r"""Apify Pay-Per-Event entrypoint for suriyayat-ephemeris-engine."""

from __future__ import annotations

import time
from typing import Any

from apify import Actor

from . import ACTOR_VERSION
from .suriyayat import compute_suriyayat_chart

PPE_EVENT_NAME = "chart-computed"


async def main() -> None:
    async with Actor:
        t0 = time.perf_counter()
        actor_input: dict[str, Any] = await Actor.get_input() or {}

        raw_timestamps = actor_input.get("timestamps")
        if raw_timestamps is None:
            raw_timestamps = ["now"]
        timestamps = [str(ts).strip() for ts in raw_timestamps if str(ts).strip()][:2000]

        latitude = max(-90.0, min(90.0, float(actor_input.get("latitude", 13.7563))))
        longitude = max(-180.0, min(180.0, float(actor_input.get("longitude", 100.5018))))
        time_standard = str(actor_input.get("timeStandard") or "bangkok_utc_642")
        if time_standard not in ("bangkok_utc_642", "clock_as_given"):
            time_standard = "bangkok_utc_642"
        adjust_lon = bool(actor_input.get("adjustLocalLongitude", True))

        if not timestamps:
            Actor.log.warning("No timestamps supplied; exiting cleanly with 0 charged events.")
            await Actor.set_value("SUMMARY", {
                "actor_version": ACTOR_VERSION,
                "requested_total": 0,
                "valid_charts": 0,
                "invalid_free": 0,
                "charged_events": 0,
                "elapsed_secs": round(time.perf_counter() - t0, 4),
            })
            return

        valid_count = 0
        charged_events = 0

        for ts_str in timestamps:
            row = compute_suriyayat_chart(
                ts_str,
                latitude=latitude,
                longitude=longitude,
                time_standard=time_standard,
                adjust_local_longitude=adjust_lon,
            )
            await Actor.push_data(row)
            if row.get("valid"):
                valid_count += 1
                try:
                    charge_res = await Actor.charge(event_name=PPE_EVENT_NAME, count=1)
                    charged_events += 1
                    if getattr(charge_res, "event_charge_limit_reached", False):
                        Actor.log.info("User Pay-Per-Event spend limit reached; stopping cleanly.")
                        break
                except Exception as exc:
                    Actor.log.warning(f"Actor.charge skipped in local mode: {exc}")

        summary = {
            "actor_version": ACTOR_VERSION,
            "time_standard": time_standard,
            "requested_total": len(timestamps),
            "valid_charts": valid_count,
            "invalid_free": len(timestamps) - valid_count,
            "charged_events": charged_events,
            "elapsed_secs": round(time.perf_counter() - t0, 4),
        }
        await Actor.set_value("SUMMARY", summary)
        Actor.log.info(
            f"suriyayat-ephemeris-engine v{ACTOR_VERSION} | valid={valid_count}/{len(timestamps)} "
            f"charged={charged_events} elapsed={summary['elapsed_secs']}s"
        )
