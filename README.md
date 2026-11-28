# Indian Stock Intelligence

Milestone 1 starter: FastAPI + PostgreSQL + React/Vite.

## Prerequisites
- Python 3.12+
- Node.js LTS (20+ recommended)
- PostgreSQL running locally
- VS Code
- Optional: Docker Desktop (Redis only)

## 1. PostgreSQL
Create a database and user using pgAdmin or `psql`:

```sql
CREATE USER stock_app WITH PASSWORD 'change_this_password';
CREATE DATABASE stock_intelligence OWNER stock_app;
```

If the user already exists, use `ALTER USER stock_app WITH PASSWORD 'change_this_password';`.

## 2. Backend (PowerShell)
Open PowerShell in the project root:

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` and set your PostgreSQL connection string.

Example:
`DATABASE_URL=postgresql+psycopg://stock_app:change_this_password@localhost:5432/stock_intelligence`

Run migrations:

```powershell
alembic upgrade head
```

Start the API:

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Verify:
- http://127.0.0.1:8000/health
- http://127.0.0.1:8000/health/ready
- http://127.0.0.1:8000/docs

`/health` checks that the API process is alive. `/health/ready` also checks PostgreSQL.

If PowerShell blocks activation for this terminal only:
`Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`

## 3. Frontend (new PowerShell terminal)
From the project root:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open http://127.0.0.1:5173

## 4. Optional Redis
From the project root:

```powershell
docker compose -f infrastructure/docker-compose.yml up -d
```

Redis is optional in Milestone 1. The API does not depend on it yet.

## 5. VS Code
Open the project root:

```powershell
code .
```

Recommended extensions:
- Python (Microsoft)
- Pylance (Microsoft)
- ESLint
- Prettier
- PostgreSQL (optional)

Select interpreter:
`backend\.venv\Scripts\python.exe`

## 6. Useful commands

Backend tests:
```powershell
cd backend
pytest
```

Create a new migration after changing SQLAlchemy models:
```powershell
alembic revision --autogenerate -m "describe change"
alembic upgrade head
```

Frontend production build:
```powershell
cd frontend
npm run build
```

## 7. Kite Connect authentication (Milestone 2)

1. In the Kite developer console, register this local redirect URL:
   `http://127.0.0.1:8000/api/v1/kite/callback`
2. Add the following values to `backend/.env` (never commit this file):

```dotenv
KITE_API_KEY=your_api_key
KITE_API_SECRET=your_api_secret
KITE_REDIRECT_URL=http://127.0.0.1:8000/api/v1/kite/callback
KITE_TOKEN_ENCRYPTION_KEY=your_fernet_key
```

Generate the Fernet key once, then keep it private and stable (changing it makes
previously stored tokens unreadable):

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

3. Apply migrations: `alembic upgrade head`.
4. Start the backend and open `http://127.0.0.1:8000/api/v1/kite/login` in a browser.
5. Complete the Zerodha login. The callback verifies the profile and stores only an
   encrypted access token in PostgreSQL. Check `GET /api/v1/kite/status` afterwards.

Kite access tokens expire at 06:00 IST; repeat the browser login on each trading
day before using authenticated data operations.

## 8. Instrument master sync (Milestone 2)

After completing Kite authentication, run `alembic upgrade head`, then issue a
`POST` request to `http://127.0.0.1:8000/api/v1/instruments/sync`. This downloads
Kite's current instrument master and imports only NSE/BSE cash-equity records.
The operation is idempotent: it updates existing records by the stable
`exchange + tradingsymbol` key and marks records absent from a later dump inactive.

Browse the imported universe at `GET /api/v1/instruments`, or search with, for
example, `GET /api/v1/instruments?exchange=NSE&query=INFY`.

## 9. Historical daily OHLCV (Milestone 2)

Apply the latest migrations, then import a selected instrument's last five years
of daily candles (the default initial backfill):

```powershell
alembic upgrade head
Invoke-RestMethod -Method Post http://127.0.0.1:8000/api/v1/historical/daily/1/sync
```

Replace `1` with an instrument ID from the Market Data page or instrument API. On
later runs the endpoint starts one day after the latest stored candle. Use
`from_date` and `to_date` query parameters for a specific repair/backfill range.
Every run is retained at `GET /api/v1/historical/ingestion-runs`; invalid candles
are rejected and counted rather than stored.

## 10. Quote refresh and cache (Milestone 2)

Apply the latest migration and install the updated dependencies. Redis is optional:
when it is unavailable, quotes still persist in PostgreSQL but are not cached.

```powershell
pip install -r requirements.txt
alembic upgrade head
```

Refresh up to 500 active instruments in one request, using their internal IDs:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/quotes/refresh" -ContentType "application/json" -Body '{"instrument_ids":[1,2]}'
```

Read the latest cache-or-database snapshots with:

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/quotes?instrument_ids=1,2"
```

## 11. Data quality checks (Milestone 2)

Run validation after a historical import:

```powershell
alembic upgrade head
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/v1/data-quality/daily/1/validate"
```

The validator persists open findings for missing weekday candles, unexpected daily
timestamps, invalid OHLC relationships, and invalid numeric values. List findings
with `GET /api/v1/data-quality/issues?instrument_id=1`. Weekday gaps are warnings
until the exchange holiday calendar is added in Step 2.6.

## Market calendar and scheduler

Install dependencies and run `alembic upgrade head`. The scheduler is disabled by
default. Add holidays via `POST /api/v1/market-calendar/holidays` with JSON fields
`exchange` (NSE, BSE, or BOTH), `holiday_date` (YYYY-MM-DD), and `name`. Check the
official lists for both exchanges, then set `MARKET_CALENDAR_VERIFIED_YEARS=[2026]`
in `backend/.env`. The calendar otherwise stays closed. Special sessions are not
automatically supported; review exchange notices before enabling the scheduler.

Set `MARKET_SCHEDULER_ENABLED=true` and `QUOTE_REFRESH_INSTRUMENT_IDS=[1,2]` only
after checking the calendar and Kite data entitlement. Restart one backend process;
each process starts its own scheduler. Check `/api/v1/market-calendar/status` and
backend logs. The default session is 09:15–15:30 IST and refresh interval 15 minutes.

## Equity screening (Milestone 3)

Open **Stock Screener** in the dashboard. A screen uses classified ordinary
equities with at least 21 stored daily candles; it ignores today's potentially
incomplete candle. Price, estimated turnover, average volume, and unusual-volume
thresholds are user-controlled research filters, not recommendations. Each run
stores its settings and all matching results; the page can reopen saved runs.

NSE classifications can be refreshed with `python -m scripts.classify_nse` and
reviewed NSE equity/ETF CSV snapshots. `python -m scripts.classify_bse` downloads
and reconciles the public BSE security master. These conservative classifications
are snapshots and need periodic review, especially after symbol or listing changes.
Unknown and unmatched instruments are excluded. Historical data, classification,
and exchange-calendar coverage are not yet complete.

Optional automated screening runs at 18:00 IST when `DAILY_SCREEN_ENABLED=true`.
It requires verified calendars for both exchanges and runs only after normal market
close. Keep this disabled until the market-calendar special-session handling and
daily data ingestion have been verified. Run a single backend process when enabling
in-process scheduling. The scheduled defaults are exploratory, not trading rules.

## Quarterly fundamentals

The history modal displays source-attributed quarterly revenue, net profit, EPS,
and year-over-year revenue/profit changes. Data is not yet imported automatically.
Records can be added via `POST /api/v1/fundamentals/quarterly/{instrument_id}`
in the API documentation, with a publication date, filing URL, and statement basis.
Enter individual-quarter figures in INR crore (EPS in INR per share), not annual
or cumulative year-to-date figures. Consolidated and standalone are kept separate.
YoY growth is calculated only where the same prior-year quarter is available and
its value is positive; missing or non-positive baselines show as unavailable.

## Annual valuation and financial health

`POST /api/v1/fundamentals/annual/{instrument_id}` accepts source-attributed annual
inputs and rejects a duplicate period/basis. `GET` on the same URL returns the
most recently published statement and the latest eligible completed daily close.
Price / annual basic EPS uses that annual EPS (not a trailing-twelve-month EPS).
ROE uses owners' profit and average opening/closing owners' equity; ROCE uses
annual EBIT and supplied period-end capital employed. Debt/equity uses supplied
total debt and owners' equity. Operating cash less capex follows the source's
specified capex convention and is not necessarily comparable to other free-cash-flow
definitions. Missing inputs and non-positive denominators remain unavailable.
Data sources, statement periods and prices must be reviewed before use.

## Notes
- Never commit `.env`, API keys, Zerodha tokens, or passwords.
- This milestone contains no broker integration and makes no trading recommendations.
- Keep PostgreSQL credentials local and use a dedicated least-privilege application user.
