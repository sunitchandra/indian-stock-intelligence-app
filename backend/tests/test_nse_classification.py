from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.instrument import Instrument
from app.services.kite import IST
from app.services.nse_classification import classify_nse


def test_classification_excludes_etfs_and_non_equity_and_matches_series():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for token, symbol in enumerate(["STOCK", "SUSP-BE", "FUND", "OTHER"], 1):
            db.add(Instrument(instrument_token=token, exchange="NSE", tradingsymbol=symbol, segment="NSE", instrument_type="EQ", tick_size=0.05, lot_size=1, last_synced_at=datetime.now(IST)))
        db.commit()
        equity = "SYMBOL,SERIES,ISIN NUMBER\nSTOCK,EQ,INE111111111\nSUSP,BE,INE222222222\nFUND,EQ,INF333333333\nOTHER,EQ,INE444444444\n"
        etf = "Symbol,ISINNumber\nFUND,INF333333333\nOTHER,INE444444444\n"
        result = classify_nse(db, equity, etf, "NSE test")
        assert result["matched"] == 2
        classes = {i.tradingsymbol: i.security_class for i in db.query(Instrument).all()}
        assert classes == {"STOCK": "ordinary_equity", "SUSP-BE": "ordinary_equity", "FUND": "unknown", "OTHER": "unknown"}
