"""CLI entry point: python -m qynt.data"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime

from qynt.data.db import close_pool, get_pool
from qynt.data.pipeline import run_full_pipeline, run_incremental


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Qynt data pipeline — ingest A-share market data from AKShare into TimescaleDB"
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Full backfill of all historical data",
    )
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Target date for incremental ingestion (YYYY-MM-DD)",
    )
    parser.add_argument(
        "--symbols",
        type=str,
        default=None,
        help="Comma-separated list of symbols to process (for debugging)",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable debug logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    symbols = args.symbols.split(",") if args.symbols else None

    pool = get_pool()
    try:
        if args.full:
            run_full_pipeline(pool, symbols=symbols)
        elif args.date:
            target = datetime.strptime(args.date, "%Y-%m-%d").date()
            run_incremental(pool, target, symbols=symbols)
        else:
            # Default: incremental for last trading day
            from qynt.data.pipeline import run_incremental_auto

            run_incremental_auto(pool, symbols=symbols)
    except KeyboardInterrupt:
        print("\nInterrupted by user")
        sys.exit(1)
    finally:
        close_pool()


if __name__ == "__main__":
    main()
