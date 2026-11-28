import { useEffect, useState } from "react";
import { Activity, BarChart3, Bell, BriefcaseBusiness, Database, LayoutDashboard, RefreshCw, Server, Settings, TrendingUp } from "lucide-react";
import { getInstruments, getKiteStatus, getReadiness, syncInstruments, type Instrument, type KiteStatus, type ServiceStatus } from "./api";

function App() {
  const [status, setStatus] = useState<ServiceStatus | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [checking, setChecking] = useState(false);
  const [page, setPage] = useState<"overview" | "market-data">("market-data");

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
    { label: "Stock Screener", icon: BarChart3 },
    { label: "Opportunities", icon: TrendingUp },
    { label: "Portfolio", icon: BriefcaseBusiness },
    { label: "Market Intelligence", icon: Activity },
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
            <button className={`nav-item ${target === page ? "active" : ""}`} key={label} onClick={() => target && setPage(target)} type="button">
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
          <div><span className="eyebrow">WORKSPACE / {page === "market-data" ? "MARKET DATA" : "OVERVIEW"}</span><h1>{page === "market-data" ? "Market data" : "Market intelligence"}</h1></div>
          <div className="topbar-right">
            <span className="env-tag">LOCAL DEVELOPMENT</span>
            <div className="avatar">SI</div>
          </div>
        </header>

        {page === "market-data" ? <MarketDataPage /> : <>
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
    <section className="instrument-panel">
      <div className="section-heading"><div><h3>Equity instrument master</h3><p>{loading ? "Loading records…" : `${items.length} matching active instruments`}</p></div><button className="refresh-button" onClick={() => void load()} disabled={loading}><RefreshCw size={15} className={loading ? "spin" : ""} /> Refresh</button></div>
      <form className="instrument-filters" onSubmit={(event) => void handleSearch(event)}>
        <select value={exchange} onChange={(event) => setExchange(event.target.value as "" | "NSE" | "BSE")} aria-label="Exchange"><option value="">NSE + BSE</option><option value="NSE">NSE only</option><option value="BSE">BSE only</option></select>
        <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search symbol or company, e.g. INFY" />
        <button className="refresh-button" type="submit">Search</button>
      </form>
      <div className="table-wrap"><table><thead><tr><SortableHeader label="ID" field="id" mark={sortMark("id")} onSort={changeSort} /><SortableHeader label="Symbol" field="tradingsymbol" mark={sortMark("tradingsymbol")} onSort={changeSort} /><SortableHeader label="Company" field="name" mark={sortMark("name")} onSort={changeSort} /><SortableHeader label="Exchange" field="exchange" mark={sortMark("exchange")} onSort={changeSort} /><SortableHeader label="Token" field="instrument_token" mark={sortMark("instrument_token")} onSort={changeSort} /><SortableHeader label="Tick" field="tick_size" mark={sortMark("tick_size")} onSort={changeSort} /><SortableHeader label="Lot" field="lot_size" mark={sortMark("lot_size")} onSort={changeSort} /><SortableHeader label="Last sync" field="last_synced_at" mark={sortMark("last_synced_at")} onSort={changeSort} /></tr></thead><tbody>{sortedItems.map((instrument) => <tr key={instrument.id}><td>{instrument.id}</td><td className="symbol">{instrument.tradingsymbol}</td><td>{instrument.name ?? "—"}</td><td><span className="exchange-tag">{instrument.exchange}</span></td><td>{instrument.instrument_token}</td><td>{instrument.tick_size}</td><td>{instrument.lot_size}</td><td>{new Date(instrument.last_synced_at).toLocaleString()}</td></tr>)}{!loading && items.length === 0 && <tr><td className="empty-cell" colSpan={8}>No imported instruments found. Connect Kite and run the first sync.</td></tr>}</tbody></table></div>
    </section>
  </>;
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
