from datetime import datetime

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.instrument import Instrument
from app.services.instruments import sync_equity_instruments
from app.services.kite import IST

INITIAL_CSV = """instrument_token,exchange_token,tradingsymbol,name,last_price,expiry,strike,tick_size,lot_size,instrument_type,segment,exchange
408065,1594,INFY,INFOSYS,0,,,0.05,1,EQ,NSE,NSE
779521,3045,SBIN,STATE BANK OF INDIA,0,,,0.05,1,EQ,NSE,NSE
5720322,22345,NIFTY15DECFUT,,78.0,2015-12-31,,0.05,75,FUT,NFO-FUT,NFO
999,100,BAD,Bad data,0,,,not-a-number,1,EQ,NSE,NSE
"""

UPDATED_CSV = """instrument_token,exchange_token,tradingsymbol,name,last_price,expiry,strike,tick_size,lot_size,instrument_type,segment,exchange
408065,1594,INFY,INFOSYS LIMITED,0,,,0.10,1,EQ,NSE,NSE
"""


def test_equity_instrument_sync_is_idempotent_and_deactivates_missing_records():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    now = datetime(2026, 11, 28, 9, 0, tzinfo=IST)
    try:
        initial = sync_equity_instruments(session, INITIAL_CSV, now=now)
        assert (initial.created, initial.updated, initial.deactivated, initial.skipped) == (2, 0, 0, 1)

        updated = sync_equity_instruments(session, UPDATED_CSV, now=now)
        assert (updated.created, updated.updated, updated.deactivated, updated.skipped) == (0, 1, 1, 0)

        instruments = {item.tradingsymbol: item for item in session.scalars(select(Instrument))}
        assert instruments["INFY"].name == "INFOSYS LIMITED"
        assert str(instruments["INFY"].tick_size) == "0.1000"
        assert instruments["SBIN"].is_active is False
    finally:
        session.close()
        Base.metadata.drop_all(engine)
