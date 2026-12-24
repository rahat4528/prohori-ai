import React, { useState, useEffect } from "react";
import { X, History, Bot, UserCheck, Download, Search } from "lucide-react";

interface AuditEntry {
  id: string;
  ts: string;
  action_type: string;
  actor: string;
  input_event_id?: string;
  model_used: string;
  citations?: string[];
  verdict: Record<string, any>;
  human_approved: boolean;
  operator_id?: string;
}

interface AuditLogDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  apiBase: string;
  globalLanguage?: "en" | "bn";
}

export const AuditLogDrawer: React.FC<AuditLogDrawerProps> = ({
  isOpen,
  onClose,
  apiBase,
  globalLanguage = "en"
}) => {
  const isBn = globalLanguage === "bn";
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [fetchError, setFetchError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (!isOpen) return;
    let isMounted = true;
    Promise.resolve().then(() => {
      if (isMounted) {
        setLoading(true);
        setFetchError(null);
      }
    });
    fetch(`${apiBase}/audit?limit=50`, { credentials: "include" })
      .then(async (r) => {
        if (r.status === 401) {
          throw new Error(isBn ? "অডিট লগ দেখতে সাইন ইন করুন (HTTP 401)।" : "Sign in with PROHORI_API_KEY to view the audit log (HTTP 401).");
        }
        if (!r.ok) {
          throw new Error(`Audit API returned HTTP ${r.status}`);
        }
        return r.json();
      })
      .then((d) => {
        if (isMounted) setLogs(Array.isArray(d) ? d : []);
      })
      .catch((e: any) => {
        console.error("Error loading audit logs:", e);
        if (isMounted) {
          setLogs([]);
          setFetchError(
            e?.message || (isBn ? "ব্যাকএন্ড সংযোগ না থাকায় অডিট লগ পাওয়া যায়নি।" : "Could not load audit log (backend offline or unreachable).")
          );
        }
      })
      .finally(() => {
        if (isMounted) setLoading(false);
      });
    return () => {
      isMounted = false;
    };
  }, [isOpen, apiBase, isBn]);

  // Close on ESC
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const filteredLogs = logs.filter((log) => {
    if (!searchQuery.trim()) return true;
    const q = searchQuery.toLowerCase();
    const actionMatch = log.action_type.toLowerCase().includes(q);
    const actorMatch = log.actor.toLowerCase().includes(q);
    const modelMatch = log.model_used.toLowerCase().includes(q);
    const verdictMatch = JSON.stringify(log.verdict).toLowerCase().includes(q);
    return actionMatch || actorMatch || modelMatch || verdictMatch;
  });

  const handleExportJson = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(logs, null, 2));
    const downloadAnchor = document.createElement("a");
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `prohori_audit_trail_${new Date().toISOString().slice(0, 10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label={isBn ? "অডিট লগ" : "Hash-Chained Audit Log"}
      style={{
        position: "fixed",
        inset: 0,
        background: "var(--navy-alpha-75)",
        backdropFilter: "blur(6px)",
        zIndex: 2000,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        padding: "20px"
      }}
    >
      <div
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-label="Immutable Audit Log"
        style={{
          background: "var(--cream)",
          color: "var(--navy)",
          border: "1px solid var(--navy-alpha-25)",
          borderRadius: "12px",
          width: "920px",
          maxWidth: "96vw",
          maxHeight: "88vh",
          display: "flex",
          flexDirection: "column",
          boxShadow: "var(--shadow-lg)"
        }}
      >
        {/* Header */}
        <div style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "16px 22px",
          borderBottom: "1px solid var(--navy-alpha-15)",
          flexWrap: "wrap",
          gap: "10px"
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
            <History size={20} color="var(--navy)" />
            <div>
              <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                <h2 style={{ fontSize: "16px", fontWeight: 800, color: "var(--navy)", margin: 0 }}>
                  {isBn ? "অপরিবর্তনীয় অডিট লগ" : "HASH-CHAINED AUDIT LOG"}
                </h2>
                <span className="badge" style={{ background: "var(--navy-alpha-12)", color: "var(--navy)", border: "1px solid var(--navy-alpha-25)" }}>
                  {isBn ? "দায়িত্বশীল এআই যাচাইকৃত" : "RESPONSIBLE AI VERIFIED"}
                </span>
              </div>
              <span style={{ fontSize: "13px", color: "var(--navy-alpha-75)" }}>
                {isBn
                  ? "অপরিবর্তনীয় অডিট ট্রেইল ও SHA-256 হ্যাশ-চেইন টাইমস্ট্যাম্প"
                  : "Append-only audit trail with SHA-256 hash chaining"}
              </span>
            </div>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
            <button
              onClick={handleExportJson}
              className="btn btn-secondary-cream"
              style={{ fontSize: "13px", padding: "6px 12px", minHeight: "36px" }}
              title={isBn ? "অডিট ট্রেইল JSON হিসেবে ডাউনলোড করুন" : "Export complete audit trail to JSON for regulatory compliance"}
            >
              <Download size={14} />
              <span>{isBn ? "JSON এক্সপোর্ট" : "Export Audit Trail"}</span>
            </button>
            <button
              onClick={onClose}
              className="btn btn-secondary-cream"
              style={{ padding: "6px 10px", minHeight: "36px" }}
              title={isBn ? "বন্ধ করুন (Esc)" : "Close audit log (Esc)"}
              aria-label={isBn ? "বন্ধ করুন" : "Close"}
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Filter bar */}
        <div style={{ padding: "10px 22px", borderBottom: "1px solid var(--navy-alpha-15)", background: "var(--navy-alpha-04)", display: "flex", alignItems: "center", gap: "10px" }}>
          <Search size={16} color="var(--navy-alpha-75)" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder={
              isBn
                ? "অ্যাকশন, অপারেটর, মডেল বা সিদ্ধান্ত দিয়ে অডিট খুঁজুন..."
                : "Filter audit entries by action, operator, model, or verdict..."
            }
            className="input-control"
            style={{ flex: 1, padding: "8px 12px", height: "38px", fontSize: "14px" }}
          />
          <span style={{ fontSize: "13px", color: "var(--navy-alpha-75)" }} className="font-mono">
            {filteredLogs.length} {isBn ? "টি এন্ট্রি" : "entries"}
          </span>
        </div>

        {/* Content list */}
        <div style={{ flex: 1, overflowY: "auto", padding: "16px 22px" }}>
          {loading ? (
            <div style={{ textAlign: "center", padding: "40px", color: "var(--navy-alpha-75)", fontSize: "15px" }}>
              {isBn ? "ডেটাবেস থেকে অডিট লগ লোড হচ্ছে..." : "Loading audit logs from database..."}
            </div>
          ) : fetchError ? (
            <div
              role="alert"
              style={{
                padding: "18px",
                borderRadius: "8px",
                background: "var(--coral-alpha-15)",
                border: "1.5px solid var(--coral)",
                color: "var(--navy)",
                fontSize: "14px",
                fontWeight: 700,
                textAlign: "center"
              }}
            >
              {fetchError}
            </div>
          ) : filteredLogs.length === 0 ? (
            <div style={{ textAlign: "center", padding: "40px", color: "var(--navy-alpha-75)", fontSize: "15px" }}>
              {isBn ? "মিলে যাওয়া কোনো অডিট রেকর্ড পাওয়া যায়নি।" : "No audit records matching your criteria."}
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "12px" }}>
              {filteredLogs.map((log) => (
                <div
                  key={log.id}
                  style={{
                    background: "var(--cream)",
                    border: "1px solid var(--navy-alpha-20)",
                    borderRadius: "8px",
                    padding: "14px 16px",
                    display: "flex",
                    flexDirection: "column",
                    gap: "10px",
                    boxShadow: "var(--shadow-sm)"
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "8px" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "8px", flexWrap: "wrap" }}>
                      <span className="badge font-mono" style={{
                        background: log.action_type.includes("APPROVE") ? "var(--navy)" : "var(--navy-alpha-12)",
                        color: log.action_type.includes("APPROVE") ? "var(--cream)" : "var(--navy)",
                        border: `1px solid ${log.action_type.includes("APPROVE") ? "var(--navy)" : "var(--navy-alpha-30)"}`
                      }}>
                        {log.action_type}
                      </span>
                      <span style={{ fontSize: "13px", color: "var(--navy-alpha-85)" }}>
                        Actor: <strong style={{ color: "var(--navy)" }}>{log.actor}</strong>
                      </span>
                      <span className="badge font-mono" style={{ background: "var(--navy-alpha-08)", color: "var(--navy)", border: "1px solid var(--navy-alpha-20)" }}>
                        Model: {log.model_used}
                      </span>
                    </div>

                    <div style={{ display: "flex", alignItems: "center", gap: "8px" }}>
                      {log.human_approved ? (
                        <span className="badge" style={{ background: "var(--coral)", color: "var(--navy)", border: "1px solid var(--coral)" }}>
                          <UserCheck size={12} style={{ marginRight: "3px" }} />
                          {isBn ? "মানব অনুমোদিত" : "HUMAN APPROVED"}
                        </span>
                      ) : (
                        <span className="badge" style={{ background: "var(--navy-alpha-15)", color: "var(--navy)", border: "1px solid var(--navy-alpha-30)" }}>
                          <Bot size={12} style={{ marginRight: "3px" }} />
                          {isBn ? "স্বয়ংক্রিয় ট্রায়াজ" : "AUTONOMOUS TRIAGE"}
                        </span>
                      )}
                      <span style={{ fontSize: "12px", color: "var(--navy-alpha-75)" }} className="font-mono">
                        {log.ts?.slice(0, 19).replace("T", " ")}
                      </span>
                    </div>
                  </div>

                  {/* Citations */}
                  {log.citations && log.citations.length > 0 && (
                    <div style={{ display: "flex", gap: "6px", alignItems: "center", flexWrap: "wrap" }}>
                      <span style={{ fontSize: "11px", color: "var(--navy-alpha-75)", textTransform: "uppercase", fontWeight: 700 }}>Citations:</span>
                      {log.citations.map((c, i) => (
                        <span key={i} className="badge font-mono" style={{ background: "var(--navy-alpha-08)", color: "var(--navy)", border: "1px solid var(--navy-alpha-20)" }}>
                          {c}
                        </span>
                      ))}
                    </div>
                  )}

                  {/* Verdict summary */}
                  <div style={{ fontSize: "12px", color: "var(--navy)", background: "var(--navy-alpha-04)", padding: "10px 14px", borderRadius: "6px", border: "1px solid var(--navy-alpha-15)" }} className="font-mono">
                    {JSON.stringify(log.verdict, null, 1).replace(/\n\s*/g, " ")}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
