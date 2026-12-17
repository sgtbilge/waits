#!/usr/bin/env python3
"""Generate retro Data Disc / III CRT AppIcon PNGs for WAITSTerminal using pure Python stdlib."""

from __future__ import annotations

import json
import math
import struct
import zlib
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "Sources" / "Assets.xcassets"
ICONSET_DIR = OUT_DIR / "AppIcon.appiconset"

GLYPHS = {
    "λ": [
        "0100",
        "0100",
        "0110",
        "1001",
        "1001",
    ],
    "W": [
        "10001",
        "10001",
        "10101",
        "11011",
        "10001",
    ],
    "A": [
        "0110",
        "1001",
        "1111",
        "1001",
        "1001",
    ],
    "I": [
        "111",
        "010",
        "010",
        "010",
        "111",
    ],
    "T": [
        "1111",
        "0110",
        "0110",
        "0110",
        "0110",
    ],
    "S": [
        "0111",
        "1000",
        "0110",
        "0001",
        "1110",
    ],
}


def encode_png_rgba(width: int, height: int, pixels: bytearray) -> bytes:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(pixels[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=6)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


def rounded_box_sdf(px: float, py: float, bx: float, by: float, r: float) -> float:
    qx = abs(px) - (bx - r)
    qy = abs(py) - (by - r)
    return math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r


def clamp_u8(v: float) -> int:
    return max(0, min(255, int(round(v))))


def sample_glyph(nx: float, ny: float) -> float:
    glow = 0.0
    # Upper row: 'λ' and cursor block
    if -0.68 <= nx <= -0.44 and -0.44 <= ny <= -0.18:
        gx = int((nx - (-0.68)) / 0.24 * 4.0)
        gy = int((ny - (-0.44)) / 0.26 * 5.0)
        if 0 <= gx < 4 and 0 <= gy < 5 and GLYPHS["λ"][gy][gx] == "1":
            glow = 1.0
    if -0.36 <= nx <= -0.14 and -0.44 <= ny <= -0.18:
        glow = max(glow, 0.92)

    # Lower row: "WAITS"
    chars = ["W", "A", "I", "T", "S"]
    widths = [0.28, 0.24, 0.18, 0.24, 0.24]
    gap = 0.045
    cur_x = -0.69
    for ch, cw in zip(chars, widths):
        if cur_x <= nx <= cur_x + cw and -0.04 <= ny <= 0.28:
            bitmap = GLYPHS[ch]
            cols = len(bitmap[0])
            gx = int((nx - cur_x) / cw * cols)
            gy = int((ny - (-0.04)) / 0.32 * 5.0)
            if 0 <= gx < cols and 0 <= gy < 5 and bitmap[gy][gx] == "1":
                glow = 1.0
        cur_x += cw + gap
    return glow


def render_icon(size: int) -> bytes:
    pixels = bytearray(size * size * 4)
    for y in range(size):
        ny = (y + 0.5) / size * 2.0 - 1.0
        for x in range(size):
            nx = (x + 0.5) / size * 2.0 - 1.0
            idx = (y * size + x) * 4

            chassis_d = rounded_box_sdf(nx, ny, 0.90, 0.90, 0.22)
            if chassis_d > 0.015:
                continue

            # SAIL slate-aluminum outer chassis
            r, g, b = 34.0, 42.0, 56.0
            bezel_d = rounded_box_sdf(nx, ny, 0.77, 0.73, 0.14)
            if bezel_d < 0.0:
                # Deep Data Disc P4 / III cyan-white CRT screen
                screen_d = rounded_box_sdf(nx, ny, 0.71, 0.67, 0.11)
                if screen_d < 0.0:
                    sx = nx / 0.71
                    sy = ny / 0.67
                    vig = max(0.25, 1.0 - 0.42 * (sx * sx + sy * sy))
                    r, g, b = 10.0 * vig, 22.0 * vig, 30.0 * vig

                    # Subtle scanline
                    if (y % max(2, size // 64)) == 0:
                        r *= 0.80
                        g *= 0.80
                        b *= 0.80

                    lit = sample_glyph(sx, sy)
                    if lit > 0.0:
                        r = min(255.0, r + 150.0 * lit)
                        g = min(255.0, g + 225.0 * lit)
                        b = min(255.0, b + 255.0 * lit)
                else:
                    r, g, b = 20.0, 24.0, 32.0

            alpha = 255 if chassis_d <= 0.0 else clamp_u8(max(0.0, 1.0 - chassis_d / 0.015) * 255.0)
            pixels[idx] = clamp_u8(r)
            pixels[idx + 1] = clamp_u8(g)
            pixels[idx + 2] = clamp_u8(b)
            pixels[idx + 3] = alpha

    return encode_png_rgba(size, size, pixels)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ICONSET_DIR.mkdir(parents=True, exist_ok=True)

    (OUT_DIR / "Contents.json").write_text(
        json.dumps({"info": {"author": "xcode", "version": 1}}, indent=2) + "\n",
        encoding="utf-8",
    )

    specs = [
        (16, 1), (16, 2),
        (32, 1), (32, 2),
        (128, 1), (128, 2),
        (256, 1), (256, 2),
        (512, 1), (512, 2),
    ]
    images_json = []
    cache: dict[int, bytes] = {}
    for pt, scale in specs:
        px = pt * scale
        if px not in cache:
            cache[px] = render_icon(px)
        fname = f"icon_{pt}x{pt}{'@2x' if scale == 2 else ''}.png"
        (ICONSET_DIR / fname).write_bytes(cache[px])
        images_json.append(
            {
                "filename": fname,
                "idiom": "mac",
                "scale": f"{scale}x",
                "size": f"{pt}x{pt}",
            }
        )

    (ICONSET_DIR / "Contents.json").write_text(
        json.dumps({"images": images_json, "info": {"author": "xcode", "version": 1}}, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Generated WAITS AppIcon set in {ICONSET_DIR}")


if __name__ == "__main__":
    main()
