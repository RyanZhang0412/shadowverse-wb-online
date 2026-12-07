"""Build web-optimised official site assets for the simulator UI.

Reads the raw official-site dump at ``site_assets/sim`` (large PNG / MP4) and writes
compressed WebP / MP4 files into ``byd_sim/web/official`` which is served at ``/official``.

Usage:
    python scripts/build_official_assets.py            # images + videos
    python scripts/build_official_assets.py --no-video # images only
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site_assets" / "sim"
DST = ROOT / "byd_sim" / "web" / "official"

CRAFTS = ["forest", "sword", "rune", "dragon", "abyss", "haven", "portal"]

# Face focal point for circular leader medallions: (center_x, center_y, crop_side) as fractions of width/height
FACE_CROPS = {
    "abyss": (0.625, 0.375, 0.23),
    "dragon": (0.505, 0.130, 0.15),
    "forest": (0.478, 0.145, 0.165),
    "haven": (0.468, 0.212, 0.15),
    "portal": (0.492, 0.205, 0.15),
    "rune": (0.475, 0.188, 0.15),
    "sword": (0.525, 0.225, 0.16),
    "portal-eudie": (0.495, 0.205, 0.16),
}


def _save_webp(im: Image.Image, out: Path, quality: int = 82) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "WEBP", quality=quality, method=6)


def _resize_w(im: Image.Image, width: int) -> Image.Image:
    if im.width <= width:
        return im
    return im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)


def _resize_h(im: Image.Image, height: int) -> Image.Image:
    if im.height <= height:
        return im
    return im.resize((round(im.width * height / im.height), height), Image.LANCZOS)


def _trim_alpha(im: Image.Image, threshold: int = 20, pad: int = 6) -> Image.Image:
    """Crop away fully transparent margins (keeps a small glow padding)."""
    alpha = im.getchannel("A").point(lambda a: 255 if a > threshold else 0)
    bbox = alpha.getbbox()
    if not bbox:
        return im
    l, t, r, b = bbox
    return im.crop((max(0, l - pad), max(0, t - pad), min(im.width, r + pad), min(im.height, b + pad)))


def build_images() -> None:
    # Brand logos: keep kv-logo (946x910) & header-logo (380x160) uncropped so official CSS % coordinates match 1:1
    for name, width, trim in (
        ("header-logo", 380, False),
        ("kv-logo", 946, False),
        ("wordmark", 1200, True),
        ("footer-logo", 819, True),
    ):
        im = Image.open(SRC / "brand" / f"{name}.png").convert("RGBA")
        if trim:
            im = _trim_alpha(im)
        _save_webp(_resize_w(im, width), DST / "brand" / f"{name}.webp", 92)

    # Craft backgrounds (full + small), icons, select tabs
    for c in CRAFTS:
        im = Image.open(SRC / "craft" / "background" / f"{c}.png").convert("RGB")
        _save_webp(_resize_w(im, 1920), DST / "craft" / "bg" / f"{c}.webp", 78)
        _save_webp(_resize_w(im, 800), DST / "craft" / "bg-sm" / f"{c}.webp", 74)
        (DST / "craft" / "icon").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SRC / "craft" / "icon" / f"{c}.png", DST / "craft" / "icon" / f"{c}.png")
    for state in ("select-on", "select-off"):
        for p in (SRC / "craft" / state).glob("*.png"):
            im = Image.open(p).convert("RGBA").resize((206, 152), Image.LANCZOS)
            _save_webp(im, DST / "craft" / state / f"{p.stem}.webp", 88)

    # Leader busts (full-body cut-outs) + circular face medallions
    for p in (SRC / "leader" / "bust").glob("*.png"):
        im = Image.open(p).convert("RGBA")
        _save_webp(_resize_w(im, 1400), DST / "leader" / "bust" / f"{p.stem}.webp", 84)
        if p.stem in FACE_CROPS:
            fx, fy, s = FACE_CROPS[p.stem]
            w, h = im.size
            side = int(s * w)
            cx, cy = int(fx * w), int(fy * h)
            box = (cx - side // 2, cy - side // 2, cx + side // 2, cy + side // 2)
            face = im.crop(box).resize((360, 360), Image.LANCZOS)
            _save_webp(face, DST / "leader" / "face" / f"{p.stem}.webp", 88)

    for p in (SRC / "leader" / "full").glob("*.png"):
        im = Image.open(p).convert("RGBA")
        _save_webp(_resize_h(im, 1400), DST / "leader" / "full" / f"{p.stem}.webp", 84)

    # Card set logos
    for p in (SRC / "set").glob("*.png"):
        im = Image.open(p).convert("RGBA")
        _save_webp(_resize_w(im, 760), DST / "set" / f"{p.stem}.webp", 86)


def _ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-v", "error", *args]
    subprocess.run(cmd, check=True)


def build_videos() -> None:
    vdir = DST / "video"
    vdir.mkdir(parents=True, exist_ok=True)
    common = ["-c:v", "libx264", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an"]
    _ffmpeg(["-i", str(SRC / "video" / "kv-desktop.mp4"), "-vf", "scale=1600:-2,fps=30", "-crf", "25", *common, str(vdir / "kv-desktop.mp4")])
    _ffmpeg(["-i", str(SRC / "video" / "kv-mobile.mp4"), "-vf", "scale=720:-2,fps=30", "-crf", "26", *common, str(vdir / "kv-mobile.mp4")])
    _ffmpeg(["-i", str(SRC / "video" / "intro-desktop.mp4"), "-vf", "scale=1600:-2", "-crf", "23", *common, str(vdir / "intro-desktop.mp4")])
    _ffmpeg(["-i", str(SRC / "video" / "intro-mobile.mp4"), "-vf", "scale=720:-2", "-crf", "24", *common, str(vdir / "intro-mobile.mp4")])
    # Poster frame for instant first paint before the KV video starts
    poster = vdir / "kv-poster.jpg"
    _ffmpeg(["-i", str(SRC / "video" / "kv-desktop.mp4"), "-frames:v", "1", "-vf", "scale=1600:-2", "-q:v", "4", str(poster)])
    im = Image.open(poster).convert("RGB")
    _save_webp(im, vdir / "kv-poster.webp", 76)
    poster.unlink()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-video", action="store_true")
    args = ap.parse_args()
    if not SRC.is_dir():
        print(f"Missing source dir: {SRC}", file=sys.stderr)
        return 1
    if DST.exists():
        shutil.rmtree(DST)
    build_images()
    if not args.no_video:
        build_videos()
    total = sum(f.stat().st_size for f in DST.rglob("*") if f.is_file())
    count = sum(1 for f in DST.rglob("*") if f.is_file())
    print(f"Built {count} files, {total / 1024 / 1024:.2f} MB -> {DST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
