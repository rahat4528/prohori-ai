import React, { useState, useEffect } from "react";
import { X, Bot, Shield, CheckCircle, RefreshCw, FileText, AlertOctagon, ShieldAlert } from "lucide-react";
import type { SecurityEvent } from "../types";

interface EventDetailDrawerProps {
  event: SecurityEvent | null;
  onClose: () => void;
  onRetriage: (eventId: string) => Promise<void>;
  onApproveDefense?: (actionId: string, target: string, actionType: string) => Promise<any>;
  globalLanguage: "en" | "bn";
  apiBase?: string;
}

export const EventDetailDrawer: React.FC<EventDetailDrawerProps> = ({
  event,
  onClose,
  onRetriage,
  onApproveDefense,
  globalLanguage,
  apiBase = "http://localhost:8000"
}) => {
  const [langTabOverride, setLangTabOverride] = useState<"en" | "bn" | null>(null);
  const langTab = langTabOverride ?? globalLanguage;
  const [retriaging, setRetriaging] = useState(false);
  const [actionApproved, setActionApproved] = useState(false);
  const [approving, setApproving] = useState(false);
  const [approveError, setApproveError] = useState<string | null>(null);

  // Handle ESC key press
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && event) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [event, onClose]);

  if (!event) return null;

  const analyst = event.analyst;
  const narrative = langTab === "bn" ? analyst?.narrative_bn : analyst?.narrative_en;

  const handleRetriageClick = async () => {
    setRetriaging(true);
    try {
      await onRetriage(event.id);
    } finally {
      setRetriaging(false);
    }
  };

  const handleApproveAction = async () => {
    const rawTarget = String(event.details?.source_ip || event.details?.target_host || "").trim();
    if (!rawTarget) {
      setApproveError(
        langTab === "bn"
          ? "কোনো বৈধ টার্গেট আইপি পাওয়া যায়নি।"
          : "No valid target IP is present on this event to enforce."
      );
      return;
    }
    const promptMsg =
      langTab === "bn"
        ? `নিশ্চিত করুন: আইপি ${rawTarget} কে রেট-লিমিটার ডিনাইলিস্টে যুক্ত করবেন?`
        : `Confirm: add ${rawTarget} to Prohori's active rate-limiter denylist and log to audit trail?`;
    if (typeof window !== "undefined" && typeof window.confirm === "function" && !window.confirm(promptMsg)) {
      return;
    }
    setApproving(true);
    setApproveError(null);
    const actionId = `ACT-EV-${event.id.slice(0, 8)}`;
    try {
      if (onApproveDefense) {
        const res = await onApproveDefense(actionId, rawTarget, "PERIMETER_FIREWALL_DROP");
        if (res) {
          setActionApproved(true);
        }
      } else {
        const resp = await fetch(`${apiBase}/audit/approve`, {
          method: "POST",
          credentials: "include",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            action_id: actionId,
            target: rawTarget,
            action_type: "PERIMETER_FIREWALL_DROP",
            event_id: event.id
          })
        });
        if (!resp.ok) {
          const err = await resp.json().catch(() => null);
          throw new Error(err?.detail || `Approval failed (HTTP ${resp.status})`);
        }
        setActionApproved(true);
      }
    } catch (e: any) {
      setApproveError(
        e?.message || (langTab === "bn" ? "প্রতিরোধ অনুমোদন ব্যর্থ হয়েছে।" : "Failed to approve defensive block.")
      );
    } finally {
      setApproving(false);
    }
  };

  return (
    <>
      {/* Semi-transparent Backdrop */}
      <div
        onClick={onClose}
        style={{
          position: "fixed",
          inset: 0,
          background: "var(--navy-alpha-75)",
          backdropFilter: "blur(4px)",
          zIndex: 1999
        }}
      />

      {/* Drawer Container */}
      <div
        style={{
          position: "fixed",
          top: 0,
          right: 0,
          bottom: 0,
          width: "540px",
          maxWidth: "92vw",
          background: "var(--cream)",
          color: "var(--navy)",
          borderLeft: "1px solid var(--navy-alpha-25)",
          boxShadow: "var(--shadow-lg)",
          zIndex: 2000,
          display: "flex",
          flexDirection: "column",
          padding: "24px",
          overflowY: "auto"
        }}
      >
        {/* Header */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid var(--navy-alpha-15)", paddingBottom: "16px", marginBottom: "18px" }}>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <Shield size={22} color="var(--navy)" />
            <div>
              <h2 style={{ fontSize: "16px", fontWeight: 800, color: "var(--navy)", margin: 0, letterSpacing: "0.03em" }}>
                EVENT INSPECTOR
              </h2>
              <span style={{ fontSize: "13px", color: "var(--navy-alpha-75)" }}>
                বিস্তারিত টেলিমেট্রি ও এআই বিশ্লেষণ
              </span>
            </div>
          </div>
          <button
            onClick={onClose}
            className="btn btn-secondary-cream"
            style={{ padding: "6px 10px", minHeight: "36px" }}
            title="Close inspector (Esc)"
            aria-label="Close inspector"
          >
            <X size={18} />
          </button>
        </div>

        {/* Primary Attributes Grid */}
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px", marginBottom: "18px" }}>
          <div style={{ background: "var(--navy-alpha-04)", padding: "12px 14px", borderRadius: "8px", border: "1px solid var(--navy-alpha-15)" }}>
            <div style={{ fontSize: "11px", color: "var(--navy-alpha-75)", textTransform: "uppercase", fontWeight: 700 }}>Event Source</div>
            <span className="badge" style={{ marginTop: "6px", background: "var(--navy)", color: "var(--cream)" }}>
              {event.source}
            </span>
          </div>

          <div style={{ background: "var(--navy-alpha-04)", padding: "12px 14px", borderRadius: "8px", border: "1px solid var(--navy-alpha-15)" }}>
            <div style={{ fontSize: "11px", color: "var(--navy-alpha-75)", textTransform: "uppercase", fontWeight: 700 }}>Severity Level</div>
            <span className={`badge severity-badge-${event.severity.toLowerCase()}`} style={{ marginTop: "6px" }}>
              {event.severity}
            </span>
          </div>

          <div style={{ background: "var(--navy-alpha-04)", padding: "12px 14px", borderRadius: "8px", border: "1px solid var(--navy-alpha-15)", gridColumn: "span 2" }}>
            <div style={{ fontSize: "11px", color: "var(--navy-alpha-75)", textTransform: "uppercase", fontWeight: 700 }}>Event ID & Timestamp</div>
            <div style={{ fontSize: "13px", color: "var(--navy)", marginTop: "4px" }} className="font-mono">
              {event.id} &bull; {event.ts}
            </div>
          </div>
        </div>

        {/* AI SOC Analyst Intelligence Section */}
        <div style={{
          background: "var(--navy-alpha-04)",
          border: "1px solid var(--navy-alpha-20)",
          borderRadius: "8px",
          padding: "18px",
          marginBottom: "18px"
        }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "14px" }}>
            <div style={{ display: "flex", alignItems: "center", gap: "8px", color: "var(--navy)", fontWeight: 800, fontSize: "13px" }}>
              <Bot size={18} color="var(--navy)" />
              <span>{langTab === "bn" ? "এআই নিরাপত্তা বিশ্লেষণ ও সারসংক্ষেপ" : "AI SECURITY ANALYSIS & SUMMARY"}</span>
            </div>

            {/* Language Tabs */}
            <div style={{ display: "flex", background: "var(--cream)", borderRadius: "6px", border: "1px solid var(--navy-alpha-20)", padding: "2px" }}>
              <button
                onClick={() => setLangTabOverride("en")}
                style={{
                  background: langTab === "en" ? "var(--coral)" : "transparent",
                  color: "var(--navy)",
                  border: "none",
                  borderRadius: "4px",
                  fontSize: "12px",
                  fontWeight: 700,
                  padding: "4px 10px",
                  cursor: "pointer"
                }}
              >
                EN
              </button>
              <button
                onClick={() => setLangTabOverride("bn")}
                style={{
                  background: langTab === "bn" ? "var(--coral)" : "transparent",
                  color: "var(--navy)",
                  border: "none",
                  borderRadius: "4px",
                  fontSize: "12px",
                  fontWeight: 700,
                  padding: "4px 10px",
                  cursor: "pointer"
                }}
              >
                বাংলা
              </button>
            </div>
          </div>

          {analyst ? (
            <div>
              {/* Citations & Confidence */}
              <div style={{ display: "flex", flexWrap: "wrap", gap: "8px", marginBottom: "12px" }}>
                {analyst.citations?.map((c, i) => (
                  <span
                    key={i}
                    className="badge font-mono"
                    style={{ background: "var(--navy-alpha-08)", color: "var(--navy)", border: "1px solid var(--navy-alpha-25)" }}
                  >
                    Citation: {c}
                  </span>
                ))}
                {analyst.confidence && (
                  <span className="badge font-mono" style={{ background: "var(--navy-alpha-12)", color: "var(--navy)", border: "1px solid var(--navy-alpha-30)" }}>
                    Confidence: {Math.round(analyst.confidence * 100)}%
                  </span>
                )}
                {analyst.provider && (
                  <span
                    className="badge font-mono"
                    style={{
                      background: "var(--navy)",
                      color: "var(--cream)",
                      border: "1px solid var(--navy)"
                    }}
                  >
                    {analyst.provider.includes("deterministic")
                      ? `Engine: Sovereign RAG (On-Prem)`
                      : `LLM: ${analyst.provider}`}
                  </span>
                )}
              </div>

              {/* Narrative Paragraph */}
              <div style={{
                fontSize: "14px",
                lineHeight: 1.65,
                color: "var(--navy)",
                borderLeft: "3px solid var(--coral)",
                paddingLeft: "14px",
                marginBottom: "16px",
                whiteSpace: "pre-line"
              }}>
                {narrative || analyst.narrative_en}
              </div>

              {/* Recommended Countermeasure Box */}
              {analyst.recommended_action && (
                <div style={{
                  background: "var(--cream)",
                  border: "1px solid var(--navy-alpha-20)",
                  borderRadius: "8px",
                  padding: "14px",
                  marginTop: "12px"
                }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "6px" }}>
                    <ShieldAlert size={16} color="var(--navy)" />
                    <span style={{ fontSize: "12px", color: "var(--navy)", fontWeight: 800, textTransform: "uppercase" }}>
                      {langTab === "bn" ? "প্রতিরোধের সুপারিশ (অপারেটর অনুমোদন)" : "Recommended Defensive Action (Human Approval)"}
                    </span>
                  </div>
                  <div style={{ fontSize: "13px", color: "var(--navy)", marginBottom: "12px", lineHeight: 1.5 }}>
                    {analyst.recommended_action}
                  </div>

                  {approveError && (
                    <div
                      role="alert"
                      style={{
                        marginBottom: "10px",
                        padding: "8px 10px",
                        borderRadius: "6px",
                        background: "var(--coral-alpha-15)",
                        border: "1px solid var(--coral)",
                        color: "var(--navy)",
                        fontSize: "12px",
                        fontWeight: 700
                      }}
                    >
                      {approveError}
                    </div>
                  )}

                  {actionApproved ? (
                    <div style={{ display: "flex", alignItems: "center", gap: "8px", background: "var(--navy)", color: "var(--cream)", padding: "8px 12px", borderRadius: "6px", fontSize: "12px", fontWeight: 700 }}>
                      <CheckCircle size={16} />
                      <span>{langTab === "bn" ? "অনুমোদিত ও ডিনাইলিস্টে সক্রিয়" : "APPROVED & ACTIVE IN PERIMETER DENYLIST"}</span>
                    </div>
                  ) : (
                    <button
                      onClick={handleApproveAction}
                      disabled={approving}
                      className="btn btn-primary"
                      style={{ padding: "8px 16px", fontSize: "13px", minHeight: "40px" }}
                    >
                      {approving
                        ? (langTab === "bn" ? "ব্লক কার্যকর হচ্ছে..." : "Enforcing Block...")
                        : (langTab === "bn" ? "প্রতিরোধ অনুমোদন করুন" : "Approve Defensive Block")}
                    </button>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div style={{ textAlign: "center", padding: "16px", color: "var(--navy-alpha-75)" }}>
              <AlertOctagon size={24} style={{ margin: "0 auto 6px", display: "block", color: "var(--navy)" }} />
              <p style={{ fontSize: "14px" }}>
                {langTab === "bn" ? "এই ইভেন্টের জন্য এখনও কোনো এআই বিশ্লেষণ রেকর্ড নেই।" : "No AI security analysis record exists for this event yet."}
              </p>
            </div>
          )}

          {/* Retriage Button */}
          <button
            onClick={handleRetriageClick}
            disabled={retriaging}
            className="btn btn-secondary-cream"
            style={{ width: "100%", marginTop: "14px", padding: "10px", minHeight: "42px" }}
          >
            <RefreshCw size={15} />
            <span>
              {retriaging
                ? (langTab === "bn" ? "এআই বিশ্লেষণ চলছে..." : "Running AI Analysis...")
                : (langTab === "bn" ? "পুনরায় এআই বিশ্লেষণ চালান" : "Re-Run AI Security Analysis")}
            </span>
          </button>
        </div>

        {/* Raw Event Details (JSON) */}
        <div style={{ flex: 1 }}>
          <div style={{ display: "flex", alignItems: "center", gap: "6px", fontSize: "12px", color: "var(--navy-alpha-75)", textTransform: "uppercase", fontWeight: 700, marginBottom: "8px" }}>
            <FileText size={14} />
            <span>{langTab === "bn" ? "কাঁচা প্রযুক্তিগত টেলিমেট্রি (JSON)" : "Raw Technical Telemetry (JSON)"}</span>
          </div>
          <pre style={{
            background: "var(--navy)",
            border: "1px solid var(--navy-alpha-30)",
            borderRadius: "8px",
            padding: "14px",
            fontSize: "12px",
            color: "var(--cream)",
            overflowX: "auto",
            maxHeight: "220px",
            lineHeight: 1.5
          }} className="font-mono">
            {JSON.stringify(event.details, null, 2)}
          </pre>
        </div>
      </div>
    </>
  );
};
