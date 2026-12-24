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
      expect(
        screen.getByText(/SIGN-IN REQUIRED — Operator authentication is active/i)
      ).toBeInTheDocument();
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

  it("handles Operator Sign-In rejection (401) and valid login (200)", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: false, auth_required: true, demo_mode: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/auth/login")) {
        const body = init?.body ? JSON.parse(String(init.body)) : {};
        if (body.api_key === "valid-secret") {
          return new Response(JSON.stringify({ status: "ok", principal: "operator" }), {
            status: 200,
            headers: { "Content-Type": "application/json" },
          });
        }
        return new Response(JSON.stringify({ detail: "Invalid API key" }), {
          status: 401,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/devices")) {
        return new Response(JSON.stringify({ devices: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      if (url.includes("/sovereignty/status")) {
        return new Response(
          JSON.stringify({ sovereignty_mode: "BANGLADESH_ON_PREM_ONLY", active_llm_backend: "deterministic-offline-rag" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    render(<App />);
    const input = await screen.findByLabelText(/Operator API Key/i);
    fireEvent.change(input, { target: { value: "wrong-key" } });
    fireEvent.click(screen.getByRole("button", { name: /^Sign In$/i }));
    await waitFor(() => {
      expect(screen.getByText(/Invalid API key/i)).toBeInTheDocument();
    });

    fireEvent.change(input, { target: { value: "valid-secret" } });
    fireEvent.click(screen.getByRole("button", { name: /^Sign In$/i }));
    await waitFor(() => {
      expect(screen.queryByText(/SIGN-IN REQUIRED/i)).not.toBeInTheDocument();
    });
  });

  it("shows honest failure and never fabricates APPROVED when /audit/approve fails", async () => {
    const sampleEvent = {
      id: "ev-approve-fail-1",
      ts: "2026-12-15T08:00:00Z",
      source: "honeypot",
      severity: "critical",
      type: "jndi_injection",
      details: { source_ip: "198.51.100.23", target_path: "/login" },
      analyst: {
        narrative_en: "Simulated JNDI injection test alert.",
        narrative_bn: "সিমুলেটেড পরীক্ষা।",
        confidence: 0.88,
        severity: "critical",
        mitre_technique: "T1190",
        citations: ["T1190"],
        recommended_action: "Block IP at firewall.",
        requires_human_approval: true,
        provider: "deterministic-offline-rag",
      },
    };

    let sentActionType: string | undefined;
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, auth_required: true, demo_mode: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/events")) {
        return new Response(JSON.stringify({ events: [sampleEvent] }), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/audit/approve")) {
        const parsed = init?.body ? JSON.parse(String(init.body)) : {};
        sentActionType = parsed.action_type;
        return new Response(JSON.stringify({ detail: "Approval service error" }), {
          status: 500,
          headers: { "Content-Type": "application/json" },
        });
      }
      if (url.includes("/devices")) {
        return new Response(JSON.stringify({ devices: [] }), { status: 200, headers: { "Content-Type": "application/json" } });
      }
      if (url.includes("/sovereignty/status")) {
        return new Response(
          JSON.stringify({ sovereignty_mode: "BANGLADESH_ON_PREM_ONLY", active_llm_backend: "deterministic-offline-rag" }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    render(<App />);
    const approveBtn = await screen.findByRole("button", { name: /Approve Defense: Block This Attacker/i });
    fireEvent.click(approveBtn);
    const confirmBtn = await screen.findByRole("button", { name: /Yes, Block Attacker/i });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(sentActionType).toBe("PERIMETER_FIREWALL_DROP");
      expect(screen.getByText(/Approval service error/i)).toBeInTheDocument();
      expect(screen.queryByText(/ACTIVE_DENYLIST_UPDATED/i)).not.toBeInTheDocument();
    });
  });

  it("renames a connected device via PUT /devices/label and keeps detected name visible", async () => {
    let savedLabelPayload: Record<string, string> | null = null;
    const initialDevice = {
      device_id: "lan_192_168_0_102",
      device_name: "Phone / Tablet (Private MAC)",
      detected_name: "Phone / Tablet (Private MAC)",
      custom_label: "",
      ip_address: "192.168.0.102",
      mac_address: "06-ED-E6-BF-85-11",
      mac_vendor: "Private / Randomized MAC (iOS/Android Privacy)",
      device_type: "mobile",
      discovery_source: "lan_arp_scan",
      status: "detected",
      last_seen: "2026-12-22T12:00:00Z",
    };

    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, auth_required: true, demo_mode: false }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/devices/label")) {
        savedLabelPayload = init?.body ? JSON.parse(String(init.body)) : null;
        return new Response(
          JSON.stringify({
            devices: [
              {
                ...initialDevice,
                device_name: "Realme 8",
                custom_label: "Realme 8",
              },
            ],
            local_ip: "192.168.0.103",
            default_gateway: "192.168.0.1",
            subnet: "192.168.0.0/24",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/devices")) {
        return new Response(
          JSON.stringify({
            devices: [initialDevice],
            local_ip: "192.168.0.103",
            default_gateway: "192.168.0.1",
            subnet: "192.168.0.0/24",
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
      return new Response(JSON.stringify([]), { status: 200, headers: { "Content-Type": "application/json" } });
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.queryByText(/SIGN-IN REQUIRED/i)).not.toBeInTheDocument();
    });
    fireEvent.keyDown(window, { key: "W", shiftKey: true });

    await waitFor(() => {
      expect(document.body.style.overflow).toBe("hidden");
    });

    const renameBtn = await screen.findByRole("button", { name: /Rename Phone \/ Tablet \(Private MAC\)/i });
    fireEvent.click(renameBtn);
    const input = await screen.findByLabelText(/Custom device name/i);
    fireEvent.change(input, { target: { value: "Realme 8" } });
    fireEvent.click(screen.getByRole("button", { name: /^Save$/i }));

    await waitFor(() => {
      expect(savedLabelPayload).toEqual({
        mac_address: "06-ED-E6-BF-85-11",
        ip_address: "192.168.0.102",
        label: "Realme 8",
      });
      expect(screen.getByText("Realme 8")).toBeInTheDocument();
      expect(screen.getByText(/Detected: Phone \/ Tablet \(Private MAC\)/i)).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Close modal/i }));
    await waitFor(() => {
      expect(document.body.style.overflow).toBe("");
    });
  });

  it("asks window.confirm before resetting demo and skips /demo/reset when cancelled", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockRejectedValue(new Error("Offline preview"));
    const confirmSpy = vi.spyOn(window, "confirm").mockReturnValue(false);

    render(<App />);

    const moreBtn = await screen.findByRole("button", { name: /More options and tools/i });
    fireEvent.click(moreBtn);
    const resetBtn = await screen.findByRole("menuitem", { name: /Reset Demo/i });
    fireEvent.click(resetBtn);

    expect(confirmSpy).toHaveBeenCalledTimes(1);
    const resetCalls = fetchMock.mock.calls.filter(([u]) => String(u).includes("/demo/reset"));
    expect(resetCalls).toHaveLength(0);
  });

  it("surfaces /analyst/ask HTTP 500 errors instead of masking them with offline fallback", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/healthz")) {
        return new Response(JSON.stringify({ status: "ok" }), { status: 200 });
      }
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, auth_required: true, demo_mode: false }),
          { status: 200 }
        );
      }
      if (url.endsWith("/events") || url.includes("/events?")) {
        return new Response(
          JSON.stringify({
            events: [
              {
                id: "evt-ask-500",
                ts: new Date().toISOString(),
                source: "deception",
                severity: "high",
                type: "honeypot_hit",
                details: { source_ip: "198.51.100.77", attempts: 3 },
                analyst: {
                  summary_en: "Probe detected",
                  mitre_technique: "T1190",
                  citations: ["T1190"],
                  confidence: 0.75,
                  requires_human_approval: true
                }
              }
            ]
          }),
          { status: 200 }
        );
      }
      if (url.includes("/analyst/incidents") || url.includes("/devices")) {
        return new Response(JSON.stringify([]), { status: 200 });
      }
      if (url.includes("/sovereignty/status")) {
        return new Response(
          JSON.stringify({ sovereignty_mode: "BANGLADESH_ON_PREM_ONLY", cloud_egress_blocked: true }),
          { status: 200 }
        );
      }
      if (url.includes("/analyst/ask")) {
        return new Response(JSON.stringify({ detail: "Simulated upstream 500" }), { status: 500 });
      }
      return new Response(JSON.stringify({}), { status: 200 });
    });

    render(<App />);

    const input = await screen.findByPlaceholderText(/Ask in plain English or বাংলা/i);
    fireEvent.change(input, { target: { value: "How do I block this IP?" } });
    fireEvent.submit(input.closest("form")!);

    expect(await screen.findByText(/Analyst API returned HTTP 500/i)).toBeInTheDocument();
    expect(screen.queryByText(/client-side-offline-rag/i)).not.toBeInTheDocument();
  });

  it("renders actual PC and phone model names cleanly in Connected Devices modal", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.includes("/healthz")) {
        return new Response(JSON.stringify({ status: "ok" }), { status: 200 });
      }
      if (url.includes("/auth/session")) {
        return new Response(
          JSON.stringify({ authenticated: true, auth_required: true, demo_mode: false }),
          { status: 200 }
        );
      }
      if (url.includes("/devices")) {
        return new Response(
          JSON.stringify({
            devices: [
              {
                device_id: "host_192_168_0_103",
                device_name: "HP EliteBook 845 G7 Notebook PC (Chrome)",
                device_model: "HP EliteBook 845 G7 Notebook PC",
                detected_name: "HP EliteBook 845 G7 Notebook PC (Chrome)",
                custom_label: "",
                ip_address: "192.168.0.103",
                mac_address: "HOST_INTERFACE",
                mac_vendor: "HP",
                device_type: "server",
                status: "online",
                is_local_host: true,
                risk_level: "high",
                risk_score: 65,
                is_vulnerable: true,
                is_attack_target: true,
                open_ports: [],
                vulnerabilities: [],
                last_seen: new Date().toISOString(),
              },
              {
                device_id: "phone_realme_8",
                device_name: "Realme 8 (Chrome)",
                device_model: "Realme 8",
                detected_name: "Realme 8 (Chrome)",
                custom_label: "",
                ip_address: "192.168.0.102",
                mac_address: "06-ED-E6-BF-85-11",
                mac_vendor: "Private / Randomized MAC (iOS/Android Privacy)",
                device_type: "mobile",
                status: "online",
                risk_level: "low",
                risk_score: 0,
                open_ports: [],
                vulnerabilities: [],
                last_seen: new Date().toISOString(),
              },
            ],
            total_lan_devices: 2,
            local_ip: "192.168.0.103",
            default_gateway: "192.168.0.1",
            subnet: "192.168.0.0/24",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/sovereignty/status")) {
        return new Response(
          JSON.stringify({ sovereignty_mode: "BANGLADESH_ON_PREM_ONLY", cloud_egress_blocked: true }),
          { status: 200 }
        );
      }
      return new Response(JSON.stringify([]), { status: 200 });
    });

    render(<App />);
    await waitFor(() => {
      expect(screen.queryByText(/SIGN-IN REQUIRED — Operator authentication is active/i)).not.toBeInTheDocument();
    });

    fireEvent.keyDown(window, { key: "W", shiftKey: true });

    expect(await screen.findByText("HP EliteBook 845 G7 Notebook PC (Chrome)")).toBeInTheDocument();
    expect(screen.getByText(/Main Computer · Model: HP EliteBook 845 G7 Notebook PC/i)).toBeInTheDocument();
    expect(screen.getByText("Realme 8 (Chrome)")).toBeInTheDocument();
    expect(screen.getByText(/Phone or Tablet · Model: Realme 8/i)).toBeInTheDocument();
  });
});
