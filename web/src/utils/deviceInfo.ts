/**
 * Client device fingerprinting and relative time utilities for Prohori AI
 * Strict 90/10 compliant and zero cloud telemetry.
 */

export function getDeviceId(): string {
  if (typeof window === "undefined") return "server_rendered";
  try {
    let id = localStorage.getItem("prohori_device_id");
    if (!id) {
      const randomPart =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID().slice(0, 8)
          : Math.random().toString(36).substring(2, 10);
      id = `dev_${randomPart}`;
      localStorage.setItem("prohori_device_id", id);
    }
    return id;
  } catch {
    return `dev_${Math.random().toString(36).substring(2, 10)}`;
  }
}

const MODEL_MAP: Record<string, string> = {
  RMX3085: "Realme 8",
  RMX3081: "Realme 8 Pro",
  RMX3241: "Realme 8 5G",
  RMX3151: "Realme 8i",
  RMX3261: "Realme C21Y",
  RMX3201: "Realme C21",
  RMX2001: "Realme 6",
  RMX2151: "Realme 7",
  RMX3360: "Realme GT Master",
};

const GENERIC_MODELS = new Set(["", "k", "android", "linux", "mobile", "windows", "unknown"]);
const UA_MODEL_REGEX = /\b(RMX\d{4}[A-Z]?|SM-[A-Z0-9]{4,8}|(?:Pixel|Redmi|POCO|OnePlus|Nothing Phone|Infinix|TECNO|vivo|iQOO|OPPO|moto)\s+[A-Za-z0-9 +-]{1,22}?)(?:\s+Build\/|;|\))/i;

export function resolveKnownModelCode(raw: string): string {
  const token = (raw || "").trim().replace(/^"+|"+$/g, "");
  if (!token || GENERIC_MODELS.has(token.toLowerCase())) return "";
  const upper = token.toUpperCase();
  if (MODEL_MAP[upper]) return MODEL_MAP[upper];
  if (/^RMX\d{4}[A-Z]?$/.test(upper)) return `Realme ${upper}`;
  if (/^SM-[A-Z0-9]{4,8}$/.test(upper)) return `Samsung ${upper}`;
  return token;
}

export function getBrowserLabel(ua: string): string {
  if (/edg/i.test(ua)) return "Edge";
  if (/samsungbrowser/i.test(ua)) return "Samsung Internet";
  if (/chrome|crios/i.test(ua)) return "Chrome";
  if (/firefox|fxios/i.test(ua)) return "Firefox";
  if (/safari/i.test(ua) && !/chrome/i.test(ua)) return "Safari";
  return "Browser";
}

export function getDeviceName(modelOverride = ""): string {
  if (typeof navigator === "undefined") return "LAN Device";
  const ua = navigator.userAgent;
  const resolvedModel = resolveKnownModelCode(modelOverride);
  let os = "LAN Device";

  if (resolvedModel) {
    os = resolvedModel;
  } else if (/windows/i.test(ua)) {
    os = "Windows PC";
  } else if (/android/i.test(ua)) {
    const m = ua.match(UA_MODEL_REGEX);
    os = (m && resolveKnownModelCode(m[1])) || "Android Device";
  } else if (/iphone/i.test(ua)) {
    os = "iPhone";
  } else if (/ipad/i.test(ua)) {
    os = "iPad";
  } else if (/macintosh|mac os x/i.test(ua)) {
    os = "Mac";
  } else if (/linux/i.test(ua)) {
    os = "Linux Machine";
  }

  const browser = getBrowserLabel(ua);
  return `${os} (${browser})`;
}

export async function getResolvedDeviceInfo(): Promise<{ deviceName: string; deviceModel: string }> {
  const ua = typeof navigator !== "undefined" ? navigator.userAgent : "";
  let model = "";
  try {
    const uaData = (navigator as any)?.userAgentData;
    if (uaData && typeof uaData.getHighEntropyValues === "function") {
      const hints = await uaData.getHighEntropyValues(["model", "platform"]);
      model = resolveKnownModelCode(hints?.model || "");
    }
  } catch {
    // Ignore restricted Client Hints contexts
  }
  if (!model && typeof navigator !== "undefined") {
    const m = ua.match(UA_MODEL_REGEX);
    if (m) model = resolveKnownModelCode(m[1]);
  }
  return {
    deviceName: getDeviceName(model),
    deviceModel: model,
  };
}

export function formatRelativeTime(isoString: string): string {
  if (!isoString) return "Never";
  try {
    const diffMs = Date.now() - new Date(isoString).getTime();
    if (diffMs < 5000) return "Just now";
    const sec = Math.floor(diffMs / 1000);
    if (sec < 60) return `${sec}s ago`;
    const min = Math.floor(sec / 60);
    if (min < 60) return `${min}m ago`;
    const hr = Math.floor(min / 60);
    if (hr < 24) return `${hr}h ago`;
    return `${Math.floor(hr / 24)}d ago`;
  } catch {
    return isoString;
  }
}
