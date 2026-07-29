import argparse

from stock.signals.signal_engine import SignalEngine


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--trade-date")
    parser.add_argument("--mock", action="store_true")
    args = parser.parse_args()
    df = SignalEngine(mock=args.mock, dry_run=args.mock).scan(args.trade_date)
    print(f"signal rows={len(df)}")


if __name__ == "__main__":
    main()
