Here’s the current reference for the app. These addresses work when the relevant local frontend and backend servers are running.

The easiest way to explore and run all API functions is [API documentation](http://127.0.0.1:8000/docs). It lists parameters and lets you run both `GET` and `POST` requests using **Try it out**.

For the PowerShell examples below, replace instrument ID `1` with the internal **ID** shown on the Market Data page. It is different from the Kite instrument token.

## App and system

| Function | Method | URL |
|---|---|---|
| Open the dashboard and Market Data page | Browser | [http://127.0.0.1:5173](http://127.0.0.1:5173) |
| API home | GET | [http://127.0.0.1:8000/](http://127.0.0.1:8000/) |
| Interactive API documentation | GET | [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs) |
| Check that the backend is running | GET | [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health) |
| Check backend and PostgreSQL readiness | GET | [http://127.0.0.1:8000/health/ready](http://127.0.0.1:8000/health/ready) |
| View application and milestone information | GET | [http://127.0.0.1:8000/api/v1/system](http://127.0.0.1:8000/api/v1/system) |

## Kite connection

| Function | Method | URL |
|---|---|---|
| Start the manual Kite login | GET | [Kite login](http://127.0.0.1:8000/api/v1/kite/login) |
| View stored session status | GET | [Kite status](http://127.0.0.1:8000/api/v1/kite/status) |
| Verify the session against Kite | GET | [Verify connection](http://127.0.0.1:8000/api/v1/kite/verify) |
| Complete the login callback | GET | `http://127.0.0.1:8000/api/v1/kite/callback` |

The callback is invoked automatically by Zerodha after login. **Status** checks the stored session and expiry; **verify** makes a live request to Kite.

## Instrument master

| Function | Method | URL |
|---|---|---|
| List active NSE and BSE instruments | GET | [Instrument list](http://127.0.0.1:8000/api/v1/instruments) |
| Search NSE for INFY | GET | [Search example](http://127.0.0.1:8000/api/v1/instruments?exchange=NSE&query=INFY) |
| Get a specific instrument | GET | [NSE:INFY example](http://127.0.0.1:8000/api/v1/instruments/NSE/INFY) |
| Import or refresh the instrument master | POST | `http://127.0.0.1:8000/api/v1/instruments/sync` |

Run the sync in PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/instruments/sync"
```

The list supports `exchange=NSE` or `exchange=BSE`; omit `exchange` for both. It also supports `query`, `active_only`, `limit` and `offset`.

## Historical daily candles

| Function | Method | URL |
|---|---|---|
| Import or incrementally update candles | POST | `http://127.0.0.1:8000/api/v1/historical/daily/1/sync` |
| View stored candles | GET | [Candles for instrument 1](http://127.0.0.1:8000/api/v1/historical/daily/1) |
| View import runs and errors | GET | [Ingestion runs for instrument 1](http://127.0.0.1:8000/api/v1/historical/ingestion-runs?instrument_id=1) |

Import using PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/historical/daily/1/sync"
```

For a specific date range:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/historical/daily/1/sync?from_date=2026-01-01&to_date=2026-06-30"
```

The first import defaults to roughly five years; subsequent imports begin after the latest stored candle. Live import still needs verification after the Kite 403 is resolved.

## Quotes

| Function | Method | URL |
|---|---|---|
| Refresh quotes for selected instruments | POST | `http://127.0.0.1:8000/api/v1/quotes/refresh` |
| Read latest stored quotes | GET | [Quotes for IDs 1 and 2](http://127.0.0.1:8000/api/v1/quotes?instrument_ids=1,2) |

Refresh example:

```powershell
Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/api/v1/quotes/refresh" `
  -ContentType "application/json" `
  -Body '{"instrument_ids":[1,2]}'
```

Quote refresh requires an active Kite session and market-data entitlement. The read endpoint uses Redis when available, otherwise PostgreSQL.

## Data quality

| Function | Method | URL |
|---|---|---|
| Validate an instrument’s stored daily candles | POST | `http://127.0.0.1:8000/api/v1/data-quality/daily/1/validate` |
| View open findings | GET | [Open issues for instrument 1](http://127.0.0.1:8000/api/v1/data-quality/issues?instrument_id=1) |
| View resolved findings | GET | [Resolved issues](http://127.0.0.1:8000/api/v1/data-quality/issues?status=resolved) |

Run validation:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/data-quality/daily/1/validate"
```

Missing weekday candles are currently **warnings**: the gap check does not yet account for exchange holidays.

## Market calendar

| Function | Method | URL |
|---|---|---|
| Check NSE session status | GET | [NSE market status](http://127.0.0.1:8000/api/v1/market-calendar/status?exchange=NSE) |
| Check BSE session status | GET | [BSE market status](http://127.0.0.1:8000/api/v1/market-calendar/status?exchange=BSE) |
| List stored holidays for a year | GET | [2026 holidays](http://127.0.0.1:8000/api/v1/market-calendar/holidays?year=2026) |
| Add or update a holiday | POST | `http://127.0.0.1:8000/api/v1/market-calendar/holidays` |

The calendar stays closed for scheduling until its holiday year is explicitly marked verified. The scheduler is disabled by default, and special trading sessions are not yet handled automatically.




| Table | Purpose |
|---|---|
| `instruments` | Kite’s imported instrument master: exchange, symbol, instrument token, and related details. |
| `candles` | Historical OHLCV candles, linked to an instrument. The 19 test candles are here. |
| `ingestion_runs` | Historical import attempts, including status, counts, and errors. Some earlier interrupted attempts may still show `running`. |
| `broker_sessions` | Encrypted Kite access token and session metadata. |
| `quote_snapshots` | Timestamped periodic quote snapshots. |
| `data_quality_issues` | Findings such as invalid candles and potential missing dates. |
| `market_holidays` | Manually entered exchange holidays used by the calendar. |
| `stocks` | The original Milestone 1 starter table; the current instrument import uses `instruments` instead. |
| `alembic_version` | Tracks which database migrations have been applied. |