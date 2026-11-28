"""Conservative reconciliation against a BSE equity security-master CSV."""
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.nse_classification import rows


def classify_bse(db: Session, csv_text: str, source: str) -> dict:
    master = rows(csv_text, {"FinInstrmId", "TckrSymb", "SctyTpFlg", "ISIN", "Sts", "FinInstrmTp"})
    instruments = {i.exchange_token: i for i in db.scalars(select(Instrument).where(Instrument.exchange == "BSE", Instrument.is_active.is_(True))) if i.exchange_token}
    matched, skipped = 0, 0
    now = datetime.now(IST)
    for row in master:
        isin = row["ISIN"].upper()
        code = row["FinInstrmId"]
        instrument = instruments.get(code)
        if (row["SctyTpFlg"].upper() != "EQ" or row["FinInstrmTp"].upper() != "E"
            or row["Sts"].upper() != "A" or len(isin) != 12 or not isin.startswith("INE")
            or isin[7:9] != "01" or instrument is None
            or instrument.tradingsymbol.upper() != row["TckrSymb"].upper()):
            skipped += 1
            continue
        instrument.security_class = "ordinary_equity"
        instrument.classification_source = source
        instrument.classified_at = now
        matched += 1
    db.commit()
    return {"master_rows": len(master), "matched": matched, "not_matched_or_excluded": skipped}
