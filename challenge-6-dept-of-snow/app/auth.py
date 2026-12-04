"""Google ID-token auth for the IAM-protected Cloud Run MCP servers.

On Agent Runtime the token comes from the service identity (metadata server).
On a developer machine Application Default Credentials are usually a user
account, which cannot mint an ID token for an audience, so the code falls back
to ``gcloud auth print-identity-token``. URLs on localhost get no token, so a
server started on the developer machine works without auth.
"""

from __future__ import annotations

import asyncio
import subprocess
import time

import google.auth.exceptions
import google.auth.transport.requests
from google.adk.agents.readonly_context import ReadonlyContext
from google.oauth2 import id_token

TOKEN_TTL_SECONDS = 45 * 60  # ID tokens last 60 minutes. Refresh early.

_cache: dict[str, tuple[str, float]] = {}
LOCAL_PREFIXES = ("http://127.0.0.1", "http://localhost", "http://[::1]")


def is_local(url: str) -> bool:
    """Return True for a URL that points at the developer machine."""
    return url.startswith(LOCAL_PREFIXES)


def _gcloud_identity_token() -> str:
    """Mint an ID token for the signed-in gcloud user (local development)."""
    out = subprocess.run(  # noqa: S603 - fixed command, no user input
        ["gcloud", "auth", "print-identity-token"],  # noqa: S607
        capture_output=True,
        text=True,
        check=True,
        timeout=30,
    )
    return out.stdout.strip()


def fetch_token(audience: str) -> str:
    """Return a cached or fresh Google ID token for a Cloud Run service URL."""
    cached = _cache.get(audience)
    if cached and cached[1] > time.monotonic():
        return cached[0]
    try:
        token = id_token.fetch_id_token(
            google.auth.transport.requests.Request(), audience
        )
    except google.auth.exceptions.DefaultCredentialsError:
        token = _gcloud_identity_token()
    _cache[audience] = (token, time.monotonic() + TOKEN_TTL_SECONDS)
    return token


def make_header_provider(audience: str):
    """Build an async ``McpToolset`` header provider for one service audience.

    The token is fetched on every call (cached), so long sessions never send an
    expired token.
    """

    async def provider(_context: ReadonlyContext) -> dict[str, str]:
        if is_local(audience):
            return {}
        token = await asyncio.to_thread(fetch_token, audience)
        return {"Authorization": f"Bearer {token}"}

    return provider
