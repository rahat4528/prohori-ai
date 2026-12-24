export type EventSource = "scanner" | "honeypot" | "ratelimiter" | "analyst";
export type EventSeverity = "info" | "low" | "medium" | "high" | "critical";

export interface RecommendedAction {
  action_id: string;
  action_type: string;
  target: string;
  description_en: string;
  description_bn: string;
  risk_level: string;
  status: "PENDING_APPROVAL" | "APPROVED" | "EXECUTED";
  requires_human_approval: boolean;
}

export interface AnalystEnrichment {
  severity?: EventSeverity;
  confidence?: number;
  narrative_en?: string;
  narrative_bn?: string;
  citations?: string[];
  mitre_technique?: string;
  recommended_action?: string;
  recommendations?: RecommendedAction[];
  requires_human_approval?: boolean;
  provider?: string;
}

export interface SecurityEvent {
  id: string;
  ts: string;
  source: EventSource;
  severity: EventSeverity;
  type: string;
  details: Record<string, any>;
  analyst?: AnalystEnrichment | null;
  isDemoSample?: boolean;
}

export interface Incident {
  incident_id: string;
  source_ip: string;
  severity: EventSeverity;
  status?: "ACTIVE" | "CONTAINED" | "RESOLVED";
  event_count: number;
  events: SecurityEvent[];
  summary_en: string;
  summary_bn: string;
  first_seen?: string;
  last_seen?: string;
}

export interface KnowledgeDoc {
  id: string;
  type: string;
  title: string;
  content: string;
  mitigation: string;
  metadata?: Record<string, any>;
}


export interface AskResponse {
  question: string;
  answer: string;
  language: "en" | "bn";
  citations: string[];
  referenced_event_ids: string[];
  provider: string;
}

export interface DeviceOpenPort {
  port: number;
  protocol: string;
  service: string;
  risk: "critical" | "high" | "medium" | "low";
  banner?: string;
  reason_en?: string;
  reason_bn?: string;
  reference_id?: string;
  cve_matches?: Array<{
    cve_id: string;
    name: string;
    cvss?: number;
    severity?: string;
    mitigation?: string;
  }>;
}

export interface DeviceVulnerability {
  id: string;
  title: string;
  severity: "critical" | "high" | "medium" | "low";
  cvss?: number | null;
  port?: number | null;
  source: string;
  mitigation?: string;
}

export interface ConnectedDevice {
  device_id: string;
  device_name: string;
  device_model?: string;
  detected_name?: string;
  custom_label?: string;
  ip_address: string;
  mac_address?: string;
  mac_vendor?: string;
  device_type?: "server" | "router" | "laptop" | "mobile" | "iot" | "unknown";
  discovery_source?: "websocket_session" | "lan_arp_scan" | "both";
  user_agent?: string;
  status: "online" | "reachable" | "detected" | "offline";
  is_local_host?: boolean;
  is_gateway?: boolean;
  has_active_console?: boolean;
  connected_at?: string;
  last_seen: string;
  risk_score?: number;
  risk_level?: "critical" | "high" | "medium" | "low";
  exposure_role?: "vulnerable" | "active_target" | "suspicious_source" | "monitored_low_risk";
  is_vulnerable?: boolean;
  is_attack_target?: boolean;
  is_blocked?: boolean;
  correlated_alerts_count?: number;
  active_incident_id?: string | null;
  open_ports?: DeviceOpenPort[];
  vulnerabilities?: DeviceVulnerability[];
  risk_reasons_en?: string[];
  risk_reasons_bn?: string[];
  target_likelihood_en?: string;
  target_likelihood_bn?: string;
  remediation_en?: string;
  remediation_bn?: string;
}


