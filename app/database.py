import secrets
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from app.config import get_settings


def _db_path() -> Path:
    return Path(get_settings().database_url)


@contextmanager
def get_db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(_db_path(), check_same_thread=False, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA temp_store=MEMORY")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create Stage 1 tables and performance indexes if they do not exist."""
    with get_db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS complaints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tracking_id TEXT UNIQUE NOT NULL,
                channel TEXT NOT NULL,
                farmer_phone TEXT NOT NULL,
                district TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Registered',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS price_alert_subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_phone TEXT NOT NULL,
                district TEXT NOT NULL,
                crop TEXT NOT NULL,
                target_price_per_kg REAL NOT NULL,
                channel TEXT NOT NULL DEFAULT 'whatsapp',
                active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                UNIQUE(farmer_phone, district, crop)
            );

            CREATE TABLE IF NOT EXISTS plant_diagnoses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_phone TEXT NOT NULL,
                channel TEXT NOT NULL,
                filename TEXT,
                crop_name TEXT NOT NULL,
                disease_name TEXT NOT NULL,
                confidence TEXT NOT NULL,
                advice_ta TEXT NOT NULL,
                advice_en TEXT NOT NULL,
                follow_up_status TEXT NOT NULL DEFAULT 'Scheduled (3 days)',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS interaction_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel TEXT NOT NULL,
                farmer_phone TEXT NOT NULL,
                intent TEXT NOT NULL,
                user_input TEXT NOT NULL,
                reply_ta TEXT NOT NULL,
                reply_en TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS farmer_language_state (
                farmer_phone TEXT PRIMARY KEY,
                preferred_lang TEXT NOT NULL DEFAULT 'ta',
                last_payload_type TEXT,
                last_payload_json TEXT,
                last_user_text TEXT,
                last_bot_msg_id TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS processed_webhook_messages (
                message_id TEXT PRIMARY KEY,
                sender TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS farmer_profiles (
                farmer_phone TEXT PRIMARY KEY,
                state TEXT,
                district TEXT,
                village TEXT,
                preferred_language TEXT DEFAULT 'ta',
                land_area TEXT,
                irrigation_type TEXT,
                soil_type TEXT,
                current_crops TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mandis (
                market_id TEXT PRIMARY KEY,
                official_name TEXT NOT NULL,
                state TEXT NOT NULL,
                district TEXT NOT NULL,
                location TEXT,
                market_type TEXT,
                source_identifier TEXT,
                market_status TEXT NOT NULL DEFAULT 'registered',
                data_source_ref TEXT NOT NULL,
                agmarknet_id INTEGER,
                live_feed_slug TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS mandi_price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                market_id TEXT,
                market_name TEXT NOT NULL,
                district TEXT NOT NULL,
                state TEXT NOT NULL,
                commodity TEXT NOT NULL,
                variety TEXT,
                grade TEXT,
                arrival_date TEXT NOT NULL,
                min_price REAL,
                max_price REAL,
                modal_price REAL,
                price_unit TEXT NOT NULL,
                arrival_qty REAL,
                arrival_unit TEXT,
                data_source TEXT NOT NULL,
                fetched_at TEXT NOT NULL,
                UNIQUE(market_name, district, state, commodity, variety, arrival_date, data_source)
            );

            CREATE TABLE IF NOT EXISTS mandi_query_context (
                farmer_phone TEXT PRIMARY KEY,
                commodity TEXT,
                market_name TEXT,
                district TEXT,
                state TEXT,
                variety TEXT,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS whatsapp_sessions (
                farmer_phone TEXT PRIMARY KEY,
                lang TEXT NOT NULL DEFAULT 'ta',
                current_flow TEXT NOT NULL DEFAULT 'idle',
                current_step TEXT NOT NULL DEFAULT 'idle',
                state_json TEXT NOT NULL DEFAULT '{}',
                history_json TEXT NOT NULL DEFAULT '[]',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS community_posts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_phone TEXT NOT NULL,
                district TEXT NOT NULL,
                village TEXT NOT NULL,
                post_type TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS crop_guides (
                crop_id TEXT PRIMARY KEY,
                name_en TEXT NOT NULL,
                name_ta TEXT NOT NULL,
                scientific_name TEXT NOT NULL,
                botanical_family TEXT,
                aliases_json TEXT NOT NULL,
                tanglish_aliases_json TEXT NOT NULL,
                en_pdf_path TEXT NOT NULL,
                en_file_size INTEGER NOT NULL DEFAULT 0,
                en_pages INTEGER NOT NULL DEFAULT 0,
                en_sha256 TEXT,
                en_media_id TEXT,
                en_media_updated_at TEXT,
                ta_pdf_path TEXT NOT NULL,
                ta_file_size INTEGER NOT NULL DEFAULT 0,
                ta_pages INTEGER NOT NULL DEFAULT 0,
                ta_sha256 TEXT,
                ta_media_id TEXT,
                ta_media_updated_at TEXT,
                version TEXT NOT NULL DEFAULT '1.0',
                references_json TEXT NOT NULL DEFAULT '[]',
                validation_status TEXT NOT NULL DEFAULT 'validated',
                review_status TEXT NOT NULL DEFAULT 'pending_expert_review',
                published INTEGER NOT NULL DEFAULT 1,
                last_reviewed_at TEXT,
                approved_at TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS crop_guide_deliveries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                farmer_phone TEXT NOT NULL,
                crop_id TEXT NOT NULL,
                language TEXT NOT NULL,
                message_id TEXT,
                query_text TEXT,
                delivery_status TEXT NOT NULL,
                error_reason TEXT,
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_interaction_logs_phone_id
                ON interaction_logs(farmer_phone, id DESC);
            CREATE INDEX IF NOT EXISTS idx_complaints_tracking_id
                ON complaints(tracking_id);
            CREATE INDEX IF NOT EXISTS idx_price_alerts_active
                ON price_alert_subscriptions(active);
            CREATE INDEX IF NOT EXISTS idx_mandis_state_district
                ON mandis(state, district);
            CREATE INDEX IF NOT EXISTS idx_mandis_name
                ON mandis(official_name);
            CREATE INDEX IF NOT EXISTS idx_mandi_history_lookup
                ON mandi_price_history(commodity, state, district, arrival_date);
            CREATE INDEX IF NOT EXISTS idx_crop_guide_deliveries_crop
                ON crop_guide_deliveries(crop_id, created_at DESC);
            """
        )
        # Backward-compatible migration if farmer_language_state already existed without last_bot_msg_id
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(farmer_language_state)").fetchall()]
        if "last_bot_msg_id" not in cols:
            conn.execute("ALTER TABLE farmer_language_state ADD COLUMN last_bot_msg_id TEXT")
        # Backward-compatible migration for enriched farmer_profiles fields
        p_cols = [r["name"] for r in conn.execute("PRAGMA table_info(farmer_profiles)").fetchall()]
        for new_col in ("cultivation_stage", "previous_issues", "previous_recommendations"):
            if new_col not in p_cols:
                conn.execute(f"ALTER TABLE farmer_profiles ADD COLUMN {new_col} TEXT")


def claim_webhook_message(message_id: str, sender: str) -> bool:
    """Atomically claim a WhatsApp message ID; returns False if already processed."""
    if not message_id:
        return True
    with get_db() as conn:
        cur = conn.execute(
            "INSERT OR IGNORE INTO processed_webhook_messages (message_id, sender, created_at) VALUES (?, ?, ?)",
            (message_id, sender, now_iso()),
        )
        return cur.rowcount == 1


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def next_tracking_id(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM complaints").fetchone()
    seq = int(row["next_id"]) if row else 1
    suffix = secrets.token_hex(2).upper()
    return f"FH-2026-{seq:04d}-{suffix}"
