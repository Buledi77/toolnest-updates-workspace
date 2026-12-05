#!/usr/bin/env python3
"""Add intrinsic width/height to images that lack them (CLS / mobile layout).

Sizes are taken from the CSS rules that already control each logo slot, so the
attributes match what the browser paints. Images whose slot is fluid are given
their file's intrinsic size, which is what the browser uses anyway.
"""
from __future__ import annotations

import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SLOT_SIZES = {
    "tn-pro-mini": 20,
    "tn-pro-logo": 32,
    "pp-logo": 72,
    "logo": 24,
}


def intrinsic(path: Path) -> tuple[int, int] | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return int(w), int(h)
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            length = struct.unpack(">H", data[i + 2 : i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack(">HH", data[i + 5 : i + 9])
                return int(w), int(h)
            i += 2 + length
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return w, h
        if chunk == b"VP8 ":
            w = int.from_bytes(data[26:28], "little") & 0x3FFF
            h = int.from_bytes(data[28:30], "little") & 0x3FFF
            return w, h
        if chunk == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if data[:5] == b"<?xml" or data.lstrip()[:4] == b"<svg":
        svg = data.decode("utf-8", errors="ignore")
        wm = re.search(r'width="(\d+)', svg)
        hm = re.search(r'height="(\d+)', svg)
        if wm and hm:
            return int(wm.group(1)), int(hm.group(1))
        vb = re.search(r'viewBox="[\d.\-]+[ ,][\d.\-]+[ ,]([\d.]+)[ ,]([\d.]+)"', svg)
        if vb:
            return int(float(vb.group(1))), int(float(vb.group(2)))
    return None


IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
SRC_RE = re.compile(r'src="(/[^"]+)"')


def main() -> int:
    fixed = skipped = 0
    for page in sorted(ROOT.rglob("*.html")):
        if ".git" in page.parts:
            continue
        content = page.read_text(encoding="utf-8")
        changed = [0]

        def repl(m: re.Match[str]) -> str:
            nonlocal fixed, skipped
            tag = m.group(0)
            if "width=" in tag and "height=" in tag:
                return tag
            src = SRC_RE.search(tag)
            if not src:
                return tag
            local = ROOT / src.group(1).lstrip("/")
            if not local.exists():
                skipped += 1
                return tag
            size = None
            before = content[max(0, m.start() - 260) : m.start()]
            for slot, px in SLOT_SIZES.items():
                if f'class="{slot}"' in before or f"class='{slot}'" in before:
                    size = (px, px)
                    break
            if size is None:
                size = intrinsic(local)
            if not size:
                skipped += 1
                return tag
            w, h = size
            fixed += 1
            changed[0] = 1
            insert = f' width="{w}" height="{h}"'
            return tag[:-1].rstrip() + insert + ">"

        new = IMG_RE.sub(repl, content)
        if changed[0] and new != content:
            page.write_text(new, encoding="utf-8")
    print(f"images given dimensions: {fixed}")
    print(f"images skipped (missing file or unknown size): {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
