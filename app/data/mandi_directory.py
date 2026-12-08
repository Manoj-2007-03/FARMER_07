"""Verified National Mandi Reference Directory (AGMARKNET, e-NAM & State Boards).

Maintains a deduplicated registry of Indian agricultural wholesale markets with:
- Official market_id, official_name, state, district, location, market_type
- Cross-source identifiers (agmarknet_id, enam_integrated, live_feed_slug)
- Status distinction: registered | integrated | reporting
- Optional live sync with AGMARKNET 2.0's public 4,906-market directory API.
"""

import re
import time
from typing import Any

from app.database import get_db, now_iso
from app.services.http_pool import get_http_client

# Curated verified baseline covering major Indian States/UTs & State Marketing Boards.
# Never fabricates prices; used strictly for verified market identification & disambiguation.
VERIFIED_SEED_MANDIS: list[dict[str, Any]] = [
    {
        "market_id": "TN-CHN-KOYAMBEDU",
        "official_name": "Koyambedu Wholesale Market",
        "state": "Tamil Nadu",
        "district": "Chennai",
        "location": "Koyambedu, Chennai 600107",
        "market_type": "Wholesale Market (TNAMB)",
        "source_identifier": "tnamb:koyambedu|feed:koyambedu",
        "market_status": "reporting",
        "data_source_ref": "Tamil Nadu Agricultural Marketing Board / Live TN Feed",
        "agmarknet_id": None,
        "live_feed_slug": "koyambedu",
        "aliases": ["koyambedu", "koyambed", "koyembedu", "கோயம்பேடு", "chennai koyambedu"],
    },
    {
        "market_id": "TN-CHN-MADHAVARAM",
        "official_name": "Madhavaram Wholesale Market",
        "state": "Tamil Nadu",
        "district": "Chennai",
        "location": "Madhavaram, Chennai",
        "market_type": "Wholesale Market (TNAMB)",
        "source_identifier": "tnamb:madhavaram",
        "market_status": "registered",
        "data_source_ref": "Tamil Nadu Agricultural Marketing Board",
        "agmarknet_id": None,
        "live_feed_slug": None,
        "aliases": ["madhavaram", "மாதவரம்"],
    },
    {
        "market_id": "TN-CBE-MGR",
        "official_name": "Coimbatore MGR Wholesale Market",
        "state": "Tamil Nadu",
        "district": "Coimbatore",
        "location": "Coimbatore, Tamil Nadu",
        "market_type": "Principal Market Yard (e-NAM / TNAMB)",
        "source_identifier": "enam:tn-cbe|feed:coimbatore",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "coimbatore",
        "aliases": ["coimbatore", "kovai", "கோயம்புத்தூர்", "கோவை"],
    },
    {
        "market_id": "TN-MDU-MATTUTHAVANI",
        "official_name": "Madurai Mattuthavani Wholesale Market",
        "state": "Tamil Nadu",
        "district": "Madurai",
        "location": "Mattuthavani, Madurai",
        "market_type": "Principal Market Yard (e-NAM / TNAMB)",
        "source_identifier": "enam:tn-mdu|feed:madurai",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "madurai",
        "aliases": ["madurai", "mattuthavani", "மதுரை", "மாட்டுத்தாவணி"],
    },
    {
        "market_id": "TN-DGL-ODDANCHATRAM",
        "official_name": "Oddanchatram Vegetable Market",
        "state": "Tamil Nadu",
        "district": "Dindigul",
        "location": "Oddanchatram, Dindigul",
        "market_type": "Regulated Market (TNAMB)",
        "source_identifier": "tnamb:oddanchatram|feed:dindigul",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "dindigul",
        "aliases": ["oddanchatram", "dindigul", "ஒட்டன்சத்திரம்", "திண்டுக்கல்"],
    },
    {
        "market_id": "TN-TNJ-APMC",
        "official_name": "Thanjavur Regulated Market",
        "state": "Tamil Nadu",
        "district": "Thanjavur",
        "location": "Thanjavur, Tamil Nadu",
        "market_type": "Principal Market Yard (e-NAM / TNAMB)",
        "source_identifier": "enam:tn-tnj|agm:thanjavur",
        "market_status": "integrated",
        "data_source_ref": "AGMARKNET / e-NAM / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": None,
        "aliases": ["thanjavur", "tanjore", "தஞ்சாவூர்", "தஞ்சை"],
    },
    {
        "market_id": "TN-TRY-GANDHI",
        "official_name": "Trichy Gandhi Market",
        "state": "Tamil Nadu",
        "district": "Tiruchirappalli",
        "location": "Tiruchirappalli, Tamil Nadu",
        "market_type": "Wholesale Market (TNAMB)",
        "source_identifier": "tnamb:trichy|feed:tiruchirappalli",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "tiruchirappalli",
        "aliases": ["trichy", "tiruchirappalli", "திருச்சி"],
    },
    {
        "market_id": "TN-SLM-APMC",
        "official_name": "Salem Regulated Market",
        "state": "Tamil Nadu",
        "district": "Salem",
        "location": "Salem, Tamil Nadu",
        "market_type": "Principal Market Yard (e-NAM / TNAMB)",
        "source_identifier": "enam:tn-slm|feed:salem",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "salem",
        "aliases": ["salem", "சேலம்"],
    },
    {
        "market_id": "TN-ERD-APMC",
        "official_name": "Erode Regulated Market",
        "state": "Tamil Nadu",
        "district": "Erode",
        "location": "Erode, Tamil Nadu",
        "market_type": "Principal Market Yard (e-NAM / TNAMB)",
        "source_identifier": "enam:tn-erd|feed:erode",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "erode",
        "aliases": ["erode", "ஈரோடு"],
    },
    {
        "market_id": "TN-TVL-APMC",
        "official_name": "Tirunelveli Regulated Market",
        "state": "Tamil Nadu",
        "district": "Tirunelveli",
        "location": "Tirunelveli, Tamil Nadu",
        "market_type": "Regulated Market (TNAMB)",
        "source_identifier": "tnamb:tirunelveli|feed:tirunelveli",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / TNAMB",
        "agmarknet_id": None,
        "live_feed_slug": "tirunelveli",
        "aliases": ["tirunelveli", "nellai", "திருநெல்வேலி", "நெல்லை"],
    },
    {
        "market_id": "DL-DEL-AZADPUR",
        "official_name": "Azadpur Mandi (APMC)",
        "state": "NCT of Delhi",
        "district": "North Delhi",
        "location": "Azadpur, Delhi 110033",
        "market_type": "Principal Market Yard (AGMARKNET / e-NAM)",
        "source_identifier": "agm:delhi-azadpur|feed:delhi",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / Delhi Agricultural Marketing Board",
        "agmarknet_id": None,
        "live_feed_slug": "delhi",
        "aliases": ["delhi", "azadpur", "new delhi", "டெல்லி", "दिल्ली"],
    },
    {
        "market_id": "MP-IND-APMC",
        "official_name": "Indore (Laxmibai Nagar) Mandi",
        "state": "Madhya Pradesh",
        "district": "Indore",
        "location": "Indore, Madhya Pradesh",
        "market_type": "Principal Market Yard (AGMARKNET / e-NAM)",
        "source_identifier": "agm:mp-indore|enam:mp-indore|feed:indore",
        "market_status": "integrated",
        "data_source_ref": "AGMARKNET / e-NAM / MP Mandi Board",
        "agmarknet_id": None,
        "live_feed_slug": "indore",
        "aliases": ["indore", "இந்திராபூர்", "इंदौर"],
    },
    {
        "market_id": "MH-MUM-VASHI",
        "official_name": "Mumbai (Vashi APMC)",
        "state": "Maharashtra",
        "district": "Mumbai",
        "location": "Vashi, Navi Mumbai",
        "market_type": "Principal Market Yard (MSAMB / AGMARKNET)",
        "source_identifier": "msamb:vashi|feed:mumbai",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / MSAMB",
        "agmarknet_id": None,
        "live_feed_slug": "mumbai",
        "aliases": ["mumbai", "vashi", "bombay", "मुंबई"],
    },
    {
        "market_id": "MH-PUN-GULTEKDI",
        "official_name": "Pune (Gultekdi APMC)",
        "state": "Maharashtra",
        "district": "Pune",
        "location": "Market Yard, Gultekdi, Pune",
        "market_type": "Principal Market Yard (MSAMB / AGMARKNET)",
        "source_identifier": "msamb:pune|feed:pune",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / MSAMB",
        "agmarknet_id": None,
        "live_feed_slug": "pune",
        "aliases": ["pune", "poona", "gultekdi", "पुणे"],
    },
    {
        "market_id": "MH-NSK-LASALGAON",
        "official_name": "Lasalgaon APMC",
        "state": "Maharashtra",
        "district": "Nashik",
        "location": "Lasalgaon, Nashik, Maharashtra",
        "market_type": "Principal Market Yard (e-NAM / MSAMB)",
        "source_identifier": "agm:lasalgaon|enam:lasalgaon",
        "market_status": "integrated",
        "data_source_ref": "AGMARKNET / e-NAM / MSAMB",
        "agmarknet_id": None,
        "live_feed_slug": None,
        "aliases": ["lasalgaon", "nashik", "nasik", "लासलगाव"],
    },
    {
        "market_id": "KA-BLR-YESHWANTHPUR",
        "official_name": "Bengaluru (Yeshwanthpur APMC)",
        "state": "Karnataka",
        "district": "Bengaluru",
        "location": "Yeshwanthpur, Bengaluru",
        "market_type": "Principal Market Yard (KSAMB / e-NAM)",
        "source_identifier": "ksamb:bangalore|feed:bangalore",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / Karnataka State Agricultural Marketing Board",
        "agmarknet_id": None,
        "live_feed_slug": "bangalore",
        "aliases": ["bangalore", "bengaluru", "yeshwanthpur", "ಬೆಂಗಳೂರು"],
    },
    {
        "market_id": "TS-HYD-BOWENPALLY",
        "official_name": "Hyderabad (Bowenpally APMC)",
        "state": "Telangana",
        "district": "Hyderabad",
        "location": "Bowenpally, Hyderabad",
        "market_type": "Agricultural Market Committee (Telangana / e-NAM)",
        "source_identifier": "tsamc:hyderabad|feed:hyderabad",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / Telangana Agricultural Marketing Dept",
        "agmarknet_id": None,
        "live_feed_slug": "hyderabad",
        "aliases": ["hyderabad", "bowenpally", "gaddiannaram", "హైదరాబాద్"],
    },
    {
        "market_id": "AP-VJA-APMC",
        "official_name": "Vijayawada Agricultural Market Yard",
        "state": "Andhra Pradesh",
        "district": "NTR (Krishna)",
        "location": "Vijayawada, Andhra Pradesh",
        "market_type": "Agricultural Market Committee (AP / e-NAM)",
        "source_identifier": "apamc:vijayawada|feed:vijayawada",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / AP Agricultural Marketing Dept",
        "agmarknet_id": None,
        "live_feed_slug": "vijayawada",
        "aliases": ["vijayawada", "bezawada", "విజయవాడ"],
    },
    {
        "market_id": "AP-VSP-APMC",
        "official_name": "Visakhapatnam Agricultural Market Yard",
        "state": "Andhra Pradesh",
        "district": "Visakhapatnam",
        "location": "Visakhapatnam, Andhra Pradesh",
        "market_type": "Agricultural Market Committee (AP)",
        "source_identifier": "apamc:visakhapatnam|feed:visakhapatnam",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / AP Agricultural Marketing Dept",
        "agmarknet_id": None,
        "live_feed_slug": "visakhapatnam",
        "aliases": ["visakhapatnam", "vizag", "విశాఖపట్నం"],
    },
    {
        "market_id": "GJ-AMD-APMC",
        "official_name": "Ahmedabad (Jamalpur APMC)",
        "state": "Gujarat",
        "district": "Ahmedabad",
        "location": "Ahmedabad, Gujarat",
        "market_type": "Principal Market Yard (e-NAM / AGMARKNET)",
        "source_identifier": "enam:gj-amd|feed:ahmedabad",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM",
        "agmarknet_id": None,
        "live_feed_slug": "ahmedabad",
        "aliases": ["ahmedabad", "amdavad", "અમદાવાદ"],
    },
    {
        "market_id": "WB-KOL-KOLEY",
        "official_name": "Kolkata (Koley / Mechhua Market)",
        "state": "West Bengal",
        "district": "Kolkata",
        "location": "Kolkata, West Bengal",
        "market_type": "Wholesale Market (AGMARKNET)",
        "source_identifier": "agm:kolkata|feed:kolkata",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / WB State Marketing Board",
        "agmarknet_id": None,
        "live_feed_slug": "kolkata",
        "aliases": ["kolkata", "calcutta", "কলকাতা"],
    },
    {
        "market_id": "RJ-JPR-MUHANA",
        "official_name": "Jaipur (Muhana Mandi APMC)",
        "state": "Rajasthan",
        "district": "Jaipur",
        "location": "Muhana, Jaipur, Rajasthan",
        "market_type": "Principal Market Yard (e-NAM / AGMARKNET)",
        "source_identifier": "enam:rj-jpr|feed:jaipur",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM",
        "agmarknet_id": None,
        "live_feed_slug": "jaipur",
        "aliases": ["jaipur", "muhana", "जयपुर"],
    },
    {
        "market_id": "UP-LKO-APMC",
        "official_name": "Lucknow (Dubagga / Naveen Mandi)",
        "state": "Uttar Pradesh",
        "district": "Lucknow",
        "location": "Lucknow, Uttar Pradesh",
        "market_type": "Principal Market Yard (UP Mandi Parishad / e-NAM)",
        "source_identifier": "enam:up-lko|feed:lucknow",
        "market_status": "reporting",
        "data_source_ref": "AGMARKNET / e-NAM / UP Mandi Parishad",
        "agmarknet_id": None,
        "live_feed_slug": "lucknow",
        "aliases": ["lucknow", "लखनऊ"],
    },
]

_DIRECTORY_CACHE_SYNCED_AT: float = 0.0
_DIRECTORY_SYNC_TTL = 86400.0  # 24h


def _normalize_token(text: str) -> str:
    return re.sub(r"[^a-z0-9\u0b80-\u0bff\u0900-\u097f\u0c00-\u0c7f\u0c80-\u0cff\u0d00-\u0d7f]+", " ", text.lower()).strip()


def seed_mandi_directory() -> None:
    """Ensure curated baseline mandis exist in SQLite without duplicates."""
    ts = now_iso()
    with get_db() as conn:
        for m in VERIFIED_SEED_MANDIS:
            conn.execute(
                """
                INSERT INTO mandis (
                    market_id, official_name, state, district, location,
                    market_type, source_identifier, market_status,
                    data_source_ref, agmarknet_id, live_feed_slug, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(market_id) DO UPDATE SET
                    official_name = excluded.official_name,
                    state = excluded.state,
                    district = excluded.district,
                    location = excluded.location,
                    market_type = excluded.market_type,
                    source_identifier = excluded.source_identifier,
                    market_status = excluded.market_status,
                    data_source_ref = excluded.data_source_ref,
                    live_feed_slug = COALESCE(excluded.live_feed_slug, mandis.live_feed_slug),
                    updated_at = excluded.updated_at
                """,
                (
                    m["market_id"],
                    m["official_name"],
                    m["state"],
                    m["district"],
                    m["location"],
                    m["market_type"],
                    m["source_identifier"],
                    m["market_status"],
                    m["data_source_ref"],
                    m["agmarknet_id"],
                    m["live_feed_slug"],
                    ts,
                ),
            )


async def sync_agmarknet_mandis_if_needed(force: bool = False) -> int:
    """Sync the official 4,906-market AGMARKNET 2.0 directory into SQLite (deduplicated)."""
    global _DIRECTORY_CACHE_SYNCED_AT
    now_mono = time.monotonic()
    if not force and _DIRECTORY_CACHE_SYNCED_AT and (now_mono - _DIRECTORY_CACHE_SYNCED_AT) < _DIRECTORY_SYNC_TTL:
        return 0

    seed_mandi_directory()
    url = "https://api.agmarknet.gov.in/v1/dashboard-market-filter"
    headers = {
        "User-Agent": "Mozilla/5.0",
        "Origin": "https://agmarknet.gov.in",
        "Referer": "https://agmarknet.gov.in/",
    }
    try:
        client = get_http_client(timeout=12.0)
        resp = await client.get(url, headers=headers)
        resp.raise_for_status()
        rows = resp.json().get("data") or []
        if not rows:
            return 0

        ts = now_iso()
        inserted = 0
        with get_db() as conn:
            existing_keys = {
                (
                    _normalize_token(r["state"]),
                    _normalize_token(r["district"]),
                    _normalize_token(r["official_name"].split("(")[0]),
                ): r["market_id"]
                for r in conn.execute("SELECT market_id, official_name, state, district FROM mandis").fetchall()
            }
            for item in rows:
                agm_id = item.get("id")
                name = (item.get("mkt_name") or "").strip()
                state = (item.get("state_name") or "").strip()
                district = (item.get("district_name") or "").strip()
                if not name or not state:
                    continue
                dedup_key = (_normalize_token(state), _normalize_token(district), _normalize_token(name))
                if dedup_key in existing_keys:
                    conn.execute(
                        "UPDATE mandis SET agmarknet_id = COALESCE(agmarknet_id, ?), updated_at = ? WHERE market_id = ?",
                        (agm_id, ts, existing_keys[dedup_key]),
                    )
                    continue
                market_id = f"AGM-{agm_id}"
                conn.execute(
                    """
                    INSERT OR IGNORE INTO mandis (
                        market_id, official_name, state, district, location,
                        market_type, source_identifier, market_status,
                        data_source_ref, agmarknet_id, live_feed_slug, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        market_id,
                        name,
                        state,
                        district or state,
                        (item.get("mkt_address") or "").strip(),
                        (item.get("mkt_category") or "Regulated Market").strip(),
                        f"agmarknet:{agm_id}",
                        "registered" if item.get("status") == 1 else "inactive",
                        "AGMARKNET 2.0 (agmarknet.gov.in)",
                        agm_id,
                        None,
                        ts,
                    ),
                )
                inserted += 1
        _DIRECTORY_CACHE_SYNCED_AT = now_mono
        return inserted
    except Exception:
        return 0


def search_verified_mandis(
    query: str,
    state_filter: str | None = None,
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Search verified mandis by market name, alias, district, or state."""
    seed_mandi_directory()
    q_norm = _normalize_token(query)
    if not q_norm:
        return []

    matches: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    # 1. Check curated aliases first for spelling variations & regional scripts
    for m in VERIFIED_SEED_MANDIS:
        if state_filter and state_filter.lower() not in m["state"].lower():
            continue
        aliases = m.get("aliases", [])
        if any(a.lower() in query.lower() or _normalize_token(a) == q_norm for a in aliases):
            matches.append(dict(m))
            seen_ids.add(m["market_id"])

    # 2. Query SQLite directory (including synced 4,906 AGMARKNET markets)
    with get_db() as conn:
        like_pat = f"%{q_norm}%"
        if state_filter:
            rows = conn.execute(
                """
                SELECT * FROM mandis
                WHERE lower(state) LIKE ?
                  AND (lower(official_name) LIKE ? OR lower(district) LIKE ? OR lower(location) LIKE ?)
                ORDER BY CASE market_status WHEN 'reporting' THEN 1 WHEN 'integrated' THEN 2 ELSE 3 END, official_name
                LIMIT ?
                """,
                (f"%{state_filter.lower()}%", like_pat, like_pat, like_pat, limit * 2),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM mandis
                WHERE lower(official_name) LIKE ? OR lower(district) LIKE ? OR lower(state) LIKE ?
                ORDER BY CASE market_status WHEN 'reporting' THEN 1 WHEN 'integrated' THEN 2 ELSE 3 END, official_name
                LIMIT ?
                """,
                (like_pat, like_pat, like_pat, limit * 2),
            ).fetchall()

    for r in rows:
        row_dict = dict(r)
        if row_dict["market_id"] not in seen_ids:
            matches.append(row_dict)
            seen_ids.add(row_dict["market_id"])
            if len(matches) >= limit:
                break

    return matches[:limit]


def get_directory_stats() -> dict[str, int]:
    seed_mandi_directory()
    with get_db() as conn:
        total = conn.execute("SELECT COUNT(*) FROM mandis").fetchone()[0]
        reporting = conn.execute("SELECT COUNT(*) FROM mandis WHERE market_status = 'reporting'").fetchone()[0]
        integrated = conn.execute("SELECT COUNT(*) FROM mandis WHERE market_status = 'integrated'").fetchone()[0]
    return {"total_mandis": total, "reporting_mandis": reporting, "integrated_mandis": integrated}
