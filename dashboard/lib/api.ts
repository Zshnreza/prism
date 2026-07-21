// Thin server-side client for the Prism gateway admin API.
//
// The dashboard is designed to render even with no gateway attached (e.g. the
// public demo / a fresh clone): if the admin API is unreachable it falls back to
// representative demo data and flags it, so the UI is never broken or empty.

export interface Summary {
  requests: number;
  cost_usd: number;
  tokens: number;
  avg_latency_ms: number;
  cache_hit_rate: number;
}

export interface ProviderRow {
  provider: string;
  requests: number;
  cost_usd: number;
}

export interface DashboardData {
  summary: Summary;
  byProvider: ProviderRow[];
  live: boolean; // true when served by a real gateway, false for demo data
}

const GATEWAY_URL = process.env.PRISM_GATEWAY_URL ?? "http://localhost:8000";
const ADMIN_KEY = process.env.PRISM_ADMIN_KEY ?? "";

const DEMO: Omit<DashboardData, "live"> = {
  summary: {
    requests: 48213,
    cost_usd: 412.87,
    tokens: 91_400_000,
    avg_latency_ms: 742,
    cache_hit_rate: 0.31,
  },
  byProvider: [
    { provider: "openai", requests: 26140, cost_usd: 248.11 },
    { provider: "anthropic", requests: 14980, cost_usd: 141.6 },
    { provider: "gemini", requests: 5120, cost_usd: 21.34 },
    { provider: "ollama", requests: 1973, cost_usd: 0.0 },
  ],
};

async function fetchJson<T>(path: string): Promise<T> {
  const res = await fetch(`${GATEWAY_URL}${path}`, {
    headers: { Authorization: `Bearer ${ADMIN_KEY}` },
    // Analytics should always reflect current state.
    cache: "no-store",
  });
  if (!res.ok) throw new Error(`gateway ${path} -> ${res.status}`);
  return res.json() as Promise<T>;
}

export async function getDashboardData(hours = 24): Promise<DashboardData> {
  try {
    const [summary, byProvider] = await Promise.all([
      fetchJson<Summary>(`/v1/analytics/summary?hours=${hours}`),
      fetchJson<ProviderRow[]>(`/v1/analytics/by-provider?hours=${hours}`),
    ]);
    return { summary, byProvider, live: true };
  } catch {
    return { ...DEMO, live: false };
  }
}

export function formatUsd(n: number): string {
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(n);
}

export function formatCompact(n: number): string {
  return new Intl.NumberFormat("en-US", { notation: "compact", maximumFractionDigits: 1 }).format(n);
}
