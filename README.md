# Suriyayat Thai Ephemeris & Planet Positions (`คัมภีร์สุริยยาตร์`)

Deterministic JSON & MCP ephemeris engine implementing **Luang Wisandarunkorn's classical Siamese Suriyayat and Manat treatises (`คัมภีร์พระสุริยยาตร์ และ พระมานัตต์`)** to single-arcminute precision.

Large language models routinely hallucinate Thai astrological charts because Suriyayat is neither Western tropical ephemeris nor Indian Lahiri sidereal—it uses Chula Sakarat (`จุลศักราช`) `หรคุณ` / `กัมมัชพล` integer cycles (`292,207` days per `800` years), specific `ฉายา` / `มนทผล` / `สิงฆผล` epicycles, independent `ราหู` and `เกตุ` cycles, and the classical Bangkok meridian (`UTC+06:42`) plus `อันโตนาทีสามัญ` ascendant rules.

## Verified 10/10 Planet Parity Against Published Thai Ephemeris

Verified against the published Suriyayat & Manat reference table for **1 December B.E. 2569 (`24:00:00` Bangkok `UTC+06:42`, `จ.ศ. 1388`, `หรคุณ 507,210`, `กำลังมานัตต์ 16,818,340`):**

| Planet | Classical Formula Output | Reference Almanac | Drift |
|---|---|---|---|
| `๑` อาทิตย์ (Sun) | `พิจิก (7) 14°49'` (`13,489'`) | `7 , 14° 49'` (`13,489'`) | `0'` |
| `๒` จันทร์ (Moon) | `สิงห์ (4) 19°10'` (`8,350'`) | `4 , 19° 10'` (`8,350'`) | `0'` |
| `๓` อังคาร (Mars) | `สิงห์ (4) 07°58'` (`7,678'`) | `4 , 07° 58'` (`7,678'`) | `0'` |
| `๔` พุธ (Mercury) | `พิจิก (7) 02°13'` (`12,733'`) | `7 , 02° 13'` (`12,733'`) | `0'` |
| `๕` พฤหัสบดี (Jupiter) | `สิงห์ (4) 04°28'` (`7,468'`) | `4 , 04° 28'` (`7,468'`) | `0'` |
| `๖` ศุกร์ (Venus) | `ตุลย์ (6) 10°08'` (`11,408'`) | `6 , 10° 08'` (`11,408'`) | `0'` |
| `๗` เสาร์ (Saturn) | `มีน (11) 07°18'` (`20,238'`) | `11 , 07° 18'` (`20,238'`) | `0'` |
| `๘` ราหู (Rahu) | `มังกร (9) 29°28'` (`17,968'`) | `9 , 29° 28'` (`17,968'`) | `0'` |
| `๙` เกตุ (Ketu) | `ตุลย์ (6) 04°31'` (`11,071'`) | `6 , 04° 31'` (`11,071'`) | `0'` |
| `๐` มฤตยู (Uranus) | `พฤษภ (1) 17°48'` (`2,868'`) | `1 , 17° 48'` (`2,868'`) | `0'` |

### Independent cross-check (why this table is believed, not just asserted)

The table above is a printed almanac, so every row was re-measured against a **second, independent
source**: `myhora.com`'s own server-computed Suriyayat positions, read straight out of the
`chart-*.aspx?sN=rasi,degree,arcmin` URLs its per-day pages embed (`/calendar/astro-suriyayas-DD-MM-<BE>.aspx`).

| Engine input (`clock_as_given`) | Chula Sakarat | Planets compared | Mismatches |
|---|---|---|---|
| `2026-04-14T00:00:00` (Songkran, CS year boundary) | 1387 | 10 | 0 |
| `2026-04-16T00:00:00` (Songkran-day) | 1387 | 10 | 0 |
| `2024-03-01T00:00:00` (leap-day edge) | 1385 | 10 | 0 |
| `2019-01-02T00:00:00` (historical) | 1380 | 10 | 0 |
| `2026-12-02T00:00:00` (1 Dec 2569 24:00, the table above) | 1388 | 10 | 0 |
| `2027-01-01T00:00:00` (31 Dec 2569 24:00) | 1388 | 10 | 0 |

Each myhora day-page states positions for the end of that day, which is the next calendar day at
`00:00` in this Actor's `clock_as_given` standard. Re-measure it any time, no key needed:
`python scripts\suriyayat_vs_myhora.py` → `TOTAL mismatches: 0`.

> **What verification caught here**: the Moon's apogee correction (`uchaphon` interpolation) is
> **subtracted**, and the first build added it. That shifted the Moon by 7°20′ at 1 Dec 2569 24:00 and
> 9°38′ at 31 Dec 2569 24:00 — a wrong rasi, nakshatra, navāṃśa and house on every row. The fix is
> anchored by `test_moon_apogee_correction_sign_regression_vs_independent_instant`, which asserts the
> 31 Dec 2569 positions and `horakhun 507240` / `มาสเกณฑ์ 17176` / `อวมาน 683` from myhora's footer.

## Measured Cloud Performance (run `YvIscj0Dv3yU8OzG9`, build `0.1.1`, 1024 MB)

| Measurement | Value |
|---|---|
| Timestamps in one run | 11 (10 valid + 1 invalid control `bad-date`) |
| Compute time | `0.8441` s total → **≈77 ms per chart** |
| Whole run (boot + compute) | `3,355` ms |
| `SUMMARY` | `valid_charts: 10`, `charged_events: 10`, `invalid_free: 1` |
| `chargedEventCounts` | `chart-computed: 10`, `apify-actor-start: 1` |
| Dataset rows | 11 (the invalid timestamp is pushed, never charged) |
| Rows / planets per row | 42 fields, 10 planets |

No network fetching happens in this Actor, so cost scales with charts, never with egress.

## Output Fields Per Timestamp

- **Calendar & Era:** `chula_sakarat` (`จ.ศ.`), `buddhist_era` (`พ.ศ.`), `horakhun`, `kammajaphon`, `masaken`, `avoman`, `tithi`, `lunar_phase_th` (`ขึ้น/แรม`), `vara_th`.
- **Lagna Ascendant (`ลัคนาอันโตนาทีสามัญ`):** `lagna_rasi_th`, `lagna_degree`, `lagna_arcmin`, `lagna_navamsa` (`นวางศ์ 1–9`), `lagna_drekkana` (`ตรียางศ์ 1–3`), `lagna_nakshatra_th` (`ฤกษ์ 1–27`), and `lagna_roek_group_th` (`หมวดฤกษ์ทั้ง 9`).
- **10 Classical Planets (`planets` array):** Exact Rasi, degree, arcminute, Navamsa, Drekkana, 27-Nakshatra index & group, house from Lagna (`ภพ 1–12`), and traditional dignity (`เกษตร`, `อุจจ์`, `มหาจักร`, `ราชาโชค`, `ประ`, `นิจ`).

## Fair Pay-Per-Event Pricing

- **Event `chart-computed` (`$0.0015` / chart):** `$1.50 per 1,000` computed charts (supports up to 2,000 timestamps in one fast run). Invalid timestamp strings cost `$0.00`.

## MCP & API Usage

```json
{
  "mcpServers": {
    "apify": {
      "url": "https://mcp.apify.com/?tools=mycelia/suriyayat-ephemeris-engine"
    }
  }
}
```


## Live visualisation

**Live demo:** <https://webstatic.github.io/suriyayat-ephemeris-engine/suriyayat.html>

[`suriyayat.html`](suriyayat.html) - one self-contained file, no build, no server: open it in a browser.
It runs the **same treatise arithmetic** as `src/suriyayat.py`, ported to JavaScript, and draws the
10 planets, the 12 rasi, the 27 nakshatras, the whole-sign houses and the anto-nata lagna in three.js,
animating the clock forward so the planets actually move.

It also proves its own port: a **parity self-test** recomputes three golden charts (the published
reference instant, the Moon apogee sign-fix anchor, and Songkran-day) and compares every planet position,
nakshatra, navamsa, drekkana, house and calendar constant against the values this Actor's Python engine
emits. On load it prints `PASS - 30 planet positions (30 exact)`; the same comparison runs offline in Node
against the identical table.
