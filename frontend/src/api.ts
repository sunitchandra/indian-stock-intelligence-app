const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

export type NewsItem = { id: number; source: string; title: string; url: string; summary: string | null; published_at: string | null; fetched_at: string; explanation: string | null; explanation_model: string | null; explanation_created_at: string | null };
export type NewsSync = { status: string; received: number; created: number; updated: number; skipped: number; completed_at: string | null; error_summary: string | null };

export async function getNews(offset: number): Promise<NewsItem[]> {
  const response = await fetch(`${API_BASE}/api/v1/news?limit=25&offset=${offset}`);
  if (!response.ok) throw new Error(`Could not load updates (HTTP ${response.status})`);
  return ((await response.json()) as { items: NewsItem[] }).items;
}
export async function getNewsSync(): Promise<NewsSync | null> {
  const response = await fetch(`${API_BASE}/api/v1/news/sync-runs?limit=1`);
  if (!response.ok) throw new Error(`Could not load sync status (HTTP ${response.status})`);
  return (((await response.json()) as { items: NewsSync[] }).items[0] ?? null);
}
export async function syncNews(): Promise<NewsSync> {
  const response = await fetch(`${API_BASE}/api/v1/news/sync/sebi`, { method: "POST" });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({})) as { detail?: string };
    throw new Error(payload.detail ?? `SEBI refresh failed (HTTP ${response.status}).`);
  }
  return response.json() as Promise<NewsSync>;
}

export type ServiceStatus = {
  status: string;
  database?: string;
};

export type ScreenResult = {
  as_of: string; eligible_instruments: number; without_candles: number; instruments_with_data: number; insufficient_history: number; stale: number; matches: number; notice: string;
  items: { instrument_id: number; exchange: string; symbol: string; name: string | null; date: string; close: string; volume: number; avg_volume: string; avg_turnover: string; relative_volume: string | null; unusual_volume: boolean }[];
};

export async function getDailyScreen(params: URLSearchParams): Promise<ScreenResult> {
  const payload = Object.fromEntries(params.entries());
  const response = await fetch(`${API_BASE}/api/v1/screening/runs`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ ...payload, unusual_only: payload.unusual_only === "true" }) });
  if (!response.ok) throw new Error(`Screening request failed (HTTP ${response.status})`);
  const run = await response.json() as { result: ScreenResult };
  return run.result;
}

export type ScreeningRunSummary = { id: number; as_of: string; status: string; matches: number | null; started_at: string };
export async function getScreeningRuns(): Promise<ScreeningRunSummary[]> {
  const response = await fetch(`${API_BASE}/api/v1/screening/runs`);
  if (!response.ok) throw new Error(`Could not load saved screens (HTTP ${response.status})`);
  return ((await response.json()) as { items: ScreeningRunSummary[] }).items;
}
export async function getScreeningRun(id: number): Promise<{ result: ScreenResult; parameters: Record<string, string | number | boolean | null> }> {
  const response = await fetch(`${API_BASE}/api/v1/screening/runs/${id}`);
  if (!response.ok) throw new Error(`Could not load screen (HTTP ${response.status})`);
  const run = await response.json() as { status: string; result: ScreenResult | null; parameters: Record<string, string | number | boolean | null> };
  if (!run.result) throw new Error(`Screen ${id} has no results (${run.status}).`);
  return { result: run.result, parameters: run.parameters };
}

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

export type Candle = {
  id: number;
  timestamp: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: number;
};

export type QuarterlyStatement = {
  id: number; period_end: string; published_date: string; statement_basis: string;
  revenue_crore: string | number | null; net_profit_crore: string | number | null; eps_rupees: string | number | null;
  source_name: string; source_url: string;
  prior_year_period: string | null;
  revenue_yoy: { percent: string | number | null; reason: string | null };
  net_profit_yoy: { percent: string | number | null; reason: string | null };
};

type MonetaryValue = string | number | null;
export type AnnualFundamentals = {
  statement: { period_end: string; published_date: string; statement_basis: string; annual_basic_eps_rupees: MonetaryValue; owners_profit_crore: MonetaryValue; total_debt_crore: MonetaryValue; owners_equity_crore: MonetaryValue; prior_owners_equity_crore: MonetaryValue; ebit_crore: MonetaryValue; capital_employed_crore: MonetaryValue; operating_cash_flow_crore: MonetaryValue; capex_cash_outflow_crore: MonetaryValue; source_name: string; source_url: string } | null;
  price: { close: MonetaryValue; date: string; age_days: number; usable_for_valuation: boolean } | null;
  metrics: { price_to_annual_basic_eps: MonetaryValue; debt_to_equity: MonetaryValue; roe_percent: MonetaryValue; roce_percent: MonetaryValue; free_cash_flow_crore: MonetaryValue } | null;
  notice?: string;
};

export async function getAnnualFundamentals(instrumentId: number, basis: "consolidated" | "standalone", signal?: AbortSignal): Promise<AnnualFundamentals> {
  const response = await fetch(`${API_BASE}/api/v1/fundamentals/annual/${instrumentId}?basis=${basis}`, { signal });
  if (!response.ok) throw new Error(`Annual financials returned HTTP ${response.status}`);
  return response.json() as Promise<AnnualFundamentals>;
}

export async function getQuarterlyStatements(instrumentId: number, basis: "consolidated" | "standalone", signal?: AbortSignal): Promise<QuarterlyStatement[]> {
  const response = await fetch(`${API_BASE}/api/v1/fundamentals/quarterly/${instrumentId}?basis=${basis}`, { signal });
  if (!response.ok) throw new Error(`Quarterly financials returned HTTP ${response.status}`);
  return ((await response.json()) as { items: QuarterlyStatement[] }).items;
}

type MomentumReading = { period: number; current_close: string | number | null; prior_close: string | number | null; change_percent: string | number | null };
type SetupObservation = { name: string; status: "unavailable" | "conditions_met" | "conditions_not_met"; conditions: { label: string; status: "met" | "not_met" | "unavailable"; detail: string }[] };
export type TechnicalData = {
  latest_candle_date: string | null; candles_used: number; age_days: number | null; notice: string;
  indicators: { sma_20: string | null; sma_50: string | null; sma_200: string | null; ema_20: string | null; ema_50: string | null; rsi_14: string | null; atr_14: string | null; macd_12_26_9: { line: string | null; signal: string | null; histogram: string | null }; directional_14: { adx: string | null; plus_di: string | null; minus_di: string | null }; trend: { label: string; explanation: string }; setup_observations: SetupObservation[]; momentum: { sessions_5: MomentumReading; sessions_20: MomentumReading }; support_resistance: { status: string; lookback: number; pivot_width: number; candles_used: number; reference_close: string | number | null; support: string | number | null; resistance: string | number | null }; breakout_20: { status: string; lookback: number; volume_threshold: string | number; latest_close: string | number | null; previous_high: string | number | null; previous_low: string | number | null; latest_volume: number | null; average_volume: string | number | null; relative_volume: string | number | null; price_breakout_up: boolean | null; price_breakout_down: boolean | null; unusual_volume: boolean | null } };
};

export async function getTechnicalData(instrumentId: number, signal?: AbortSignal): Promise<TechnicalData> {
  const response = await fetch(`${API_BASE}/api/v1/technical/daily/${instrumentId}`, { signal });
  if (!response.ok) throw new Error(`Indicators returned HTTP ${response.status}`);
  return response.json() as Promise<TechnicalData>;
}

export type BulkHistoryJob = {
  id: number; status: string; start_date: string; end_date: string;
  total: number; processed: number; failed: number; candles_created: number;
  last_instrument_id: number; error_summary: string | null;
};

export async function bulkHistory(action: "status" | "start"): Promise<BulkHistoryJob | null> {
  const url = `${API_BASE}/api/v1/historical/bulk${action === "start" ? "/start" : ""}`;
  const response = await fetch(url, action === "start" ? { method: "POST" } : undefined);
  if (!response.ok) {
    const payload = await response.json().catch(() => ({})) as { detail?: string };
    throw new Error(payload.detail ?? `Bulk import returned HTTP ${response.status}`);
  }
  const payload = await response.json() as { job: BulkHistoryJob | null };
  return payload.job;
}

export async function getDailyCandles(instrumentId: number, signal?: AbortSignal): Promise<Candle[]> {
  const response = await fetch(`${API_BASE}/api/v1/historical/daily/${instrumentId}?limit=2000`, { signal });
  if (!response.ok) throw new Error(`Historical data returned HTTP ${response.status}`);
  const payload = await response.json() as { items: Candle[] };
  return payload.items;
}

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

export async function explainNews(id: number, force = false): Promise<{ explanation: string; source_url: string; model: string; created_at: string; cached: boolean }> {
  const response = await fetch(`${API_BASE}/api/v1/news/${id}/explain?force=${force}`, { method: "POST" });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({})) as { detail?: string };
    throw new Error(payload.detail ?? `Could not explain update (HTTP ${response.status}).`);
  }
  return response.json();
}
