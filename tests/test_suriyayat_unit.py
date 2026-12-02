r"""Offline mathematical parity, schema, and billing tests for suriyayat-ephemeris-engine."""

from __future__ import annotations

import json
import pathlib
import sys
import unittest

from src import ACTOR_VERSION
from src.suriyayat import compute_suriyayat_chart, thaloengsok_constants

ACTOR_ROOT = pathlib.Path(__file__).resolve().parent.parent


def _validate_row_against_schema(row: dict, fields_schema: dict) -> None:
    for req in fields_schema["required"]:
        assert req in row, f"Missing required field: {req}"
    props = fields_schema["properties"]
    for k, v in row.items():
        assert k in props, f"Undeclared field in row: {k}"
        allowed = props[k]["type"]
        allowed_types = allowed if isinstance(allowed, list) else [allowed]
        if v is None:
            assert "null" in allowed_types, f"{k} is None but null not allowed"
        elif isinstance(v, bool):
            assert "boolean" in allowed_types, f"{k} bool mismatch"
        elif isinstance(v, int):
            assert "integer" in allowed_types or "number" in allowed_types, f"{k} int mismatch"
        elif isinstance(v, float):
            assert "number" in allowed_types, f"{k} float mismatch"
        elif isinstance(v, str):
            assert "string" in allowed_types, f"{k} str mismatch"
        elif isinstance(v, list):
            assert "array" in allowed_types, f"{k} list mismatch"


class TestSuriyayatEphemeris(unittest.TestCase):
    def test_offline_suite_never_imports_apify_sdk(self) -> None:
        self.assertNotIn("apify", sys.modules)

    def test_manifest_caps_and_version_sync(self) -> None:
        actor_json = json.loads((ACTOR_ROOT / ".actor" / "actor.json").read_text(encoding="utf-8"))
        self.assertEqual(ACTOR_VERSION, "0.1")
        self.assertEqual(actor_json["version"], ACTOR_VERSION)
        self.assertLessEqual(len(actor_json["title"]), 63)
        self.assertLessEqual(len(actor_json["description"]), 300)
        self.assertEqual(actor_json["defaultMemoryMbytes"], 1024)
        self.assertEqual(actor_json["maxMemoryMbytes"], 4096)

    def test_push_before_charge_and_invalid_free_guard(self) -> None:
        main_src = (ACTOR_ROOT / "src" / "main.py").read_text(encoding="utf-8")
        push_idx = main_src.index("await Actor.push_data(row)")
        valid_idx = main_src.index('if row.get("valid"):')
        charge_idx = main_src.index("await Actor.charge(")
        self.assertLess(push_idx, valid_idx)
        self.assertLess(valid_idx, charge_idx)
        self.assertIn('PPE_EVENT_NAME = "chart-computed"', main_src)

    def test_thaloengsok_cs_1388_exact_constants(self) -> None:
        ts = thaloengsok_constants(1388)
        self.assertEqual(ts["horakhun_ts"], 506980)
        self.assertEqual(ts["kammajaphon_ts"], 311)
        self.assertEqual(ts["avoman_ts"], 602)
        self.assertEqual(ts["masaken_ts"], 17167)
        self.assertEqual(ts["tithi_ts"], 29)
        self.assertEqual(ts["uchaphon_ts"], 2167)

    def test_all_10_planets_zero_arcminute_parity_dec_2569_reference(self) -> None:
        # Reference: 1 Dec B.E. 2569 24:00:00 Bangkok UTC+06:42 (= 2026-12-02T00:00:00+06:42)
        row = compute_suriyayat_chart(
            "2026-12-02T00:00:00",
            time_standard="clock_as_given",
        )
        self.assertTrue(row["valid"])
        self.assertEqual(row["chula_sakarat"], 1388)
        self.assertEqual(row["horakhun"], 507210)
        self.assertEqual(row["suratin"], 230)
        self.assertEqual(row["kammajaphon"], 183511)
        self.assertEqual(row["masaken"], 17175)
        self.assertEqual(row["avoman"], 353)
        self.assertEqual(row["tithi"], 22)
        self.assertEqual(row["manat_power"], 16818340)

        by_key = {p["key"]: p for p in row["planets"]}
        expected_arcmin = {
            "sun": (7, 14, 49, 13489),
            "moon": (4, 19, 10, 8350),
            "mars": (4, 7, 58, 7678),
            "mercury": (7, 2, 13, 12733),
            "jupiter": (4, 4, 28, 7468),
            "venus": (6, 10, 8, 11408),
            "saturn": (11, 7, 18, 20238),
            "rahu": (9, 29, 28, 17968),
            "ketu": (6, 4, 31, 11071),
            "uranus": (1, 17, 48, 2868),
        }
        for key, (rasi, deg, arcmin, total) in expected_arcmin.items():
            p = by_key[key]
            self.assertEqual(
                (p["rasi_index"], p["degree"], p["arcmin"], p["total_arcmin"]),
                (rasi, deg, arcmin, total),
                msg=f"Mismatch on {key}: got {p}",
            )

    def test_moon_apogee_correction_sign_regression_vs_independent_instant(self) -> None:
        """Regression: the Moon's apogee correction is SUBTRACTED, not added.

        Caught live: the engine added it, which shifted the Moon 7 deg 20' (1 Dec 2569 24:00) and
        9 deg 38' (31 Dec 2569 24:00) - wrong rasi, nakshatra, navamsa and house on every row.

        Reference is a DIFFERENT instant from the other parity test, taken from myhora.com's own
        server-computed positions (embedded in its `chart-month.aspx?sN=` URL for
        "ราศีจักร วันที่ 31 ธันวาคม พ.ศ.2569"), so this anchor does not depend on the in-repo table.
        Reproduce offline with: `python scripts\\suriyayat_vs_myhora.py`
        """
        row = compute_suriyayat_chart("2027-01-01T00:00:00", time_standard="clock_as_given")
        self.assertTrue(row["valid"])
        self.assertEqual(row["horakhun"], 507240)  # myhora footer: หรคุณ 507240 for 31 Dec 2569
        self.assertEqual(row["masaken"], 17176)    # myhora: มาสเกณฑ์ 17176
        self.assertEqual(row["avoman"], 683)       # myhora: อวมาน 683

        by_key = {p["key"]: p for p in row["planets"]}
        myhora_31_dec_2569 = {
            "sun": (8, 15, 26), "moon": (5, 25, 35), "mars": (4, 17, 40),
            "mercury": (8, 24, 26), "jupiter": (4, 4, 18), "venus": (6, 28, 45),
            "saturn": (11, 7, 55), "rahu": (9, 27, 53), "ketu": (5, 18, 37),
            "uranus": (1, 17, 18),
        }
        for key, (rasi, deg, arcmin) in myhora_31_dec_2569.items():
            p = by_key[key]
            self.assertEqual(
                (p["rasi_index"], p["degree"], p["arcmin"]), (rasi, deg, arcmin),
                msg=f"{key} disagrees with myhora at 31 Dec 2569 24:00: got {p['formatted']}",
            )

    def test_civil_bangkok_tz_converts_to_utc_642_cleanly(self) -> None:
        # 2026-12-02T00:18:00+07:00 == 2026-12-02T00:00:00+06:42
        row_std = compute_suriyayat_chart("2026-12-02T00:18:00+07:00", time_standard="bangkok_utc_642")
        self.assertEqual(row_std["kammajaphon"], 183511)
        self.assertEqual(row_std["planets"][0]["total_arcmin"], 13489)

    def test_sunrise_lagna_matches_sun_longitude(self) -> None:
        row = compute_suriyayat_chart(
            "2026-12-02T06:00:00",
            longitude=100.5,
            time_standard="clock_as_given",
        )
        sun_arc = row["planets"][0]["total_arcmin"]
        self.assertEqual(row["lagna_total_arcmin"], sun_arc)

    def test_pre_songkran_uses_previous_chula_sakarat(self) -> None:
        row_jan = compute_suriyayat_chart("2026-01-15T12:00:00+07:00")
        self.assertEqual(row_jan["chula_sakarat"], 1387)

    def test_now_and_invalid_timestamp_schema_compliance(self) -> None:
        ds_schema = json.loads((ACTOR_ROOT / ".actor" / "dataset_schema.json").read_text(encoding="utf-8"))["fields"]
        valid_row = compute_suriyayat_chart("now")
        invalid_row = compute_suriyayat_chart("not-a-timestamp")
        self.assertTrue(valid_row["valid"])
        self.assertFalse(invalid_row["valid"])
        self.assertIsNotNone(invalid_row["error"])
        _validate_row_against_schema(valid_row, ds_schema)
        _validate_row_against_schema(invalid_row, ds_schema)


if __name__ == "__main__":
    unittest.main()
