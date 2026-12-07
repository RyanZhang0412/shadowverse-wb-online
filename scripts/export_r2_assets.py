"""Batch-convert official_cards PNG artwork (1.57 GB) to lightweight WebP for Cloudflare R2.

Usage:
    python scripts/export_r2_assets.py
    python scripts/export_r2_assets.py --lang all --quality 80 --out deploy/r2_assets

Output layout (matches `CARD_IMG_BASE_URL=https://img.xuangallery.me` + `CARD_IMG_EXT=webp`):
    deploy/r2_assets/
      card/<hash>.webp        (chs default)
      list/<hash>.webp
      eng/card/<hash>.webp    (en)
      eng/list/<hash>.webp
      jpn/card/<hash>.webp    (ja)
      jpn/list/<hash>.webp
"""
from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMAGES_ROOT = ROOT / "official_cards" / "images"
DEFAULT_OUT = ROOT / "deploy" / "r2_assets"
LANG_MAP = {"chs": ("chs", ""), "en": ("eng", "eng"), "ja": ("jpn", "jpn")}


def _convert_one(src: Path, dst: Path, quality: int, overwrite: bool) -> tuple[int, int, bool]:
    src_sz = src.stat().st_size
    if dst.exists() and not overwrite and dst.stat().st_size > 0:
        return src_sz, dst.stat().st_size, False
    dst.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im.save(dst, format="WEBP", quality=quality, method=4)
    return src_sz, dst.stat().st_size, True


def main() -> None:
    ap = argparse.ArgumentParser(description="Convert official BYD PNG card art to WebP for Cloudflare R2")
    ap.add_argument("--lang", choices=["chs", "en", "ja", "all"], default="chs", help="Language pack(s) to export")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--quality", type=int, default=82)
    ap.add_argument("--workers", type=int, default=min(12, (os.cpu_count() or 4) * 2))
    ap.add_argument("--overwrite", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="Optional cap for quick test runs")
    args = ap.parse_args()

    langs = ["chs", "en", "ja"] if args.lang == "all" else [args.lang]
    jobs: list[tuple[Path, Path]] = []
    for lg in langs:
        src_folder, out_prefix = LANG_MAP[lg]
        src_base = IMAGES_ROOT / src_folder
        dst_base = args.out / out_prefix if out_prefix else args.out
        for folder in ("card", "list"):
            sdir = src_base / folder
            if not sdir.is_dir():
                continue
            for fp in sorted(sdir.glob("*.png")):
                jobs.append((fp, dst_base / folder / (fp.stem + ".webp")))
    if args.limit > 0:
        jobs = jobs[: args.limit]

    if not jobs:
        print(f"[R2-EXPORT] 未找到 PNG 文件：{IMAGES_ROOT}")
        return

    print(f"[R2-EXPORT] 准备转换 {len(jobs)} 张图片 -> {args.out} (WebP q={args.quality}, workers={args.workers})")
    t0 = time.time()
    total_src = 0
    total_dst = 0
    converted = 0
    skipped = 0

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_convert_one, s, d, args.quality, args.overwrite) for s, d in jobs]
        for idx, fut in enumerate(as_completed(futs), 1):
            ssz, dsz, did = fut.result()
            total_src += ssz
            total_dst += dsz
            if did:
                converted += 1
            else:
                skipped += 1
            if idx % 500 == 0 or idx == len(jobs):
                pct = (1.0 - total_dst / max(1, total_src)) * 100.0
                print(
                    f"  [{idx:4d}/{len(jobs)}] 原始 {total_src/1024/1024:7.1f} MB -> WebP {total_dst/1024/1024:6.1f} MB "
                    f"(瘦身 {pct:.1f}%, 耗时 {time.time()-t0:.1f}s)"
                )

    print(f"[R2-EXPORT] 完成！新转换 {converted} 张，跳过已有 {skipped} 张，总大小 {total_dst/1024/1024:.1f} MB。")
    print(f"[R2-EXPORT] 下一步：将 `{args.out}` 中的 `card/` 和 `list/` 上传到 Cloudflare R2 存储桶根目录即可。")


if __name__ == "__main__":
    main()
