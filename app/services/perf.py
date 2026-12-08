"""Lightweight performance telemetry for latency tracking (p50 / p95)."""

from collections import deque
from typing import Any

_MAX_SAMPLES = 500

_METRICS: dict[str, deque[float]] = {
    "webhook_ack_ms": deque(maxlen=_MAX_SAMPLES),
    "ai_ttft_ms": deque(maxlen=_MAX_SAMPLES),
    "ai_completion_ms": deque(maxlen=_MAX_SAMPLES),
    "external_api_ms": deque(maxlen=_MAX_SAMPLES),
    "db_query_ms": deque(maxlen=_MAX_SAMPLES),
    "whatsapp_send_ms": deque(maxlen=_MAX_SAMPLES),
    "total_e2e_ms": deque(maxlen=_MAX_SAMPLES),
}

_COUNTS: dict[str, int] = {
    "requests": 0,
    "dedup_skipped": 0,
    "simple_fast_hits": 0,
    "delivery_sent": 0,
    "delivery_failed": 0,
}


def record_metric(name: str, ms: float) -> None:
    if name in _METRICS and ms >= 0:
        _METRICS[name].append(round(ms, 2))


def inc_counter(name: str, delta: int = 1) -> None:
    if name in _COUNTS:
        _COUNTS[name] += delta


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    s = sorted(values)
    idx = min(len(s) - 1, max(0, int(round((pct / 100.0) * (len(s) - 1)))))
    return round(s[idx], 2)


def get_metrics_snapshot() -> dict[str, Any]:
    """Return measured p50/p95 latencies and counters (no fabricated metrics)."""
    latencies: dict[str, Any] = {}
    for key, buf in _METRICS.items():
        vals = list(buf)
        latencies[key] = {
            "count": len(vals),
            "p50_ms": _percentile(vals, 50),
            "p95_ms": _percentile(vals, 95),
            "last_ms": vals[-1] if vals else None,
        }
    return {"counters": dict(_COUNTS), "latencies": latencies}
