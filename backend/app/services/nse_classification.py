"""Reconcile supplied NSE equity and ETF snapshots against Kite symbols."""
import csv
from datetime import datetime
from io import StringIO

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.instrument import Instrument
from app.services.kite import IST


def rows(text: str, required: set[str]) -> list[dict[str, str]]:
    reader = csv.DictReader(StringIO(text.lstrip("\ufeff")), skipinitialspace=True)
    if not reader.fieldnames or not required.issubset({name.strip() for name in reader.fieldnames}):
        raise ValueError("Unexpected NSE CSV columns")
    reader.fieldnames = [name.strip() for name in reader.fieldnames]
    result = [{key: (value or "").strip() for key, value in row.items() if key} for row in reader]
    if not result:
        raise ValueError("NSE CSV is empty")
    return result


def classify_nse(db: Session, equity_text: str, etf_text: str, source: str) -> dict:
    equities = rows(equity_text, {"SYMBOL", "SERIES", "ISIN NUMBER"})
    etfs = rows(etf_text, {"Symbol", "ISINNumber"})
    etf_symbols = {r["Symbol"].upper() for r in etfs if r["Symbol"]}
    etf_isins = {r["ISINNumber"].upper() for r in etfs if r["ISINNumber"]}
    instruments = {i.tradingsymbol: i for i in db.scalars(select(Instrument).where(Instrument.exchange == "NSE", Instrument.is_active.is_(True)))}
    matched = []
    unmatched = []
    excluded = []
    now = datetime.now(IST)
    for row in equities:
        symbol, series, isin = row["SYMBOL"].upper(), row["SERIES"].upper(), row["ISIN NUMBER"].upper()
        if not symbol or series not in {"EQ", "BE", "BZ"} or not isin.startswith("INE") or symbol in etf_symbols or isin in etf_isins:
            excluded.append(symbol)
            continue
        # Kite usually suffixes trade-for-trade symbols with their series. Only
        # use an unsuffixed fallback if the suffixed form is absent.
        candidate = symbol if series == "EQ" else (symbol + "-" + series if symbol + "-" + series in instruments else symbol)
        instrument = instruments.get(candidate)
        if instrument is None:
            unmatched.append(f"{symbol}:{series}")
            continue
        instrument.security_class = "ordinary_equity"
        instrument.classification_source = source
        instrument.classified_at = now
        matched.append(candidate)
    db.commit()
    return {"equity_rows": len(equities), "etf_rows": len(etfs), "matched": len(matched),
            "unmatched": unmatched, "excluded": excluded}
