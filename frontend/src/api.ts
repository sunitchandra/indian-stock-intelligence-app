const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type ServiceStatus = {
  status: string;
  database?: string;
};

export async function getReadiness(): Promise<ServiceStatus> {
  const response = await fetch(`${API_BASE}/health/ready`);
  if (!response.ok) {
    throw new Error(`API returned HTTP ${response.status}`);
  }
  return response.json() as Promise<ServiceStatus>;
}

export type KiteStatus = {
  configured: boolean;
  connected: boolean;
  user_id: string | null;
  expires_at: string | null;
};

export type Instrument = {
  id: number;
  instrument_token: number;
  exchange: "NSE" | "BSE";
  tradingsymbol: string;
  name: string | null;
  tick_size: string;
  lot_size: number;
  is_active: boolean;
  last_synced_at: string;
};

export async function getKiteStatus(): Promise<KiteStatus> {
  const response = await fetch(`${API_BASE}/api/v1/kite/status`);
  if (!response.ok) throw new Error(`Kite status returned HTTP ${response.status}`);
  return response.json() as Promise<KiteStatus>;
}

export async function syncInstruments(): Promise<{ created: number; updated: number; deactivated: number; skipped: number }> {
  const response = await fetch(`${API_BASE}/api/v1/instruments/sync`, { method: "POST" });
  if (!response.ok) throw new Error(`Instrument sync returned HTTP ${response.status}`);
  return response.json() as Promise<{ created: number; updated: number; deactivated: number; skipped: number }>;
}

export async function getInstruments(exchange: "" | "NSE" | "BSE", query: string): Promise<Instrument[]> {
  const params = new URLSearchParams({ limit: "100" });
  if (exchange) params.set("exchange", exchange);
  if (query.trim()) params.set("query", query.trim());
  const response = await fetch(`${API_BASE}/api/v1/instruments?${params}`);
  if (!response.ok) throw new Error(`Instrument list returned HTTP ${response.status}`);
  const payload = await response.json() as { items: Instrument[] };
  return payload.items;
}
