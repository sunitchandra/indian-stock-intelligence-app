from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.instrument import Instrument
from app.services.bse_classification import classify_bse
from app.services.kite import IST


def test_bse_classification_requires_matching_scrip_symbol_and_equity_type():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        for code, symbol in [("500002", "ABB"), ("500003", "FUND"), ("500004", "DIFFERENT")]:
            db.add(Instrument(instrument_token=int(code), exchange_token=code, exchange="BSE", tradingsymbol=symbol, segment="BSE", instrument_type="EQ", tick_size=0.05, lot_size=1, last_synced_at=datetime.now(IST)))
        db.commit()
        data = "FinInstrmId,TckrSymb,SctyTpFlg,ISIN,Sts,FinInstrmTp\n500002,ABB,EQ,INE117A01022,A,E\n500003,FUND,MF,INF117A01022,A,E\n500004,WRONG,EQ,INE117A01022,A,E\n"
        assert classify_bse(db, data, "BSE test")["matched"] == 1
        classes = {i.tradingsymbol: i.security_class for i in db.query(Instrument)}
        assert classes == {"ABB": "ordinary_equity", "FUND": "unknown", "DIFFERENT": "unknown"}
