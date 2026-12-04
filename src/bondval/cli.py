"""Price every bond in a folder of CSV files.

  python -m bondval.cli export sample      write sample CSV files
  python -m bondval.cli quote sample       writes sample/quotes.csv
"""
import argparse
import csv
from pathlib import Path

from .data_io import load_market, save_market
from .market import generate_market
from .model import ValuationModel


def quote_folder(folder) -> tuple:
    """Quote all bonds on the last curve day, using only earlier trades."""
    market, rejected = load_market(folder)
    day = market.days - 1
    quotes = ValuationModel(market).quote_many([b.bond_id for b in market.bonds], day)
    out = Path(folder) / "quotes.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["bond_id", "day", "price", "low", "high", "status"])
        for bond_id, q in quotes.items():
            row = [f"{q.price:.4f}", f"{q.low:.4f}", f"{q.high:.4f}", q.status] if q else ["", "", "", "REFUSED"]
            writer.writerow([bond_id, day, *row])
    return out, len(quotes), rejected


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="bondval.cli")
    parser.add_argument("command", choices=["export", "quote"])
    parser.add_argument("folder")
    args = parser.parse_args(argv)
    if args.command == "export":
        save_market(generate_market(), args.folder)
        print(f"wrote sample data to {args.folder}")
    else:
        out, count, rejected = quote_folder(args.folder)
        print(f"wrote {out}: {count} bonds, {rejected} bad trades rejected")


if __name__ == "__main__":
    main()
