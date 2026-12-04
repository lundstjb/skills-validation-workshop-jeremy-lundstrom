"""Unit tests for prompt and model selection in app.agent. No model calls."""

import pytest

from app import agent as agent_module
from app.agent import (
    ALLOWED_MODELS,
    DEFAULT_MODEL,
    DEFAULT_PROMPT_VERSION,
    build_agent,
    load_instruction,
    load_policies,
    resolve_model,
)


def _model_name(agent) -> str:
    model = agent.model
    return model if isinstance(model, str) else model.model


def test_load_policies_non_empty_and_marked_fictional() -> None:
    text = load_policies()
    assert text.strip()
    assert "fictional" in text.lower()


@pytest.mark.parametrize("version", ["v1", "v2", "v3"])
def test_load_instruction_includes_policies_for_both_versions(version: str) -> None:
    text = load_instruction(version)
    assert load_policies() in text
    assert len(text) > len(load_policies())


def test_load_instruction_rejects_unknown_version() -> None:
    with pytest.raises(ValueError, match="v9"):
        load_instruction("v9")


def test_resolve_model_defaults_when_none() -> None:
    assert resolve_model(None) == DEFAULT_MODEL


def test_resolve_model_rejects_unlisted_model() -> None:
    with pytest.raises(ValueError, match="gemini-9"):
        resolve_model("gemini-9")
    assert DEFAULT_MODEL in ALLOWED_MODELS


def test_build_agent_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("PROMPT_VERSION", "v1")
    monkeypatch.setenv("AGENT_MODEL", "gemini-2.5-pro")
    built = build_agent()
    assert _model_name(built) == "gemini-2.5-pro"
    assert built.instruction == load_instruction("v1")


def test_build_agent_defaults_when_env_unset(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("PROMPT_VERSION", raising=False)
    monkeypatch.delenv("AGENT_MODEL", raising=False)
    built = build_agent()
    assert _model_name(built) == DEFAULT_MODEL
    assert built.instruction == load_instruction(DEFAULT_PROMPT_VERSION)


def test_build_agent_invalid_env_names_the_bad_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PROMPT_VERSION", "banana")
    with pytest.raises(ValueError, match="banana"):
        build_agent()


def test_agent_has_no_tools() -> None:
    assert not agent_module.root_agent.tools


def test_pro_agent_uses_api_key_client_only_when_key_set(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PRO_GEMINI_API_KEY", "test-key-not-real")
    assert build_agent("v1", "gemini-2.5-pro").model.client is not None
    assert build_agent("v1", "gemini-2.5-flash").model.client is None
    monkeypatch.delenv("PRO_GEMINI_API_KEY")
    assert build_agent("v1", "gemini-2.5-pro").model.client is None
