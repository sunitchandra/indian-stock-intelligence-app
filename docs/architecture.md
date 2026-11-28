# Milestone 1 architecture

- FastAPI is the application API.
- React/Vite is the browser UI.
- PostgreSQL is the system of record.
- Redis is optional infrastructure for future queues/cache.
- The API uses synchronous SQLAlchemy sessions in this milestone.
- Broker, market-data, AI and trading modules are intentionally not implemented yet.

## Health endpoints
- `GET /health`: process liveness.
- `GET /health/ready`: database readiness.
- `GET /api/v1/system`: application metadata.

## Kite Connect authentication

- `GET /api/v1/kite/login`: redirects the locally authenticated user to Zerodha.
- `GET /api/v1/kite/callback`: exchanges Kite's short-lived request token on the server.
- `GET /api/v1/kite/status`: reports configuration and non-sensitive session status.
- `GET /api/v1/kite/verify`: verifies the stored encrypted access token against Kite.

The API secret and access token never reach the React frontend. The access token is
encrypted before persistence in PostgreSQL and expires at 06:00 IST, as defined by
Kite Connect.

## Instrument master

- `POST /api/v1/instruments/sync`: explicitly downloads and imports the daily Kite
  master, restricted to NSE/BSE cash equities.
- `GET /api/v1/instruments`: lists/searches the imported equity universe.
- `GET /api/v1/instruments/{exchange}/{tradingsymbol}`: returns one instrument.

`exchange + tradingsymbol` is the unique key. Kite documents that instrument tokens
may be reused, so they are not used as identity. A later import marks absent records
inactive rather than deleting historical references.

## Historical daily candles

- `POST /api/v1/historical/daily/{instrument_id}/sync`: imports daily OHLCV in
  one-year chunks; an initial import defaults to five years and later runs are
  incremental.
- `GET /api/v1/historical/daily/{instrument_id}`: returns stored daily candles.
- `GET /api/v1/historical/ingestion-runs`: returns persisted run and validation logs.

Candles are unique by instrument, interval, and timestamp. The importer validates
timestamps, non-negative volume, and OHLC relationships before upserting records.

## Periodic quote primitives

- `POST /api/v1/quotes/refresh`: retrieves up to 500 full Kite quotes, validates
  them, persists a timestamped snapshot, and updates Redis when it is available.
- `GET /api/v1/quotes?instrument_ids=1,2`: reads the current Redis cache first,
  then falls back to the latest persisted snapshot.

Market-calendar-aware scheduling is deliberately deferred to Step 2.6; it prevents
scheduled requests outside valid NSE/BSE trading sessions.

## Data quality

- `POST /api/v1/data-quality/daily/{instrument_id}/validate`: validates stored
  daily candles and upserts persistent findings.
- `GET /api/v1/data-quality/issues`: lists open or resolved findings.

The database uniqueness constraint protects against duplicate stored candles. The
validator detects invalid values and potential weekday gaps; holiday-aware gap
classification is added with the market calendar in Step 2.6.
