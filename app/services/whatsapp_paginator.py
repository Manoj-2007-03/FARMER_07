"""Universal 8 + 2 WhatsApp Interactive List Pagination System.

Rules:
- Strictly <= 10 selectable rows per WhatsApp Interactive List page.
- Up to 8 actual selectable options per page (per_page = 8).
- Last up to 2 positions reserved exclusively for pagination when needed:
  - Position 9: ➡️ அடுத்த பக்கம் (Next Page) — only when more options follow
  - Position 10: ⬅️ முந்தைய பக்கம் (Previous Page) — only when page > 0
- If total options <= 8: no pagination rows are shown.
- Single Interactive List message per page (no duplicate/extra navigation messages).
"""

import math
from typing import Any

from app.services.whatsapp_client import send_whatsapp_list


def compute_pagination(items: list[dict[str, Any]], page: int = 0) -> dict[str, Any]:
    total = len(items)
    per_page = 8
    total_pages = max(1, math.ceil(total / per_page))
    safe_page = max(0, min(page, total_pages - 1))
    start = safe_page * per_page
    end = min(start + per_page, total)
    return {
        "mode": "list",
        "page": safe_page,
        "total_pages": total_pages,
        "start_idx": start,
        "slice": items[start:end],
    }


async def send_universal_menu(
    sender: str,
    lang: str,
    items: list[dict[str, Any]],
    page: int,
    title_en: str,
    title_ta: str,
    button_label_en: str,
    button_label_ta: str,
    include_back: bool = True,
    include_main: bool = True,
) -> dict[str, Any]:
    """Send a single WhatsApp Interactive List with 8 choices + up to 2 reserved pagination rows."""
    is_ta = lang == "ta"
    pg = compute_pagination(items, page=page)
    cur_p = pg["page"] + 1
    tot_p = pg["total_pages"]

    rows = [
        {
            "id": it["id"],
            "title": ((it.get("ta") if is_ta else it.get("en")) or it.get("title", ""))[:24],
        }
        for it in pg["slice"]
    ]

    if tot_p > 1:
        # Strictly reserve last 2 positions for pagination ONLY
        if pg["page"] + 1 < tot_p:
            rows.append({
                "id": f"page_next_{pg['page'] + 1}",
                "title": "➡️ அடுத்த பக்கம்" if is_ta else "➡️ Next Page",
            })
        if pg["page"] > 0:
            rows.append({
                "id": f"page_prev_{pg['page'] - 1}",
                "title": "⬅️ முந்தைய பக்கம்" if is_ta else "⬅️ Previous Page",
            })
    else:
        # Fits within 8 options: no pagination buttons needed; optionally add Back/Main if room <=10
        if include_back and len(rows) < 10:
            rows.append({"id": "nav_back", "title": "⬅️ பின்செல்" if is_ta else "⬅️ Back"})
        if include_main and len(rows) < 10:
            rows.append({"id": "nav_main", "title": "🏠 முகப்பு மெனு" if is_ta else "🏠 Main Menu"})

    page_line = (
        f"\n\nபக்கம் {cur_p} / {tot_p}" if is_ta else f"\n\nPage {cur_p} of {tot_p}"
    ) if tot_p > 1 else ""
    body_text = f"{title_ta if is_ta else title_en}{page_line}"
    btn_label = button_label_ta if is_ta else button_label_en

    res = await send_whatsapp_list(
        sender,
        body_text=body_text,
        button_label=btn_label,
        sections=[{"title": btn_label[:24], "rows": rows}],
    )

    return {
        "mode": "list",
        "page": pg["page"],
        "total_pages": tot_p,
        "row_count": len(rows),
        "delivery": res,
    }


def resolve_numbered_or_named_choice(
    text: str,
    items: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Optional keyword/name helper."""
    clean = text.strip()
    if clean.isdigit():
        idx = int(clean) - 1
        if 0 <= idx < len(items):
            return items[idx]
        return None

    lowered = clean.lower()
    for it in items:
        en = str(it.get("en", "")).lower()
        ta = str(it.get("ta", "")).lower()
        if lowered == en or lowered == ta or (len(lowered) >= 3 and (lowered in en or lowered in ta)):
            return it
    return None
