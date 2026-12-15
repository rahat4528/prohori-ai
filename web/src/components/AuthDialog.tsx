import React, { useEffect, useRef, useState } from "react";
import { Eye, EyeOff, Lock, X } from "lucide-react";

interface AuthDialogProps {
  isOpen: boolean;
  onClose: () => void;
  onAuthenticated: () => void;
  apiBase: string;
  globalLanguage: "en" | "bn";
}

export const AuthDialog: React.FC<AuthDialogProps> = ({
  isOpen,
  onClose,
  onAuthenticated,
  apiBase,
  globalLanguage
}) => {
  const isBn = globalLanguage === "bn";
  const dialogRef = useRef<HTMLDialogElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const [apiKeyInput, setApiKeyInput] = useState<string>("");
  const [showKey, setShowKey] = useState<boolean>(false);
  const [error, setError] = useState<string>("");
  const [isSubmitting, setIsSubmitting] = useState<boolean>(false);

  useEffect(() => {
    const dlg = dialogRef.current;
    if (!dlg) return;
    if (isOpen && !dlg.open) {
      dlg.showModal();
      inputRef.current?.focus();
    } else if (!isOpen && dlg.open) {
      dlg.close();
    }
  }, [isOpen]);

  const handleClose = () => {
    setError("");
    onClose();
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const cleaned = apiKeyInput.trim();
    if (!cleaned) {
      setError(
        isBn
          ? "সাইন-ইন করতে অনুগ্রহ করে অপারেটর API কী দিন।"
          : "Please enter the operator API key to sign in."
      );
      inputRef.current?.focus();
      return;
    }

    setIsSubmitting(true);
    setError("");
    try {
      const resp = await fetch(`${apiBase}/auth/login`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ api_key: cleaned })
      });
      if (!resp.ok) {
        let msg = isBn ? "ভুল API কী। আবার চেষ্টা করুন।" : "Invalid operator API key. Please check and try again.";
        try {
          const errBody = await resp.json();
          if (errBody?.detail) msg = String(errBody.detail);
        } catch {}
        setError(msg);
        inputRef.current?.focus();
        return;
      }
      setApiKeyInput("");
      onAuthenticated();
    } catch {
      setError(
        isBn
          ? "সার্ভারের সাথে সংযোগ করা যায়নি। প্রহরী API চালু আছে কিনা যাচাই করুন।"
          : "Could not reach Prohori API server. Ensure the backend is running."
      );
      inputRef.current?.focus();
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby="prohori-auth-title"
      onCancel={(e) => {
        e.preventDefault();
        handleClose();
      }}
      className="prohori-native-dialog"
      style={{
        background: "var(--cream)",
        color: "var(--navy)",
        border: "2px solid var(--navy)",
        borderRadius: "12px",
        padding: 0,
        maxWidth: "460px",
        width: "92vw",
        boxShadow: "var(--shadow-lg)"
      }}
    >
      <div
        style={{
          background: "var(--navy)",
          color: "var(--cream)",
          padding: "16px 20px",
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "10px"
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "10px" }}>
          <Lock size={18} color="var(--coral)" />
          <h1
            id="prohori-auth-title"
            style={{ margin: 0, fontSize: "17px", fontWeight: 800, color: "var(--cream)" }}
          >
            {isBn ? "অপারেটর সাইন-ইন (Prohori AI)" : "Operator Sign-In"}
          </h1>
        </div>
        <button
          type="button"
          onClick={handleClose}
          aria-label={isBn ? "বন্ধ করুন" : "Close sign-in dialog"}
          style={{
            background: "transparent",
            border: "none",
            color: "var(--cream)",
            cursor: "pointer",
            padding: "4px",
            display: "flex",
            alignItems: "center"
          }}
        >
          <X size={18} color="var(--cream)" />
        </button>
      </div>

      <form
        method="post"
        onSubmit={handleSubmit}
        noValidate
        style={{ padding: "20px", display: "flex", flexDirection: "column", gap: "14px" }}
      >
        <p style={{ margin: 0, fontSize: "13px", lineHeight: 1.5, color: "var(--navy-alpha-85)" }}>
          {isBn
            ? "নিরাপত্তা সতর্কতা ও কন্ট্রোল ব্যবহার করতে অপারেটর API কী দিন। সেশনটি সুরক্ষিত কুকিতে সংরক্ষিত হবে।"
            : "Enter your PROHORI_API_KEY to access live alerts, devices, and firewall controls via an encrypted HttpOnly session cookie."}
        </p>

        <div style={{ display: "flex", flexDirection: "column", gap: "6px" }}>
          <label
            htmlFor="prohori-api-key-input"
            style={{ fontSize: "13px", fontWeight: 800, color: "var(--navy)" }}
          >
            {isBn ? "অপারেটর API কী *" : "Operator API Key *"}
          </label>
          <div style={{ display: "flex", gap: "8px", alignItems: "stretch" }}>
            <input
              ref={inputRef}
              id="prohori-api-key-input"
              name="api_key"
              type={showKey ? "text" : "password"}
              autoComplete="current-password"
              autoCorrect="off"
              autoCapitalize="none"
              spellCheck={false}
              required
              aria-invalid={Boolean(error)}
              aria-describedby="prohori-auth-help prohori-auth-error"
              value={apiKeyInput}
              onChange={(e) => {
                setApiKeyInput(e.target.value);
                if (error) setError("");
              }}
              style={{
                flex: 1,
                padding: "10px 12px",
                minHeight: "44px",
                borderRadius: "8px",
                border: `1.5px solid ${error ? "var(--coral)" : "var(--navy-alpha-30)"}`,
                background: "var(--cream)",
                color: "var(--navy)",
                fontSize: "15px",
                fontWeight: 600
              }}
            />
            <button
              type="button"
              aria-pressed={showKey}
              aria-label={
                showKey
                  ? isBn
                    ? "API কী লুকান"
                    : "Hide API key"
                  : isBn
                  ? "API কী দেখুন"
                  : "Show API key"
              }
              onClick={() => setShowKey((prev) => !prev)}
              style={{
                padding: "0 12px",
                minHeight: "44px",
                borderRadius: "8px",
                border: "1.5px solid var(--navy-alpha-30)",
                background: "var(--navy-alpha-08)",
                color: "var(--navy)",
                cursor: "pointer",
                display: "inline-flex",
                alignItems: "center",
                justifyContent: "center"
              }}
            >
              {showKey ? <EyeOff size={16} /> : <Eye size={16} />}
            </button>
          </div>
          <span id="prohori-auth-help" style={{ fontSize: "11.5px", color: "var(--navy-alpha-75)" }}>
            {isBn
              ? "আপনার .env ফাইল বা সার্ভার কনসোল থেকে PROHORI_API_KEY দিন।"
              : "Paste the PROHORI_API_KEY configured in your server environment (.env)."}
          </span>
        </div>

        <div
          id="prohori-auth-error"
          role="status"
          aria-live="polite"
          style={{
            minHeight: "18px",
            fontSize: "12.5px",
            fontWeight: 700,
            color: "var(--navy)",
            padding: error ? "8px 10px" : 0,
            borderRadius: "6px",
            background: error ? "var(--coral-alpha-20)" : "transparent",
            border: error ? "1px solid var(--coral)" : "none",
            display: error ? "block" : "none"
          }}
        >
          {error}
        </div>

        <div style={{ display: "flex", justifyContent: "flex-end", gap: "10px", marginTop: "4px" }}>
          <button
            type="button"
            onClick={handleClose}
            className="btn"
            style={{
              padding: "9px 14px",
              minHeight: "42px",
              borderRadius: "8px",
              border: "1px solid var(--navy-alpha-25)",
              background: "transparent",
              color: "var(--navy)",
              fontWeight: 700,
              cursor: "pointer"
            }}
          >
            {isBn ? "পরে দেখুন" : "Browse Preview Only"}
          </button>
          <button
            type="submit"
            disabled={isSubmitting}
            className="btn"
            style={{
              padding: "9px 18px",
              minHeight: "42px",
              borderRadius: "8px",
              border: "1px solid var(--coral)",
              background: "var(--coral)",
              color: "var(--navy)",
              fontWeight: 800,
              cursor: isSubmitting ? "wait" : "pointer"
            }}
          >
            {isSubmitting ? (isBn ? "যাচাই হচ্ছে..." : "Signing In...") : isBn ? "সাইন ইন করুন" : "Sign In"}
          </button>
        </div>
      </form>
    </dialog>
  );
};
