"""CLI importer for official Shadowverse: Worlds Beyond deck QR screenshots and share URLs.

Supports both international (``shadowverse-wb.com``) and CN (``163.com``) share
QR codes or ``?hash=1.x....`` strings, runs the 982-card ``swb-core`` rule
coverage gate (``rule_not_covered`` / ``rule_not_exact``), and registers
validated decks into ``byd_sim/saved_decks.json``.

Usage:
    python -m scripts.import_deck_qr deck_share.png --name my_deck --display-name "我的测试卡组"
    python -m scripts.import_deck_qr "https://shadowverse-wb.com/cht/deck/detail/?hash=1.4.dhqm..." --display-name "龙族"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from byd_sim.data import CardRepository, Craft  # noqa: E402
from byd_sim.decks import (  # noqa: E402
    DEFAULT_STORE_PATH,
    DeckStore,
    decode_official_qr_hash,
    encode_official_share_url,
    extract_official_qr_hash,
)


def _decode_qr_image_text(img_path: Path) -> str:
    """Decode a QR code from an uncropped deck share screenshot or image file."""
    # 1. Prefer zxing-cpp when installed (handles rotation, scaling, inversion)
    try:
        import zxingcpp  # type: ignore
        from PIL import Image, ImageOps

        pil_img = Image.open(img_path).convert("RGB")
        for cand in (pil_img, ImageOps.invert(pil_img)):
            hits = zxingcpp.read_barcodes(cand)
            for h in hits:
                if h.text:
                    return h.text.strip()
    except ImportError:
        pass

    # 2. Fallback to OpenCV QRCodeDetector + Pillow multi-scale / corner-crop scans
    try:
        import cv2  # type: ignore
        import numpy as np  # type: ignore
        from PIL import Image, ImageOps
    except ImportError as exc:
        raise RuntimeError(
            "缺少扫码依赖，请安装 Pillow + opencv-python 或 zxing-cpp，或直接传入官方分享链接/hash"
        ) from exc

    pil_img = Image.open(img_path).convert("RGB")
    detector = cv2.QRCodeDetector()

    def _try_arr(arr_rgb) -> Optional[str]:
        data, _, _ = detector.detectAndDecode(arr_rgb)
        if data and extract_official_qr_hash(data):
            return data.strip()
        if data:
            return data.strip()
        return None

    w, h = pil_img.size
    candidates: list[Image.Image] = [
        pil_img,
        ImageOps.invert(pil_img),
    ]
    if max(w, h) > 1600:
        scale = 1600.0 / max(w, h)
        candidates.append(pil_img.resize((int(w * scale), int(h * scale))))

    crop_boxes = [
        (0.55, 0.50, 1.00, 1.00),
        (0.65, 0.65, 1.00, 1.00),
        (0.00, 0.50, 0.45, 1.00),
        (0.55, 0.00, 1.00, 0.50),
        (0.00, 0.65, 1.00, 1.00),
        (0.00, 0.00, 0.45, 0.50),
    ]
    for rx0, ry0, rx1, ry1 in crop_boxes:
        crop = pil_img.crop((int(w * rx0), int(h * ry0), int(w * rx1), int(h * ry1)))
        cw, ch = crop.size
        if cw < 320 or ch < 320:
            crop = crop.resize((cw * 2, ch * 2), Image.Resampling.NEAREST)
        candidates.append(crop)
        candidates.append(ImageOps.invert(crop))

    for im in candidates:
        arr = np.array(im)
        hit = _try_arr(arr)
        if hit:
            return hit

    raise ValueError(f"无法从图片识别官方卡组二维码：{img_path}")


def import_deck_qr(
    source: str,
    *,
    deck_id: Optional[str] = None,
    display_name: Optional[str] = None,
    store_path: Path = DEFAULT_STORE_PATH,
    save: bool = True,
) -> dict:
    """Import an official SVWB QR screenshot, share URL, or raw hash string."""
    raw_text = source.strip()
    p = Path(raw_text)
    if p.is_file():
        raw_text = _decode_qr_image_text(p)

    repo = CardRepository.default()
    decoded = decode_official_qr_hash(raw_text, repo)

    name = (display_name or "").strip() or (deck_id or "").strip() or f"官方QR导入 ({decoded['craft']})"
    if not save:
        return {**decoded, "name": name}

    store = DeckStore(repo, store_path=store_path)
    saved = store.save_deck(
        name=name,
        craft=decoded["craft"],
        battle_format=decoded["format"],
        cards=decoded["cards"],
        deck_id=deck_id,
    )
    saved["trainable"] = decoded["trainable"]
    saved["official_hash"] = decoded["official_hash"]
    saved["official_url"] = encode_official_share_url(
        Craft[decoded["craft"]],
        decoded["format"],
        decoded["cards"],
    )
    return saved


def main() -> None:
    ap = argparse.ArgumentParser(description="Import an official Shadowverse: Worlds Beyond deck QR or share URL")
    ap.add_argument("source", help="Path to uncropped QR screenshot, shadowverse-wb.com / 163.com URL, or raw hash")
    ap.add_argument("--name", default=None, help="Optional custom saved deck id")
    ap.add_argument("--display-name", default=None, help="Display name for the imported deck")
    ap.add_argument("--store-path", type=Path, default=DEFAULT_STORE_PATH, help="DeckStore JSON output path")
    ap.add_argument("--dry-run", action="store_true", help="Decode & audit without writing saved_decks.json")
    args = ap.parse_args()

    out = import_deck_qr(
        args.source,
        deck_id=args.name,
        display_name=args.display_name,
        store_path=args.store_path,
        save=not args.dry_run,
    )
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
