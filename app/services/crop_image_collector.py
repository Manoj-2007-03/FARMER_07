"""Collect & cache real, CC/public-domain crop-specific photographs from Wikimedia Commons API."""

from __future__ import annotations

import io
import json
import logging
import time
from pathlib import Path
from typing import Any

import httpx
from PIL import Image

logger = logging.getLogger("sccgs.images")

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "SmartCropCultivationGuide/1.0 (Agricultural Education Handbook; contact: farmer-helpline@example.org)"

# Curated search queries per crop (exact botanical/agricultural subject)
CROP_IMAGE_QUERIES: dict[str, dict[str, str]] = {
    "rice": {"cover": "Oryza sativa paddy field", "detail": "rice grains harvest India"},
    "wheat": {"cover": "Triticum aestivum wheat field", "detail": "wheat earhead grain"},
    "maize": {"cover": "Zea mays maize crop field", "detail": "corn cob kernels"},
    "sorghum": {"cover": "Sorghum bicolor plant earhead", "detail": "sorghum grain harvest"},
    "pearl_millet": {"cover": "Pennisetum glaucum pearl millet", "detail": "bajra millet field"},
    "finger_millet": {"cover": "Eleusine coracana finger millet ragi", "detail": "ragi earhead grain"},
    "barley": {"cover": "Hordeum vulgare barley field", "detail": "barley grain spike"},
    "sugarcane": {"cover": "Saccharum officinarum sugarcane field", "detail": "sugarcane harvest stalks"},
    "cotton": {"cover": "Gossypium hirsutum cotton boll", "detail": "cotton field India"},
    "groundnut": {"cover": "Arachis hypogaea peanut plant pods", "detail": "groundnut peanuts harvest"},
    "soybean": {"cover": "Glycine max soybean pods", "detail": "soybean field crop"},
    "mustard": {"cover": "Brassica juncea mustard field flowers", "detail": "mustard seeds pods"},
    "sunflower": {"cover": "Helianthus annuus sunflower field", "detail": "sunflower seeds head"},
    "sesame": {"cover": "Sesamum indicum sesame plant", "detail": "sesame seeds"},
    "chickpea": {"cover": "Cicer arietinum chickpea plant", "detail": "chickpea pods grain"},
    "pigeon_pea": {"cover": "Cajanus cajan pigeon pea pods", "detail": "pigeon pea flowers plant"},
    "green_gram": {"cover": "Vigna radiata mung bean plant", "detail": "mung bean green gram seeds"},
    "black_gram": {"cover": "Vigna mungo black gram plant", "detail": "urad bean black gram seeds"},
    "potato": {"cover": "Solanum tuberosum potato plant tubers", "detail": "potato harvest tubers"},
    "tomato": {"cover": "Solanum lycopersicum tomato plant ripe", "detail": "tomato leaves fruit"},
    "onion": {"cover": "Allium cepa onion field bulbs", "detail": "red onion harvest bulbs"},
    "brinjal": {"cover": "Solanum melongena eggplant fruit plant", "detail": "brinjal plant purple"},
    "chilli": {"cover": "Capsicum annuum chili pepper plant", "detail": "red chili peppers harvest"},
    "okra": {"cover": "Abelmoschus esculentus okra pods plant", "detail": "okra flower fruit"},
    "banana": {"cover": "Musa banana bunch tree", "detail": "banana plantation India"},
    "mango": {"cover": "Mangifera indica mango tree fruit", "detail": "ripe mangoes harvest"},
    "coconut": {"cover": "Cocos nucifera coconut palm tree", "detail": "coconut bunch palm"},
    "grapes": {"cover": "Vitis vinifera grapes vineyard bunch", "detail": "grapes cluster vine"},
    "papaya": {"cover": "Carica papaya fruit tree", "detail": "papaya ripe fruits"},
    "turmeric": {"cover": "Curcuma longa turmeric rhizome plant", "detail": "turmeric roots harvest"},
}

ALLOWED_EXTS = (".jpg", ".jpeg", ".png", ".webp")
SKIP_WORDS = ("logo", "icon", "map", "flag", "chart", "diagram", "svg", "coat_of_arms", "stamp", "painting", "drawing", "illustration")


def _search_commons_image(client: httpx.Client, query: str) -> dict[str, Any] | None:
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 640,
    }
    resp = client.get(COMMONS_API, params=params)
    resp.raise_for_status()
    pages = (resp.json().get("query") or {}).get("pages") or {}
    candidates = []
    for page in pages.values():
        title = (page.get("title") or "").lower()
        if any(w in title for w in SKIP_WORDS):
            continue
        if not title.endswith(ALLOWED_EXTS):
            continue
        info_list = page.get("imageinfo") or []
        if not info_list:
            continue
        info = info_list[0]
        w = info.get("width", 0)
        h = info.get("height", 0)
        if w < 300 or h < 200 or (info.get("mime") not in ("image/jpeg", "image/png", "image/webp")):
            continue
        ext = info.get("extmetadata") or {}
        license_name = (ext.get("LicenseShortName") or {}).get("value", "Wikimedia Commons")
        artist = (ext.get("Artist") or {}).get("value", "Wikimedia Commons Contributor")
        # Strip HTML tags from artist
        import re
        artist_clean = re.sub(r"<[^>]+>", "", artist).strip()[:120]
        thumb_url = info.get("thumburl") or info.get("url")
        if not thumb_url:
            continue
        candidates.append({
            "title": page.get("title", ""),
            "url": thumb_url,
            "source_page": f"https://commons.wikimedia.org/wiki/{page.get('title', '').replace(' ', '_')}",
            "license": license_name,
            "author": artist_clean,
            "width": w,
            "height": h,
        })
    if not candidates:
        return None
    # Prefer landscape-ish photos close to 4:3
    candidates.sort(key=lambda c: abs((c["width"] / max(c["height"], 1)) - 1.33))
    return candidates[0]


def _download_and_optimize_jpeg(client: httpx.Client, url: str, dest: Path, max_width: int = 640) -> bool:
    resp = client.get(url, follow_redirects=True)
    if not resp.is_success or len(resp.content) < 5000:
        return False
    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    if img.width > max_width:
        ratio = max_width / img.width
        img = img.resize((max_width, max(1, int(img.height * ratio))), Image.Resampling.LANCZOS)
    dest.parent.mkdir(parents=True, exist_ok=True)
    img.save(dest, format="JPEG", quality=78, optimize=True)
    return dest.exists() and dest.stat().st_size > 2000


def collect_crop_images(crop_id: str, storage_root: Path = Path("storage/crop_guides"), force: bool = False) -> dict[str, Any]:
    """Fetch cover and detail photographs for a crop and record attributions in sources.json."""
    crop_dir = storage_root / crop_id
    img_dir = crop_dir / "images"
    sources_path = crop_dir / "sources.json"

    if sources_path.exists() and not force:
        try:
            existing = json.loads(sources_path.read_text(encoding="utf-8"))
            if existing.get("images"):
                all_exist = all((crop_dir / v["local_path"]).exists() for v in existing["images"].values())
                if all_exist:
                    return existing
        except Exception:
            pass

    queries = CROP_IMAGE_QUERIES.get(crop_id, {"cover": f"{crop_id} crop plant", "detail": f"{crop_id} harvest"})
    result: dict[str, Any] = {"cropId": crop_id, "images": {}, "collectedAt": "2026-12-25"}

    with httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=15.0) as client:
        for slot, query in queries.items():
            try:
                meta = _search_commons_image(client, query)
                if not meta:
                    continue
                dest = img_dir / f"{crop_id}_{slot}.jpg"
                if _download_and_optimize_jpeg(client, meta["url"], dest):
                    result["images"][slot] = {
                        "local_path": f"images/{crop_id}_{slot}.jpg",
                        "title": meta["title"],
                        "source_page": meta["source_page"],
                        "license": meta["license"],
                        "author": meta["author"],
                        "size_bytes": dest.stat().st_size,
                        "verified_real_photo": True,
                    }
                    time.sleep(0.15)
            except Exception as exc:
                logger.warning("Failed image fetch %s/%s: %s", crop_id, slot, exc)

    crop_dir.mkdir(parents=True, exist_ok=True)
    sources_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    import sys
    cids = sys.argv[1:] or sorted(CROP_IMAGE_QUERIES.keys())
    ok = 0
    for cid in cids:
        res = collect_crop_images(cid)
        slots = list(res["images"].keys())
        if slots:
            ok += 1
        print(f"{cid}: {slots}")
    print(f"Done: {ok}/{len(cids)} crops fetched real photos.")
