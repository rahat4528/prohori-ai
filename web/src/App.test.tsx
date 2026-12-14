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
});
