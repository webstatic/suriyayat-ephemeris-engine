r"""Local CLI runner for suriyayat-ephemeris-engine."""

from __future__ import annotations

import argparse
import json
import sys

from .suriyayat import compute_suriyayat_chart


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Compute Siamese Suriyayat 10-planet ephemeris & Lagna.")
    parser.add_argument("timestamps", nargs="*", default=["now"], help="ISO-8601 timestamps or 'now'")
    parser.add_argument("--lat", type=float, default=13.7563)
    parser.add_argument("--lon", type=float, default=100.5018)
    parser.add_argument("--time-standard", default="bangkok_utc_642", choices=["bangkok_utc_642", "clock_as_given"])
    parser.add_argument("--no-lon-adjust", action="store_true")
    args = parser.parse_args()
    rows = [
        compute_suriyayat_chart(
            ts,
            latitude=args.lat,
            longitude=args.lon,
            time_standard=args.time_standard,
            adjust_local_longitude=not args.no_lon_adjust,
        )
        for ts in args.timestamps
    ]
    print(json.dumps(rows, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
