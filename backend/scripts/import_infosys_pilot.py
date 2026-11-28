"""Load a reviewed, source-attributed Infosys sample without overwriting records."""
import json
from pathlib import Path
from sqlalchemy import select
from app.api.v1.fundamentals import QuarterlyStatementInput
from app.db.session import SessionLocal
from app.models.financial_statement import FinancialStatement
from app.models.instrument import Instrument


def import_sample(db, sample: dict) -> dict:
    instrument = db.scalar(select(Instrument).where(Instrument.exchange == sample["exchange"], Instrument.tradingsymbol == sample["tradingsymbol"]))
    if instrument is None:
        raise ValueError("NSE:INFY is missing from the instrument master")
    created, unchanged = 0, 0
    for row in sample["records"]:
        validated = QuarterlyStatementInput(**row)
        existing = db.scalar(select(FinancialStatement).where(
            FinancialStatement.instrument_id == instrument.id,
            FinancialStatement.period_end == validated.period_end,
            FinancialStatement.statement_basis == validated.statement_basis))
        values = validated.model_dump()
        values["source_url"] = str(validated.source_url)
        if existing:
            fields = ("published_date", "revenue_crore", "net_profit_crore", "eps_rupees", "source_name", "source_url")
            if any(getattr(existing, field) != values[field] for field in fields):
                raise ValueError(f"Existing record differs for {validated.period_end}; no changes were committed")
            unchanged += 1
            continue
        db.add(FinancialStatement(instrument_id=instrument.id, **values))
        created += 1
    db.commit()
    return {"instrument_id": instrument.id, "created": created, "unchanged": unchanged}


def main():
    path = Path(__file__).resolve().parents[1] / "data" / "fundamentals" / "infosys_quarterly_pilot.json"
    sample = json.loads(path.read_text(encoding="utf-8"))
    with SessionLocal() as db:
        print(import_sample(db, sample))


if __name__ == "__main__":
    main()
