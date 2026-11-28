import argparse
from pathlib import Path
from app.db.session import SessionLocal
from app.services.nse_classification import classify_nse


def main():
    parser = argparse.ArgumentParser(description="Classify NSE ordinary shares from supplied equity and ETF CSV snapshots.")
    parser.add_argument("equity_csv", type=Path)
    parser.add_argument("etf_csv", type=Path)
    parser.add_argument("--source", required=True)
    args = parser.parse_args()
    with SessionLocal() as db:
        print(classify_nse(db, args.equity_csv.read_text(encoding="utf-8-sig"), args.etf_csv.read_text(encoding="utf-8-sig"), args.source))


if __name__ == "__main__":
    main()
