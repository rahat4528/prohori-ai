"""
WebSocket Connection Manager & Unified LAN/Session Registry for Prohori AI
Maintains real-time state of active web console sessions, discovered LAN devices,
and broadcasts synchronized device state over WebSocket to all connected operators.
"""

import asyncio
import logging
import re
import time
from datetime import UTC, datetime
from typing import Any

from fastapi import WebSocket

from .network_discovery import (
    assess_device_security,
    discover_lan_endpoints,
    get_default_gateway_ip,
    get_primary_lan_ip,
    is_lan_scan_enabled,
)

logger = logging.getLogger("prohori.websocket")


_REAL_DEVICE_MODEL_MAP: dict[str, str] = {
    "RMX3085": "Realme 8",
    "RMX3081": "Realme 8 Pro",
    "RMX3241": "Realme 8 5G",
    "RMX3151": "Realme 8i",
    "RMX3261": "Realme C21Y",
    "RMX3201": "Realme C21",
    "RMX2001": "Realme 6",
    "RMX2151": "Realme 7",
    "RMX3360": "Realme GT Master",
}

_LABEL_PREFIX = "device_label:"
_PLACEHOLDER_MACS = {"", "HOST_INTERFACE", "REMOTE_BROWSER", "00-00-00-00-00-00", "FF-FF-FF-FF-FF-FF"}


def normalize_device_label_key(mac_address: str = "", ip_address: str = "") -> str:
    """Return canonical SystemSettingRecord key preferring MAC address over IP fallback."""
    mac = (mac_address or "").strip().replace(":", "-").upper()
    if mac and mac not in _PLACEHOLDER_MACS and re.match(r"^[0-9A-F]{2}(?:-[0-9A-F]{2}){5}$", mac):
        return f"{_LABEL_PREFIX}mac:{mac}"
    ip = (ip_address or "").strip()
    if ip:
        return f"{_LABEL_PREFIX}ip:{ip}"
    return ""


def _extract_ua_model_label(user_agent: str) -> str:
    """Extract genuine mobile model token sent by Android browsers without guessing."""
    if not user_agent:
        return ""
    for model_code, friendly in _REAL_DEVICE_MODEL_MAP.items():
        if re.search(rf"\b{re.escape(model_code)}\b", user_agent, flags=re.IGNORECASE):
            return friendly
    m_rmx = re.search(r"\b(RMX\d{4}[A-Z]?)\b", user_agent, flags=re.IGNORECASE)
    if m_rmx:
        return f"Realme {m_rmx.group(1).upper()}"
    m_named = re.search(r"\b((?:Pixel|Redmi|POCO|OnePlus)\s+[A-Za-z0-9 +\-]{1,18}?)(?:\s+Build/|;|\))", user_agent, flags=re.IGNORECASE)
    if m_named:
        return m_named.group(1).strip()
    m_sm = re.search(r"\b(SM-[A-Z0-9]{4,8})\b", user_agent)
    if m_sm:
        return f"Samsung {m_sm.group(1)}"
    return ""


def parse_device_name_from_ua(user_agent: str) -> str:
    """Derive a friendly device label from the HTTP User-Agent."""
    ua = user_agent.lower()
    os_name = "LAN Host"
    if "windows" in ua:
        os_name = "Windows PC"
    elif "android" in ua:
        model_label = _extract_ua_model_label(user_agent)
        os_name = model_label or "Android Smartphone"
    elif "iphone" in ua:
        os_name = "iPhone"
    elif "ipad" in ua:
        os_name = "iPad"
    elif "macintosh" in ua or "mac os" in ua:
        os_name = "MacBook / Mac"
    elif "linux" in ua:
        os_name = "Linux Machine"

    browser = "Browser"
    if "edg" in ua:
        browser = "Edge"
    elif "chrome" in ua or "crios" in ua:
        browser = "Chrome"
    elif "firefox" in ua or "fxios" in ua:
        browser = "Firefox"
    elif "safari" in ua and "chrome" not in ua:
        browser = "Safari"

    return f"{os_name} ({browser})"


class ConnectionManager:
    def __init__(self, max_sessions: int = 500, offline_session_ttl_sec: int = 3600):
        self.active_connections: set[WebSocket] = set()
        self.sessions: dict[str, dict[str, Any]] = {}
        self.lan_devices: dict[str, dict[str, Any]] = {}
        self.ws_to_device: dict[WebSocket, str] = {}
        self.device_to_ws: dict[str, set[WebSocket]] = {}
        self._lan_scan_lock = asyncio.Lock()
        self._last_lan_scan: float = 0
        self._bg_tasks: set[asyncio.Task[Any]] = set()
        self._db_ip_intel: dict[str, dict[str, Any]] = {}
        self.custom_labels: dict[str, str] = {}
        self.max_sessions = max_sessions
        self.offline_session_ttl_sec = offline_session_ttl_sec

    def set_db_ip_intel(self, intel_map: dict[str, dict[str, Any]]) -> None:
        """Store latest DB alert/incident/denylist telemetry per IP for device risk correlation."""
        self._db_ip_intel = intel_map

    def set_custom_labels(self, labels: dict[str, str]) -> None:
        """Replace in-memory custom device labels loaded from persistent storage."""
        self.custom_labels = dict(labels)

    def update_custom_label(self, key: str, label: str) -> None:
        """Set or remove a single custom device label in memory."""
        if not key:
            return
        if label:
            self.custom_labels[key] = label
        else:
            self.custom_labels.pop(key, None)

    def _lookup_custom_label(self, mac_address: str, ip_address: str) -> str:
        mac_key = normalize_device_label_key(mac_address=mac_address)
        if mac_key and mac_key in self.custom_labels:
            return self.custom_labels[mac_key]
        ip_key = normalize_device_label_key(ip_address=ip_address)
        if ip_key and ip_key in self.custom_labels:
            return self.custom_labels[ip_key]
        return ""

    def _prune_stale_sessions(self) -> None:
        now = time.time()
        to_remove: list[str] = []
        for dev_id, sess in self.sessions.items():
            if sess.get("status") == "offline":
                try:
                    last_dt = datetime.fromisoformat(sess.get("last_seen", ""))
                    if last_dt.tzinfo is None:
                        last_dt = last_dt.replace(tzinfo=UTC)
                    if now - last_dt.timestamp() > self.offline_session_ttl_sec:
                        to_remove.append(dev_id)
                except Exception:
                    pass
        for dev_id in to_remove:
            self.sessions.pop(dev_id, None)
        while len(self.sessions) > self.max_sessions:
            offline_candidate = next(
                (k for k, v in self.sessions.items() if v.get("status") == "offline"),
                None,
            )
            if offline_candidate:
                self.sessions.pop(offline_candidate, None)
            else:
                break

    def normalize_client_ip(self, raw_ip: str) -> tuple[str, bool]:
        """Normalize localhost / loopback to host's primary physical LAN IP."""
        if not raw_ip or raw_ip in ("127.0.0.1", "::1", "localhost", "testclient"):
            return get_primary_lan_ip(), True
        return raw_ip, False

    async def connect(
        self,
        websocket: WebSocket,
        client_ip: str = "127.0.0.1",
        user_agent: str = ""
    ) -> None:
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)

        real_ip, is_local = self.normalize_client_ip(client_ip)
        logger.info(f"WebSocket client connected from {real_ip} (local={is_local}). Total sockets: {len(self.active_connections)}")

        # Trigger background passive discovery (active probing runs only when ENABLE_LAN_SCAN=true or manual scan)
        if time.time() - self._last_lan_scan > 45:
            task = asyncio.create_task(
                self.scan_and_refresh_lan(broadcast_after=False, active_port_scan=is_lan_scan_enabled())
            )
            self._bg_tasks.add(task)
            task.add_done_callback(self._bg_tasks.discard)

        # Send welcome/handshake event including current devices snapshot
        try:
            summary = self.get_network_summary()
            await websocket.send_json({
                "type": "connection_established",
                "message": "Connected to Prohori AI live event stream",
                "client_ip": real_ip,
                "is_local_host": is_local,
                "active_clients": len(self.active_connections),
                "devices": summary["devices"],
                "total_connected": summary["total_connected_consoles"],
                "total_lan_devices": summary["total_lan_devices"],
                "risk_summary": summary["risk_summary"],
                "local_ip": summary["local_ip"],
                "default_gateway": summary["default_gateway"],
                "subnet": summary["subnet"]
            })
        except Exception:
            pass

    async def register_device(
        self,
        websocket: WebSocket,
        device_id: str | None,
        device_name: str | None,
        client_ip: str = "127.0.0.1",
        user_agent: str = ""
    ) -> dict[str, Any]:
        """Register or update a client web console session associated with a WebSocket."""
        now_iso = datetime.now(UTC).isoformat()
        real_ip, is_local = self.normalize_client_ip(client_ip)

        if not device_id or str(device_id).strip() == "":
            device_id = f"dev_{real_ip.replace('.', '_')}"
        if not device_name or str(device_name).strip() == "":
            device_name = parse_device_name_from_ua(user_agent)

        existing = self.sessions.get(device_id)
        if existing:
            existing["device_name"] = device_name
            existing["ip_address"] = real_ip
            existing["user_agent"] = user_agent
            existing["status"] = "online"
            existing["is_local_host"] = is_local
            existing["has_active_console"] = True
            existing["last_seen"] = now_iso
            session_record = existing
        else:
            session_record = {
                "device_id": device_id,
                "device_name": device_name,
                "ip_address": real_ip,
                "user_agent": user_agent,
                "status": "online",
                "is_local_host": is_local,
                "has_active_console": True,
                "discovery_source": "websocket_session",
                "connected_at": now_iso,
                "last_seen": now_iso,
            }
            self.sessions[device_id] = session_record

        self.ws_to_device[websocket] = device_id
        if device_id not in self.device_to_ws:
            self.device_to_ws[device_id] = set()
        self.device_to_ws[device_id].add(websocket)

        logger.info(f"Console session registered: {device_id} ({device_name}) at {real_ip}")

        # Broadcast live update to all connected clients
        await self.broadcast_device_update()
        return session_record

    async def register_device_http(
        self,
        device_id: str | None,
        device_name: str | None,
        client_ip: str = "127.0.0.1",
        user_agent: str = ""
    ) -> dict[str, Any]:
        """Register or update a client device session over HTTP."""
        now_iso = datetime.now(UTC).isoformat()
        real_ip, is_local = self.normalize_client_ip(client_ip)

        if not device_id or str(device_id).strip() == "":
            device_id = f"dev_{real_ip.replace('.', '_')}"
        if not device_name or str(device_name).strip() == "":
            device_name = parse_device_name_from_ua(user_agent)

        session_record = {
            "device_id": device_id,
            "device_name": device_name,
            "ip_address": real_ip,
            "user_agent": user_agent,
            "status": "online",
            "is_local_host": is_local,
            "has_active_console": True,
            "discovery_source": "websocket_session",
            "connected_at": now_iso,
            "last_seen": now_iso,
        }
        self.sessions[device_id] = session_record
        await self.broadcast_device_update()
        return session_record

    async def heartbeat(self, websocket: WebSocket | None = None, device_id: str | None = None) -> None:
        """Update last seen timestamp for a session."""
        now_iso = datetime.now(UTC).isoformat()
        target_id = device_id
        if not target_id and websocket:
            target_id = self.ws_to_device.get(websocket)

        if target_id and target_id in self.sessions:
            self.sessions[target_id]["last_seen"] = now_iso
            self.sessions[target_id]["status"] = "online"

    async def disconnect(self, websocket: WebSocket) -> None:
        """Remove a disconnected WebSocket client and update device state."""
        self.active_connections.discard(websocket)
        target_id = self.ws_to_device.pop(websocket, None)
        logger.info(f"WebSocket client disconnected ({target_id}). Active sockets: {len(self.active_connections)}")

        if target_id and target_id in self.device_to_ws:
            self.device_to_ws[target_id].discard(websocket)
            if not self.device_to_ws[target_id]:
                # No more active sockets for this session
                del self.device_to_ws[target_id]
                if target_id in self.sessions:
                    self.sessions[target_id]["status"] = "offline"
                    self.sessions[target_id]["has_active_console"] = False
                    self.sessions[target_id]["last_seen"] = datetime.now(UTC).isoformat()

                await self.broadcast_device_update()

    async def scan_and_refresh_lan(
        self,
        broadcast_after: bool = True,
        active_port_scan: bool | None = None,
    ) -> list[dict[str, Any]]:
        """Perform LAN discovery (passive ARP unless active_port_scan enabled), cache, and broadcast."""
        async with self._lan_scan_lock:
            try:
                endpoints = await discover_lan_endpoints(active_port_scan=active_port_scan)
                new_map = {}
                for ep in endpoints:
                    new_map[ep["ip_address"]] = ep
                self.lan_devices = new_map
                self._last_lan_scan = time.time()
                logger.info(f"LAN discovery complete: {len(self.lan_devices)} network assets identified.")
            except Exception as e:
                logger.warning(f"LAN discovery failed: {e}")

        if broadcast_after:
            await self.broadcast_device_update()

        return self.get_unified_devices()

    def get_unified_devices(self) -> list[dict[str, Any]]:
        """
        Produce a unified list of devices by merging:
        1. Live LAN endpoints discovered via ARP & subnet probes.
        2. Active WebSocket operator console sessions.
        """
        lan_by_ip = {ep["ip_address"]: dict(ep) for ep in self.lan_devices.values()}
        devices: dict[str, dict[str, Any]] = {}
        consumed_ips: set[str] = set()

        # 1. Process all registered console sessions
        for dev_id, session in self.sessions.items():
            ip = session["ip_address"]
            lan_match = lan_by_ip.get(ip)
            dev_type = session.get("device_type")
            if not dev_type or dev_type == "unknown":
                if lan_match:
                    dev_type = lan_match.get("device_type", "laptop")
                elif "android" in session.get("user_agent", "").lower() or "iphone" in session.get("user_agent", "").lower():
                    dev_type = "mobile"
                else:
                    dev_type = "laptop"

            is_online = session.get("status") == "online" and session.get("has_active_console", False)
            raw_device = {
                "device_id": dev_id,
                "device_name": session.get("device_name", "Web Console"),
                "ip_address": ip,
                "mac_address": lan_match.get("mac_address", "REMOTE_BROWSER") if lan_match else "REMOTE_BROWSER",
                "mac_vendor": lan_match.get("mac_vendor", "Web Console Session") if lan_match else "Web Console Session",
                "device_type": dev_type,
                "discovery_source": "both" if lan_match else "websocket_session",
                "user_agent": session.get("user_agent", ""),
                "status": "online" if is_online else "offline",
                "is_local_host": session.get("is_local_host", False),
                "is_gateway": bool(lan_match.get("is_gateway", False)) if lan_match else False,
                "has_active_console": is_online,
                "open_ports": list(lan_match.get("open_ports", [])) if lan_match else [],
                "connected_at": session.get("connected_at", ""),
                "last_seen": session.get("last_seen", "")
            }
            devices[dev_id] = assess_device_security(raw_device, self._db_ip_intel.get(ip))
            if is_online:
                consumed_ips.add(ip)

        # 2. Add remaining LAN devices that have not opened an active console
        for ip, lan_dev in lan_by_ip.items():
            if ip not in consumed_ips:
                devices[lan_dev["device_id"]] = assess_device_security(dict(lan_dev), self._db_ip_intel.get(ip))

        device_list = list(devices.values())
        for dev in device_list:
            detected = str(dev.get("device_name") or "")
            dev["detected_name"] = detected
            custom = self._lookup_custom_label(
                str(dev.get("mac_address") or ""),
                str(dev.get("ip_address") or ""),
            )
            dev["custom_label"] = custom
            if custom:
                dev["device_name"] = custom

        def sort_priority(d: dict[str, Any]) -> tuple[int, int, int, str]:
            risk_rank = 0 if d.get("risk_level") in ("critical", "high") else (1 if d.get("is_vulnerable") or d.get("is_attack_target") else 2)
            if d.get("is_local_host"):
                role_rank = 0
            elif d.get("has_active_console") and d.get("status") == "online":
                role_rank = 1
            elif d.get("is_gateway"):
                role_rank = 2
            elif d.get("status") == "reachable":
                role_rank = 3
            elif d.get("status") == "detected":
                role_rank = 4
            else:
                role_rank = 5

            return (-int(d.get("risk_score", 0)), risk_rank, role_rank, d.get("ip_address", ""))

        device_list.sort(key=sort_priority)
        return device_list

    def get_active_devices(self) -> list[dict[str, Any]]:
        """Return list of active online devices."""
        return [d for d in self.get_unified_devices() if d.get("status") == "online" or d.get("has_active_console")]

    def get_network_summary(self) -> dict[str, Any]:
        """Produce full network inventory summary for REST and WebSocket payloads."""
        self._prune_stale_sessions()
        devices = self.get_unified_devices()
        local_ip = get_primary_lan_ip()
        gateway = get_default_gateway_ip()

        active_consoles = sum(1 for d in devices if d.get("has_active_console") and d.get("status") == "online")
        lan_count = sum(1 for d in devices if d.get("discovery_source") in ("lan_arp_scan", "both"))
        risk_summary = {
            "critical": sum(1 for d in devices if d.get("risk_level") == "critical"),
            "high": sum(1 for d in devices if d.get("risk_level") == "high"),
            "medium": sum(1 for d in devices if d.get("risk_level") == "medium"),
            "low": sum(1 for d in devices if d.get("risk_level") == "low"),
            "vulnerable": sum(1 for d in devices if d.get("is_vulnerable")),
            "attack_targets": sum(1 for d in devices if d.get("is_attack_target")),
            "suspicious_sources": sum(1 for d in devices if d.get("exposure_role") == "suspicious_source"),
            "blocked": sum(1 for d in devices if d.get("is_blocked")),
        }

        parts = local_ip.split(".")
        subnet = f"{parts[0]}.{parts[1]}.{parts[2]}.0/24" if len(parts) == 4 else "192.168.1.0/24"

        return {
            "devices": devices,
            "total_connected_consoles": max(active_consoles, 1 if self.active_connections else 0),
            "total_lan_devices": lan_count,
            "total_registered": len(devices),
            "risk_summary": risk_summary,
            "lan_active_scan_enabled": is_lan_scan_enabled(),
            "local_ip": local_ip,
            "default_gateway": gateway,
            "subnet": subnet,
            "timestamp": datetime.now(UTC).isoformat()
        }

    async def broadcast_device_update(self) -> None:
        """Broadcast updated unified device list to all connected clients."""
        summary = self.get_network_summary()
        await self.broadcast({
            "type": "device_list_update",
            "devices": summary["devices"],
            "total_connected": summary["total_connected_consoles"],
            "total_lan_devices": summary["total_lan_devices"],
            "risk_summary": summary["risk_summary"],
            "local_ip": summary["local_ip"],
            "default_gateway": summary["default_gateway"],
            "subnet": summary["subnet"]
        })

    async def broadcast(self, message: dict[str, Any]) -> None:
        """Broadcast payload to all currently connected WebSocket clients."""
        if not self.active_connections:
            return

        dead_connections = set()
        for connection in list(self.active_connections):
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.debug(f"Failed to deliver websocket message: {e}")
                dead_connections.add(connection)

        for dead in dead_connections:
            await self.disconnect(dead)


# Global singleton instance
ws_manager = ConnectionManager()
