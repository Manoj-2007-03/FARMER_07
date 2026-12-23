"""Lightweight multilingual RAG retriever over verified local agricultural knowledge.

Indexes existing TNAU/ICAR-aligned crop manuals, soil guidelines, and scheme entries
without external vector-DB latency or extra API costs. Returns only top-k relevant
sections with source references to ground Gemini responses.
"""

import re
from typing import Any

from app.data.crop_manuals import CROP_MANUALS
from app.data.sample_data import GOVERNMENT_SCHEMES
from app.data.soil_knowledge import SOIL_PROFILES

_STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "what", "how", "when", "where",
    "which", "are", "was", "were", "can", "will", "should", "have", "has", "about", "into",
    "enna", "epdi", "eppadi", "iruku", "irukku", "sollunga", "please", "tell", "give", "my",
    "your", "in", "on", "of", "to", "is", "it", "a", "an",
}

_INDEX: list[dict[str, Any]] | None = None


def _tokenize(text: str) -> set[str]:
    raw = re.findall(r"[\w\u0b80-\u0bff]+", (text or "").lower())
    return {tok for tok in raw if len(tok) >= 2 and tok not in _STOPWORDS}


def _build_index() -> list[dict[str, Any]]:
    docs: list[dict[str, Any]] = []

    for key, manual in CROP_MANUALS.items():
        name_en = manual.get("name_en", key.title())
        name_ta = manual.get("name_ta", name_en)
        aliases = " ".join(manual.get("aliases") or [])
        summary_en = " | ".join(
            f"{lbl}: {manual[fld]}"
            for fld, lbl in (
                ("varieties_en", "Varieties"),
                ("soil_en", "Soil"),
                ("spacing_en", "Spacing"),
                ("seed_rate_en", "Seed rate"),
                ("nutrient_en", "Nutrients"),
                ("water_en", "Water"),
                ("pest_disease_en", "Pest/Disease"),
                ("harvest_en", "Harvest"),
            )
            if manual.get(fld)
        )
        if not summary_en:
            summary_en = str(manual)[:420]
        text_for_tokens = f"{key} {name_en} {name_ta} {aliases} {summary_en}"
        docs.append({
            "id": f"crop:{key}",
            "title": f"{name_en} ({name_ta}) Cultivation Guide",
            "source": "TNAU Agritech Portal / ICAR Crop Guidelines (verified local manual)",
            "content": summary_en[:520],
            "tokens": _tokenize(text_for_tokens),
        })

    for key, soil in SOIL_PROFILES.items():
        name_en = soil.get("name_en", key.title())
        name_ta = soil.get("name_ta", name_en)
        content = " | ".join(
            f"{lbl}: {soil[fld]}"
            for fld, lbl in (
                ("ph_range", "pH"),
                ("crops_en", "Suitable crops"),
                ("management_en", "Management"),
            )
            if soil.get(fld)
        )
        if not content:
            content = str(soil)[:380]
        docs.append({
            "id": f"soil:{key}",
            "title": f"{name_en} ({name_ta})",
            "source": "ICAR / TNAU Soil Health Guidelines (verified local guide)",
            "content": content[:420],
            "tokens": _tokenize(f"{key} {name_en} {name_ta} {' '.join(soil.get('aliases') or [])} {content}"),
        })

    for key, scheme in GOVERNMENT_SCHEMES.items():
        title = scheme.get("name_en", key.upper())
        content = (
            f"Eligibility: {scheme.get('eligibility_en', '')} | "
            f"Benefit: {scheme.get('benefit_en', '')} | "
            f"How to apply: {scheme.get('apply_en', '')}"
        )
        docs.append({
            "id": f"scheme:{key}",
            "title": title,
            "source": "Govt of India / TN Agriculture Dept Scheme Summary",
            "content": content[:420],
            "tokens": _tokenize(f"{key} {title} {scheme.get('name_ta', '')} {content}"),
        })

    return docs


def retrieve_agri_context(query: str, active_crop: str | None = None, top_k: int = 2) -> list[dict[str, str]]:
    """Retrieve the top-k most relevant verified knowledge sections for a multilingual query."""
    global _INDEX
    if _INDEX is None:
        _INDEX = _build_index()

    query_tokens = _tokenize(f"{query} {active_crop or ''}")
    if not query_tokens:
        return []

    scored: list[tuple[float, dict[str, Any]]] = []
    crop_l = (active_crop or "").lower()
    for doc in _INDEX:
        overlap = len(query_tokens & doc["tokens"])
        if overlap == 0:
            continue
        score = float(overlap)
        if crop_l and crop_l in doc["id"].lower():
            score += 2.5
        scored.append((score, doc))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [
        {"title": d["title"], "source": d["source"], "content": d["content"]}
        for _s, d in scored[:top_k]
    ]


def format_rag_prompt_block(snippets: list[dict[str, str]]) -> str:
    """Compact prompt block for Gemini grounding without wasting tokens."""
    if not snippets:
        return ""
    lines = ["VERIFIED LOCAL KNOWLEDGE (cite source briefly when relevant; never invent dosages):"]
    for s in snippets:
        lines.append(f"- [{s['title']}] ({s['source']}): {s['content']}")
    return "\n".join(lines)
