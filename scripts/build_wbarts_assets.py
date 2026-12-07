"""Build compressed WBArts static assets (`deploy/wbarts_dist/`) and JS manifest (`byd_sim/web/wbarts-manifest.js`).

Source assets live in `site_assets/wbarts/`:
  - `card-art/*.png` (1,912 borderless 848x1024 PNGs) -> `deploy/wbarts_dist/card-art/*.webp` (528x638 WebP)
  - `card-back/*.png` (383 764x1024 PNG sleeves) -> `deploy/wbarts_dist/card-back/*.webp` (382x512 WebP)
  - `leader-preview/*.webp` (127), `emblem/*.webp` (866), `ui/**` (64) -> linked/copied into `deploy/wbarts_dist/`

Usage:
    python scripts/build_wbarts_assets.py
    python scripts/build_wbarts_assets.py --workers 16
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
WBARTS_SRC = ROOT / "site_assets" / "wbarts"
DEFAULT_OUT = ROOT / "deploy" / "wbarts_dist"
MANIFEST_JS = ROOT / "byd_sim" / "web" / "wbarts-manifest.js"

CLASS_ID_TO_CRAFT = {
    1: "FOREST",
    2: "SWORD",
    3: "RUNE",
    4: "DRAGON",
    5: "ABYSS",
    6: "HAVEN",
    7: "PORTAL",
}

DEFAULT_LEADER_BY_CRAFT = {
    "FOREST": "1001",
    "SWORD": "1002",
    "RUNE": "1003",
    "DRAGON": "1004",
    "ABYSS": "1005",
    "HAVEN": "1006",
    "PORTAL": "1007",
}

DEFAULT_SLEEVE_BY_CRAFT = {
    "FOREST": "200011001",
    "SWORD": "200012001",
    "RUNE": "200013001",
    "DRAGON": "200014001",
    "ABYSS": "200015001",
    "HAVEN": "200016001",
    "PORTAL": "200017001",
    "DEFAULT": "200000001",
}

STD_SLEEVE_NAMES = {
    "200000001": ("标准卡背（Worlds Beyond）", "Worlds Beyond Standard", "スタンダード（Worlds Beyond）"),
    "200011001": ("标准卡背·精灵", "Forestcraft Standard", "スタンダード・エルフ"),
    "200012001": ("标准卡背·皇家护卫", "Swordcraft Standard", "スタンダード・ロイヤル"),
    "200013001": ("标准卡背·巫师", "Runecraft Standard", "スタンダード・ウィッチ"),
    "200014001": ("标准卡背·龙族", "Dragoncraft Standard", "スタンダード・ドラゴン"),
    "200015001": ("标准卡背·梦魇", "Abysscraft Standard", "スタンダード・ナイトメア"),
    "200016001": ("标准卡背·主教", "Havencraft Standard", "スタンダード・ビショップ"),
    "200017001": ("标准卡背·超越者", "Portalcraft Standard", "スタンダード・ネメシス"),
    "300000001": ("经典卡背（Shadowverse）", "Classic Shadowverse Standard", "スタンダード（Shadowverse）"),
    "340000001": ("亚里莎（经典）", "Arisa (Classic)", "アリサ（クラシック）"),
    "340000002": ("艾莉卡（经典）", "Erika (Classic)", "エリカ（クラシック）"),
    "340000003": ("伊莎贝尔（经典）", "Isabelle (Classic)", "イザベル（クラシック）"),
    "340000004": ("罗文（经典）", "Rowen (Classic)", "ローウェン（クラシック）"),
    "340000005": ("露娜（经典）", "Luna (Classic)", "ルナ（クラシック）"),
    "340000006": ("尤里亚斯（经典）", "Urias (Classic)", "ユリアス（クラシック）"),
    "340000007": ("伊莉丝（经典）", "Eris (Classic)", "イリス（クラシック）"),
    "340000008": ("伊昂（经典）", "Yuwan (Classic)", "ユアン（クラシック）"),
}

EMBLEM_CAT_I18N = {
    "": ("其他", "Other", "その他"),
    "主战者皮肤": ("主战者皮肤", "Leaders", "リーダースキン"),
    "卡牌插画（中立）": ("卡牌插画（中立）", "Card Art (Neutral)", "カードイラスト（ニュートラル）"),
    "卡牌插画（精灵）": ("卡牌插画（精灵）", "Card Art (Forestcraft)", "カードイラスト（エルフ）"),
    "卡牌插画（皇家护卫）": ("卡牌插画（皇家护卫）", "Card Art (Swordcraft)", "カードイラスト（ロイヤル）"),
    "卡牌插画（巫师）": ("卡牌插画（巫师）", "Card Art (Runecraft)", "カードイラスト（ウィッチ）"),
    "卡牌插画（龙族）": ("卡牌插画（龙族）", "Card Art (Dragoncraft)", "カードイラスト（ドラゴン）"),
    "卡牌插画（梦魇）": ("卡牌插画（梦魇）", "Card Art (Abysscraft)", "カードイラスト（ナイトメア）"),
    "卡牌插画（主教）": ("卡牌插画（主教）", "Card Art (Havencraft)", "カードイラスト（ビショップ）"),
    "卡牌插画（超越者）": ("卡牌插画（超越者）", "Card Art (Portalcraft)", "カードイラスト（ネメシス）"),
    "剧情": ("剧情", "Story", "ストーリー"),
    "活动": ("活动", "Events", "イベント"),
    "联动": ("联动", "Collaborations", "コラボレーション"),
    "赛事": ("赛事", "Tournaments", "大会"),
    "其他": ("其他", "Other", "その他"),
}

_RUBY_RE = re.compile(r'<rub="[^"]*">|</rub>')


def _clean_text(raw: str) -> str:
    return _RUBY_RE.sub("", str(raw or "")).strip()


def _link_or_copy(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists() and dst.stat().st_size == src.stat().st_size:
        return
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def _transcode_webp(task: tuple[Path, Path, tuple[int, int]]) -> int:
    src, dst, size = task
    if dst.exists() and dst.stat().st_size > 0:
        return 0
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp.webp")
    with Image.open(src) as im:
        conv = im.convert("RGBA") if "A" in im.getbands() else im.convert("RGB")
        if conv.size != size:
            conv = conv.resize(size, Image.Resampling.LANCZOS)
        conv.save(tmp, format="WEBP", quality=82, method=4)
    tmp.replace(dst)
    return 1


def _sync_static_tree(src_dir: Path, dst_dir: Path) -> int:
    count = 0
    for root, _, files in os.walk(src_dir):
        rel = Path(root).relative_to(src_dir)
        out_root = dst_dir / rel
        for fn in files:
            _link_or_copy(Path(root) / fn, out_root / fn)
            count += 1
    return count


def build_wbarts_manifest(src_root: Path = WBARTS_SRC, out_js: Path = MANIFEST_JS) -> dict:
    idx_dir = src_root / "index"
    art_stems = {p.stem for p in (src_root / "card-art").glob("*.png")}
    cb_stems = {p.stem for p in (src_root / "card-back").glob("*.png")}
    prev_stems = {p.stem for p in (src_root / "leader-preview").glob("*.webp")}
    emblem_stems = sorted(p.stem for p in (src_root / "emblem").glob("*.webp"))

    cards_core = json.loads((idx_dir / "cards_core.json").read_text(encoding="utf-8"))
    card_by_id: dict[int, dict] = {}
    cards_map: dict[str, list] = {}

    for c in cards_core:
        cid = int(c["card_id"])
        card_by_id[cid] = c
        rarity = int(c.get("rarity") or 1)
        tex = c.get("textures") or {}
        evo_stem = Path(tex["evo"]).stem if tex.get("evo") else f"{cid}1"
        has_evo = 1 if evo_stem in art_stems else 0
        skins = []
        for sk in ("skin1", "skin1e", "skin2", "skin2e"):
            if tex.get(sk):
                s_stem = Path(tex[sk]).stem
                if s_stem in art_stems:
                    skins.append(s_stem)
        entry: list = [rarity, has_evo]
        if skins:
            entry.extend(skins)
        cards_map[str(cid)] = entry

    # Parse leader skins by craft (keeping kind == 'class' or unique previewSourceId)
    leaders_raw = json.loads((idx_dir / "leader_skin_index.json").read_text(encoding="utf-8"))
    leaders_by_craft: dict[str, dict[str, dict]] = {cr: {} for cr in CLASS_ID_TO_CRAFT.values()}
    for item in leaders_raw:
        lc = item.get("leaderClass")
        if lc not in CLASS_ID_TO_CRAFT:
            continue
        craft = CLASS_ID_TO_CRAFT[lc]
        nid = str(item.get("numId") or "")
        p_src = str(item.get("previewSourceId") or nid)
        preview_id = p_src if p_src in prev_stems else (nid if nid in prev_stems else "")
        if not preview_id:
            continue
        names = item.get("names") or {}
        chs = _clean_text(names.get("chs") or item.get("name") or preview_id)
        eng = _clean_text(names.get("eng") or item.get("name") or chs)
        jpn = _clean_text(names.get("jpn") or item.get("name") or chs)
        prev_rec = leaders_by_craft[craft].get(preview_id)
        if prev_rec is None or item.get("kind") == "class":
            leaders_by_craft[craft][preview_id] = {
                "id": preview_id,
                "numId": int(preview_id) if preview_id.isdigit() else 999999,
                "kind": item.get("kind") or "class",
                "chs": chs,
                "en": eng,
                "ja": jpn,
            }

    leaders_out: dict[str, list[dict]] = {}
    for craft, dmap in leaders_by_craft.items():
        def_id = DEFAULT_LEADER_BY_CRAFT[craft]
        sorted_vals = sorted(
            dmap.values(),
            key=lambda r: (0 if r["id"] == def_id else 1, 0 if 1100 <= r["numId"] < 1200 else 1, r["numId"]),
        )
        leaders_out[craft] = [
            {"id": r["id"], "chs": r["chs"], "en": r["en"], "ja": r["ja"]}
            for r in sorted_vals
        ]

    # Parse sleeves present on disk
    sleeves_raw = json.loads((idx_dir / "sleeve_index.json").read_text(encoding="utf-8"))
    cat_priority = {1: 0, 700: 1, 500: 2, 800: 3, 400: 4, 300: 5, 900: 6, 910: 7, 600: 8}
    sleeves_out = []
    for s in sleeves_raw:
        sid = str(s["sleeve_id"])
        if sid not in cb_stems:
            continue
        cat = int(s.get("category") or 0)
        cat_chs = str(s.get("category_name_chs") or "")
        cat_eng = str(s.get("category_name_eng") or cat_chs)
        cat_jpn = str(s.get("category_name_jpn") or cat_chs)
        raw_jpn = _clean_text(s.get("name_jpn") or sid)
        if sid in STD_SLEEVE_NAMES:
            n_chs, n_eng, n_jpn = STD_SLEEVE_NAMES[sid]
        else:
            n_chs, n_eng, n_jpn = raw_jpn, raw_jpn, raw_jpn
            # Enrich card-art sleeve names from cards_core when ID prefix matches card_id
            if len(sid) == 9 and sid[:8].isdigit():
                card_hit = card_by_id.get(int(sid[:8]))
                if card_hit:
                    evo_sfx_c = "·进化" if sid[-1] in ("1", "3", "5") else ""
                    evo_sfx_e = " (Evolved)" if sid[-1] in ("1", "3", "5") else ""
                    style_c = "（异画）" if sid[-1] in ("2", "3", "4", "5") else ""
                    style_e = " (Alt)" if sid[-1] in ("2", "3", "4", "5") else ""
                    n_chs = _clean_text(card_hit.get("name_chs")) + evo_sfx_c + style_c
                    n_eng = _clean_text(card_hit.get("name_eng")) + evo_sfx_e + style_e
        sleeves_out.append({
            "id": sid,
            "cat": cat,
            "catChs": cat_chs,
            "catEn": cat_eng,
            "catJa": cat_jpn,
            "chs": n_chs,
            "en": n_eng,
            "ja": n_jpn,
            "_sort": (cat_priority.get(cat, 20), int(sid) if sid.isdigit() else 0),
        })
    sleeves_out.sort(key=lambda r: r.pop("_sort"))

    # Parse emblems present on disk
    emblems_txt = (idx_dir / "emblems.js").read_text(encoding="utf-8")
    m = re.search(r"const\s+EMBLEMS\s*=\s*(\[.*\]);", emblems_txt, re.DOTALL)
    emblems_raw = json.loads(m.group(1)) if m else []
    emblem_set = set(emblem_stems)
    emblems_out = []
    seen_emb = set()
    for e in emblems_raw:
        eid = str(e["id"])
        if eid not in emblem_set or eid in seen_emb:
            continue
        seen_emb.add(eid)
        cat_raw = str(e.get("cat") or "")
        c_chs, c_en, c_ja = EMBLEM_CAT_I18N.get(cat_raw, (cat_raw or "其他", cat_raw or "Other", cat_raw or "その他"))
        nm = e.get("n") or {}
        emblems_out.append({
            "id": eid,
            "cat": c_chs,
            "catEn": c_en,
            "catJa": c_ja,
            "chs": _clean_text(nm.get("chs") or eid),
            "en": _clean_text(nm.get("eng") or nm.get("chs") or eid),
            "ja": _clean_text(nm.get("jpn") or nm.get("chs") or eid),
        })

    manifest_data = {
        "cards": cards_map,
        "emblemIds": emblem_stems,
        "leaders": leaders_out,
        "defaultLeaderByCraft": DEFAULT_LEADER_BY_CRAFT,
        "defaultSleeveByCraft": DEFAULT_SLEEVE_BY_CRAFT,
        "sleeves": sleeves_out,
        "emblems": emblems_out,
    }

    js_source = (
        "/* Auto-generated WBArts asset manifest & helpers by scripts/build_wbarts_assets.py */\n"
        "(function () {\n"
        '  "use strict";\n'
        '  const BASE = "/wbarts";\n'
        f"  const DATA = {json.dumps(manifest_data, ensure_ascii=False, separators=(',', ':'))};\n"
        '  const RARITIES = ["bronze", "bronze", "silver", "gold", "legend"];\n'
        '  const CLASS_IDX = { NEUTRAL: 0, FOREST: 1, SWORD: 2, RUNE: 3, DRAGON: 4, ABYSS: 5, HAVEN: 6, PORTAL: 7 };\n'
        "  const EMBLEM_SET = new Set(DATA.emblemIds || []);\n"
        "  const SLEEVE_BY_ID = new Map((DATA.sleeves || []).map((s) => [s.id, s]));\n"
        "  const EMBLEM_BY_ID = new Map((DATA.emblems || []).map((e) => [e.id, e]));\n"
        "\n"
        "  function normCraft(c) {\n"
        '    return String(c || "PORTAL").toUpperCase();\n'
        "  }\n"
        "\n"
        "  function cardArt(baseId, evolved = false) {\n"
        "    const id = Number(baseId);\n"
        "    const rec = DATA.cards[id];\n"
        '    const suffix = evolved && (!rec || rec[1]) ? "1" : "0";\n'
        "    return `${BASE}/card-art/${id}${suffix}.webp`;\n"
        "  }\n"
        "\n"
        "  function cardRarity(baseId) {\n"
        "    const rec = DATA.cards[Number(baseId)];\n"
        '    return RARITIES[rec ? rec[0] : 1] || "bronze";\n'
        "  }\n"
        "\n"
        "  function frame2d(cardType, baseId) {\n"
        '    const ct = String(cardType || "FOLLOWER").toUpperCase();\n'
        '    const typeSlug = ct === "FOLLOWER" ? "follower" : ct === "SPELL" ? "spell" : "amulet";\n'
        "    const raritySlug = cardRarity(baseId);\n"
        "    return `${BASE}/ui/frames/frame2d_${typeSlug}_${raritySlug}.png`;\n"
        "  }\n"
        "\n"
        "  function crestArt(artBaseId) {\n"
        "    const id = Number(artBaseId);\n"
        "    if (EMBLEM_SET.has(`${id}0`)) return `${BASE}/emblem/${id}0.webp`;\n"
        "    if (EMBLEM_SET.has(`${id}1`)) return `${BASE}/emblem/${id}1.webp`;\n"
        "    return cardArt(id, false);\n"
        "  }\n"
        "\n"
        "  function emblemUrl(emblemId) {\n"
        '    const s = String(emblemId || "").trim();\n'
        '    return s && EMBLEM_SET.has(s) ? `${BASE}/emblem/${s}.webp` : "";\n'
        "  }\n"
        "\n"
        "  function cardBackUrl(sleeveId, craft) {\n"
        '    const s = String(sleeveId || "").trim();\n'
        '    if (s && s !== "auto" && SLEEVE_BY_ID.has(s)) return `${BASE}/card-back/${s}.webp`;\n'
        '    const def = DATA.defaultSleeveByCraft[normCraft(craft)] || DATA.defaultSleeveByCraft.DEFAULT || "200000001";\n'
        "    return `${BASE}/card-back/${def}.webp`;\n"
        "  }\n"
        "\n"
        "  function leaderInfo(craft, leaderId) {\n"
        "    const list = DATA.leaders[normCraft(craft)] || [];\n"
        '    const lid = String(leaderId || "").trim();\n'
        "    if (lid) {\n"
        "      const hit = list.find((l) => l.id === lid);\n"
        "      if (hit) return hit;\n"
        "    }\n"
        "    const defId = DATA.defaultLeaderByCraft[normCraft(craft)];\n"
        "    return list.find((l) => l.id === defId) || list[0] || { id: defId || '1007', chs: '', en: '', ja: '' };\n"
        "  }\n"
        "\n"
        "  function leaderPortraitUrl(craft, leaderId) {\n"
        "    const info = leaderInfo(craft, leaderId);\n"
        "    return `${BASE}/leader-preview/${info.id}.webp`;\n"
        "  }\n"
        "\n"
        "  function classIconUrl(craft) {\n"
        "    const idx = CLASS_IDX[normCraft(craft)] ?? 0;\n"
        "    return `${BASE}/ui/class_icons/card2d_class_icon_${idx}.png`;\n"
        "  }\n"
        "\n"
        "  window.SVWbArts = {\n"
        "    BASE,\n"
        "    cards: DATA.cards,\n"
        "    leaders: DATA.leaders,\n"
        "    sleeves: DATA.sleeves,\n"
        "    emblems: DATA.emblems,\n"
        "    emblemById: EMBLEM_BY_ID,\n"
        "    sleeveById: SLEEVE_BY_ID,\n"
        "    defaultLeaderByCraft: DATA.defaultLeaderByCraft,\n"
        "    defaultSleeveByCraft: DATA.defaultSleeveByCraft,\n"
        "    hasCardArt: (baseId) => Boolean(DATA.cards[Number(baseId)]),\n"
        "    cardRarity,\n"
        "    cardArt,\n"
        "    frame2d,\n"
        "    crestArt,\n"
        "    emblemUrl,\n"
        "    cardBackUrl,\n"
        "    leaderInfo,\n"
        "    leaderPortraitUrl,\n"
        "    classIconUrl,\n"
        "  };\n"
        "})();\n"
    )
    out_js.parent.mkdir(parents=True, exist_ok=True)
    out_js.write_text(js_source, encoding="utf-8")
    return {
        "cards": len(cards_map),
        "leaders": sum(len(v) for v in leaders_out.values()),
        "sleeves": len(sleeves_out),
        "emblems": len(emblems_out),
        "js_kb": len(js_source.encode("utf-8")) / 1024,
    }


def build_wbarts_assets(
    src_root: Path = WBARTS_SRC,
    out_dir: Path = DEFAULT_OUT,
    *,
    workers: int | None = None,
) -> dict:
    if not src_root.is_dir():
        raise FileNotFoundError(f"WBArts source directory not found: {src_root}")
    t0 = time.perf_counter()
    max_workers = workers or min(16, (os.cpu_count() or 8))

    art_tasks = [
        (p, out_dir / "card-art" / f"{p.stem}.webp", (528, 638))
        for p in sorted((src_root / "card-art").glob("*.png"))
    ]
    cb_tasks = [
        (p, out_dir / "card-back" / f"{p.stem}.webp", (382, 512))
        for p in sorted((src_root / "card-back").glob("*.png"))
    ]
    all_tasks = art_tasks + cb_tasks

    transcoded = 0
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        for res in pool.map(_transcode_webp, all_tasks):
            transcoded += res

    n_prev = _sync_static_tree(src_root / "leader-preview", out_dir / "leader-preview")
    n_emb = _sync_static_tree(src_root / "emblem", out_dir / "emblem")
    n_ui = _sync_static_tree(src_root / "ui", out_dir / "ui")
    manifest_stats = build_wbarts_manifest(src_root, MANIFEST_JS)

    dt = time.perf_counter() - t0
    total_files = len(art_tasks) + len(cb_tasks) + n_prev + n_emb + n_ui
    print(
        f"[WBARTS] card-art={len(art_tasks)}, card-back={len(cb_tasks)} (transcoded {transcoded}), "
        f"leader-preview={n_prev}, emblem={n_emb}, ui={n_ui} -> total={total_files} files in {dt:.1f}s"
    )
    print(
        f"[WBARTS] manifest cards={manifest_stats['cards']}, leaders={manifest_stats['leaders']}, "
        f"sleeves={manifest_stats['sleeves']}, emblems={manifest_stats['emblems']} -> {MANIFEST_JS} ({manifest_stats['js_kb']:.1f} KB)"
    )
    return {"total_files": total_files, **manifest_stats}


def main() -> None:
    parser = argparse.ArgumentParser(description="Build compressed WBArts assets & JS manifest")
    parser.add_argument("--src", type=Path, default=WBARTS_SRC)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--workers", type=int, default=None)
    args = parser.parse_args()
    build_wbarts_assets(args.src, args.out, workers=args.workers)


if __name__ == "__main__":
    main()
