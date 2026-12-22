"""
Tests for Connected Device Discovery and Real-Time Tracking
"""

import os

from starlette.testclient import TestClient

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"

from app.main import app


def test_device_rest_endpoints():
    """Verify GET /devices, POST /devices/scan, and POST /devices/register."""
    with TestClient(app) as client:
        # Initial list
        res = client.get("/devices")
        assert res.status_code == 200
        data = res.json()
        assert "devices" in data
        assert "total_connected_consoles" in data
        assert "total_lan_devices" in data
        assert "risk_summary" in data
        assert "local_ip" in data

        # Test on-demand LAN scan endpoint
        scan_res = client.post("/devices/scan")
        assert scan_res.status_code == 200
        scan_data = scan_res.json()
        assert "devices" in scan_data
        assert scan_data["total_lan_devices"] >= 1
        assert "risk_summary" in scan_data
        # At least host server should be discovered with risk posture fields
        host_device = next((d for d in scan_data["devices"] if d.get("is_local_host")), None)
        assert host_device is not None
        assert host_device["device_type"] == "server"
        assert host_device["risk_level"] in ("low", "medium", "high", "critical")
        assert "open_ports" in host_device
        assert "vulnerabilities" in host_device
        assert "target_likelihood_en" in host_device and host_device["target_likelihood_en"]

        # Register a device over HTTP
        reg_payload = {
            "device_id": "test_phone_001",
            "device_name": "Test Client Phone (Chrome Mobile)",
            "user_agent": "Mozilla/5.0 (Linux; Android 14; SM-S928B)"
        }
        post_res = client.post("/devices/register", json=reg_payload)
        assert post_res.status_code == 200
        post_data = post_res.json()
        assert post_data["status"] == "ok"
        assert post_data["device"]["device_id"] == "test_phone_001"
        assert post_data["device"]["status"] == "online"

        # Verify device appears in GET /devices
        list_res = client.get("/devices")
        assert list_res.status_code == 200
        list_data = list_res.json()
        ids = [d["device_id"] for d in list_data["devices"]]
        assert "test_phone_001" in ids


def test_device_security_risk_and_cve_assessment():
    """Verify per-device risk scoring detects vulnerable CVEs, unsafe ports, gateways, and blocks SSRF IPs."""
    from app.network_discovery import _is_safe_lan_probe_ip, assess_device_security

    # Strictly block cloud metadata & external WAN probing in LAN scanner
    assert _is_safe_lan_probe_ip("192.168.1.25") is True
    assert _is_safe_lan_probe_ip("127.0.0.1") is True
    assert _is_safe_lan_probe_ip("169.254.169.254") is False
    assert _is_safe_lan_probe_ip("8.8.8.8") is False

    from app.network_discovery import (
        _is_safe_ssdp_location_url,
        _parse_mdns_ptr_answers,
        _parse_upnp_device_xml,
        format_discovered_device_name,
        resolve_mac_vendor_and_type,
    )

    assert resolve_mac_vendor_and_type("D8-32-14-11-FC-F0", is_gateway=True) == ("Tenda Technology", "router")
    assert resolve_mac_vendor_and_type("50-0F-F5-03-9A-F8", is_gateway=False) == ("Tenda Technology", "router")
    assert resolve_mac_vendor_and_type("00-00-00-11-22-33", is_gateway=True) == ("Default Gateway", "router")

    # Naming honesty: main router, secondary sub-router/repeater, SSDP, and randomized MACs
    assert format_discovered_device_name(
        vendor="Tenda Technology",
        dev_type="router",
        is_gateway=True,
        ssdp_name="Tenda Wireless-N Broadband Router",
    ) == "Main Router — Tenda Wireless-N Broadband Router"
    assert format_discovered_device_name(
        vendor="Tenda Technology",
        dev_type="router",
        is_gateway=False,
    ) == "Router / Repeater (Tenda Technology)"
    assert format_discovered_device_name(
        vendor="Private / Randomized MAC (iOS/Android Privacy)",
        dev_type="mobile",
        is_gateway=False,
        is_private_mac=True,
    ) == "Phone / Tablet (Private MAC)"
    assert format_discovered_device_name(
        vendor="Private / Randomized MAC (iOS/Android Privacy)",
        dev_type="mobile",
        is_gateway=False,
        hostname="Rahat-iPhone",
        is_private_mac=True,
    ) == "Rahat-iPhone (Private MAC)"

    # Secondary router/repeater is flagged as a likely target even when not default gateway
    sub_router = assess_device_security(
        {
            "device_id": "lan_192_168_0_100",
            "device_name": "Router / Repeater (Tenda Technology)",
            "ip_address": "192.168.0.100",
            "mac_address": "50-0F-F5-03-9A-F8",
            "mac_vendor": "Tenda Technology",
            "device_type": "router",
            "is_gateway": False,
            "status": "detected",
            "open_ports": [],
        }
    )
    assert sub_router["is_attack_target"] is True
    assert sub_router["risk_score"] >= 10

    # SSRF guard for SSDP Location URLs and safe regex XML parser (no XXE)
    assert _is_safe_ssdp_location_url("http://192.168.0.1:1980/InternetGatewayDevice.xml") is True
    assert _is_safe_ssdp_location_url("http://127.0.0.1:8000/secret") is False
    assert _is_safe_ssdp_location_url("http://169.254.169.254/latest/meta-data/") is False
    assert _is_safe_ssdp_location_url("https://evil.example.com/dev.xml") is False
    assert _is_safe_ssdp_location_url("file:///etc/passwd") is False
    sample_xml = (
        "<root><device><manufacturer>Tenda</manufacturer>"
        "<friendlyName>Wireless-N Broadband Router</friendlyName></device></root>"
    )
    assert _parse_upnp_device_xml(sample_xml) == "Tenda Wireless-N Broadband Router"
    assert _parse_mdns_ptr_answers(b"\x00" * 4) == []

    # Case 1: Vulnerable endpoint running Telnet (23) + outdated OpenSSH (CVE-2023-38606)
    vuln_dev = assess_device_security(
        {
            "device_id": "lan_192_168_1_55",
            "device_name": "Raspberry Pi Sensor (Raspberry Pi Foundation)",
            "ip_address": "192.168.1.55",
            "mac_address": "B8-27-EB-11-22-33",
            "mac_vendor": "Raspberry Pi Foundation",
            "device_type": "iot",
            "status": "reachable",
            "open_ports": [
                {
                    "port": 23,
                    "protocol": "tcp",
                    "service": "telnet",
                    "risk": "critical",
                    "banner": "Linux telnetd",
                    "cve_matches": [],
                },
                {
                    "port": 22,
                    "protocol": "tcp",
                    "service": "ssh",
                    "risk": "medium",
                    "banner": "SSH-2.0-OpenSSH_8.9p1",
                    "cve_matches": [
                        {
                            "cve_id": "CVE-2023-38606",
                            "name": "OpenSSH Terrapin Attack",
                            "cvss": 5.9,
                            "severity": "medium",
                            "mitigation": "Upgrade OpenSSH to 9.6p1 or newer.",
                        }
                    ],
                },
            ],
        }
    )
    assert vuln_dev["risk_level"] in ("high", "critical")
    assert vuln_dev["risk_score"] >= 70
    assert vuln_dev["is_vulnerable"] is True
    assert vuln_dev["is_attack_target"] is True
    vuln_ids = {v["id"] for v in vuln_dev["vulnerabilities"]}
    assert "CVE-2023-38606" in vuln_ids
    assert "CWE-319" in vuln_ids
    assert vuln_dev["remediation_en"]
    assert vuln_dev["remediation_bn"]

    # Case 2: Gateway router with HTTP admin panel -> flagged as potential attack target
    gateway_dev = assess_device_security(
        {
            "device_id": "lan_192_168_1_1",
            "device_name": "Router / Default Gateway",
            "ip_address": "192.168.1.1",
            "mac_address": "00-11-22-33-44-55",
            "mac_vendor": "Wi-Fi Router / Default Gateway",
            "device_type": "router",
            "is_gateway": True,
            "status": "reachable",
            "open_ports": [
                {"port": 80, "protocol": "tcp", "service": "http", "risk": "medium", "banner": "HTTP/1.1 200 OK", "cve_matches": []}
            ],
        }
    )
    assert gateway_dev["is_attack_target"] is True
    assert gateway_dev["risk_level"] in ("medium", "high")
    assert gateway_dev["is_vulnerable"] is False

    # Case 3: Safe mobile device with 0 risky open ports -> low risk
    safe_dev = assess_device_security(
        {
            "device_id": "lan_192_168_1_77",
            "device_name": "Apple iPhone",
            "ip_address": "192.168.1.77",
            "mac_address": "AA-BB-CC-DD-EE-FF",
            "mac_vendor": "Apple, Inc.",
            "device_type": "mobile",
            "status": "detected",
            "open_ports": [],
        }
    )
    assert safe_dev["risk_level"] == "low"
    assert safe_dev["is_vulnerable"] is False
    assert safe_dev["is_attack_target"] is False


def test_devices_correlate_live_db_alerts():
    """Verify GET /devices correlates live DB events/incidents onto matching connected device IPs."""
    with TestClient(app) as client:
        # Register an online endpoint and ingest a scanner CVE event targeting its IP
        client.post(
            "/devices/register",
            json={
                "device_id": "target_node_99",
                "device_name": "DB Worker Host",
                "user_agent": "Mozilla/5.0 (X11; Linux x86_64)",
            },
        )
        ev_res = client.post(
            "/events",
            json={
                "source": "scanner",
                "severity": "critical",
                "type": "cve_matched",
                "details": {
                    "source_ip": "127.0.0.1",
                    "target_host": "127.0.0.1",
                    "port": 8080,
                    "cve_id": "CVE-2021-44228",
                    "cve_name": "Log4Shell (Apache Log4j RCE)",
                    "cvss": 10.0,
                },
            },
        )
        assert ev_res.status_code == 201

        dev_res = client.get("/devices")
        assert dev_res.status_code == 200
        body = dev_res.json()
        assert body["risk_summary"]["vulnerable"] >= 1
        assert body["risk_summary"]["attack_targets"] >= 1
        host_dev = next((d for d in body["devices"] if d["device_id"] == "target_node_99" or d.get("is_local_host")), None)
        assert host_dev is not None
        assert host_dev["correlated_alerts_count"] >= 1
        assert host_dev["is_vulnerable"] is True
        assert host_dev["risk_level"] in ("high", "critical")


def test_device_websocket_lifecycle():
    """Verify WebSocket device registration, real-time broadcast, and disconnect."""
    with TestClient(app) as client:
        with client.websocket_connect("/stream") as ws1:
            # Step 1: Handshake
            handshake = ws1.receive_json()
            assert handshake["type"] == "connection_established"
            assert "devices" in handshake

            # Step 2: Register device via WebSocket
            ws1.send_json({
                "type": "register_device",
                "device_id": "laptop_client_42",
                "device_name": "ThinkPad X1 (Windows Chrome)",
                "user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
            })

            # Client receives broadcasted device_list_update
            update_msg = ws1.receive_json()
            assert update_msg["type"] == "device_list_update"
            device_ids = [d["device_id"] for d in update_msg["devices"]]
            assert "laptop_client_42" in device_ids
            registered_device = next(d for d in update_msg["devices"] if d["device_id"] == "laptop_client_42")
            assert registered_device["status"] == "online"

            # Step 3: Connect a second device in parallel
            with client.websocket_connect("/stream") as ws2:
                ws2_handshake = ws2.receive_json()
                assert ws2_handshake["type"] == "connection_established"

                ws2.send_json({
                    "type": "register_device",
                    "device_id": "ipad_pro_108",
                    "device_name": "iPad Pro (Safari)",
                    "user_agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"
                })

                # ws2 receives device_list_update
                ws2_update = ws2.receive_json()
                assert ws2_update["type"] == "device_list_update"
                assert any(d["device_id"] == "ipad_pro_108" for d in ws2_update["devices"])

                # ws1 also receives the real-time broadcast of ws2 connecting!
                ws1_heard = ws1.receive_json()
                assert ws1_heard["type"] == "device_list_update"
                assert any(d["device_id"] == "ipad_pro_108" for d in ws1_heard["devices"])

            # Step 4: After ws2 disconnects, ws1 receives broadcast that ws2 is offline
            ws1_disconnect_msg = ws1.receive_json()
            assert ws1_disconnect_msg["type"] == "device_list_update"
            offline_dev = next((d for d in ws1_disconnect_msg["devices"] if d["device_id"] == "ipad_pro_108"), None)
            assert offline_dev is not None
            assert offline_dev["status"] == "offline"


def test_device_custom_labels_and_ua_model_names():
    """Verify persistent device renaming (MAC-preferred, IP fallback, clear) and UA model extraction."""
    from app.connection_mgr import normalize_device_label_key, parse_device_name_from_ua, ws_manager

    assert parse_device_name_from_ua("Mozilla/5.0 (Linux; Android 13; RMX3085) Chrome/120.0") == "Realme 8 (Chrome)"
    assert parse_device_name_from_ua("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) Safari/604.1") == "iPhone (Safari)"
    assert parse_device_name_from_ua("Mozilla/5.0 (Linux; Android 14; Pixel 7 Build/UP1A) Chrome/120.0") == "Pixel 7 (Chrome)"
    assert normalize_device_label_key(mac_address="06:ed:e6:bf:85:11", ip_address="192.168.0.102") == "device_label:mac:06-ED-E6-BF-85-11"
    assert normalize_device_label_key(mac_address="HOST_INTERFACE", ip_address="192.168.0.103") == "device_label:ip:192.168.0.103"

    with TestClient(app) as client:
        # Reject empty target
        bad = client.put("/devices/label", json={"label": "Ghost"})
        assert bad.status_code == 422

        # Seed a LAN device in manager with randomized MAC
        ws_manager.lan_devices["192.168.0.102"] = {
            "device_id": "lan_192_168_0_102",
            "device_name": "Phone / Tablet (Private MAC)",
            "ip_address": "192.168.0.102",
            "mac_address": "06-ED-E6-BF-85-11",
            "mac_vendor": "Private / Randomized MAC (iOS/Android Privacy)",
            "device_type": "mobile",
            "discovery_source": "lan_arp_scan",
            "status": "detected",
            "is_local_host": False,
            "is_gateway": False,
            "has_active_console": False,
            "open_ports": [],
            "last_seen": "2026-12-22T12:00:00+00:00",
        }

        save_res = client.put(
            "/devices/label",
            json={
                "mac_address": "06:ed:e6:bf:85:11",
                "ip_address": "192.168.0.102",
                "label": "Realme 8",
            },
        )
        assert save_res.status_code == 200
        dev = next(d for d in save_res.json()["devices"] if d["mac_address"] == "06-ED-E6-BF-85-11")
        assert dev["device_name"] == "Realme 8"
        assert dev["custom_label"] == "Realme 8"
        assert dev["detected_name"] == "Phone / Tablet (Private MAC)"

        # Verify label follows MAC even if DHCP IP changes later
        ws_manager.lan_devices.pop("192.168.0.102", None)
        ws_manager.lan_devices["192.168.0.155"] = {
            "device_id": "lan_192_168_0_155",
            "device_name": "Phone / Tablet (Private MAC)",
            "ip_address": "192.168.0.155",
            "mac_address": "06-ED-E6-BF-85-11",
            "mac_vendor": "Private / Randomized MAC (iOS/Android Privacy)",
            "device_type": "mobile",
            "discovery_source": "lan_arp_scan",
            "status": "detected",
            "is_local_host": False,
            "is_gateway": False,
            "has_active_console": False,
            "open_ports": [],
            "last_seen": "2026-12-22T12:05:00+00:00",
        }
        after_ip_change = client.get("/devices").json()["devices"]
        moved_dev = next(d for d in after_ip_change if d["ip_address"] == "192.168.0.155")
        assert moved_dev["device_name"] == "Realme 8"

        # Clear label restores auto-detected name
        clear_res = client.put(
            "/devices/label",
            json={"mac_address": "06-ED-E6-BF-85-11", "label": ""},
        )
        assert clear_res.status_code == 200
        restored = next(d for d in clear_res.json()["devices"] if d["ip_address"] == "192.168.0.155")
        assert restored["device_name"] == "Phone / Tablet (Private MAC)"
        assert restored["custom_label"] == ""
        ws_manager.lan_devices.pop("192.168.0.155", None)
