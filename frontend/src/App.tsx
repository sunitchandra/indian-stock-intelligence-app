import { useEffect, useRef, useState } from "react";
import { Activity, BarChart3, Bell, BriefcaseBusiness, Database, LayoutDashboard, Moon, RefreshCw, Server, Settings, Sun, TrendingUp } from "lucide-react";
import { bulkHistory, getDailyCandles, getDailyScreen, getScreeningRun, getScreeningRuns, getInstruments, getKiteStatus, getReadiness, getTechnicalData, getQuarterlyStatements, getAnnualFundamentals, getNews, getNewsSync, syncNews, explainNews, syncInstruments, type AnnualFundamentals, type BulkHistoryJob, type Candle, type Instrument, type KiteStatus, type NewsItem, type NewsSync, type ScreenResult, type ScreeningRunSummary, type ServiceStatus, type TechnicalData, type QuarterlyStatement } from "./api";

type Page = "overview" | "market-data" | "screener" | "intelligence";
function pageFromHash(): Page {
  const page = window.location.hash.slice(1);
  return page === "overview" || page === "screener" || page === "market-data" || page === "intelligence" ? page : "market-data";
}

function App() {
  const [status, setStatus] = useState<ServiceStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [page, setPage] = useState<Page>(pageFromHash);
  const [theme, setTheme] = useState<"dark" | "light">(() => {
    try { return localStorage.getItem("stock-intelligence-theme") === "light" ? "light" : "dark"; }
    catch { return "dark"; }
  });
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem("stock-intelligence-theme", theme); } catch { /* Storage may be disabled. */ }
  }, [theme]);
  useEffect(() => {
    const onHashChange = () => setPage(pageFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  async function checkServices() {
    setChecking(true);
    setError(null);
    try {
      const result = await getReadiness();
      setStatus(result);
    } catch (err) {
      setStatus(null);
      setError(err instanceof Error ? err.message : "Unable to reach backend");
    } finally {
      setChecking(false);
    }
  }

  useEffect(() => {
    void checkServices();
  }, []);

  const navItems = [
    { label: "Overview", icon: LayoutDashboard, page: "overview" as const },
    { label: "Market Data", icon: Database, page: "market-data" as const },
    { label: "Stock Screener", icon: BarChart3, page: "screener" as const },
    { label: "Opportunities", icon: TrendingUp },
    { label: "Portfolio", icon: BriefcaseBusiness },
    { label: "Market Intelligence", icon: Activity, page: "intelligence" as const },
    { label: "Alerts", icon: Bell },
    { label: "Settings", icon: Settings },
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark"><TrendingUp size={21} /></div>
          <div><strong>Stock Intelligence</strong><span>INDIAN EQUITY PLATFORM</span></div>
        </div>
        <div className="nav-caption">WORKSPACE</div>
        <nav>
          {navItems.map(({ label, icon: Icon, page: target }) => (
            <button className={`nav-item ${target === page ? "active" : ""}`} key={label} onClick={() => { if (target) { window.location.hash = target; setPage(target); } }} type="button">
              <Icon size={18} /><span>{label}</span>
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <span className="small-dot" /> Development environment
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><span className="eyebrow">WORKSPACE / {page === "market-data" ? "MARKET DATA" : page === "screener" ? "STOCK SCREENER" : page === "intelligence" ? "MARKET INTELLIGENCE" : "OVERVIEW"}</span><h1>{page === "market-data" ? "Market data" : page === "screener" ? "Stock screener" : page === "intelligence" ? "Market intelligence" : "Overview"}</h1></div>
          <div className="topbar-right">
            <button className="theme-toggle" type="button" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}>
              {theme === "dark" ? <Sun size={16} /> : <Moon size={16} />} <span>{theme === "dark" ? "Light" : "Dark"}</span>
            </button>
            <span className="env-tag">LOCAL DEVELOPMENT</span>
            <div className="avatar">SI</div>
          </div>
        </header>

        {page === "market-data" ? <MarketDataPage /> : page === "screener" ? <ScreenerPage /> : page === "intelligence" ? <IntelligencePage /> : <>
        <section className="welcome">
          <div>
            <span className="eyebrow light">MILESTONE 01 · FOUNDATION</span>
            <h2>Your research workspace starts here.</h2>
            <p>Infrastructure is being established. Market data and trading intelligence will be added in the next milestones.</p>
          </div>
          <div className="welcome-icon"><BarChart3 size={42} /></div>
        </section>

        <div className="section-heading">
          <div><h3>System status</h3><p>Live connectivity checks for your local services</p></div>
          <button className="refresh-button" onClick={() => void checkServices()} disabled={checking}>
            <RefreshCw size={15} className={checking ? "spin" : ""} />
            {checking ? "Checking" : "Refresh"}
          </button>
        </div>

        <section className="status-grid">
          <StatusCard
            icon={<Server size={19} />}
            title="FastAPI backend"
            value={error ? "Unavailable" : status ? "Connected" : "Checking"}
            detail={error ?? "http://127.0.0.1:8000"}
            good={!error && !!status}
          />
          <StatusCard
            icon={<Database size={19} />}
            title="PostgreSQL"
            value={status?.database === "connected" ? "Connected" : error ? "Not verified" : "Checking"}
            detail={status?.database === "connected" ? "Database readiness check passed" : "Waiting for readiness check"}
            good={status?.database === "connected"}
          />
          <StatusCard
            icon={<Activity size={19} />}
            title="Market data"
            value="Not configured"
            detail="Zerodha integration · Future milestone"
            good={false}
          />
        </section>

        {error && <div className="error-banner"><strong>Backend connection failed.</strong> {error} Start FastAPI and refresh this page.</div>}

        <div className="section-heading lower-heading">
          <div><h3>Platform modules</h3><p>Planned capabilities — not active yet</p></div>
          <span className="muted-tag">BUILD ROADMAP</span>
        </div>
        <section className="module-grid">
          <Module icon={<BarChart3 />} title="Stock screening" description="Discover liquid NSE and BSE stocks using configurable filters." />
          <Module icon={<TrendingUp />} title="Trading strategies" description="Swing and positional setups with entries, exits and risk checks." />
          <Module icon={<Activity />} title="Market regime" description="Measure breadth, sector strength, volatility and market direction." />
          <Module icon={<BriefcaseBusiness />} title="Portfolio intelligence" description="Review Zerodha holdings, exposure and potential exit conditions." />
        </section>

        </>}
        <footer>Indian Stock Intelligence <span>·</span> Milestone 2 market data <span>·</span> No live trading enabled</footer>
      </main>
    </div>
  );
}

function IntelligencePage() {
  const [items, setItems] = useState<NewsItem[]>([]);
  const [lastSync, setLastSync] = useState<NewsSync | null>(null);
  const [offset, setOffset] = useState(0);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [explanations, setExplanations] = useState<Record<number, string>>({});
  const [explaining, setExplaining] = useState<number | null>(null);
  const [explainErrors, setExplainErrors] = useState<Record<number, string>>({});
  const [error, setError] = useState<string | null>(null);
  async function load(pageOffset: number) {
    setLoading(true); setError(null);
    try { const [news, status] = await Promise.all([getNews(pageOffset), getNewsSync()]); setItems(news); setLastSync(status); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to load updates."); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(offset); }, [offset]);
  async function refreshFeed() {
    setSyncing(true); setError(null);
    try { await syncNews(); if (offset !== 0) setOffset(0); else await load(0); }
    catch (err) { setError(err instanceof Error ? err.message : "Could not refresh the feed."); try { setLastSync(await getNewsSync()); } catch { /* Keep the existing status. */ } }
    finally { setSyncing(false); }
  }
  async function explain(id: number, force = false) {
    setExplaining(id); setExplainErrors((old) => ({ ...old, [id]: "" }));
    try { const result = await explainNews(id, force); setExplanations((old) => ({ ...old, [id]: result.explanation })); setItems((old) => old.map((item) => item.id === id ? { ...item, explanation: result.explanation, explanation_created_at: result.created_at, explanation_model: result.model } : item)); }
    catch (err) { setExplainErrors((old) => ({ ...old, [id]: err instanceof Error ? err.message : "Explanation failed." })); }
    finally { setExplaining(null); }
  }
  return <><section className="welcome"><div><span className="eyebrow light">MARKET INTELLIGENCE · SOURCE FEED</span><h2>Regulatory updates in one place.</h2><p>Browse headlines from SEBI’s public RSS feed. These are regulatory updates, not a complete market-news feed.</p></div></section><section className="instrument-panel"><div className="section-heading"><div><h3>SEBI updates</h3><p>{lastSync?.completed_at ? `Last attempt: ${new Date(lastSync.completed_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST · ${lastSync.status}` : "No feed refresh has been run yet."}</p></div><button className="refresh-button primary-button" onClick={() => void refreshFeed()} disabled={syncing}><RefreshCw size={15} className={syncing ? "spin" : ""} />{syncing ? "Refreshing…" : "Refresh SEBI feed"}</button></div><p className="screen-summary">Headlines and dates come from the source. Open the original source or request an AI explanation. New or regenerated explanations send source text to OpenAI and may incur API charges. Saved explanations may become outdated.</p>{error && <div className="error-banner" role="alert">{error}</div>}{loading ? <p className="history-empty">Loading updates…</p> : items.length === 0 ? <p className="history-empty">No updates on this page. Refresh the SEBI feed to import available items.</p> : <div className="news-list">{items.map((item) => <article className="news-item" key={item.id}><span className="news-meta">{item.source} · {item.published_at ? new Date(item.published_at).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", dateStyle: "medium" }) : "Publication date unavailable"}</span><a href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a>{item.summary && item.summary !== item.title && <p>{item.summary}</p>}<button className="refresh-button" disabled={explaining !== null} onClick={() => void explain(item.id, Boolean(item.explanation))}>{explaining === item.id ? "Explaining…" : item.explanation ? "Regenerate explanation" : "Explain with AI"}</button>{explainErrors[item.id] && <p role="alert">{explainErrors[item.id]}</p>}{(explanations[item.id] || item.explanation) && <div><p><strong>Saved AI explanation · verify against the original source</strong>{item.explanation_created_at && <> · {new Date(item.explanation_created_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST</>}</p><p style={{ whiteSpace: "pre-wrap" }}>{explanations[item.id] || item.explanation}</p></div>}</article>)}</div>}<div className="news-pagination"><button className="refresh-button" disabled={offset === 0 || loading} onClick={() => setOffset(Math.max(0, offset - 25))}>Previous</button><span>Page {Math.floor(offset / 25) + 1}</span><button className="refresh-button" disabled={items.length < 25 || loading} onClick={() => setOffset(offset + 25)}>Next</button></div></section></>;
}

function ScreenerPage() {
  const [exchange, setExchange] = useState("");
  const [minPrice, setMinPrice] = useState("0");
  const [maxPrice, setMaxPrice] = useState("1000000");
  const [minVolume, setMinVolume] = useState("0");
  const [minTurnover, setMinTurnover] = useState("0");
  const [volumeMultiple, setVolumeMultiple] = useState("2");
  const [unusualOnly, setUnusualOnly] = useState(false);
  const [data, setData] = useState<ScreenResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [runs, setRuns] = useState<ScreeningRunSummary[]>([]);
  type SortKey = "instrument" | "date" | "close" | "volume" | "avg_volume" | "avg_turnover" | "relative_volume";
  const [sort, setSort] = useState<{ field: SortKey; ascending: boolean }>({ field: "relative_volume", ascending: false });
  function changeSort(field: SortKey) { setSort((previous) => ({ field, ascending: previous.field === field ? !previous.ascending : true })); }
  function header(label: string, field: SortKey) {
    const direction = sort.field === field ? (sort.ascending ? "ascending" : "descending") : undefined;
    return <th scope="col" aria-sort={direction}><button className="sort-button" type="button" onClick={() => changeSort(field)}>{label}{sort.field === field ? (sort.ascending ? " ↑" : " ↓") : " ↕"}</button></th>;
  }
  useEffect(() => { getScreeningRuns().then(setRuns).catch(() => setError("Could not load saved screens.")); }, []);
  async function run(event: React.FormEvent) {
    event.preventDefault(); setBusy(true); setError(null);
    const params = new URLSearchParams({ min_price: minPrice, max_price: maxPrice, min_avg_volume: minVolume, min_avg_turnover: minTurnover, volume_multiple: volumeMultiple, unusual_only: String(unusualOnly) });
    if (exchange) params.set("exchange", exchange);
    try { setData(await getDailyScreen(params)); setRuns(await getScreeningRuns()); }
    catch (err) { setError(err instanceof Error ? err.message : "Unable to screen instruments"); }
    finally { setBusy(false); }
  }
  async function openSaved(id: number) {
    try {
      const saved = await getScreeningRun(id);
      const p = saved.parameters;
      setExchange(String(p.exchange ?? "")); setMinPrice(String(p.min_price)); setMaxPrice(String(p.max_price));
      setMinVolume(String(p.min_avg_volume)); setMinTurnover(String(p.min_avg_turnover));
      setVolumeMultiple(String(p.volume_multiple)); setUnusualOnly(Boolean(p.unusual_only));
      setData(saved.result); setError(null);
    } catch (err) { setError(err instanceof Error ? err.message : "Could not load saved screen."); }
  }
  return <>
    <section className="welcome"><div><span className="eyebrow light">MILESTONE 03 · EQUITY SCREENER</span><h2>Find shares to research.</h2><p>Choose a price range and minimum trading activity. Only classified ordinary shares with sufficient stored daily history are shown.</p></div></section>
    <section className="instrument-panel">
      <form className="screen-form" onSubmit={(event) => void run(event)}>
        <label>Exchange<select value={exchange} onChange={(e) => setExchange(e.target.value)}><option value="">NSE + BSE</option><option>NSE</option><option>BSE</option></select></label>
        <label>Min price (₹)<input type="number" min="0" step="any" required value={minPrice} onChange={(e) => setMinPrice(e.target.value)} /></label>
        <label>Max price (₹)<input type="number" min="0.01" step="any" required value={maxPrice} onChange={(e) => setMaxPrice(e.target.value)} /></label>
        <label>Min avg. volume (shares)<input type="number" min="0" required value={minVolume} onChange={(e) => setMinVolume(e.target.value)} /></label>
        <label>Min est. turnover (₹)<input type="number" min="0" step="any" required value={minTurnover} onChange={(e) => setMinTurnover(e.target.value)} /></label>
        <label>Unusual volume (×)<input type="number" min="0.01" step="0.1" required value={volumeMultiple} onChange={(e) => setVolumeMultiple(e.target.value)} /></label>
        <label className="screen-checkbox"><input type="checkbox" checked={unusualOnly} onChange={(e) => setUnusualOnly(e.target.checked)} /> Show unusual volume only</label>
        <button className="refresh-button primary-button" disabled={busy}>{busy ? "Screening…" : "Run screen"}</button>
      </form>
      <p className="screen-summary">Average volume and estimated turnover use the 20 sessions before the latest completed day. Unusual volume compares that day’s volume with its 20-session average; it is not a buy signal. Today's potentially incomplete candle is excluded.</p>
      <p className="screen-notice">Classification coverage may be incomplete. Instruments without an explicitly reviewed ordinary-share classification are excluded.</p>
      {runs.length > 0 && <label className="saved-screen-label">Saved screens <select defaultValue="" onChange={(event) => { if (event.target.value) void openSaved(Number(event.target.value)); }}><option value="">Select a saved run</option>{runs.map((item) => <option key={item.id} value={item.id}>#{item.id} · {item.as_of} · {item.status} · {item.matches ?? "—"} matches</option>)}</select></label>}
      {error && <div className="error-banner" role="alert">{error}</div>}
      {data && <><p className="screen-notice">{data.notice} Zero thresholds are exploratory defaults, not liquidity recommendations.</p><p className="screen-summary">As of {data.as_of} · {data.matches} matches · {data.eligible_instruments} classified · {data.without_candles} without candles · {data.insufficient_history} insufficient history · {data.stale} stale.</p><div className="table-wrap"><table><thead><tr>{header("Instrument", "instrument")}{header("Candle date", "date")}{header("Close (₹)", "close")}{header("Volume", "volume")}{header("Avg. volume", "avg_volume")}{header("Est. turnover (₹)", "avg_turnover")}{header("Volume vs avg.", "relative_volume")}</tr></thead><tbody>{[...data.items].sort((a, b) => {
        const left = sort.field === "instrument" ? `${a.exchange}:${a.symbol}` : a[sort.field];
        const right = sort.field === "instrument" ? `${b.exchange}:${b.symbol}` : b[sort.field];
        if (left == null || right == null) return left == null ? (right == null ? 0 : 1) : -1;
        const comparison = sort.field === "instrument" || sort.field === "date" ? String(left).localeCompare(String(right), undefined, { numeric: true }) : Number(left) - Number(right);
        return (sort.ascending ? comparison : -comparison) || a.instrument_id - b.instrument_id;
      }).map((item) => <tr key={item.instrument_id}><td className="symbol">{item.exchange}:{item.symbol}</td><td>{item.date}</td><td>{item.close}</td><td>{Number(item.volume).toLocaleString("en-IN")}</td><td>{Number(item.avg_volume).toLocaleString("en-IN")}</td><td>{Number(item.avg_turnover).toLocaleString("en-IN")}</td><td>{item.relative_volume === null ? "—" : `${item.relative_volume}×`}{item.unusual_volume ? " · Unusual" : ""}</td></tr>)}{data.items.length === 0 && <tr><td colSpan={7} className="empty-cell">No matching instruments with sufficient recent data.</td></tr>}</tbody></table></div></>}
    </section>
  </>;
}

function MarketDataPage() {
  const [kite, setKite] = useState<KiteStatus | null>(null);
  const [items, setItems] = useState<Instrument[]>([]);
  const [exchange, setExchange] = useState<"" | "NSE" | "BSE">("");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [sortField, setSortField] = useState<keyof Instrument>("tradingsymbol");
  const [sortAscending, setSortAscending] = useState(true);
  const [selected, setSelected] = useState<Instrument | null>(null);
  const [candles, setCandles] = useState<Candle[]>([]);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);
  const [bulkJob, setBulkJob] = useState<BulkHistoryJob | null>(null);
  const [bulkLoading, setBulkLoading] = useState(false);
  const [bulkError, setBulkError] = useState<string | null>(null);

  async function loadBulk(action: "status" | "start" = "status") {
    setBulkLoading(true); setBulkError(null);
    try { setBulkJob(await bulkHistory(action)); }
    catch (err) { setBulkError(err instanceof Error ? err.message : "Unable to load import status"); }
    finally { setBulkLoading(false); }
  }
  useEffect(() => { void loadBulk(); }, []);

  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    setCandles([]); setHistoryError(null); setHistoryLoading(true);
    getDailyCandles(selected.id, controller.signal)
      .then(setCandles)
      .catch((err: unknown) => { if (!controller.signal.aborted) setHistoryError(err instanceof Error ? err.message : "Unable to load historical data"); })
      .finally(() => { if (!controller.signal.aborted) setHistoryLoading(false); });
    return () => controller.abort();
  }, [selected]);

  async function load() {
    setLoading(true); setError(null);
    try {
      const [status, instruments] = await Promise.all([getKiteStatus(), getInstruments(exchange, query)]);
      setKite(status); setItems(instruments);
    } catch (err) { setError(err instanceof Error ? err.message : "Unable to load market data"); }
    finally { setLoading(false); }
  }
  useEffect(() => { void load(); }, [exchange]);

  async function handleSearch(event: React.FormEvent) { event.preventDefault(); await load(); }
  async function handleSync() {
    setSyncing(true); setError(null); setMessage(null);
    try {
      const result = await syncInstruments();
      setMessage(`Sync complete — ${result.created} added, ${result.updated} updated, ${result.deactivated} deactivated.`);
      await load();
    } catch (err) { setError(err instanceof Error ? err.message : "Instrument sync failed"); }
    finally { setSyncing(false); }
  }
  function changeSort(field: keyof Instrument) {
    if (field === sortField) setSortAscending((value) => !value);
    else { setSortField(field); setSortAscending(true); }
  }
  const sortedItems = [...items].sort((left, right) => {
    const a = left[sortField] ?? "";
    const b = right[sortField] ?? "";
    const comparison = typeof a === "number" && typeof b === "number"
      ? a - b
      : String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: "base" });
    return sortAscending ? comparison : -comparison;
  });
  const sortMark = (field: keyof Instrument) => field === sortField ? (sortAscending ? " ↑" : " ↓") : " ↕";

  return <>
    <section className="welcome market-welcome">
      <div><span className="eyebrow light">MILESTONE 02 · INSTRUMENT MASTER</span><h2>Build your NSE/BSE research universe.</h2><p>Search the imported cash-equity instruments or run a fresh sync from Kite. No trading actions are available here.</p></div>
      <div className="welcome-icon"><Database size={42} /></div>
    </section>
    <section className="market-toolbar">
      <div className="connection-summary"><span className={`connection-dot ${kite?.connected ? "connected" : ""}`} /> <div><strong>{kite?.connected ? "Kite connected" : "Kite session unavailable"}</strong><span>{kite?.connected ? `Account ${kite.user_id ?? "connected"}` : "Sign in through the Kite login endpoint first"}</span></div></div>
      <button className="refresh-button primary-button" onClick={() => void handleSync()} disabled={syncing || !kite?.connected}><RefreshCw size={15} className={syncing ? "spin" : ""} />{syncing ? "Syncing instruments" : "Sync instruments"}</button>
    </section>
    {message && <div className="success-banner">{message}</div>}
    {error && <div className="error-banner"><strong>Market data request failed.</strong> {error}</div>}
    <section className="instrument-panel bulk-panel">
      <div className="section-heading"><div><h3>Historical data for all instruments</h3><p>Imports daily candles for the last five years for all active instrument records.</p></div><div className="bulk-actions"><button className="refresh-button" type="button" onClick={() => void loadBulk()} disabled={bulkLoading}><RefreshCw size={15} /> Refresh status</button><button className="refresh-button primary-button" type="button" onClick={() => void loadBulk("start")} disabled={bulkLoading || bulkJob?.status === "running"}>{bulkJob?.status === "paused" ? "Resume import" : "Import all history"}</button></div></div>
      <p className="bulk-detail">Keep the backend running. The import can take many hours and pauses if Kite authentication expires. A resumed import retries the current instrument.</p>
      {bulkError && <div className="error-banner">{bulkError}</div>}
      {bulkJob && <div className="bulk-progress"><strong>Status: {bulkJob.status}</strong><span>{bulkJob.processed.toLocaleString("en-IN")} / {bulkJob.total.toLocaleString("en-IN")} instruments processed</span><span>{bulkJob.candles_created.toLocaleString("en-IN")} candles added · {bulkJob.failed} failed attempts</span><span>{bulkJob.start_date} to {bulkJob.end_date}</span>{bulkJob.error_summary && <span className="bulk-error">{bulkJob.error_summary}</span>}<progress max={Math.max(bulkJob.total, 1)} value={bulkJob.processed} /></div>}
    </section>
    <section className="instrument-panel">
      <div className="section-heading"><div><h3>Equity instrument master</h3><p>{loading ? "Loading records…" : `${items.length} matching active instruments`}</p></div><button className="refresh-button" onClick={() => void load()} disabled={loading}><RefreshCw size={15} className={loading ? "spin" : ""} /> Refresh</button></div>
      <form className="instrument-filters" onSubmit={(event) => void handleSearch(event)}>
        <select value={exchange} onChange={(event) => setExchange(event.target.value as "" | "NSE" | "BSE")} aria-label="Exchange"><option value="">NSE + BSE</option><option value="NSE">NSE only</option><option value="BSE">BSE only</option></select>
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search symbol or company, e.g. INFY" />
        <button className="refresh-button" type="submit">Search</button>
      </form>
      <div className="table-wrap"><table><thead><tr><SortableHeader label="ID" field="id" mark={sortMark("id")} onSort={changeSort} /><SortableHeader label="Symbol" field="tradingsymbol" mark={sortMark("tradingsymbol")} onSort={changeSort} /><SortableHeader label="Company" field="name" mark={sortMark("name")} onSort={changeSort} /><SortableHeader label="Exchange" field="exchange" mark={sortMark("exchange")} onSort={changeSort} /><SortableHeader label="Token" field="instrument_token" mark={sortMark("instrument_token")} onSort={changeSort} /><SortableHeader label="Tick" field="tick_size" mark={sortMark("tick_size")} onSort={changeSort} /><SortableHeader label="Lot" field="lot_size" mark={sortMark("lot_size")} onSort={changeSort} /><SortableHeader label="Last sync" field="last_synced_at" mark={sortMark("last_synced_at")} onSort={changeSort} /><th>History</th></tr></thead><tbody>{sortedItems.map((instrument) => <tr key={instrument.id}><td>{instrument.id}</td><td className="symbol">{instrument.tradingsymbol}</td><td>{instrument.name ?? "—"}</td><td><span className="exchange-tag">{instrument.exchange}</span></td><td>{instrument.instrument_token}</td><td>{instrument.tick_size}</td><td>{instrument.lot_size}</td><td>{new Date(instrument.last_synced_at).toLocaleString()}</td><td><button className="refresh-button" type="button" onClick={() => setSelected(instrument)} aria-label={`View historical data for ${instrument.exchange} ${instrument.tradingsymbol}`}>View</button></td></tr>)}{!loading && items.length === 0 && <tr><td className="empty-cell" colSpan={9}>No imported instruments found. Connect Kite and run the first sync.</td></tr>}</tbody></table></div>
    </section>
    {selected && <HistoryModal instrument={selected} candles={candles} loading={historyLoading} error={historyError} onClose={() => setSelected(null)} />}
  </>;
}

function HistoryModal({ instrument, candles, loading, error, onClose }: { instrument: Instrument; candles: Candle[]; loading: boolean; error: string | null; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [period, setPeriod] = useState("all");
  const [technical, setTechnical] = useState<TechnicalData | null>(null);
  const [technicalError, setTechnicalError] = useState<string | null>(null);
  useEffect(() => { dialog.current?.showModal(); }, []);
  useEffect(() => {
    const controller = new AbortController();
    setTechnical(null); setTechnicalError(null);
    getTechnicalData(instrument.id, controller.signal).then(setTechnical).catch((err: unknown) => {
      if (!controller.signal.aborted) setTechnicalError(err instanceof Error ? err.message : "Unable to load indicators");
    });
    return () => controller.abort();
  }, [instrument.id]);
  const chronological = [...candles].reverse();
  const cutoff = period === "all" || chronological.length === 0 ? null : new Date(new Date(chronological[chronological.length - 1].timestamp).getTime() - Number(period) * 86400000);
  const visible = cutoff ? chronological.filter((candle) => new Date(candle.timestamp) >= cutoff) : chronological;
  const points = visible.filter((candle) => Number.isFinite(Number(candle.close)));
  const prices = points.map((candle) => Number(candle.close));
  const levels = technical?.indicators.support_resistance;
  const referenceLevels = [levels?.support, levels?.resistance].filter((value): value is string | number => value != null && Number.isFinite(Number(value))).map(Number);
  const min = Math.min(...prices, ...referenceLevels); const max = Math.max(...prices, ...referenceLevels);
  const padding = Math.max((max - min) * 0.08, Math.abs(max) * 0.01, 0.01);
  const lower = min - padding; const upper = max + padding;
  const coords = prices.map((price, index) => `${points.length === 1 ? 50 : index * 100 / (points.length - 1)},${95 - (price - lower) / (upper - lower) * 90}`).join(" ");
  const formatDate = (value: string) => new Date(value).toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", day: "2-digit", month: "short", year: "numeric" });
  return <dialog ref={dialog} className="history-dialog" aria-labelledby="history-title" onCancel={(event) => { event.preventDefault(); onClose(); }} onClick={(event) => { if (event.target === dialog.current) onClose(); }}>
    <div className="history-dialog-content">
      <div className="section-heading"><div><h3 id="history-title">{instrument.exchange}:{instrument.tradingsymbol} · Daily history</h3><p>{loading ? "Loading candles…" : `${visible.length} daily candles shown · dates in IST`}</p></div><button className="refresh-button" type="button" onClick={onClose} autoFocus>Close</button></div>
      {technical && <SetupObservations data={technical} />}
      {technical && <MomentumPanel data={technical} />}
      {error ? <><AnnualMetrics instrumentId={instrument.id} /><QuarterlyFinancials instrumentId={instrument.id} /><div className="error-banner" role="alert">{error}</div></> : loading ? <p className="history-empty">Loading historical data…</p> : candles.length === 0 ? <><AnnualMetrics instrumentId={instrument.id} /><QuarterlyFinancials instrumentId={instrument.id} /><p className="history-empty">No daily candles stored for this instrument. Import its historical data first.</p></> : <>
        <div className="chart-header"><div><strong>Closing price</strong><span>Daily · ₹ per share</span></div><label>Period <select value={period} onChange={(event) => setPeriod(event.target.value)}><option value="7">7 days</option><option value="15">15 days</option><option value="30">1 month</option><option value="90">3 months</option><option value="180">6 months</option><option value="365">1 year</option><option value="all">All available</option></select></label></div>
        {points.length > 0 ? <div className="price-chart" role="img" aria-label={`Closing price from ${formatDate(points[0].timestamp)} to ${formatDate(points[points.length - 1].timestamp)}, chart range ${min.toFixed(2)} to ${max.toFixed(2)} rupees`}><div className="chart-y-labels"><span>₹{max.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</span><span>₹{min.toLocaleString("en-IN", { maximumFractionDigits: 2 })}</span></div><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true"><line x1="0" y1="5" x2="100" y2="5" /><line x1="0" y1="50" x2="100" y2="50" /><line x1="0" y1="95" x2="100" y2="95" />{levels?.support != null && <line className="support-line" x1="0" x2="100" y1={95 - (Number(levels.support) - lower) / (upper - lower) * 90} y2={95 - (Number(levels.support) - lower) / (upper - lower) * 90} vectorEffect="non-scaling-stroke" />}{levels?.resistance != null && <line className="resistance-line" x1="0" x2="100" y1={95 - (Number(levels.resistance) - lower) / (upper - lower) * 90} y2={95 - (Number(levels.resistance) - lower) / (upper - lower) * 90} vectorEffect="non-scaling-stroke" />}<polyline points={coords} vectorEffect="non-scaling-stroke" />{points.length === 1 && <circle cx="50" cy={95 - (prices[0] - lower) / (upper - lower) * 90} r="1" />}</svg><div className="chart-dates"><span>{formatDate(points[0].timestamp)}</span><span>{formatDate(points[points.length - 1].timestamp)}</span></div></div> : <p className="history-empty">No valid closing prices in this period.</p>}
        <div className="history-table-title">Technical indicators <span>Latest stored completed day · independent of chart period</span></div>
        {technicalError ? <p className="screen-notice">Indicators unavailable: {technicalError}</p> : technical ? <><div className="indicator-grid">{Object.entries({ "SMA 20": technical.indicators.sma_20, "SMA 50": technical.indicators.sma_50, "SMA 200": technical.indicators.sma_200, "EMA 20": technical.indicators.ema_20, "EMA 50": technical.indicators.ema_50, "RSI 14": technical.indicators.rsi_14, "ATR 14": technical.indicators.atr_14, "MACD": technical.indicators.macd_12_26_9.line, "MACD signal": technical.indicators.macd_12_26_9.signal, "ADX 14": technical.indicators.directional_14.adx, "+DI 14": technical.indicators.directional_14.plus_di, "−DI 14": technical.indicators.directional_14.minus_di }).map(([label, value]) => <div key={label}><span>{label}</span><strong>{value == null ? "Not enough data" : Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}</strong></div>)}</div><p className="screen-summary"><strong>Trend: {technical.indicators.trend.label.replaceAll("_", " ")}</strong> · {technical.indicators.trend.explanation} The 25 ADX threshold is an exploratory rule, not a buy or sell signal.</p><p className="screen-summary">As of {technical.latest_candle_date ?? "—"} · {technical.candles_used} candles · {technical.notice}</p></> : <p className="screen-summary">Loading indicators…</p>}
        {technical && <BreakoutPanel data={technical} />}
        {technical && <SupportResistancePanel data={technical} />}
        <AnnualMetrics instrumentId={instrument.id} />
        <QuarterlyFinancials instrumentId={instrument.id} />
        <div className="history-table-title">Daily OHLCV <span>Most recent first · up to 2,000 records</span></div><div className="table-wrap history-table"><table><thead><tr><th>Date (IST)</th><th>Open</th><th>High</th><th>Low</th><th>Close</th><th>Volume</th></tr></thead><tbody>{[...visible].reverse().map((candle) => <tr key={candle.id}><td>{formatDate(candle.timestamp)}</td><td>{candle.open}</td><td>{candle.high}</td><td>{candle.low}</td><td>{candle.close}</td><td>{Number(candle.volume).toLocaleString("en-IN")}</td></tr>)}</tbody></table></div>
      </>}
    </div>
  </dialog>;
}

function AnnualMetrics({ instrumentId }: { instrumentId: number }) {
  const [basis, setBasis] = useState<"consolidated" | "standalone">("consolidated");
  const [data, setData] = useState<AnnualFundamentals | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    const controller = new AbortController(); setData(null); setError(null); setLoading(true);
    getAnnualFundamentals(instrumentId, basis, controller.signal).then(setData).catch((err: unknown) => {
      if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Unable to load annual financials");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [instrumentId, basis]);
  const show = (value: string | number | null, suffix: string) => value == null ? "Unavailable" : `${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}${suffix}`;
  return <section aria-label="Valuation and financial health"><div className="chart-header"><div><strong>Valuation and financial health</strong><span>Annual statements · research measures</span></div><label>Basis <select value={basis} onChange={(event) => setBasis(event.target.value as "consolidated" | "standalone")}><option value="consolidated">Consolidated</option><option value="standalone">Standalone</option></select></label></div>
    {loading ? <p className="screen-summary">Loading annual financials…</p> : error ? <p className="screen-notice" role="alert">{error}</p> : !data?.statement || !data.metrics ? <p className="screen-summary">No sourced annual financial inputs for this instrument and basis yet.</p> : <><div className="indicator-grid">{Object.entries({ "Price / annual basic EPS": show(data.metrics.price_to_annual_basic_eps, "×"), "Debt / owners’ equity": show(data.metrics.debt_to_equity, "×"), "ROE (average equity)": show(data.metrics.roe_percent, "%"), "ROCE (period-end capital)": show(data.metrics.roce_percent, "%"), "Operating cash less capex": show(data.metrics.free_cash_flow_crore, " cr") }).map(([label, value]) => <div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div><p className="screen-summary">Year ended {data.statement.period_end} · published {data.statement.published_date} · <a href={data.statement.source_url} target="_blank" rel="noopener noreferrer">{data.statement.source_name}</a>. Price {data.price ? `₹${data.price.close} on ${data.price.date} (${data.price.age_days} calendar days old)` : "unavailable"}{data.price && !data.price.usable_for_valuation ? "; unavailable for valuation because it is stale, non-positive or predates publication" : ""}.</p><p className="screen-summary">Price / annual basic EPS is not trailing-twelve-month P/E. ROE uses owners’ profit divided by average opening and closing owners’ equity. ROCE uses annual EBIT divided by period-end capital employed. Cash less capex uses the supplied cash outflow definition. Missing inputs or non-positive denominators are unavailable; conventions vary by company. Not investment advice.</p></>}
  </section>;
}

function QuarterlyFinancials({ instrumentId }: { instrumentId: number }) {
  const [basis, setBasis] = useState<"consolidated" | "standalone">("consolidated");
  const [items, setItems] = useState<QuarterlyStatement[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    setItems([]); setLoading(true); setError(null);
    getQuarterlyStatements(instrumentId, basis, controller.signal).then(setItems).catch((err: unknown) => {
      if (!controller.signal.aborted) setError(err instanceof Error ? err.message : "Unable to load financials");
    }).finally(() => { if (!controller.signal.aborted) setLoading(false); });
    return () => controller.abort();
  }, [instrumentId, basis]);
  const format = (value: string | number | null) => value == null ? "—" : Number(value).toLocaleString("en-IN", { maximumFractionDigits: 4 });
  return <section aria-label="Quarterly financials"><div className="chart-header"><div><strong>Quarterly financials</strong><span>Source-attributed figures · ₹ crore except basic EPS</span></div><label>Basis <select value={basis} onChange={(event) => setBasis(event.target.value as "consolidated" | "standalone")}><option value="consolidated">Consolidated</option><option value="standalone">Standalone</option></select></label></div>
    {loading ? <p className="screen-summary">Loading financials…</p> : error ? <p className="screen-notice" role="alert">{error}</p> : items.length === 0 ? <p className="screen-summary">No quarterly financials have been added for this instrument and basis yet.</p> : <><p className="screen-summary">Source-reviewed figures. Revenue is from operations; profit is attributable to owners; EPS is basic and not annualized. Verify the linked filing. YoY compares the same period one year earlier; — means the comparison is missing or the prior value is zero or negative.</p><div className="table-wrap"><table><thead><tr><th>Quarter ending</th><th>Published</th><th>Revenue (₹ cr)</th><th>Revenue YoY</th><th>Owners’ profit (₹ cr)</th><th>Profit YoY</th><th>Basic EPS (₹)</th><th>Source</th></tr></thead><tbody>{items.map((item) => <tr key={item.id}><td>{item.period_end}</td><td>{item.published_date}</td><td>{format(item.revenue_crore)}</td><td title={item.revenue_yoy.reason ?? `Compared with ${item.prior_year_period}`}>{item.revenue_yoy.percent == null ? "—" : `${format(item.revenue_yoy.percent)}%`}</td><td>{format(item.net_profit_crore)}</td><td title={item.net_profit_yoy.reason ?? `Compared with ${item.prior_year_period}`}>{item.net_profit_yoy.percent == null ? "—" : `${format(item.net_profit_yoy.percent)}%`}</td><td>{format(item.eps_rupees)}</td><td><a href={item.source_url} target="_blank" rel="noopener noreferrer">{item.source_name}</a></td></tr>)}</tbody></table></div></>}
  </section>;
}

function SetupObservations({ data }: { data: TechnicalData }) {
  const labels = { met: "Met", not_met: "Not met", unavailable: "Unavailable" } as const;
  const statuses = { conditions_met: "Conditions met", conditions_not_met: "Conditions not met", unavailable: "Insufficient data" } as const;
  return <section aria-label="Exploratory setup observations"><div className="history-table-title">Exploratory setup observations <span>As of {data.latest_candle_date ?? "—"}</span></div><p className="screen-summary">These are unbacktested rule checks, not trade recommendations. They do not assess fundamentals, risk, position sizing or data completeness. Latest candle is {data.age_days == null ? "unavailable" : `${data.age_days} calendar day(s) before the requested cutoff`}{data.age_days != null && data.age_days > 7 ? " — data may be stale" : ""}; exchange holidays and gaps are not fully verified.</p><div className="setup-grid">{data.indicators.setup_observations.map((setup) => <article className="setup-card" key={setup.name}><div className="setup-heading"><strong>{setup.name}</strong><span>{statuses[setup.status]}</span></div><ul>{setup.conditions.map((item) => <li key={item.label}><div><strong>{item.label}</strong><span className={`setup-status setup-status--${item.status}`}>{labels[item.status]}</span></div><p>{item.detail}</p></li>)}</ul></article>)}</div></section>;
}

function MomentumPanel({ data }: { data: TechnicalData }) {
  const items = [data.indicators.momentum.sessions_5, data.indicators.momentum.sessions_20];
  return <section aria-label="Price momentum"><div className="history-table-title">Price momentum <span>Latest completed candle · independent of chart period</span></div><div className="indicator-grid">{items.map((item) => <div key={item.period}><span>{item.period}-session price change</span><strong>{item.change_percent == null ? "Not enough data" : `${Number(item.change_percent) > 0 ? "+" : ""}${Number(item.change_percent).toFixed(2)}%`}</strong></div>)}</div><p className="screen-summary">Percentage change from the close {items[0].period} or {items[1].period} stored sessions ago to the latest completed close. A negative value means the close fell over that period. Missing or stale candles can distort this comparison; it is not a trading signal.</p></section>;
}

function SupportResistancePanel({ data }: { data: TechnicalData }) {
  const levels = data.indicators.support_resistance;
  const money = (value: string | number | null) => value == null ? "No confirmed level" : `₹${Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 })}`;
  return <section aria-label="Support and resistance"><div className="history-table-title">Support and resistance <span>Reference levels as of {data.latest_candle_date ?? "—"}</span></div>
    {levels.status !== "available" ? <p className="screen-summary">At least five completed daily candles are needed to identify confirmed pivots.</p> : <><div className="indicator-grid"><div><span>Support · green dashed line</span><strong>{money(levels.support)}</strong></div><div><span>Resistance · orange dashed line</span><strong>{money(levels.resistance)}</strong></div><div><span>Reference close</span><strong>{money(levels.reference_close)}</strong></div></div><p className="screen-summary">Closest confirmed local low at or below the latest close and local high at or above it, using up to {levels.lookback} completed candles. Each pivot requires {levels.pivot_width} lower highs or higher lows on each side. Chart lines show these current levels across the selected period; they are not historical level changes or guaranteed reversal points. Stale or missing candles may affect the result.</p></>}
  </section>;
}

function BreakoutPanel({ data }: { data: TechnicalData }) {
  const b = data.indicators.breakout_20;
  const format = (value: string | number | null) => value == null ? "—" : Number(value).toLocaleString("en-IN", { maximumFractionDigits: 2 });
  const price = b.price_breakout_up ? "Above previous high" : b.price_breakout_down ? "Below previous low" : "Inside previous range";
  const volume = b.unusual_volume == null ? "Unavailable (previous average is zero)" : b.unusual_volume ? "Above threshold" : "Below threshold";
  return <section aria-label="Price and volume breakout"><div className="history-table-title">Price and volume breakout <span>Latest completed candle · previous 20 stored sessions</span></div>
    {b.status !== "available" ? <p className="screen-summary">At least 21 daily candles are needed to calculate the comparison.</p> : <><div className="indicator-grid"><div><span>Price comparison</span><strong>{price}</strong></div><div><span>Latest close</span><strong>₹{format(b.latest_close)}</strong></div><div><span>Previous 20-session high / low</span><strong>₹{format(b.previous_high)} / ₹{format(b.previous_low)}</strong></div><div><span>Volume comparison</span><strong>{volume}</strong></div><div><span>Latest / average volume</span><strong>{format(b.latest_volume)} / {format(b.average_volume)}</strong></div><div><span>Relative volume</span><strong>{b.relative_volume == null ? "Unavailable" : `${format(b.relative_volume)}×`}</strong></div></div><p className="screen-summary">A close must be strictly above the prior high or below the prior low. Volume is flagged at {format(b.volume_threshold)}× the prior average. These are separate exploratory observations, not trading signals; gaps or stale candles can distort them.</p></>}
  </section>;
}

function SortableHeader({ label, field, mark, onSort }: { label: string; field: keyof Instrument; mark: string; onSort: (field: keyof Instrument) => void }) {
  return <th><button className="sort-button" type="button" onClick={() => onSort(field)}>{label}{mark}</button></th>;
}

function StatusCard({ icon, title, value, detail, good }: {
  icon: React.ReactNode; title: string; value: string; detail: string; good: boolean;
}) {
  return (
    <article className="status-card">
      <div className="card-top"><div className="card-icon">{icon}</div><span className={`status-pill ${good ? "good" : "pending"}`}>{good ? "● ONLINE" : "● PENDING"}</span></div>
      <h4>{title}</h4><div className="status-value">{value}</div><p>{detail}</p>
    </article>
  );
}

function Module({ icon, title, description }: { icon: React.ReactNode; title: string; description: string }) {
  return <article className="module-card"><div className="module-icon">{icon}</div><h4>{title}</h4><p>{description}</p><span>COMING IN A FUTURE MILESTONE</span></article>;
}

export default App;
