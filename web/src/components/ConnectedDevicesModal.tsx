import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  Check,
  Crosshair,
  Info,
  Laptop,
  Network,
  Pencil,
  RefreshCw,
  Router,
  Server,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Wifi,
  X
} from "lucide-react";
import type { ConnectedDevice } from "../types";
import { formatRelativeTime } from "../utils/deviceInfo";

interface ConnectedDevicesModalProps {
  isOpen: boolean;
  onClose: () => void;
  devices: ConnectedDevice[];
  currentDeviceId: string;
  globalLanguage: "en" | "bn";
  localIp?: string;
  defaultGateway?: string | null;
  subnet?: string;
  apIsolationDetected?: boolean;
  onRefresh?: () => void;
  onTriggerLanScan?: () => Promise<void> | void;
  onSaveDeviceLabel?: (payload: {
    mac_address?: string;
    ip_address?: string;
    label: string;
  }) => Promise<void>;
}

type DeviceFilterTab = "all" | "risky" | "targets" | "consoles" | "lan";

const RISK_LABEL: Record<string, { en: string; bn: string; marker: string }> = {
  critical: { en: "Very High Risk", bn: "খুব বেশি ঝুঁকি", marker: "▲" },
  high: { en: "High Risk", bn: "বেশি ঝুঁকি", marker: "◆" },
  medium: { en: "Needs Check", bn: "সতর্ক থাকুন", marker: "●" },
  low: { en: "Safe", bn: "নিরাপদ", marker: "✓" }
};

export const ConnectedDevicesModal: React.FC<ConnectedDevicesModalProps> = ({
  isOpen,
  onClose,
  devices,
  currentDeviceId,
  globalLanguage,
  localIp = "",
  defaultGateway = "",
  subnet = "",
  apIsolationDetected = false,
  onRefresh,
  onTriggerLanScan,
  onSaveDeviceLabel
}) => {
  const isBn = globalLanguage === "bn";
  const [activeTab, setActiveTab] = useState<DeviceFilterTab>("all");
  const [isScanning, setIsScanning] = useState<boolean>(false);
  const [scanStatus, setScanStatus] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [editingDeviceId, setEditingDeviceId] = useState<string | null>(null);
  const [draftLabel, setDraftLabel] = useState<string>("");
  const [isSavingLabel, setIsSavingLabel] = useState<boolean>(false);
  const [labelError, setLabelError] = useState<string | null>(null);

  const onRefreshRef = useRef(onRefresh);
  useEffect(() => {
    onRefreshRef.current = onRefresh;
  }, [onRefresh]);

  useEffect(() => {
    if (isOpen) {
      onRefreshRef.current?.();
    }
  }, [isOpen]);

  useEffect(() => {
    if (!isOpen) return;
    const prevBodyOverflow = document.body.style.overflow;
    const prevHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = prevBodyOverflow;
      document.documentElement.style.overflow = prevHtmlOverflow;
    };
  }, [isOpen]);

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        if (editingDeviceId) {
          setEditingDeviceId(null);
          setLabelError(null);
          return;
        }
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose, editingDeviceId]);

  const startRename = (device: ConnectedDevice) => {
    setEditingDeviceId(device.device_id || device.ip_address);
    setDraftLabel(device.custom_label || device.device_name || "");
    setLabelError(null);
  };

  const handleLabelSubmit = async (device: ConnectedDevice, nextLabel: string) => {
    if (!onSaveDeviceLabel || isSavingLabel) return;
    setIsSavingLabel(true);
    setLabelError(null);
    try {
      await onSaveDeviceLabel({
        mac_address: device.mac_address || "",
        ip_address: device.ip_address || "",
        label: nextLabel.trim()
      });
      setEditingDeviceId(null);
      setDraftLabel("");
    } catch (err) {
      setLabelError(
        err instanceof Error
          ? err.message
          : isBn
          ? "নাম সংরক্ষণ করা যায়নি।"
          : "Could not save device name."
      );
    } finally {
      setIsSavingLabel(false);
    }
  };

  if (!isOpen) return null;

  const handleScanClick = async () => {
    if (isScanning || !onTriggerLanScan) return;
    setIsScanning(true);
    setScanStatus(null);
    try {
      await onTriggerLanScan();
      setIsScanning(false);
      setScanStatus({
        type: "success",
        text: isBn ? "সম্পন্ন! সব ডিভাইস যাচাই করা হয়েছে।" : "Done! Device safety updated."
      });
    } catch {
      setIsScanning(false);
      setScanStatus({
        type: "error",
        text: isBn ? "স্ক্যান সম্পন্ন করা যায়নি।" : "Could not check devices right now."
      });
    } finally {
      setTimeout(() => setScanStatus(null), 4000);
    }
  };

  const isRiskyOrVulnerable = (d: ConnectedDevice): boolean =>
    d.risk_level === "critical" ||
    d.risk_level === "high" ||
    Boolean(d.is_vulnerable) ||
    Boolean(d.is_blocked) ||
    Boolean(d.active_incident_id);

  const riskyDevices = devices.filter(isRiskyOrVulnerable);
  const vulnerableCount = devices.filter((d) => Boolean(d.is_vulnerable)).length;
  const targetDevices = devices.filter((d) => Boolean(d.is_attack_target));
  const activeConsoles = devices.filter((d) => d.has_active_console || d.status === "online");
  const lanOnlyDevices = devices.filter(
    (d) => !d.has_active_console && d.discovery_source !== "websocket_session"
  );
  const lowRiskCount = Math.max(0, devices.length - riskyDevices.length);
  const allUnprobedPassive =
    devices.length > 0 &&
    devices.every((d) => (d.open_ports?.length || 0) === 0 && !d.is_vulnerable && !d.is_blocked);

  const filteredDevices = devices.filter((d) => {
    if (activeTab === "risky") return isRiskyOrVulnerable(d);
    if (activeTab === "targets") return Boolean(d.is_attack_target);
    if (activeTab === "consoles") return d.has_active_console || d.status === "online";
    if (activeTab === "lan") return !d.has_active_console;
    return true;
  });

  const getDeviceIcon = (device: ConnectedDevice) => {
    const devType = device.device_type || "";
    const nameLower = `${device.device_name || ""} ${device.device_model || ""}`.toLowerCase();
    const vendorLower = (device.mac_vendor || "").toLowerCase();

    if (device.is_local_host || devType === "server" || nameLower.includes("server")) {
      return <Server size={18} color="var(--navy)" />;
    }
    if (device.is_gateway || devType === "router" || nameLower.includes("router") || nameLower.includes("gateway")) {
      return <Router size={18} color="var(--navy)" />;
    }
    if (
      devType === "mobile" ||
      nameLower.includes("phone") ||
      nameLower.includes("android") ||
      nameLower.includes("realme") ||
      nameLower.includes("redmi") ||
      nameLower.includes("poco") ||
      nameLower.includes("pixel") ||
      nameLower.includes("oneplus") ||
      nameLower.includes("samsung") ||
      nameLower.includes("ipad") ||
      vendorLower.includes("apple") ||
      vendorLower.includes("samsung")
    ) {
      return <Smartphone size={18} color="var(--navy)" />;
    }
    if (
      devType === "laptop" ||
      nameLower.includes("pc") ||
      nameLower.includes("windows") ||
      nameLower.includes("elitebook") ||
      nameLower.includes("thinkpad") ||
      nameLower.includes("probook") ||
      nameLower.includes("pavilion") ||
      nameLower.includes("ideapad") ||
      nameLower.includes("vivobook") ||
      nameLower.includes("latitude") ||
      nameLower.includes("macbook") ||
      nameLower.includes("mac") ||
      vendorLower.includes("intel") ||
      vendorLower.includes("hp") ||
      vendorLower.includes("dell") ||
      vendorLower.includes("lenovo")
    ) {
      return <Laptop size={18} color="var(--navy)" />;
    }
    return <Network size={18} color="var(--navy)" />;
  };

  const getFriendlyTypeLabel = (device: ConnectedDevice): string => {
    const devType = device.device_type || "";
    const modelStr = (device.device_model || "").trim();
    const hasPrivateMac = (device.mac_vendor || "").includes("Private / Randomized MAC");

    if (device.is_local_host) {
      return modelStr
        ? isBn
          ? `আপনার মূল কম্পিউটার · মডেল: ${modelStr}`
          : `Main Computer · Model: ${modelStr}`
        : isBn
          ? "আপনার মূল কম্পিউটার (এই সার্ভার)"
          : "Main Computer (Runs Prohori)";
    }
    if (device.is_gateway) {
      return modelStr
        ? isBn
          ? `প্রধান ওয়াই-ফাই রাউটার · ${modelStr}`
          : `Main Wi-Fi Router · ${modelStr}`
        : isBn
          ? "আপনার প্রধান ওয়াই-ফাই রাউটার"
          : "Main Wi-Fi Router";
    }
    if (devType === "router") {
      return modelStr
        ? isBn
          ? `অতিরিক্ত রাউটার / রিপিটার · ${modelStr}`
          : `Secondary Router / Repeater · ${modelStr}`
        : isBn
          ? "অতিরিক্ত রাউটার / রিপিটার"
          : "Secondary Router / Repeater";
    }
    if (devType === "mobile") {
      if (modelStr) {
        return isBn ? `ফোন / ট্যাবলেট · মডেল: ${modelStr}` : `Phone or Tablet · Model: ${modelStr}`;
      }
      if (hasPrivateMac) {
        return isBn
          ? "ফোন / ট্যাবলেট · Private MAC মডেলের তথ্য লুকিয়ে রাখে — ফোনে অ্যাপ খুলুন বা Rename করুন"
          : "Phone or Tablet · Private MAC hides model on Wi-Fi — open app on phone or Rename";
      }
      return isBn ? "মোবাইল ফোন বা ট্যাবলেট" : "Phone or Tablet";
    }
    if (devType === "iot") {
      return modelStr
        ? isBn
          ? `স্মার্ট ডিভাইস · ${modelStr}`
          : `Smart Device · ${modelStr}`
        : isBn
          ? "স্মার্ট হোম / IoT ডিভাইস"
          : "Smart Device / Gadget";
    }
    if (device.has_active_console) {
      return modelStr
        ? isBn
          ? `ড্যাশবোর্ডে যুক্ত · মডেল: ${modelStr}`
          : `Opened Dashboard · Model: ${modelStr}`
        : isBn
          ? "ওয়েব ব্রাউজারে যুক্ত ডিভাইস"
          : "Opened This Dashboard";
    }
    if (modelStr) {
      return isBn ? `ডিভাইস মডেল: ${modelStr}` : `Device Model: ${modelStr}`;
    }
    if (device.mac_vendor && !device.mac_vendor.includes("Generic") && !device.mac_vendor.includes("Host")) {
      return isBn ? `${device.mac_vendor} ডিভাইস` : `${device.mac_vendor} Device`;
    }
    return isBn ? "ওয়াই-ফাইয়ে যুক্ত কম্পিউটার বা ডিভাইস" : "Computer / Device on Your Wi-Fi";
  };

  const networkAccessUrl = localIp ? `http://${localIp}:3000` : (isBn ? "অনুপলব্ধ" : "Not detected");

  const filterTabs: Array<{ id: DeviceFilterTab; label: string; count: number }> = [
    { id: "all", label: isBn ? "সব ডিভাইস" : "All Devices", count: devices.length },
    { id: "risky", label: isBn ? "ঝুঁকিপূর্ণ ও দুর্বল" : "Need Attention", count: riskyDevices.length },
    { id: "targets", label: isBn ? "সম্ভাব্য টার্গেট" : "Possible Targets", count: targetDevices.length },
    { id: "consoles", label: isBn ? "অ্যাপে সংযুক্ত" : "Using App", count: activeConsoles.length },
    { id: "lan", label: isBn ? "অন্যান্য ডিভাইস" : "Other Wi-Fi", count: lanOnlyDevices.length }
  ];

  return (
    <div
      style={{
        position: "fixed",
        inset: 0,
        backgroundColor: "var(--navy-alpha-75)",
        backdropFilter: "blur(4px)",
        zIndex: 2000,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "16px",
        overscrollBehavior: "contain"
      }}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={isBn ? "ওয়াই-ফাই ও নেটওয়ার্ক নিরাপত্তা পরীক্ষা" : "Wi-Fi & Network Safety Check"}
    >
      <div
        style={{
          background: "var(--cream)",
          color: "var(--navy)",
          width: "100%",
          maxWidth: "920px",
          borderRadius: "12px",
          border: "2px solid var(--navy-alpha-20)",
          boxShadow: "var(--shadow-lg)",
          display: "flex",
          flexDirection: "column",
          maxHeight: "90vh",
          overflow: "hidden"
        }}
        onClick={(e) => e.stopPropagation()}
      >
        {/* Modal Header */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "14px 20px",
            borderBottom: "1px solid var(--navy-alpha-15)",
            background: "var(--navy)",
            color: "var(--cream)",
            gap: "12px",
            flexWrap: "wrap",
            flexShrink: 0
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "12px", flex: "1 1 260px", minWidth: 0 }}>
            <div
              style={{
                width: "36px",
                height: "36px",
                borderRadius: "8px",
                backgroundColor: "var(--coral)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0
              }}
            >
              <Wifi size={20} color="var(--navy)" />
            </div>
            <div>
              <h2 style={{ margin: 0, fontSize: "18px", fontWeight: 800, color: "var(--cream)" }}>
                {isBn ? "ওয়াই-ফাই ও নেটওয়ার্ক নিরাপত্তা" : "Wi-Fi & Network Safety Check"}
              </h2>
              <p
                style={{
                  margin: "2px 0 0 0",
                  fontSize: "12px",
                  color: "var(--cream-alpha-75)"
                }}
              >
                {isBn
                  ? `কোন ডিভাইস নিরাপদ, দুর্বল বা হ্যাকের টার্গেট হতে পারে তা সহজভাবে দেখুন${subnet ? ` (${subnet})` : ""}`
                  : `See which devices on your Wi-Fi are safe, have weak spots, or could be attacked${subnet ? ` (${subnet})` : ""}`}
              </p>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", justifyContent: "flex-end", gap: "8px", marginLeft: "auto", flexShrink: 0, flexWrap: "wrap" }}>
            {onTriggerLanScan && (
              <button
                type="button"
                onClick={handleScanClick}
                disabled={isScanning}
                className="btn"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "6px",
                  padding: "7px 14px",
                  fontSize: "12px",
                  fontWeight: 800,
                  color: "var(--navy)",
                  background: "var(--coral)",
                  border: "1px solid var(--coral)",
                  borderRadius: "6px",
                  cursor: isScanning ? "wait" : "pointer"
                }}
                title={isBn ? "সব ডিভাইস নতুন করে পরীক্ষা করুন" : "Check all connected devices again"}
              >
                <RefreshCw
                  size={13}
                  color="var(--navy)"
                  style={{ animation: isScanning ? "spin 1s linear infinite" : "none" }}
                />
                <span>
                  {isScanning
                    ? isBn
                      ? "যাচাই চলছে..."
                      : "Checking..."
                    : isBn
                    ? "সব ডিভাইস যাচাই করুন"
                    : "Check All Devices"}
                </span>
              </button>
            )}

            {onRefresh && (
              <button
                type="button"
                onClick={onRefresh}
                className="btn"
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "5px",
                  padding: "7px 10px",
                  fontSize: "12px",
                  fontWeight: 700,
                  color: "var(--cream)",
                  background: "var(--cream-alpha-15)",
                  border: "1px solid var(--cream-alpha-30)",
                  borderRadius: "6px",
                  cursor: "pointer"
                }}
                title={isBn ? "তালিকা রিফ্রেশ করুন" : "Refresh list"}
                aria-label={isBn ? "তালিকা রিফ্রেশ করুন" : "Refresh device list"}
              >
                <RefreshCw size={13} color="var(--cream)" />
              </button>
            )}

            {scanStatus && (
              <span
                role="status"
                style={{
                  fontSize: "11px",
                  padding: "4px 8px",
                  borderRadius: "4px",
                  background: scanStatus.type === "success" ? "var(--cream-alpha-20)" : "var(--coral-alpha-20)",
                  color: scanStatus.type === "success" ? "var(--cream)" : "var(--coral)",
                  border: `1px solid ${scanStatus.type === "success" ? "var(--cream-alpha-30)" : "var(--coral)"}`,
                  fontWeight: 700
                }}
              >
                {scanStatus.text}
              </span>
            )}

            <button
              type="button"
              onClick={onClose}
              className="btn"
              style={{
                background: "transparent",
                border: "none",
                cursor: "pointer",
                padding: "6px",
                color: "var(--cream)",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                borderRadius: "6px"
              }}
              aria-label="Close modal"
            >
              <X size={20} color="var(--cream)" />
            </button>
          </div>
        </div>

        {/* 4 Beginner-Friendly Summary Cards */}
        <div
          style={{
            padding: "10px 22px",
            background: "var(--navy-alpha-08)",
            borderBottom: "1px solid var(--navy-alpha-15)",
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(175px, 1fr))",
            gap: "8px"
          }}
        >
          <button
            type="button"
            onClick={() => setActiveTab("risky")}
            style={{
              textAlign: "left",
              padding: "9px 12px",
              borderRadius: "8px",
              background: riskyDevices.length > 0 ? "var(--coral-alpha-20)" : "var(--cream)",
              border: `1.5px solid ${riskyDevices.length > 0 ? "var(--coral)" : "var(--navy-alpha-15)"}`,
              cursor: "pointer",
              color: "var(--navy)"
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: "11px", fontWeight: 800 }}>
              <span>{isBn ? "সতর্কতা প্রয়োজন" : "RISKY DEVICES"}</span>
              <ShieldAlert size={14} color="var(--navy)" />
            </div>
            <div className="font-tabular" style={{ fontSize: "17px", fontWeight: 800, marginTop: "2px" }}>
              {riskyDevices.length} {isBn ? "টি ঝুঁকিপূর্ণ" : "Need Attention"}
            </div>
            <div style={{ fontSize: "10.5px", color: "var(--navy-alpha-75)", marginTop: "2px" }}>
              {isBn ? "বেশি ঝুঁকি বা ব্লক করা আছে" : "Open doors or recent alerts"}
            </div>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("risky")}
            style={{
              textAlign: "left",
              padding: "9px 12px",
              borderRadius: "8px",
              background: vulnerableCount > 0 ? "var(--coral-alpha-15)" : "var(--cream)",
              border: `1.5px solid ${vulnerableCount > 0 ? "var(--coral)" : "var(--navy-alpha-15)"}`,
              cursor: "pointer",
              color: "var(--navy)"
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: "11px", fontWeight: 800 }}>
              <span>{isBn ? "দুর্বলতা পাওয়া গেছে" : "WEAKNESSES"}</span>
              <AlertTriangle size={14} color="var(--navy)" />
            </div>
            <div className="font-tabular" style={{ fontSize: "17px", fontWeight: 800, marginTop: "2px" }}>
              {vulnerableCount} {isBn ? "টি দুর্বল" : "Have Weak Spots"}
            </div>
            <div style={{ fontSize: "10.5px", color: "var(--navy-alpha-75)", marginTop: "2px" }}>
              {isBn ? "অনিরাপদ সেবা বা পুরোনো অ্যাপ" : "Unsafe ports or old software"}
            </div>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("targets")}
            style={{
              textAlign: "left",
              padding: "9px 12px",
              borderRadius: "8px",
              background: "var(--cream)",
              border: "1.5px solid var(--navy-alpha-25)",
              cursor: "pointer",
              color: "var(--navy)"
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: "11px", fontWeight: 800 }}>
              <span>{isBn ? "সম্ভাব্য আক্রমণের লক্ষ্য" : "POSSIBLE TARGETS"}</span>
              <Crosshair size={14} color="var(--navy)" />
            </div>
            <div className="font-tabular" style={{ fontSize: "17px", fontWeight: 800, marginTop: "2px" }}>
              {targetDevices.length} {isBn ? "টি টার্গেট" : "Likely Targets"}
            </div>
            <div style={{ fontSize: "10.5px", color: "var(--navy-alpha-75)", marginTop: "2px" }}>
              {isBn ? "রাউটার, মূল পিসি বা আক্রান্ত" : "Routers, servers & attacked PCs"}
            </div>
          </button>

          <button
            type="button"
            onClick={() => setActiveTab("all")}
            style={{
              textAlign: "left",
              padding: "9px 12px",
              borderRadius: "8px",
              background: "var(--cream)",
              border: "1.5px solid var(--navy-alpha-15)",
              cursor: "pointer",
              color: "var(--navy)"
            }}
          >
            <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", fontSize: "11px", fontWeight: 800 }}>
              <span>{isBn ? "নিরাপদ অবস্থা" : "LOOKING SAFE"}</span>
              <ShieldCheck size={14} color="var(--navy)" />
            </div>
            <div className="font-tabular" style={{ fontSize: "17px", fontWeight: 800, marginTop: "2px" }}>
              {lowRiskCount} {isBn ? "টি নিরাপদ" : "Safe Devices"}
            </div>
            <div style={{ fontSize: "10.5px", color: "var(--navy-alpha-75)", marginTop: "2px" }}>
              {isBn ? "বেশি ঝুঁকি নেই (টার্গেট হতে পারে)" : "Not high-risk (may still be a target)"}
            </div>
          </button>
        </div>

        {apIsolationDetected && (
          <div
            style={{
              padding: "7px 22px",
              background: "var(--cream)",
              borderBottom: "1px solid var(--navy-alpha-15)",
              fontSize: "12px",
              fontWeight: 700,
              color: "var(--navy)",
              display: "flex",
              alignItems: "center",
              gap: "8px"
            }}
          >
            <Info size={14} color="var(--navy)" />
            <span>
              {isBn
                ? "পাবলিক / ক্যাম্পাস ওয়াই-ফাই আইসোলেশন (Proxy ARP) শনাক্ত হয়েছে — রাউটার অন্য ডিভাইসগুলো আড়াল করে রাখে। নিজস্ব হটস্পট ব্যবহার করুন বা অন্য ফোনে নিচের লিংকটি খুলুন।"
                : "Campus / Public Wi-Fi client isolation (Proxy ARP) detected — access point hides peer devices over Wi-Fi. Use Mobile Hotspot or open the link below on another phone to track it live."}
            </span>
          </div>
        )}

        {allUnprobedPassive && onTriggerLanScan && (
          <div
            style={{
              padding: "7px 22px",
              background: "var(--coral-alpha-15)",
              borderBottom: "1px solid var(--navy-alpha-15)",
              fontSize: "12px",
              fontWeight: 700,
              color: "var(--navy)",
              display: "flex",
              alignItems: "center",
              gap: "8px"
            }}
          >
            <Info size={14} color="var(--navy)" />
            <span>
              {isBn
                ? "এখন শুধু প্যাসিভ তালিকা দেখাচ্ছে (পোর্ট পরীক্ষা বাকি) — খোলা পোর্ট ও ঝুঁকি দেখতে উপরের \"সব ডিভাইস যাচাই করুন\" বোতামে ক্লিক করুন।"
                : "Showing passive Wi-Fi list only (open ports not probed yet) — click \"Check All Devices\" above to inspect live ports and risks."}
            </span>
          </div>
        )}

        {/* Access Banner & Accessible Tablist */}
        <div
          style={{
            padding: "10px 22px",
            background: "var(--navy-alpha-04)",
            borderBottom: "1px solid var(--navy-alpha-15)",
            display: "flex",
            flexDirection: "column",
            gap: "8px"
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
            <ShieldCheck size={15} color="var(--navy)" />
            <span style={{ fontSize: "12px", fontWeight: 700, color: "var(--navy)" }}>
              {isBn ? "অন্য ফোন থেকে দেখার লিংক:" : "Open on another phone or PC:"}
            </span>
            <code
              className="font-mono font-tabular"
              style={{
                background: "var(--navy-alpha-08)",
                padding: "2px 7px",
                borderRadius: "4px",
                fontSize: "12px",
                fontWeight: 800,
                color: "var(--navy)"
              }}
            >
              {networkAccessUrl}
            </code>
            {defaultGateway && (
              <span style={{ fontSize: "11px", color: "var(--navy-alpha-75)" }}>
                ({isBn ? "ওয়াই-ফাই রাউটার" : "Wi-Fi Router"}: {defaultGateway})
              </span>
            )}
          </div>

          <div
            role="tablist"
            aria-label={isBn ? "ডিভাইস ফিল্টার ট্যাব" : "Filter devices by safety status"}
            className="device-filter-tablist"
          >
            {filterTabs.map((tab) => {
              const selected = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  role="tab"
                  aria-selected={selected}
                  onClick={() => setActiveTab(tab.id)}
                  className="device-filter-tab font-tabular"
                >
                  {tab.label} ({tab.count})
                </button>
              );
            })}
          </div>
        </div>

        {/* Simple Beginner Help Accordion (Native <details>, no heading inside <summary>) */}
        <div style={{ padding: "8px 22px", borderBottom: "1px solid var(--navy-alpha-15)", background: "var(--cream)" }}>
          <details className="device-security-details" style={{ marginTop: 0, borderTop: "none", paddingTop: 0 }}>
            <summary className="device-security-summary" style={{ background: "transparent", border: "none", padding: "2px 0" }}>
              <Info size={13} color="var(--navy)" />
              <span>
                {isBn
                  ? "নতুন ব্যবহারকারী? এই নিরাপত্তা লেবেলগুলোর অর্থ সহজভাবে জানুন"
                  : "New here? What do 'Risky', 'Has Weakness', and 'Possible Target' mean?"}
              </span>
            </summary>

            <div
              style={{
                marginTop: "8px",
                padding: "10px 12px",
                borderRadius: "6px",
                background: "var(--navy-alpha-04)",
                border: "1px solid var(--navy-alpha-15)",
                fontSize: "11.5px",
                lineHeight: "1.55",
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                gap: "10px"
              }}
            >
              <div>
                <strong>{isBn ? "• ঝুঁকিপূর্ণ (Risky):" : "• Risky / Needs Attention:"}</strong>{" "}
                {isBn
                  ? "এই ডিভাইসে অনিরাপদ খোলা দরজা (পোর্ট) বা সাম্প্রতিক নিরাপত্তা সতর্কতা পাওয়া গেছে।"
                  : "This device leaves unsafe digital doors ('ports') open or triggered recent alerts."}
              </div>
              <div>
                <strong>{isBn ? "• দুর্বলতা আছে (Weakness):" : "• Has Weakness (Vulnerable):"}</strong>{" "}
                {isBn
                  ? "পুরোনো সফটওয়্যার বা পাসওয়ার্ডহীন সেবার কারণে হ্যাকারদের জন্য ভেতরে ঢোকা সহজ।"
                  : "Something specific—like unencrypted passwords or open file sharing—is easy to break into."}
              </div>
              <div>
                <strong>{isBn ? "• সম্ভাব্য টার্গেট (Target):" : "• Possible Target:"}</strong>{" "}
                {isBn
                  ? "হ্যাকাররা সাধারণত রাউটার, মূল সার্ভার বা আগে আক্রমণ হওয়া ডিভাইসকে আগে লক্ষ্য করে।"
                  : "Hackers often target routers, main servers, or devices that already received alerts."}
              </div>
              <div>
                <strong>{isBn ? "• কোনো ডিভাইস কম দেখালে:" : "• Missing a phone or device?"}</strong>{" "}
                {isBn
                  ? "ঘুমন্ত ফোন ওয়াই-ফাইয়ে সাড়া নাও দিতে পারে (স্ক্রিন চালু করুন বা উপরের লিংকটি খুলুন)। প্রাইভেট MAC ব্র্যান্ড লুকিয়ে রাখে, আর অতিরিক্ত রাউটার NAT মোডে থাকলে তার নিচের ফোনগুলো আলাদা নেটওয়ার্কে লুকিয়ে থাকে (AP মোড ব্যবহার করুন)।"
                  : "Locked/idle phones may stay hidden until woken (or opening the link above). Private MAC hides phone brand on iOS/Android, and a sub-router in Router/NAT mode hides phones behind its own subnet (use AP/Bridge mode to see them)."}
              </div>
            </div>
          </details>
        </div>

        {/* Device List Panel */}
        <div
          role="tabpanel"
          aria-label={filterTabs.find((t) => t.id === activeTab)?.label}
          style={{
            padding: "14px 22px",
            overflowY: "auto",
            overscrollBehavior: "contain",
            minHeight: 0,
            flex: 1
          }}
        >
          {filteredDevices.length === 0 ? (
            <div style={{ textAlign: "center", padding: "40px 16px", color: "var(--navy-alpha-75)" }}>
              <Wifi size={34} color="var(--navy-alpha-40)" style={{ margin: "0 auto 10px auto" }} />
              <p style={{ margin: 0, fontSize: "14px", fontWeight: 700 }}>
                {isBn ? "এই তালিকায় কোনো ডিভাইস নেই" : "No devices in this group right now"}
              </p>
              <p style={{ margin: "6px 0 0 0", fontSize: "12px" }}>
                {isBn
                  ? "সব ডিভাইস দেখতে 'সব ডিভাইস' ট্যাবে যান অথবা 'সব ডিভাইস যাচাই করুন' বাটনে চাপ দিন।"
                  : "Switch back to All Devices or click Check All Devices above."}
              </p>
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
              {filteredDevices.map((device) => {
                const isCurrent = device.device_id === currentDeviceId || device.is_local_host;
                const isConsole = device.has_active_console || device.status === "online";
                const riskLevel = device.risk_level || "low";
                const riskScore = device.risk_score ?? 0;
                const riskMeta = RISK_LABEL[riskLevel] || RISK_LABEL.low;
                const isHighOrCrit = riskLevel === "critical" || riskLevel === "high";
                const needsAttention = isHighOrCrit || Boolean(device.is_vulnerable) || riskLevel === "medium";
                const openPorts = device.open_ports || [];
                const vulns = device.vulnerabilities || [];
                const reasons = (isBn ? device.risk_reasons_bn : device.risk_reasons_en) || [];
                const remediation = isBn ? device.remediation_bn : device.remediation_en;
                const targetSummary = isBn ? device.target_likelihood_bn : device.target_likelihood_en;

                return (
                  <div
                    key={device.device_id || device.ip_address}
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      padding: "13px 16px",
                      borderRadius: "8px",
                      background: isHighOrCrit ? "var(--coral-alpha-10)" : "var(--navy-alpha-04)",
                      border: `${isHighOrCrit ? "2px" : "1.5px"} solid ${
                        isHighOrCrit
                          ? "var(--coral)"
                          : isCurrent
                          ? "var(--navy)"
                          : "var(--navy-alpha-20)"
                      }`,
                      gap: "8px"
                    }}
                  >
                    {/* Top Row: Device Name + Clear Plain Badges + IP & Activity */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        gap: "12px",
                        flexWrap: "wrap"
                      }}
                    >
                      <div style={{ display: "flex", alignItems: "center", gap: "12px", minWidth: "240px", flex: 1 }}>
                        <div
                          style={{
                            width: "38px",
                            height: "38px",
                            borderRadius: "8px",
                            background: isHighOrCrit || isConsole ? "var(--coral)" : "var(--cream)",
                            border: "1px solid var(--navy-alpha-20)",
                            display: "flex",
                            alignItems: "center",
                            justifyContent: "center",
                            flexShrink: 0
                          }}
                        >
                          {getDeviceIcon(device)}
                        </div>

                        <div style={{ flex: 1, minWidth: 0 }}>
                          {editingDeviceId === (device.device_id || device.ip_address) ? (
                            <form
                              onSubmit={(e) => {
                                e.preventDefault();
                                void handleLabelSubmit(device, draftLabel);
                              }}
                              style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}
                            >
                              <input
                                type="text"
                                value={draftLabel}
                                onChange={(e) => setDraftLabel(e.target.value)}
                                maxLength={80}
                                autoFocus
                                aria-label={isBn ? "ডিভাইসের নাম" : "Custom device name"}
                                placeholder={isBn ? "যেমন: Realme 8 বা আমার iPhone" : "e.g., Realme 8 or My iPhone"}
                                style={{
                                  padding: "4px 8px",
                                  fontSize: "13px",
                                  fontWeight: 700,
                                  color: "var(--navy)",
                                  background: "var(--cream)",
                                  border: "1.5px solid var(--navy)",
                                  borderRadius: "5px",
                                  minWidth: "180px",
                                  flex: "1 1 180px"
                                }}
                              />
                              <button
                                type="submit"
                                disabled={isSavingLabel}
                                style={{
                                  display: "inline-flex",
                                  alignItems: "center",
                                  gap: "4px",
                                  padding: "4px 9px",
                                  fontSize: "11.5px",
                                  fontWeight: 800,
                                  color: "var(--navy)",
                                  background: "var(--coral)",
                                  border: "1px solid var(--coral)",
                                  borderRadius: "5px",
                                  cursor: isSavingLabel ? "wait" : "pointer"
                                }}
                              >
                                <Check size={12} color="var(--navy)" />
                                {isBn ? "সেভ" : "Save"}
                              </button>
                              {device.custom_label && (
                                <button
                                  type="button"
                                  disabled={isSavingLabel}
                                  onClick={() => void handleLabelSubmit(device, "")}
                                  style={{
                                    padding: "4px 8px",
                                    fontSize: "11.5px",
                                    fontWeight: 700,
                                    color: "var(--navy)",
                                    background: "var(--navy-alpha-08)",
                                    border: "1px solid var(--navy-alpha-25)",
                                    borderRadius: "5px",
                                    cursor: "pointer"
                                  }}
                                >
                                  {isBn ? "রিসেট" : "Reset"}
                                </button>
                              )}
                              <button
                                type="button"
                                disabled={isSavingLabel}
                                onClick={() => {
                                  setEditingDeviceId(null);
                                  setLabelError(null);
                                }}
                                style={{
                                  padding: "4px 8px",
                                  fontSize: "11.5px",
                                  fontWeight: 700,
                                  color: "var(--navy)",
                                  background: "transparent",
                                  border: "1px solid var(--navy-alpha-25)",
                                  borderRadius: "5px",
                                  cursor: "pointer"
                                }}
                              >
                                {isBn ? "বাতিল" : "Cancel"}
                              </button>
                              {labelError && (
                                <span role="alert" style={{ width: "100%", fontSize: "11px", fontWeight: 700, color: "var(--navy)" }}>
                                  {labelError}
                                </span>
                              )}
                            </form>
                          ) : (
                            <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
                              <span style={{ fontSize: "14.5px", fontWeight: 800, color: "var(--navy)" }}>
                                {device.device_name || (isBn ? "নেটওয়ার্ক ডিভাইস" : "Connected Device")}
                              </span>

                              {onSaveDeviceLabel && (
                                <button
                                  type="button"
                                  onClick={() => startRename(device)}
                                  title={isBn ? "ডিভাইসের নাম পরিবর্তন করুন" : "Rename this device"}
                                  aria-label={
                                    isBn
                                      ? `${device.device_name || device.ip_address} এর নাম পরিবর্তন করুন`
                                      : `Rename ${device.device_name || device.ip_address}`
                                  }
                                  style={{
                                    display: "inline-flex",
                                    alignItems: "center",
                                    gap: "3px",
                                    padding: "1px 6px",
                                    fontSize: "10.5px",
                                    fontWeight: 700,
                                    color: "var(--navy)",
                                    background: "var(--cream)",
                                    border: "1px solid var(--navy-alpha-25)",
                                    borderRadius: "4px",
                                    cursor: "pointer"
                                  }}
                                >
                                  <Pencil size={10} color="var(--navy)" />
                                  {isBn ? "নাম দিন" : "Rename"}
                                </button>
                              )}

                            {/* Clear Safety Status Pill */}
                            <span
                              style={{
                                fontSize: "11px",
                                fontWeight: 800,
                                padding: "2px 8px",
                                borderRadius: "4px",
                                background: isHighOrCrit
                                  ? "var(--coral)"
                                  : riskLevel === "medium"
                                  ? "var(--navy)"
                                  : "var(--navy-alpha-12)",
                                color: riskLevel === "medium" ? "var(--cream)" : "var(--navy)"
                              }}
                            >
                              {riskMeta.marker} {isBn ? riskMeta.bn : riskMeta.en}
                            </span>

                            {device.is_vulnerable && (
                              <span
                                style={{
                                  fontSize: "10.5px",
                                  fontWeight: 800,
                                  padding: "2px 7px",
                                  borderRadius: "4px",
                                  background: "var(--navy)",
                                  color: "var(--coral)",
                                  border: "1px solid var(--coral)"
                                }}
                              >
                                {isBn ? "দুর্বলতা আছে" : "Has Weakness"}
                              </span>
                            )}

                            {device.is_attack_target && (
                              <span
                                style={{
                                  fontSize: "10.5px",
                                  fontWeight: 800,
                                  padding: "2px 7px",
                                  borderRadius: "4px",
                                  background: "var(--cream)",
                                  color: "var(--navy)",
                                  border: "1.5px solid var(--navy)"
                                }}
                              >
                                {isBn ? "সম্ভাব্য টার্গেট" : "Possible Target"}
                              </span>
                            )}

                            {device.is_blocked && (
                              <span
                                style={{
                                  fontSize: "10.5px",
                                  fontWeight: 800,
                                  padding: "2px 7px",
                                  borderRadius: "4px",
                                  background: "var(--navy)",
                                  color: "var(--cream)"
                                }}
                              >
                                {isBn ? "ব্লক করা" : "Blocked"}
                              </span>
                            )}
                          </div>
                          )}

                          <div
                            style={{
                              fontSize: "11.5px",
                              color: "var(--navy-alpha-75)",
                              marginTop: "2px",
                              fontWeight: 600
                            }}
                          >
                            {getFriendlyTypeLabel(device)}
                            {device.custom_label && device.detected_name && device.detected_name !== device.custom_label && (
                              <span>
                                {" "}
                                · {isBn ? "শনাক্তকৃত" : "Detected"}: {device.detected_name}
                              </span>
                            )}
                          </div>
                        </div>
                      </div>

                      <div style={{ display: "flex", alignItems: "center", gap: "18px", flexWrap: "wrap" }}>
                        <div>
                          <div style={{ fontSize: "10px", fontWeight: 700, color: "var(--navy-alpha-65)" }}>
                            {isBn ? "আইপি ঠিকানা" : "Address (IP)"}
                          </div>
                          <code className="font-mono font-tabular" style={{ fontSize: "12.5px", fontWeight: 800 }}>
                            {device.ip_address}
                          </code>
                        </div>

                        <div>
                          <div style={{ fontSize: "10px", fontWeight: 700, color: "var(--navy-alpha-65)" }}>
                            {isBn ? "সর্বশেষ সক্রিয়" : "Last Active"}
                          </div>
                          <div style={{ fontSize: "11.5px", fontWeight: 700 }}>
                            <span className="font-tabular">{formatRelativeTime(device.last_seen)}</span>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Plain-Language 1-Sentence Verdict Strip */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "space-between",
                        flexWrap: "wrap",
                        gap: "8px",
                        padding: "7px 11px",
                        borderRadius: "6px",
                        background: "var(--cream)",
                        border: "1px solid var(--navy-alpha-15)",
                        fontSize: "12px"
                      }}
                    >
                      <span style={{ fontWeight: 700, color: "var(--navy)" }}>
                        {targetSummary ||
                          (isBn
                            ? "নিরাপত্তা যাচাই করতে 'সব ডিভাইস যাচাই করুন' চাপুন"
                            : "Click 'Check All Devices' to check for open risks")}
                      </span>

                      <div style={{ display: "flex", alignItems: "center", gap: "6px", flexWrap: "wrap" }}>
                        <span
                          className="font-tabular"
                          style={{
                            fontSize: "11px",
                            fontWeight: 800,
                            padding: "2px 7px",
                            borderRadius: "4px",
                            background: openPorts.some((p) => p.risk === "critical" || p.risk === "high")
                              ? "var(--coral)"
                              : "var(--navy-alpha-08)",
                            color: "var(--navy)"
                          }}
                        >
                          {openPorts.length > 0
                            ? isBn
                              ? `${openPorts.length}টি খোলা সার্ভিস`
                              : `${openPorts.length} Open Service${openPorts.length > 1 ? "s" : ""}`
                            : isBn
                            ? "ঝুঁকিপূর্ণ সেবা নেই"
                            : "0 Risky Ports Open"}
                        </span>

                        {(device.correlated_alerts_count ?? 0) > 0 && (
                          <span
                            className="font-tabular"
                            style={{
                              fontSize: "11px",
                              fontWeight: 800,
                              padding: "2px 7px",
                              borderRadius: "4px",
                              background: "var(--navy)",
                              color: "var(--cream)"
                            }}
                          >
                            {device.correlated_alerts_count} {isBn ? "টি সতর্কতা" : device.correlated_alerts_count === 1 ? "Alert" : "Alerts"}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Plain Immediate Explanation + Quick Action for Flagged Devices */}
                    {needsAttention && reasons.length > 0 && (
                      <div
                        style={{
                          padding: "9px 12px",
                          borderRadius: "6px",
                          background: "var(--cream)",
                          border: "1px solid var(--coral)",
                          fontSize: "12px",
                          lineHeight: "1.5",
                          display: "grid",
                          gap: "4px"
                        }}
                      >
                        <div>
                          <strong>{isBn ? "কেন এটি ঝুঁকিপূর্ণ:" : "Why it matters:"}</strong> {reasons[0]}
                        </div>
                        {remediation && (
                          <div>
                            <strong>{isBn ? "কী করবেন:" : "What to do:"}</strong> {remediation}
                          </div>
                        )}
                      </div>
                    )}

                    {/* Collapsible Full Reasons, Fix Steps & Technical Details */}
                    <details className="device-security-details">
                      <summary className="device-security-summary">
                        <span>
                          {isBn
                            ? "বিস্তারিত কারণ, সমাধান এবং প্রযুক্তিগত তথ্য দেখুন"
                            : "See full reasons, fix steps & technical details"}
                        </span>
                      </summary>

                      <div
                        style={{
                          marginTop: "8px",
                          padding: "11px 12px",
                          borderRadius: "6px",
                          background: "var(--cream)",
                          border: "1px solid var(--navy-alpha-15)",
                          display: "grid",
                          gap: "10px",
                          fontSize: "12px"
                        }}
                      >
                        {reasons.length > 0 && (
                          <div>
                            <div style={{ fontWeight: 800, fontSize: "11.5px", marginBottom: "4px" }}>
                              {isBn ? "সবগুলো কারণ" : "What Prohori Found"}
                            </div>
                            <ul style={{ margin: 0, paddingLeft: "18px", display: "grid", gap: "4px", lineHeight: "1.45" }}>
                              {reasons.map((r, i) => (
                                <li key={i}>{r}</li>
                              ))}
                            </ul>
                          </div>
                        )}

                        {remediation && (
                          <div
                            style={{
                              padding: "8px 10px",
                              borderRadius: "6px",
                              background: "var(--navy)",
                              color: "var(--cream)",
                              fontSize: "12px",
                              lineHeight: "1.45"
                            }}
                          >
                            <strong>{isBn ? "সমাধানের সহজ উপায়:" : "Recommended Fix:"}</strong> {remediation}
                          </div>
                        )}

                        {/* Progressive Disclosure: Advanced Ports, CVEs & Hardware Info */}
                        <details
                          className="device-security-details"
                          style={{ marginTop: "2px", paddingTop: "6px" }}
                        >
                          <summary
                            className="device-security-summary"
                            style={{ fontSize: "11px", background: "var(--navy-alpha-04)" }}
                          >
                            <span>
                              {isBn
                                ? `প্রযুক্তিগত তথ্য দেখুন (${openPorts.length} পোর্ট, ${vulns.length} CVE, স্কোর ${riskScore}/100)`
                                : `Show technical details (${openPorts.length} port(s), ${vulns.length} CVE/finding(s), score ${riskScore}/100)`}
                            </span>
                          </summary>

                          <div style={{ marginTop: "8px", display: "grid", gap: "8px", fontSize: "11.5px" }}>
                            <div
                              className="font-mono"
                              style={{
                                padding: "6px 8px",
                                borderRadius: "4px",
                                background: "var(--navy-alpha-04)",
                                border: "1px solid var(--navy-alpha-12)",
                                display: "flex",
                                flexWrap: "wrap",
                                gap: "12px"
                              }}
                            >
                              <span>MAC: {device.mac_address || "N/A"}</span>
                              {device.device_model && <span>Model: {device.device_model}</span>}
                              <span>Vendor: {device.mac_vendor || "N/A"}</span>
                              <span>Risk Score: {riskScore}/100</span>
                              {device.active_incident_id && <span>Incident: {device.active_incident_id}</span>}
                            </div>

                            {vulns.length > 0 && (
                              <div style={{ display: "grid", gap: "5px" }}>
                                <div style={{ fontWeight: 800, fontSize: "11px" }}>
                                  {isBn ? "সনাক্তকৃত দুর্বলতা (CVE / Weaknesses)" : "Detected Vulnerabilities & Rules"}
                                </div>
                                {vulns.map((v, i) => (
                                  <div
                                    key={`${v.id}-${i}`}
                                    style={{
                                      padding: "6px 8px",
                                      borderRadius: "5px",
                                      background: "var(--coral-alpha-15)",
                                      border: "1px solid var(--coral)"
                                    }}
                                  >
                                    <div style={{ fontWeight: 800 }}>
                                      <code>{v.id}</code> — {v.title}
                                      {v.cvss ? ` (CVSS ${v.cvss})` : ""}
                                      {v.port ? ` [TCP ${v.port}]` : ""}
                                    </div>
                                    {v.mitigation && (
                                      <div style={{ fontSize: "11px", marginTop: "2px", color: "var(--navy-alpha-85)" }}>
                                        {v.mitigation}
                                      </div>
                                    )}
                                  </div>
                                ))}
                              </div>
                            )}

                            {openPorts.length > 0 && (
                              <div style={{ overflowX: "auto" }}>
                                <div style={{ fontWeight: 800, fontSize: "11px", marginBottom: "4px" }}>
                                  {isBn ? "সক্রিয় পোর্ট ও সার্ভিস তালিকা" : "Open Ports & Service Signals"}
                                </div>
                                <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "11.5px" }}>
                                  <thead>
                                    <tr style={{ background: "var(--navy)", color: "var(--cream)", textAlign: "left" }}>
                                      <th scope="col" style={{ padding: "4px 8px" }}>Port</th>
                                      <th scope="col" style={{ padding: "4px 8px" }}>Service</th>
                                      <th scope="col" style={{ padding: "4px 8px" }}>Signal</th>
                                      <th scope="col" style={{ padding: "4px 8px" }}>Risk</th>
                                    </tr>
                                  </thead>
                                  <tbody>
                                    {openPorts.map((p) => (
                                      <tr key={p.port} style={{ borderBottom: "1px solid var(--navy-alpha-15)" }}>
                                        <td className="font-mono font-tabular" style={{ padding: "4px 8px", fontWeight: 800 }}>
                                          {p.port}/{p.protocol}
                                        </td>
                                        <td style={{ padding: "4px 8px" }}>{p.service}</td>
                                        <td className="font-mono" style={{ padding: "4px 8px", fontSize: "11px" }}>
                                          {p.banner || "active"}
                                        </td>
                                        <td style={{ padding: "4px 8px", fontWeight: 800, textTransform: "uppercase" }}>
                                          {p.risk}
                                        </td>
                                      </tr>
                                    ))}
                                  </tbody>
                                </table>
                              </div>
                            )}
                          </div>
                        </details>
                      </div>
                    </details>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Modal Footer */}
        <div
          style={{
            padding: "12px 22px",
            borderTop: "1px solid var(--navy-alpha-15)",
            background: "var(--navy-alpha-04)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "8px"
          }}
        >
          <span style={{ fontSize: "11.5px", color: "var(--navy-alpha-75)", fontWeight: 600 }}>
            {isBn
              ? "ডিভাইসগুলো স্বয়ংক্রিয়ভাবে রিয়েল-টাইমে পর্যবেক্ষণ ও আপডেট করা হয়।"
              : "Updates automatically in real time when devices join or risks change."}
          </span>
          <button
            type="button"
            onClick={onClose}
            className="btn"
            style={{
              padding: "7px 16px",
              background: "var(--navy)",
              color: "var(--cream)",
              border: "1px solid var(--navy)",
              borderRadius: "6px",
              fontWeight: 800,
              fontSize: "12px",
              cursor: "pointer"
            }}
          >
            {isBn ? "বন্ধ করুন" : "Close"}
          </button>
        </div>
      </div>
    </div>
  );
};
