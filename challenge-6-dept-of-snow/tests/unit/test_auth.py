"""Unit tests for MCP auth header providers. No network."""

import asyncio

import pytest

from app import auth


def test_local_urls_get_no_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth, "fetch_token", lambda a: pytest.fail("no token needed"))
    provider = auth.make_header_provider("http://127.0.0.1:8081")
    assert asyncio.run(provider(None)) == {}


def test_cloud_run_urls_get_bearer_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth, "fetch_token", lambda a: f"tok-for-{a}")
    provider = auth.make_header_provider("https://svc.example.run.app")
    headers = asyncio.run(provider(None))
    assert headers == {"Authorization": "Bearer tok-for-https://svc.example.run.app"}


def test_fetch_token_caches_and_falls_back_to_gcloud(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import google.auth.exceptions

    calls: list[str] = []

    def no_adc(request, audience):
        raise google.auth.exceptions.DefaultCredentialsError("user creds")

    monkeypatch.setattr(auth.id_token, "fetch_id_token", no_adc)
    monkeypatch.setattr(
        auth, "_gcloud_identity_token", lambda: calls.append("gcloud") or "local-tok"
    )
    auth._cache.clear()
    assert auth.fetch_token("https://a.run.app") == "local-tok"
    assert auth.fetch_token("https://a.run.app") == "local-tok"
    assert calls == ["gcloud"]  # second call hit the cache

