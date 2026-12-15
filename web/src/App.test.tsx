import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

describe("Prohori AI Console Smoke Tests", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.lang = "en";
    vi.restoreAllMocks();
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("shows explicit DEMO DATA banner when API is unreachable and labels demo sample events", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Network error"));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/DEMO DATA — Backend API not connected/i)).toBeInTheDocument();
    });

    const demoBtn = screen.getByRole("button", { name: /run attack detection demo/i });
    fireEvent.click(demoBtn);

    await waitFor(() => {
      expect(screen.getAllByText("DEMO SAMPLE").length).toBeGreaterThanOrEqual(1);
    });
  });

  it("switches UI to Bangla and persists choice to localStorage and html lang", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Offline preview"));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/DEMO DATA/i)).toBeInTheDocument();
    });

    const bnButton = screen.getByRole("button", { name: /বাংলায় পরিবর্তন করুন/i });
    fireEvent.click(bnButton);

    await waitFor(() => {
      expect(document.documentElement.lang).toBe("bn");
      expect(localStorage.getItem("prohori_lang")).toBe("bn");
      expect(screen.getByText(/ব্যাকএন্ড সংযোগ বিচ্ছিন্ন/i)).toBeInTheDocument();
    });
  });

  it("prompts native Sign-In dialog when backend requires operator authentication", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: false, auth_required: true, demo_mode: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify({ detail: "Unauthorized" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      });
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/SIGN-IN REQUIRED/i)).toBeInTheDocument();
      expect(screen.getByRole("heading", { name: /Operator Sign-In/i })).toBeInTheDocument();
    });
  });

  it("opens Shift Handover Report, renders DB counts, toggles Bangla, and copies printable text", async () => {
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, auth_required: true, demo_mode: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/audit/handover")) {
        const isBn = url.includes("lang=bn");
        return new Response(
          JSON.stringify({
            generated_at: "2026-12-15T08:00:00Z",
            window_start: "2026-12-14T20:00:00Z",
            window_end: "2026-12-15T08:00:00Z",
            hours: 12,
            lang: isBn ? "bn" : "en",
            is_empty: false,
            events: {
              total: 7,
              blocked_requests: 3,
              by_severity: { critical: 1, high: 2, medium: 4, low: 0, info: 0 },
              top_source_ips: [{ ip: "198.51.100.40", count: 5 }],
            },
            incidents: { opened_in_window: 2, resolved_in_window: 1, active_open: 1 },
            approvals: {
              total: 1,
              approvers: ["api-key-operator"],
              recent: [
                {
                  id: "a1",
                  ts: "2026-12-15T07:00:00Z",
                  actor: "HUMAN_OPERATOR",
                  operator_id: "api-key-operator",
                  action_type: "FIREWALL_BLOCK_IP",
                  target: "198.51.100.40",
                  decision: "APPROVED_AND_ENFORCED",
                },
              ],
            },
            devices_needing_attention: { count: 1, devices: [] },
            sovereignty: {
              mode: "BANGLADESH_ON_PREM_ONLY",
              cloud_egress_blocked: true,
              active_llm_backend: "deterministic-offline-rag",
            },
            audit_chain: { valid: true, checked_entries: 9, total_entries: 9 },
            summary_en: "Last 12h summary: 7 event(s) detected.",
            summary_bn: "গত 12 ঘণ্টার সারসংক্ষেপ: মোট 7টি ঘটনা শনাক্ত হয়েছে।",
            summary: isBn ? "গত 12 ঘণ্টার সারসংক্ষেপ: মোট 7টি ঘটনা শনাক্ত হয়েছে।" : "Last 12h summary: 7 event(s) detected.",
            printable_text: isBn ? "প্রহরী এআই — শিফট হ্যান্ডওভার" : "PROHORI AI — SHIFT HANDOVER REPORT",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/sovereignty/status")) {
        return new Response(
          JSON.stringify({ sovereignty_mode: "BANGLADESH_ON_PREM_ONLY", active_llm_backend: "deterministic-offline-rag" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/devices")) {
        return new Response(JSON.stringify({ devices: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    render(<App />);

    const moreBtn = await screen.findByRole("button", { name: /more/i });
    fireEvent.click(moreBtn);
    fireEvent.click(await screen.findByRole("menuitem", { name: /handover report/i }));

    await waitFor(() => {
      expect(screen.getByText(/Last 12h summary: 7 event/i)).toBeInTheDocument();
      expect(screen.getByText(/198\.51\.100\.40: 5/)).toBeInTheDocument();
    });

    // Switch report language to Bangla inside modal
    const bnButtons = screen.getAllByRole("button", { name: "বাংলা" });
    fireEvent.click(bnButtons[bnButtons.length - 1]);
    await waitFor(() => {
      expect(screen.getByText(/গত 12 ঘণ্টার সারসংক্ষেপ/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /কপি করুন|Copy Report/i }));
    await waitFor(() => {
      expect(writeText).toHaveBeenCalledWith("প্রহরী এআই — শিফট হ্যান্ডওভার");
    });
  });
});
