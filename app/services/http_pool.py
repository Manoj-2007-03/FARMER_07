"""Loop-aware async HTTP client pool for fast keep-alive TLS connections."""

import asyncio
import weakref

import httpx

_LOOP_CLIENTS: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, httpx.AsyncClient] = (
    weakref.WeakKeyDictionary()
)


def get_http_client(timeout: float = 12.0) -> httpx.AsyncClient:
    """Return a warm keep-alive AsyncClient bound to the active event loop."""
    loop = asyncio.get_running_loop()
    client = _LOOP_CLIENTS.get(loop)
    if client is None or client.is_closed:
        client = httpx.AsyncClient(
            timeout=max(timeout, 12.0),
            limits=httpx.Limits(max_connections=30, max_keepalive_connections=15),
        )
        _LOOP_CLIENTS[loop] = client
    return client
