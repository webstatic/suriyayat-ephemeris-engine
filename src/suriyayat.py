r"""Deterministic Siamese Suriyayat (คัมภีร์สุริยยาตร์ & มานัตต์) 10-planet ephemeris engine."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

CIRCLE_ARCMIN = 21600
HALF_CIRCLE = 10800
QUADRANT = 5400
RASI_ARCMIN = 1800

BANGKOK_642_TZ = timezone(timedelta(hours=6, minutes=42))
THAILAND_STD_TZ = timezone(timedelta(hours=7))

SUN_CHAYA: tuple[int, ...] = (35, 67, 94, 116, 129, 134)
MOON_CHAYA: tuple[int, ...] = (77, 148, 209, 256, 286, 296)

ANTONATHI_MINUTES: tuple[int, ...] = (120, 96, 72, 120, 144, 168, 168, 144, 120, 72, 96, 120)

RASI_NAMES: tuple[tuple[str, str], ...] = (
    ("เมษ", "Aries"),
    ("พฤษภ", "Taurus"),
    ("เมถุน", "Gemini"),
    ("กรกฎ", "Cancer"),
    ("สิงห์", "Leo"),
    ("กันย์", "Virgo"),
    ("ตุลย์", "Libra"),
    ("พิจิก", "Scorpio"),
    ("ธนู", "Sagittarius"),
    ("มังกร", "Capricorn"),
    ("กุมภ์", "Aquarius"),
    ("มีน", "Pisces"),
)

VARA_NAMES_TH: dict[int, str] = {
    0: "เสาร์",
    1: "อาทิตย์",
    2: "จันทร์",
    3: "อังคาร",
    4: "พุธ",
    5: "พฤหัสบดี",
    6: "ศุกร์",
}

NAKSHATRA_NAMES_TH: tuple[str, ...] = (
    "อัศวินี", "ภรณี", "กฤตติกา", "โรหิณี", "มฤคศิร", "อารทรา", "ปุนัพสุ", "ปุษยะ", "อาศเลษา",
    "มาฆะ", "ปุพพผลคุณี", "อุตตรผลคุณี", "หัสตะ", "จิตรา", "สวาติ", "วิสาขา", "อนุราธา", "เชษฐา",
    "มูละ", "ปุพษาฒ", "อุตตราษาฒ", "ศรวณะ", "ธนิษฐา", "ศตภิษัช", "ปุพพภัทรบท", "อุตตรภัทรบท", "เรวดี",
)

ROEK_GROUPS_TH: tuple[str, ...] = (
    "ทลิทโทฤกษ์",
    "มหัทธโนฤกษ์",
    "โจโรฤกษ์",
    "ภูมิปาโลฤกษ์",
    "เทศาตรีฤกษ์",
    "เทวีฤกษ์",
    "เพชฌฆาตฤกษ์",
    "ราชาฤกษ์",
    "สมโณฤกษ์",
)

KASET_RASI: dict[str, set[int]] = {
    "sun": {4},
    "moon": {3},
    "mars": {0, 7},
    "mercury": {2, 5},
    "jupiter": {8, 11},
    "venus": {1, 6},
    "saturn": {9},
    "rahu": {10},
}
UCH_RASI: dict[str, int] = {
    "sun": 0,
    "moon": 1,
    "mars": 9,
    "mercury": 5,
    "jupiter": 3,
    "venus": 11,
    "saturn": 6,
    "rahu": 7,
}
MAHAJAK_RASI: dict[str, int] = {
    "sun": 3,
    "moon": 0,
    "mars": 4,
    "mercury": 9,
    "jupiter": 7,
    "venus": 8,
    "saturn": 1,
    "rahu": 9,
}
RACHACHOK_RASI: dict[str, int] = {
    "sun": 2,
    "moon": 5,
    "mars": 6,
    "mercury": 4,
    "jupiter": 0,
    "venus": 4,
    "saturn": 7,
    "rahu": 6,
}


def gregorian_to_jdn(year: int, month: int, day: int) -> int:
    """Convert proleptic Gregorian date to integer Julian Day Number at noon."""
    a = (14 - month) // 12
    y = year + 4800 - a
    m = month + 12 * a - 3
    return day + (153 * m + 2) // 5 + 365 * y + y // 4 - y // 100 + y // 400 - 32045


def thaloengsok_constants(cs: int) -> dict[str, int]:
    """Compute Chula Sakarat New Year (เถลิงศก) base constants per Luang Wisandarunkorn."""
    total_kamma = cs * 292207 + 373
    horakhun_ts = total_kamma // 800 + 1
    kammajaphon_ts = 800 - (total_kamma % 800)
    avoman_num = horakhun_ts * 11 + 650
    avoman_q, avoman_ts = divmod(avoman_num, 692)
    masaken_ts, tithi_ts = divmod(horakhun_ts + avoman_q, 30)
    uchaphon_ts = (horakhun_ts + 2611) % 3232
    return {
        "cs": cs,
        "horakhun_ts": horakhun_ts,
        "kammajaphon_ts": kammajaphon_ts,
        "avoman_ts": avoman_ts,
        "masaken_ts": masaken_ts,
        "tithi_ts": tithi_ts,
        "uchaphon_ts": uchaphon_ts,
    }


def _interp_chaya(anomaly_arcmin: int, table: tuple[int, ...], subtract_first_half: bool) -> int:
    rasi = (anomaly_arcmin % CIRCLE_ARCMIN) // RASI_ARCMIN
    if rasi in (0, 1, 2):
        phon_ken = anomaly_arcmin
    elif rasi in (3, 4, 5):
        phon_ken = HALF_CIRCLE - anomaly_arcmin
    elif rasi in (6, 7, 8):
        phon_ken = anomaly_arcmin - HALF_CIRCLE
    else:
        phon_ken = CIRCLE_ARCMIN - anomaly_arcmin

    if phon_ken >= QUADRANT:
        phon_ken = QUADRANT
        khan = 6
        bhuj_lip = 0
    else:
        khan = phon_ken // 900
        bhuj_lip = phon_ken % 900

    if khan == 0:
        phala = (table[0] * bhuj_lip) // 900
    elif khan >= 6:
        phala = table[5]
    else:
        upper = table[khan - 1]
        lower = table[khan]
        phala = upper + ((lower - upper) * bhuj_lip) // 900

    if subtract_first_half:
        return -phala if rasi <= 5 else phala
    return phala if rasi <= 5 else -phala


def _quadrant_bhuj_koti(diff_arcmin: int) -> tuple[int, int, int, int]:
    """Return (bhuj_arcmin, bhuj_sign, koti_arcmin, koti_sign) per Suriyayat 4-pada rules."""
    d = diff_arcmin % CIRCLE_ARCMIN
    ken = d // RASI_ARCMIN
    if ken in (0, 1, 2):
        bhuj = d
        koti = QUADRANT - bhuj
        return bhuj, -1, koti, 1
    if ken in (3, 4, 5):
        koti = d - QUADRANT
        bhuj = QUADRANT - koti
        return bhuj, -1, koti, -1
    if ken in (6, 7, 8):
        bhuj = d - HALF_CIRCLE
        koti = QUADRANT - bhuj
        return bhuj, 1, koti, -1
    koti = d - (HALF_CIRCLE + QUADRANT)
    bhuj = QUADRANT - koti
    return bhuj, 1, koti, 1


def _scale_with_shadow(arcmin: int) -> int:
    """Convert 0..5400 pada angle to 60-degree rasi units + classical shadow (เงา)."""
    if arcmin >= QUADRANT:
        r, rem = 2, RASI_ARCMIN
    else:
        r, rem = divmod(max(0, arcmin), RASI_ARCMIN)
    if r == 0:
        scaled = rem * 8
    elif r == 1:
        scaled = 4 * 3600 + rem * 6
    else:
        scaled = 7 * 3600 + rem * 2
    return scaled + (scaled // 60)


def _atthathikamma(phon_akson: int) -> int:
    """Round 60-unit lipda (>=30 rounds up by 1 degree)."""
    deg, rem = divmod(phon_akson, 60)
    return deg + (1 if rem >= 30 else 0)


def _compute_manat_planet(
    *,
    mean_planet: int,
    mean_ravi: int,
    uchani: int,
    chet_arcmin: int,
    is_inner: bool,
    payat_mode: tuple[str, int, int],
) -> int:
    """Compute true longitude (มหาสมผุส) for Mars, Mercury, Jupiter, Venus, Saturn, or Uranus."""
    manda_ref = mean_ravi if is_inner else mean_planet
    bhuj, bhuj_sign, koti, koti_sign = _quadrant_bhuj_koti(manda_ref - uchani)
    manda_akson = _scale_with_shadow(bhuj)
    koti_phala = _atthathikamma(_scale_with_shadow(koti)) // 2
    phon_han = chet_arcmin + (koti_phala if koti_sign > 0 else -koti_phala)
    manda_phala = (manda_akson * 60) // phon_han
    manda_somphut = (manda_ref + bhuj_sign * manda_phala) % CIRCLE_ARCMIN

    sighra_diff = (manda_somphut - mean_planet) if is_inner else (manda_somphut - mean_ravi)
    s_bhuj, s_bhuj_sign, s_koti, s_koti_sign = _quadrant_bhuj_koti(sighra_diff)
    s_bhuj_akson = _scale_with_shadow(s_bhuj)
    s_koti_attha = _atthathikamma(_scale_with_shadow(s_koti))
    sighra_phala = _atthathikamma(s_bhuj_akson) // 3

    mode_kind, num, den = payat_mode
    if mode_kind == "fixed":
        manda_payat = num
    else:
        manda_payat = (phon_han * num) // den

    somphut_payat = manda_payat + sighra_phala
    sighra_han = somphut_payat + (s_koti_attha if s_koti_sign > 0 else -s_koti_attha)
    maha_phala = (s_bhuj_akson * 60) // sighra_han
    return (manda_somphut + s_bhuj_sign * maha_phala) % CIRCLE_ARCMIN


def _format_rasi_pos(arcmin: int) -> dict[str, Any]:
    norm = arcmin % CIRCLE_ARCMIN
    rasi_idx = norm // RASI_ARCMIN
    within = norm % RASI_ARCMIN
    deg, minute = divmod(within, 60)
    rasi_th, rasi_en = RASI_NAMES[rasi_idx]
    navamsa = (within // 200) + 1
    drekkana = (within // 600) + 1
    nak_idx_0, nak_rem = divmod(norm, 800)
    nak_idx = nak_idx_0 + 1
    nathi_roek = int((nak_rem * 3) // 40)
    return {
        "total_arcmin": norm,
        "longitude_deg": round(norm / 60.0, 4),
        "rasi_index": rasi_idx,
        "rasi_th": rasi_th,
        "rasi_en": rasi_en,
        "degree": deg,
        "arcmin": minute,
        "formatted": f"{rasi_th} ({rasi_idx}) {deg:02d}°{minute:02d}'",
        "navamsa": navamsa,
        "drekkana": drekkana,
        "nakshatra_index": nak_idx,
        "nakshatra_nathi": nathi_roek,
        "nakshatra_th": NAKSHATRA_NAMES_TH[nak_idx_0],
        "roek_group_th": ROEK_GROUPS_TH[nak_idx_0 % 9],
    }


def _planet_dignity_th(key: str, rasi_idx: int) -> str | None:
    labels: list[str] = []
    kaset = KASET_RASI.get(key)
    if kaset:
        if rasi_idx in kaset:
            labels.append("เกษตร")
        elif any((r + 6) % 12 == rasi_idx for r in kaset):
            labels.append("ประ")
    uch = UCH_RASI.get(key)
    if uch is not None:
        if rasi_idx == uch:
            labels.append("อุจจ์")
        elif (uch + 6) % 12 == rasi_idx:
            labels.append("นิจ")
    if MAHAJAK_RASI.get(key) == rasi_idx:
        labels.append("มหาจักร")
    if RACHACHOK_RASI.get(key) == rasi_idx:
        labels.append("ราชาโชค")
    return "/".join(labels) if labels else None


def compute_lagna_antonathi(sun_arcmin: int, minutes_after_sunrise: float) -> int:
    """Compute classical Suriyayat Lagna ascendant via standard Antonathi table (06:00 sunrise)."""
    sun_norm = sun_arcmin % CIRCLE_ARCMIN
    cur_rasi = sun_norm // RASI_ARCMIN
    within_sun = sun_norm % RASI_ARCMIN
    rasi_mins = float(ANTONATHI_MINUTES[cur_rasi])
    rem_rasi_arcmin = RASI_ARCMIN - within_sun
    rem_mins_in_start = (rem_rasi_arcmin / float(RASI_ARCMIN)) * rasi_mins

    mins_left = minutes_after_sunrise % 1440.0
    if mins_left < rem_mins_in_start:
        add_arcmin = int((mins_left / rasi_mins) * RASI_ARCMIN)
        return (sun_norm + add_arcmin) % CIRCLE_ARCMIN

    mins_left -= rem_mins_in_start
    cur_rasi = (cur_rasi + 1) % 12
    for _ in range(12):
        dur = float(ANTONATHI_MINUTES[cur_rasi])
        if mins_left < dur:
            into = int((mins_left / dur) * RASI_ARCMIN)
            return (cur_rasi * RASI_ARCMIN + into) % CIRCLE_ARCMIN
        mins_left -= dur
        cur_rasi = (cur_rasi + 1) % 12
    return sun_norm


def _parse_timestamp(
    raw_ts: str,
    *,
    time_standard: str,
) -> datetime:
    s = raw_ts.strip()
    if s.lower() == "now":
        dt = datetime.now(timezone.utc)
    else:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)

    if time_standard == "clock_as_given":
        return dt.replace(tzinfo=BANGKOK_642_TZ)

    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=THAILAND_STD_TZ)
    return dt.astimezone(BANGKOK_642_TZ)


def compute_suriyayat_chart(
    raw_timestamp: str,
    *,
    latitude: float = 13.7563,
    longitude: float = 100.5018,
    time_standard: str = "bangkok_utc_642",
    adjust_local_longitude: bool = True,
) -> dict[str, Any]:
    """Compute complete 10-planet Suriyayat & Manat chart plus Antonathi Lagna."""
    try:
        dt_ephem = _parse_timestamp(raw_timestamp, time_standard=time_standard)
    except Exception as exc:
        return {
            "input_timestamp": str(raw_timestamp),
            "valid": False,
            "ephemeris_time_iso": None,
            "latitude": float(latitude),
            "longitude": float(longitude),
            "chula_sakarat": None,
            "buddhist_era": None,
            "horakhun": None,
            "suratin": None,
            "kammajaphon": None,
            "masaken": None,
            "avoman": None,
            "tithi": None,
            "lunar_phase_th": None,
            "uchaphon": None,
            "manat_power": None,
            "vara": None,
            "vara_th": None,
            "lagna_total_arcmin": None,
            "lagna_rasi_index": None,
            "lagna_rasi_th": None,
            "lagna_rasi_en": None,
            "lagna_degree": None,
            "lagna_arcmin": None,
            "lagna_formatted": None,
            "lagna_navamsa": None,
            "lagna_drekkana": None,
            "lagna_nakshatra_index": None,
            "lagna_nakshatra_th": None,
            "lagna_roek_group_th": None,
            "sun_formatted": None,
            "moon_formatted": None,
            "mars_formatted": None,
            "mercury_formatted": None,
            "jupiter_formatted": None,
            "venus_formatted": None,
            "saturn_formatted": None,
            "rahu_formatted": None,
            "ketu_formatted": None,
            "uranus_formatted": None,
            "planets": [],
            "error": f"invalid_timestamp:{exc}",
        }

    jdn = gregorian_to_jdn(dt_ephem.year, dt_ephem.month, dt_ephem.day)
    sec_of_day = dt_ephem.hour * 3600 + dt_ephem.minute * 60 + dt_ephem.second + dt_ephem.microsecond / 1e6
    day_fraction = sec_of_day / 86400.0
    h_exact = (jdn - 1954168) + day_fraction

    cs_cand = dt_ephem.year - 638
    ts = thaloengsok_constants(cs_cand)
    if h_exact < ts["horakhun_ts"]:
        cs_cand -= 1
        ts = thaloengsok_constants(cs_cand)

    delta_days = h_exact - ts["horakhun_ts"]
    suratin = int(delta_days) + 1
    horakhun = ts["horakhun_ts"] + suratin
    kammajaphon = int(round(delta_days * 800.0)) + ts["kammajaphon_ts"]

    avoman_total = int(round(delta_days * 703.0)) + ts["avoman_ts"]
    avoman_q, avoman = divmod(avoman_total, 692)
    masaken_add, tithi = divmod(avoman_q + ts["tithi_ts"], 30)
    masaken = ts["masaken_ts"] + masaken_add
    uchaphon = round((ts["uchaphon_ts"] + delta_days) % 3232.0, 2)
    vara = horakhun % 7

    tithi_display = 30 if tithi == 0 else tithi
    if tithi_display <= 15:
        lunar_phase_th = f"ขึ้น {tithi_display} ค่ำ"
    else:
        lunar_phase_th = f"แรม {tithi_display - 15} ค่ำ"

    # 1. Sun (พระอาทิตย์)
    sun_kamma = kammajaphon % 292207
    s_rasi, rem1 = divmod(sun_kamma, 24350)
    s_deg, rem2 = divmod(rem1, 811)
    s_min = rem2 // 14
    mean_sun = (s_rasi * RASI_ARCMIN + s_deg * 60 + s_min - 3) % CIRCLE_ARCMIN
    sun_true = (mean_sun + _interp_chaya((mean_sun - 4800) % CIRCLE_ARCMIN, SUN_CHAYA, True)) % CIRCLE_ARCMIN

    # 2. Moon (พระจันทร์)
    av_lip = (avoman // 25) + avoman
    tithi_rasi, tithi_deg = divmod(tithi * 12, 30)
    tithi_arcmin = tithi_rasi * RASI_ARCMIN + tithi_deg * 60
    mean_moon = (av_lip + tithi_arcmin - 40 + mean_sun) % CIRCLE_ARCMIN

    uch_3 = uchaphon * 3.0
    u_rasi = int(uch_3 // 808.0)
    u_rem1 = (uch_3 - u_rasi * 808.0) * 30.0
    u_deg = int(u_rem1 // 808.0)
    u_rem2 = (u_rem1 - u_deg * 808.0) * 60.0
    u_min = int(u_rem2 // 808.0)
    mean_uch = (u_rasi * RASI_ARCMIN + u_deg * 60 + u_min + 2) % CIRCLE_ARCMIN
    uch_wiset = (mean_moon - mean_uch) % CIRCLE_ARCMIN
    # The apogee (`manda`) correction is SUBTRACTED from the mean, not added. Verified against myhora.com's
    # own server-computed positions at two independent instants: 1 Dec 2569 24:00 needs +220' and
    # 31 Dec 2569 24:00 needs +289', i.e. exactly -_interp_chaya(...). The inverted sign shifted the Moon by
    # 7 deg 20' and 9 deg 38', which also moved its rasi, nakshatra, navamsa and house-from-Lagna.
    moon_true = (mean_moon - _interp_chaya(uch_wiset, MOON_CHAYA, False)) % CIRCLE_ARCMIN

    # Manat Power (กำลังพระมานัตต์)
    mean_ravi = (mean_sun - 23) % CIRCLE_ARCMIN
    manat_power = (cs_cand - 610) * CIRCLE_ARCMIN + mean_ravi

    # 3..7 & 0 Mean & True Positions
    mars_mean = (manat_power // 2 + (manat_power * 16) // 505 + 5420) % CIRCLE_ARCMIN
    mars_true = _compute_manat_planet(
        mean_planet=mars_mean, mean_ravi=mean_ravi, uchani=7620, chet_arcmin=2700, is_inner=False, payat_mode=("ratio", 4, 15)
    )

    mercury_mean = (manat_power * 4 + (manat_power * 7) // 46 + 10642) % CIRCLE_ARCMIN
    mercury_true = _compute_manat_planet(
        mean_planet=mercury_mean, mean_ravi=mean_ravi, uchani=13200, chet_arcmin=6000, is_inner=True, payat_mode=("fixed", 1260, 1)
    )

    jupiter_mean = (manat_power // 12 + manat_power // 1032 + 14297) % CIRCLE_ARCMIN
    jupiter_true = _compute_manat_planet(
        mean_planet=jupiter_mean, mean_ravi=mean_ravi, uchani=10320, chet_arcmin=5520, is_inner=False, payat_mode=("ratio", 3, 7)
    )

    venus_mean = ((manat_power * 10) // 6 - (manat_power * 10) // 243 + 10944) % CIRCLE_ARCMIN
    venus_true = _compute_manat_planet(
        mean_planet=venus_mean, mean_ravi=mean_ravi, uchani=4800, chet_arcmin=19200, is_inner=True, payat_mode=("fixed", 660, 1)
    )

    saturn_mean = (manat_power // 30 + (manat_power * 6) // 10000 + 11944) % CIRCLE_ARCMIN
    saturn_true = _compute_manat_planet(
        mean_planet=saturn_mean, mean_ravi=mean_ravi, uchani=14820, chet_arcmin=3780, is_inner=False, payat_mode=("ratio", 7, 6)
    )

    uranus_mean = (manat_power // 84 + manat_power // 7224 + 16277) % CIRCLE_ARCMIN
    uranus_true = _compute_manat_planet(
        mean_planet=uranus_mean, mean_ravi=mean_ravi, uchani=7440, chet_arcmin=38640, is_inner=False, payat_mode=("ratio", 3, 7)
    )

    # 8. Rahu (พระราหู)
    rahu_mean = (manat_power // 20 + manat_power // 265) % CIRCLE_ARCMIN
    rahu_true = (15150 - rahu_mean) % CIRCLE_ARCMIN

    # 9. Ketu (พระเกตุ)
    ketu_rem = (horakhun - 1 - 344) % 679
    k_rasi, k_rem1 = divmod(ketu_rem * 12, 679)
    k_deg, k_rem2 = divmod(k_rem1 * 30, 679)
    k_min = (k_rem2 * 60) // 679
    ketu_mean = (k_rasi * RASI_ARCMIN + k_deg * 60 + k_min) % CIRCLE_ARCMIN
    ketu_true = (CIRCLE_ARCMIN - ketu_mean) % CIRCLE_ARCMIN

    # Lagna Ascendant (ลัคนาอันโตนาทีสามัญ อาทิตย์อุทัย 06:00 น.)
    lon_shift_mins = (float(longitude) - 100.5) * 4.0 if adjust_local_longitude else 0.0
    local_mins = (sec_of_day / 60.0) + lon_shift_mins
    mins_after_sunrise = (local_mins - 360.0) % 1440.0
    lagna_arcmin = compute_lagna_antonathi(sun_true, mins_after_sunrise)
    lagna_pos = _format_rasi_pos(lagna_arcmin)

    planet_specs = (
        ("1", "sun", "อาทิตย์", "Sun", sun_true),
        ("2", "moon", "จันทร์", "Moon", moon_true),
        ("3", "mars", "อังคาร", "Mars", mars_true),
        ("4", "mercury", "พุธ", "Mercury", mercury_true),
        ("5", "jupiter", "พฤหัสบดี", "Jupiter", jupiter_true),
        ("6", "venus", "ศุกร์", "Venus", venus_true),
        ("7", "saturn", "เสาร์", "Saturn", saturn_true),
        ("8", "rahu", "ราหู", "Rahu", rahu_true),
        ("9", "ketu", "เกตุ", "Ketu", ketu_true),
        ("0", "uranus", "มฤตยู", "Uranus", uranus_true),
    )

    planets_out: list[dict[str, Any]] = []
    formatted_lookup: dict[str, str] = {}
    for code, key, name_th, name_en, p_arc in planet_specs:
        p_pos = _format_rasi_pos(p_arc)
        house = ((p_pos["rasi_index"] - lagna_pos["rasi_index"]) % 12) + 1
        dignity = _planet_dignity_th(key, p_pos["rasi_index"])
        formatted_lookup[key] = p_pos["formatted"]
        planets_out.append({
            "code": code,
            "key": key,
            "name_th": name_th,
            "name_en": name_en,
            **p_pos,
            "dignity_th": dignity,
            "house_from_lagna": house,
        })

    return {
        "input_timestamp": str(raw_timestamp),
        "valid": True,
        "ephemeris_time_iso": dt_ephem.isoformat(),
        "latitude": float(latitude),
        "longitude": float(longitude),
        "chula_sakarat": cs_cand,
        "buddhist_era": dt_ephem.year + 543,
        "horakhun": horakhun,
        "suratin": suratin,
        "kammajaphon": kammajaphon,
        "masaken": masaken,
        "avoman": avoman,
        "tithi": tithi_display,
        "lunar_phase_th": lunar_phase_th,
        "uchaphon": uchaphon,
        "manat_power": manat_power,
        "vara": vara,
        "vara_th": VARA_NAMES_TH[vara],
        "lagna_total_arcmin": lagna_pos["total_arcmin"],
        "lagna_rasi_index": lagna_pos["rasi_index"],
        "lagna_rasi_th": lagna_pos["rasi_th"],
        "lagna_rasi_en": lagna_pos["rasi_en"],
        "lagna_degree": lagna_pos["degree"],
        "lagna_arcmin": lagna_pos["arcmin"],
        "lagna_formatted": lagna_pos["formatted"],
        "lagna_navamsa": lagna_pos["navamsa"],
        "lagna_drekkana": lagna_pos["drekkana"],
        "lagna_nakshatra_index": lagna_pos["nakshatra_index"],
        "lagna_nakshatra_th": lagna_pos["nakshatra_th"],
        "lagna_roek_group_th": lagna_pos["roek_group_th"],
        "sun_formatted": formatted_lookup["sun"],
        "moon_formatted": formatted_lookup["moon"],
        "mars_formatted": formatted_lookup["mars"],
        "mercury_formatted": formatted_lookup["mercury"],
        "jupiter_formatted": formatted_lookup["jupiter"],
        "venus_formatted": formatted_lookup["venus"],
        "saturn_formatted": formatted_lookup["saturn"],
        "rahu_formatted": formatted_lookup["rahu"],
        "ketu_formatted": formatted_lookup["ketu"],
        "uranus_formatted": formatted_lookup["uranus"],
        "planets": planets_out,
        "error": None,
    }
