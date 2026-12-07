"""Assemble the Cloudflare Workers + Static Assets output directory (`deploy/cf_dist/`).

Includes:
  - Static frontend (`byd_sim/web/**`)
  - 3-language compressed WebP card assets (`deploy/stellar_assets/**` -> `deploy/cf_dist/card_assets/**`)
  - Pre-rendered `/api/cards` and `/api/config` JSON payloads under `_cf_data/`
  - Compact `card_meta.json` runtime dictionary for `cloudflare/worker.js`

Usage:
    python scripts/build_cloudflare_site.py
    python scripts/build_cloudflare_site.py --out deploy/cf_dist
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from byd_sim.cards import PRESET_DECKS  # noqa: E402
from byd_sim.data import (  # noqa: E402
    CRAFT_LABELS,
    LANG_IMG_FOLDER,
    TRIBE_CN,
    CardRepository,
    Craft,
)
from byd_sim.decks import PLAYABLE_CRAFTS, _make_short_code, _pick_default_cover, normalize_card_list  # noqa: E402
from byd_sim.swb_adapter import swb_card_ids  # noqa: E402
from byd_sim.server import (  # noqa: E402
    FORMAT_LABELS,
    KEYWORD_LABELS,
    PRESET_NAME_LABELS,
    ServerRuntime,
    build_cards_catalog_bytes,
)

WEB_DIR = ROOT / "byd_sim" / "web"
STELLAR_ASSETS_DIR = ROOT / "deploy" / "stellar_assets"
WBARTS_DIST_DIR = ROOT / "deploy" / "wbarts_dist"
DEFAULT_OUT = ROOT / "deploy" / "cf_dist"


def _copy_or_link_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _sync_tree(src_dir: Path, dst_dir: Path, *, use_hardlink: bool = False) -> int:
    count = 0
    for root, _, files in os.walk(src_dir):
        rel = Path(root).relative_to(src_dir)
        out_root = dst_dir / rel
        out_root.mkdir(parents=True, exist_ok=True)
        for fn in files:
            s = Path(root) / fn
            d = out_root / fn
            if use_hardlink:
                _copy_or_link_file(s, d)
            else:
                shutil.copy2(s, d)
            count += 1
    return count


def build_card_meta_payload() -> dict:
    repos = {lg: CardRepository.for_lang(lg) for lg in ("chs", "en", "ja")}
    base_repo = repos["chs"]

    all_ids: set[int] = set()
    for r in repos.values():
        for c in r.all_cards():
            all_ids.add(int(c.base_id))

    cards_meta: dict[str, dict] = {}
    swb_set = swb_card_ids()
    for bid in sorted(all_ids):
        c_chs = repos["chs"].maybe_get(bid)
        c_en = repos["en"].maybe_get(bid)
        c_ja = repos["ja"].maybe_get(bid)
        ref = c_chs or c_en or c_ja
        if ref is None:
            continue

        se_list = [
            {
                "t": int(se.get("specific_effect_type") or 0),
                "id": int(se.get("card_id") or 0),
            }
            for se in (ref.specific_effects or ())
            if se.get("card_id") is not None
        ]
        style_list = [
            {
                "h": str(st.get("hash") or ""),
                "eh": str(st.get("evo_hash") or ""),
            }
            for st in (ref.style_cards or ())
        ]
        hashes_by_lang = {}
        for lg, cr_obj in (("chs", c_chs), ("en", c_en), ("ja", c_ja)):
            if cr_obj is not None:
                hm = cr_obj.img_hashes()
                compact_h = {k: v for k, v in hm.items() if v}
                if compact_h:
                    hashes_by_lang[lg] = compact_h

        rec: dict = {
            "ct": ref.card_type.name,
            "cr": ref.craft.name,
            "cid": int(ref.craft),
            "c": int(ref.cost),
            "r": int(ref.rarity),
            "dl": bool(ref.is_deck_legal),
            "rot": bool(ref.is_include_rotation),
            "set": int(ref.card_set_id),
            "max": int(ref.deck_enabled_num),
            "tr": [int(t) for t in ref.tribes],
            "ch": int(ref.chant_count),
            "tok": bool(ref.is_token),
            "sc": bool(bid in swb_set),
            "n": {
                "chs": c_chs.name if c_chs else ref.name,
                "en": c_en.name if c_en else ref.name,
                "ja": c_ja.name if c_ja else ref.name,
            },
            "sk": {
                "chs": c_chs.skill_text if c_chs else "",
                "en": c_en.skill_text if c_en else "",
                "ja": c_ja.skill_text if c_ja else "",
            },
        }
        if ref.reprint_group_id:
            rec["rg"] = int(ref.reprint_group_id)
        if se_list:
            rec["se"] = se_list
        if style_list:
            rec["st"] = style_list
        if hashes_by_lang:
            rec["ih"] = hashes_by_lang
        if ref.image_url:
            rec["iu"] = ref.image_url
        cards_meta[str(bid)] = rec

    presets_out = []
    for pid, d in PRESET_DECKS.items():
        norm_cards = normalize_card_list(list(d["cards"]), base_repo)
        all_rot = all(
            (base_repo.maybe_get(bid) is not None and base_repo.get(bid).is_include_rotation)
            for bid in norm_cards
        )
        fmt = "rotation" if all_rot else "unlimited"
        presets_out.append({
            "id": pid,
            "name": d["name"],
            "names": {
                lg: PRESET_NAME_LABELS.get(lg, PRESET_NAME_LABELS["chs"]).get(pid, d["name"])
                for lg in ("chs", "en", "ja")
            },
            "craft": d["craft"].name,
            "craft_id": int(d["craft"]),
            "format": fmt,
            "cards": norm_cards,
            "cover_card_id": _pick_default_cover(norm_cards, base_repo),
            "short_code": _make_short_code(f"preset:{pid}", set()),
        })

    craft_labels_out = {
        lg: {cr.name: label for cr, label in mp.items()}
        for lg, mp in CRAFT_LABELS.items()
    }
    tribe_labels_out = {
        "chs": {str(k): v for k, v in TRIBE_CN.items() if v},
        "en": {str(k): v for k, v in repos["en"].tribe_names.items() if v},
        "ja": {str(k): v for k, v in repos["ja"].tribe_names.items() if v},
    }

    return {
        "playable_crafts": [cr.name for cr in PLAYABLE_CRAFTS],
        "craft_names_by_id": [Craft(i).name for i in range(8)],
        "craft_labels": craft_labels_out,
        "format_labels": FORMAT_LABELS,
        "keyword_labels": KEYWORD_LABELS,
        "tribe_labels": tribe_labels_out,
        "img_folder": LANG_IMG_FOLDER,
        "presets": presets_out,
        "cards": cards_meta,
    }


def compute_cf_manifest(dist_dir: Path) -> dict[str, dict[str, object]]:
    """Compute Cloudflare Workers Static Assets manifest: { '/path': { hash, size } }."""
    manifest: dict[str, dict[str, object]] = {}
    for root, _, files in os.walk(dist_dir):
        for fn in sorted(files):
            fp = Path(root) / fn
            rel = fp.relative_to(dist_dir).as_posix()
            raw = fp.read_bytes()
            ext = fp.suffix[1:] if fp.suffix.startswith(".") else ""
            # Direct Upload formula: sha256(base64(bytes) + extWithoutDot).slice(0, 32)
            import base64
            b64 = base64.b64encode(raw).decode("ascii")
            digest = hashlib.sha256((b64 + ext).encode("utf-8")).hexdigest()[:32]
            manifest["/" + rel] = {"hash": digest, "size": len(raw)}
    return manifest


def main() -> None:
    ap = argparse.ArgumentParser(description="Build Cloudflare Workers Static Assets dist folder")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--no-assets", action="store_true", help="Skip copying 13,503 WebP card assets")
    ap.add_argument("--manifest", type=Path, default=ROOT / "deploy" / "cf_manifest.json")
    args = ap.parse_args()

    t0 = time.time()
    out_dir = args.out.resolve()
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    web_cnt = _sync_tree(WEB_DIR, out_dir, use_hardlink=False)
    print(f"[CF-BUILD] Copied {web_cnt} web files -> {out_dir}")

    assets_cnt = 0
    if not args.no_assets and STELLAR_ASSETS_DIR.is_dir():
        assets_cnt = _sync_tree(STELLAR_ASSETS_DIR, out_dir / "card_assets", use_hardlink=True)
        print(f"[CF-BUILD] Linked {assets_cnt} WebP card assets -> {out_dir / 'card_assets'}")

    wb_cnt = 0
    if not args.no_assets:
        if not WBARTS_DIST_DIR.is_dir():
            from scripts.build_wbarts_assets import build_wbarts_assets
            build_wbarts_assets()
        if WBARTS_DIST_DIR.is_dir():
            wb_cnt = _sync_tree(WBARTS_DIST_DIR, out_dir / "wbarts", use_hardlink=True)
            print(f"[CF-BUILD] Linked {wb_cnt} WBArts assets -> {out_dir / 'wbarts'}")

    cf_data_dir = out_dir / "_cf_data"
    cf_data_dir.mkdir(parents=True, exist_ok=True)

    rt = ServerRuntime(card_img_base_url="/card_assets", card_img_ext="webp", cloud_mode=True)
    for lg in ("chs", "en", "ja"):
        cards_bytes = build_cards_catalog_bytes(CardRepository.for_lang(lg))
        (cf_data_dir / f"cards_{lg}.json").write_bytes(cards_bytes)
        cfg_bytes = json.dumps(rt.config_payload(lg), ensure_ascii=False).encode("utf-8")
        (cf_data_dir / f"config_{lg}.json").write_bytes(cfg_bytes)
        print(f"[CF-BUILD] Generated _cf_data/{{cards,config}}_{lg}.json ({len(cards_bytes)/1024:.1f} KB)")

    meta = build_card_meta_payload()
    meta_bytes = json.dumps(meta, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    (cf_data_dir / "card_meta.json").write_bytes(meta_bytes)
    print(f"[CF-BUILD] Generated _cf_data/card_meta.json ({len(meta_bytes)/1024:.1f} KB, {len(meta['cards'])} cards, {len(meta['presets'])} presets)")

    manifest = compute_cf_manifest(out_dir)
    if len(manifest) >= 20000:
        raise RuntimeError(f"Cloudflare Free asset file limit (20000) exceeded: {len(manifest)}")
    args.manifest.parent.mkdir(parents=True, exist_ok=True)
    args.manifest.write_text(json.dumps(manifest, separators=(",", ":")), encoding="utf-8")
    total_bytes = sum(int(v["size"]) for v in manifest.values())
    print(f"[CF-BUILD] Wrote manifest: {len(manifest)} files ({total_bytes/1024/1024:.1f} MB) -> {args.manifest} in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
