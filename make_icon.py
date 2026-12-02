"""Zero-dependency 512x512 PNG icon generator for suriyayat-ephemeris-engine.

Deep-indigo rounded badge carrying a golden-amber **12-segment Rasi wheel** (the 12 zodiac spokes of the
Siamese zodiac dial) with alternating wedges shaded, a marked planet bead on the ring, and a sun-ring
centre. No image library: the bitmap is built per pixel with 3x3 supersampling and written with
struct + zlib, so it regenerates anywhere. Deliberately unlike Actor #1 (lead-network globe) and
Actor #3 (violet/cyan node ring + `#`).

    python make_icon.py            # writes store_icon_512.png
"""

from __future__ import annotations

import math
import pathlib
import struct
import zlib

OUT = pathlib.Path(__file__).with_name("store_icon_512.png")
SIZE = 512
SS = 3  # supersample factor per axis

INDIGO_TOP = (46, 38, 128)
INDIGO_BOTTOM = (15, 10, 54)
AMBER = (246, 178, 60)
AMBER_BRIGHT = (255, 219, 128)
PALE = (255, 246, 220)

SEGMENTS = 12
R_OUT, R_IN = 0.365, 0.195


def rounded_rect_sdf(x: float, y: float, half: float, radius: float) -> float:
    """Signed distance to a centred rounded square; x, y in [-0.5, 0.5]. Negative inside."""
    qx = abs(x) - half + radius
    qy = abs(y) - half + radius
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - radius


def ring_sdf(r: float, radius: float, half: float) -> float:
    return abs(r - radius) - half


def annulus_sdf(r: float, inner: float, outer: float) -> float:
    """Negative inside the annulus between inner and outer."""
    return -min(r - inner, outer - r)


def wheel_sdf(x: float, y: float, px: float) -> tuple[float, float, float]:
    """(wheel strokes sdf, spoke band sdf, bead sdf) at canvas point x, y."""
    r = math.hypot(x, y)
    ang = math.atan2(y, x)

    d_outer = ring_sdf(r, R_OUT, px * 2.6)
    d_inner = ring_sdf(r, R_IN, px * 1.9)

    seg = math.tau / SEGMENTS
    arc = r * abs(((ang + seg / 2) % seg) - seg / 2)          # distance to nearest spoke
    d_spoke = max(arc - px * 1.8, annulus_sdf(r, R_IN, R_OUT))

    bead_ang, bead_r = math.radians(-58), (R_OUT + R_IN) / 2
    d_bead = math.hypot(x - bead_r * math.cos(bead_ang), y - bead_r * math.sin(bead_ang)) - px * 5.5

    d_sun = ring_sdf(r, 0.082, px * 2.2)
    strokes = min(d_outer, d_inner, d_spoke, d_sun)
    return strokes, d_bead, arc


def sample(x: float, y: float, px: float) -> tuple[tuple[int, int, int], float]:
    """Composite one canvas point: badge, shaded wedges, then amber wheel and pale bead."""
    badge_cov = max(0.0, min(1.0, 0.5 - rounded_rect_sdf(x, y, 0.47, 0.115) / px))
    if badge_cov <= 0.0:
        return (0, 0, 0), 0.0

    r = math.hypot(x, y)
    ang = math.atan2(y, x)
    t = (y + 0.5) * 0.8 + max(0.0, 0.34 - r) * 0.5
    t = max(0.0, min(1.0, t))
    col = [int(INDIGO_TOP[i] * (1 - t) + INDIGO_BOTTOM[i] * t) for i in range(3)]

    seg = math.tau / SEGMENTS
    wedge = int(((ang + seg / 2) % math.tau) // seg) % 2 == 0
    in_annulus = R_IN < r < R_OUT
    if wedge and in_annulus:
        shade = 0.16 * max(0.0, min(1.0, 0.5 - annulus_sdf(r, R_IN, R_OUT) / px))
        for i, c in enumerate(AMBER):
            col[i] = int(col[i] * (1 - shade) + c * shade)

    strokes, d_bead, _arc = wheel_sdf(x, y, px)
    cov = max(0.0, min(1.0, 0.5 - strokes / px))
    for i, c in enumerate(AMBER):
        col[i] = int(col[i] * (1 - cov) + c * cov)

    # metallic highlight on the upper-left of the outer ring
    rim_ang = math.atan2(y, x)
    lift = max(0.0, math.cos(rim_ang + math.radians(135))) * 0.45
    rim = max(0.0, min(1.0, 0.5 - ring_sdf(r, R_OUT, px * 1.1) / px)) * lift
    for i, c in enumerate(AMBER_BRIGHT):
        col[i] = int(col[i] * (1 - rim) + c * rim)

    bead = max(0.0, min(1.0, 0.5 - d_bead / px))
    for i, c in enumerate(PALE):
        col[i] = int(col[i] * (1 - bead) + c * bead)
    return tuple(col), badge_cov


def render() -> bytes:
    rows = bytearray()
    px = 1.0 / SIZE
    for py in range(SIZE):
        rows.append(0)  # filter: none
        for ix in range(SIZE):
            acc = [0.0, 0.0, 0.0]
            cov_total = 0.0
            for sy in range(SS):
                for sx in range(SS):
                    u = (ix + (sx + 0.5) / SS) / SIZE
                    v = (py + (sy + 0.5) / SS) / SIZE
                    col, cov = sample(u - 0.5, v - 0.5, px)
                    for i in range(3):
                        acc[i] += col[i] * cov
                    cov_total += cov
            inv = 1.0 / (SS * SS)
            for i in range(3):
                rows.append(min(255, max(0, int(acc[i] * inv))))
            rows.append(min(255, int(cov_total * inv * 255)))
    return bytes(rows)


def png_bytes(raw: bytes) -> bytes:
    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    ihdr = struct.pack(">IIBB", SIZE, SIZE, 8, 6)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def main() -> int:
    data = png_bytes(render())
    OUT.write_bytes(data)
    print(f"wrote {OUT.name} {len(data)} bytes ({SIZE}x{SIZE} RGBA)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
