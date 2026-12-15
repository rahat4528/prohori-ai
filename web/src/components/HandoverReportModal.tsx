import React, { useCallback, useEffect, useState } from "react";
import { Check, ClipboardCopy, FileText, Printer, RefreshCw, ShieldAlert, ShieldCheck, X } from "lucide-react";

interface HandoverReportData {
  generated_at: string;
  window_start: string;
  window_end: string;
  hours: number;
  lang: "en" | "bn";
  is_empty: boolean;
  events: {
    total: number;
    blocked_requests: number;
    by_severity: Record<string, number>;
    top_source_ips: Array<{ ip: string; count: number }>;
  };
  incidents: {
    opened_in_window: number;
    resolved_in_window: number;
    active_open: number;
  };
  approvals: {
    total: number;
    approvers: string[];
    recent: Array<{
      id: string;
      ts: string | null;
      actor: string;
      operator_id: string | null;
      action_type: string;
      target: string;
      decision: string;
    }>;
  };
  devices_needing_attention: {
    count: number;
    devices: Array<{
      device_name: string;
      ip_address: string;
      risk_level: string;
      is_vulnerable: boolean;
      active_incident_id: string | null;
    }>;
  };
  sovereignty: {
    mode: string;
    cloud_egress_blocked: boolean;
    active_llm_backend: string;
  };
  audit_chain: {
    valid: boolean;
    checked_entries: number;
    total_entries: number;
  };
  summary_en: string;
  summary_bn: string;
  summary: string;
  printable_text: string;
}

interface HandoverReportModalProps {
  isOpen: boolean;
  onClose: () => void;
  apiBase: string;
  globalLanguage: "en" | "bn";
  isStaticCloudHost?: boolean;
}

export const HandoverReportModal: React.FC<HandoverReportModalProps> = ({
  isOpen,
  onClose,
  apiBase,
  globalLanguage,
  isStaticCloudHost = false,
}) => {
  const [overrideLang, setOverrideLang] = useState<"en" | "bn" | null>(null);
  const reportLang: "en" | "bn" = overrideLang ?? globalLanguage;
  const setReportLang = (lang: "en" | "bn") => setOverrideLang(lang);
  const [hours, setHours] = useState<number>(12);
  const [report, setReport] = useState<HandoverReportData | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<boolean>(false);

  const fetchReport = useCallback(async () => {
    if (!isOpen) return;
    if (isStaticCloudHost) {
      setReport(null);
      setError(
        reportLang === "bn"
          ? "ব্যাকএন্ড সংযুক্ত নেই — স্ট্যাটিক প্রিভিউতে শিফট হ্যান্ডওভার প্রতিবেদন তৈরি করা যায় না।"
          : "Backend API not connected — shift handover reports require live database telemetry."
      );
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const resp = await fetch(`${apiBase}/audit/handover?hours=${hours}&lang=${reportLang}`, {
        credentials: "include",
      });
      if (!resp.ok) {
        const msg =
          resp.status === 401
            ? reportLang === "bn"
              ? "প্রতিবেদন দেখতে অপারেটর সাইন-ইন প্রয়োজন।"
              : "Operator sign-in required to load handover report."
            : reportLang === "bn"
            ? `প্রতিবেদন লোড করা যায়নি (HTTP ${resp.status})।`
            : `Failed to load handover report (HTTP ${resp.status}).`;
        setReport(null);
        setError(msg);
        return;
      }
      const data: HandoverReportData = await resp.json();
      setReport(data);
    } catch {
      setReport(null);
      setError(
        reportLang === "bn"
          ? "ব্যাকএন্ড API পৌঁছানো যায়নি; কোনো নমুনা প্রতিবেদন দেখানো হচ্ছে না।"
          : "Backend API unreachable; no fabricated report data shown."
      );
    } finally {
      setLoading(false);
    }
  }, [apiBase, hours, isOpen, isStaticCloudHost, reportLang]);

  useEffect(() => {
    if (!isOpen) return;
    let cancelled = false;
    const load = async () => {
      if (isStaticCloudHost) {
        if (!cancelled) {
          setReport(null);
          setError(
            reportLang === "bn"
              ? "ব্যাকএন্ড সংযুক্ত নেই — স্ট্যাটিক প্রিভিউতে শিফট হ্যান্ডওভার প্রতিবেদন তৈরি করা যায় না।"
              : "Backend API not connected — shift handover reports require live database telemetry."
          );
        }
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const resp = await fetch(`${apiBase}/audit/handover?hours=${hours}&lang=${reportLang}`, {
          credentials: "include",
        });
        if (cancelled) return;
        if (!resp.ok) {
          const msg =
            resp.status === 401
              ? reportLang === "bn"
                ? "প্রতিবেদন দেখতে অপারেটর সাইন-ইন প্রয়োজন।"
                : "Operator sign-in required to load handover report."
              : reportLang === "bn"
              ? `প্রতিবেদন লোড করা যায়নি (HTTP ${resp.status})।`
              : `Failed to load handover report (HTTP ${resp.status}).`;
          setReport(null);
          setError(msg);
          return;
        }
        const data: HandoverReportData = await resp.json();
        if (!cancelled) setReport(data);
      } catch {
        if (!cancelled) {
          setReport(null);
          setError(
            reportLang === "bn"
              ? "ব্যাকএন্ড API পৌঁছানো যায়নি; কোনো নমুনা প্রতিবেদন দেখানো হচ্ছে না।"
              : "Backend API unreachable; no fabricated report data shown."
          );
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
  }, [apiBase, hours, isOpen, isStaticCloudHost, reportLang]);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const isBn = reportLang === "bn";

  const handleCopy = async () => {
    if (!report?.printable_text) return;
    try {
      await navigator.clipboard.writeText(report.printable_text);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      setError(isBn ? "ক্লিপবোর্ডে কপি করা যায়নি।" : "Could not copy to clipboard.");
    }
  };

  const handlePrint = () => {
    window.print();
  };

  return (
    <div
      className="handover-modal-backdrop"
      style={{
        position: "fixed",
        inset: 0,
        background: "var(--navy-alpha-85)",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "16px",
        zIndex: 1200,
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="handover-report-title"
        className="handover-print-sheet"
        style={{
          width: "100%",
          maxWidth: "820px",
          maxHeight: "90vh",
          overflowY: "auto",
          background: "var(--cream)",
          color: "var(--navy)",
          borderRadius: "12px",
          border: "2px solid var(--navy)",
          boxShadow: "var(--shadow-lg)",
        }}
      >
        {/* Header */}
        <div
          style={{
            background: "var(--navy)",
            color: "var(--cream)",
            padding: "16px 20px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            gap: "12px",
            flexWrap: "wrap",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <FileText size={20} color="var(--coral)" />
            <div>
              <h2 id="handover-report-title" style={{ margin: 0, fontSize: "17px", fontWeight: 800 }}>
                {isBn ? "শিফট হ্যান্ডওভার প্রতিবেদন" : "Shift Handover Report"}
              </h2>
              <p style={{ margin: "2px 0 0", fontSize: "12px", color: "var(--cream-alpha-75)" }}>
                {isBn
                  ? "ডাটাবেস ও হ্যাশ-চেইনড অডিট লগ থেকে তৈরি (অফলাইন-নিরাপদ)"
                  : "Deterministic summary generated directly from DB & hash-chained audit logs"}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={isBn ? "বন্ধ করুন" : "Close handover report"}
            className="no-print"
            style={{
              background: "transparent",
              border: "1px solid var(--cream-alpha-30)",
              color: "var(--cream)",
              borderRadius: "6px",
              padding: "6px",
              cursor: "pointer",
            }}
          >
            <X size={16} />
          </button>
        </div>

        {/* Controls */}
        <div
          className="no-print"
          style={{
            padding: "12px 20px",
            borderBottom: "1px solid var(--navy-alpha-15)",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: "10px",
          }}
        >
          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
            <label htmlFor="handover-hours" style={{ fontSize: "12.5px", fontWeight: 700 }}>
              {isBn ? "সময়কাল:" : "Window:"}
            </label>
            <select
              id="handover-hours"
              value={hours}
              onChange={(e) => setHours(Number(e.target.value))}
              style={{
                padding: "5px 8px",
                borderRadius: "6px",
                border: "1px solid var(--navy-alpha-30)",
                background: "var(--cream)",
                color: "var(--navy)",
                fontWeight: 700,
              }}
            >
              <option value={8}>{isBn ? "গত ৮ ঘণ্টা" : "Last 8 hours"}</option>
              <option value={12}>{isBn ? "গত ১২ ঘণ্টা" : "Last 12 hours"}</option>
              <option value={24}>{isBn ? "গত ২৪ ঘণ্টা" : "Last 24 hours"}</option>
              <option value={72}>{isBn ? "গত ৭২ ঘণ্টা" : "Last 72 hours"}</option>
            </select>

            <div style={{ display: "inline-flex", border: "1px solid var(--navy)", borderRadius: "6px", overflow: "hidden" }}>
              <button
                type="button"
                onClick={() => setReportLang("en")}
                style={{
                  padding: "5px 10px",
                  fontSize: "12px",
                  fontWeight: 700,
                  border: "none",
                  cursor: "pointer",
                  background: reportLang === "en" ? "var(--navy)" : "var(--cream)",
                  color: reportLang === "en" ? "var(--cream)" : "var(--navy)",
                }}
              >
                English
              </button>
              <button
                type="button"
                onClick={() => setReportLang("bn")}
                style={{
                  padding: "5px 10px",
                  fontSize: "12px",
                  fontWeight: 700,
                  border: "none",
                  cursor: "pointer",
                  background: reportLang === "bn" ? "var(--navy)" : "var(--cream)",
                  color: reportLang === "bn" ? "var(--cream)" : "var(--navy)",
                }}
              >
                বাংলা
              </button>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
            <button
              type="button"
              onClick={fetchReport}
              className="btn"
              style={{
                padding: "6px 10px",
                fontSize: "12px",
                fontWeight: 700,
                background: "var(--cream)",
                color: "var(--navy)",
                border: "1px solid var(--navy-alpha-30)",
                borderRadius: "6px",
                cursor: "pointer",
                display: "inline-flex",
                alignItems: "center",
                gap: "5px",
              }}
            >
              <RefreshCw size={13} />
              {isBn ? "রিফ্রেশ" : "Refresh"}
            </button>
            <button
              type="button"
              onClick={handleCopy}
              disabled={!report}
              style={{
                padding: "6px 10px",
                fontSize: "12px",
                fontWeight: 700,
                background: "var(--cream)",
                color: "var(--navy)",
                border: "1px solid var(--navy)",
                borderRadius: "6px",
                cursor: report ? "pointer" : "not-allowed",
                display: "inline-flex",
                alignItems: "center",
                gap: "5px",
              }}
            >
              {copied ? <Check size={13} /> : <ClipboardCopy size={13} />}
              {copied ? (isBn ? "কপি হয়েছে" : "Copied") : isBn ? "কপি করুন" : "Copy Report"}
            </button>
            <button
              type="button"
              onClick={handlePrint}
              disabled={!report}
              style={{
                padding: "6px 12px",
                fontSize: "12px",
                fontWeight: 800,
                background: "var(--coral)",
                color: "var(--navy)",
                border: "1px solid var(--navy)",
                borderRadius: "6px",
                cursor: report ? "pointer" : "not-allowed",
                display: "inline-flex",
                alignItems: "center",
                gap: "5px",
              }}
            >
              <Printer size={13} />
              {isBn ? "প্রিন্ট" : "Print"}
            </button>
          </div>
        </div>

        {/* Body */}
        <div style={{ padding: "18px 20px", display: "flex", flexDirection: "column", gap: "14px" }}>
          {loading && (
            <p style={{ margin: 0, fontSize: "13px", fontWeight: 700 }}>
              {isBn ? "প্রতিবেদন তৈরি হচ্ছে..." : "Generating report from database..."}
            </p>
          )}

          {error && (
            <div
              role="alert"
              style={{
                padding: "12px 14px",
                borderRadius: "8px",
                background: "var(--cream)",
                border: "2px solid var(--coral)",
                color: "var(--navy)",
                fontSize: "13px",
                fontWeight: 700,
              }}
            >
              {error}
            </div>
          )}

          {report && !loading && (
            <>
              {report.is_empty && (
                <div
                  style={{
                    padding: "10px 14px",
                    borderRadius: "8px",
                    background: "var(--navy-alpha-08)",
                    border: "1px solid var(--navy-alpha-25)",
                    fontSize: "13px",
                    fontWeight: 700,
                  }}
                >
                  {isBn
                    ? "এই সময়কালে কোনো নিরাপত্তা ঘটনা বা প্রতিরক্ষা অনুমোদন রেকর্ড হয়নি।"
                    : "Quiet shift: no security events or countermeasure approvals were recorded in this window."}
                </div>
              )}

              {/* Summary narrative */}
              <div
                style={{
                  padding: "12px 14px",
                  borderRadius: "8px",
                  background: "var(--navy-alpha-04)",
                  border: "1px solid var(--navy-alpha-20)",
                  fontSize: "13.5px",
                  lineHeight: 1.55,
                  fontWeight: 600,
                }}
              >
                {report.summary}
              </div>

              {/* KPI Grid */}
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(135px, 1fr))", gap: "10px" }}>
                {[
                  { label: isBn ? "শনাক্ত ঘটনা" : "Events Detected", value: report.events.total },
                  { label: isBn ? "ব্লকড রিকোয়েস্ট" : "Requests Blocked", value: report.events.blocked_requests },
                  {
                    label: isBn ? "খোলা / সমাধান" : "Incidents (Open/Res)",
                    value: `${report.incidents.opened_in_window} / ${report.incidents.resolved_in_window}`,
                  },
                  { label: isBn ? "অনুমোদন" : "Approvals", value: report.approvals.total },
                  {
                    label: isBn ? "ঝুঁকিপূর্ণ ডিভাইস" : "Devices Flagged",
                    value: report.devices_needing_attention.count,
                  },
                ].map((card) => (
                  <div
                    key={card.label}
                    style={{
                      padding: "10px 12px",
                      borderRadius: "8px",
                      border: "1.5px solid var(--navy-alpha-20)",
                      background: "var(--cream)",
                    }}
                  >
                    <div style={{ fontSize: "11px", fontWeight: 700, color: "var(--navy-alpha-75)" }}>
                      {card.label}
                    </div>
                    <div className="font-mono font-tabular" style={{ fontSize: "20px", fontWeight: 800, marginTop: "4px" }}>
                      {card.value}
                    </div>
                  </div>
                ))}
              </div>

              {/* Top Source IPs */}
              <div>
                <h3 style={{ margin: "0 0 6px", fontSize: "13.5px", fontWeight: 800 }}>
                  {isBn ? "শীর্ষ উৎস আইপি" : "Top Source IPs"}
                </h3>
                {report.events.top_source_ips.length === 0 ? (
                  <p style={{ margin: 0, fontSize: "12.5px", color: "var(--navy-alpha-75)" }}>
                    {isBn ? "কোনো উৎস আইপি রেকর্ড হয়নি।" : "No source IPs recorded in this period."}
                  </p>
                ) : (
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "8px" }}>
                    {report.events.top_source_ips.map((entry) => (
                      <span
                        key={entry.ip}
                        className="font-mono font-tabular"
                        style={{
                          padding: "4px 10px",
                          borderRadius: "5px",
                          background: "var(--navy)",
                          color: "var(--cream)",
                          fontSize: "12px",
                          fontWeight: 700,
                        }}
                      >
                        {entry.ip}: {entry.count}
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Approvals */}
              <div>
                <h3 style={{ margin: "0 0 6px", fontSize: "13.5px", fontWeight: 800 }}>
                  {isBn ? "প্রতিরক্ষা অনুমোদন ও অপারেটর" : "Approvals & Operators"}
                </h3>
                {report.approvals.recent.length === 0 ? (
                  <p style={{ margin: 0, fontSize: "12.5px", color: "var(--navy-alpha-75)" }}>
                    {isBn ? "কোনো অনুমোদন রেকর্ড হয়নি।" : "No countermeasure approvals in this period."}
                  </p>
                ) : (
                  <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12.5px", display: "flex", flexDirection: "column", gap: "4px" }}>
                    {report.approvals.recent.map((a) => (
                      <li key={a.id}>
                        <strong className="font-mono">{a.action_type}</strong> → <code className="font-mono">{a.target}</code>{" "}
                        ({a.decision}) — {a.operator_id || a.actor}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Devices needing attention */}
              <div>
                <h3 style={{ margin: "0 0 6px", fontSize: "13.5px", fontWeight: 800 }}>
                  {isBn ? "নজরদারিযোগ্য ডিভাইস" : "Devices Needing Attention"}
                </h3>
                {report.devices_needing_attention.devices.length === 0 ? (
                  <p style={{ margin: 0, fontSize: "12.5px", color: "var(--navy-alpha-75)" }}>
                    {isBn ? "কোনো উচ্চ-ঝুঁকিপূর্ণ ডিভাইস শনাক্ত হয়নি।" : "No devices currently flagged as high/critical risk."}
                  </p>
                ) : (
                  <ul style={{ margin: 0, paddingLeft: "18px", fontSize: "12.5px", display: "flex", flexDirection: "column", gap: "4px" }}>
                    {report.devices_needing_attention.devices.map((d) => (
                      <li key={`${d.ip_address}-${d.device_name}`}>
                        <strong>{d.device_name}</strong> (<code className="font-mono">{d.ip_address}</code>) —{" "}
                        {d.risk_level.toUpperCase()}
                      </li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Sovereignty & Audit Integrity Footer */}
              <div
                style={{
                  padding: "10px 14px",
                  borderRadius: "8px",
                  border: `1.5px solid ${report.audit_chain.valid ? "var(--navy)" : "var(--coral)"}`,
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  flexWrap: "wrap",
                  gap: "8px",
                  fontSize: "12px",
                  fontWeight: 700,
                }}
              >
                <span style={{ display: "inline-flex", alignItems: "center", gap: "6px" }}>
                  {report.audit_chain.valid ? (
                    <ShieldCheck size={15} color="var(--navy)" />
                  ) : (
                    <ShieldAlert size={15} color="var(--coral)" />
                  )}
                  {isBn ? "অডিট চেইন:" : "Audit Chain:"}{" "}
                  {report.audit_chain.valid
                    ? isBn
                      ? "যাচাইকৃত"
                      : "VERIFIED"
                    : isBn
                    ? "অসঙ্গতি সতর্কতা"
                    : "INTEGRITY ALERT"}{" "}
                  ({report.audit_chain.checked_entries}/{report.audit_chain.total_entries})
                </span>
                <span className="font-mono">
                  {report.sovereignty.mode} · {report.sovereignty.active_llm_backend}
                </span>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
