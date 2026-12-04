"""Unit tests for agent wiring and instructions. No network, no model calls."""

import os

import pytest

os.environ.setdefault("RAG_CORPUS", "projects/p/locations/us-west1/ragCorpora/1")

from app import agent, instructions  # noqa: E402


def _tool_names(a) -> list[str]:
    names: list[str] = []
    for tool in a.tools:
        if hasattr(tool, "tool_filter"):
            names += list(tool.tool_filter or [])
        else:
            names.append(getattr(tool, "name", type(tool).__name__))
    return names


SPECIALISTS = [agent.field_dispatch, agent.road_status, agent.public_comms]


def test_router_has_no_tools_and_three_specialists() -> None:
    assert agent.root_agent.name == "ads_router"
    assert not agent.root_agent.tools
    assert [a.name for a in agent.root_agent.sub_agents] == [
        "field_dispatch",
        "road_status",
        "public_comms",
    ]


@pytest.mark.parametrize("a", [agent.root_agent, *SPECIALISTS, agent.policy_search_agent])
def test_no_publish_tool_anywhere(a) -> None:
    """Safety rule 1: no agent has any tool that could publish an alert."""
    assert not [n for n in _tool_names(a) if "publish" in n.lower()]


def test_only_public_comms_can_draft_and_only_field_dispatch_can_dispatch() -> None:
    assert "draft_alert" in _tool_names(agent.public_comms)
    assert "draft_alert" not in _tool_names(agent.field_dispatch)
    assert "draft_alert" not in _tool_names(agent.road_status)
    assert "create_dispatch_order" in _tool_names(agent.field_dispatch)
    assert "create_dispatch_order" not in _tool_names(agent.public_comms)


def test_specialists_share_policy_and_search_agents_as_tools() -> None:
    assert "policy_search" in _tool_names(agent.field_dispatch)
    assert "google_search" in _tool_names(agent.road_status)
    assert "google_search" not in _tool_names(agent.field_dispatch)


@pytest.mark.parametrize(
    "text",
    [instructions.FIELD_DISPATCH, instructions.ROAD_STATUS, instructions.PUBLIC_COMMS, instructions.ROUTER],
)
def test_every_agent_says_it_is_unofficial(text: str) -> None:
    assert "unofficial" in text.lower() and "fictional" in text.lower()


@pytest.mark.parametrize(
    "text", [instructions.FIELD_DISPATCH, instructions.ROAD_STATUS, instructions.PUBLIC_COMMS]
)
def test_specialists_ground_and_handle_policy_gaps(text: str) -> None:
    assert "Never fill a gap" in text
    assert instructions.NO_DOCS_MARKER in text and instructions.RETRIEVAL_ERROR in text
    assert "Policy 0" in text  # citation format


def test_public_comms_requires_approval_statement() -> None:
    assert "draft awaiting operator approval" in instructions.PUBLIC_COMMS
    assert "decline" in instructions.PUBLIC_COMMS


@pytest.mark.parametrize("a", SPECIALISTS)
def test_specialists_never_transfer(a) -> None:
    """One specialist per turn: no hand-back to the router and no peer hops."""
    assert a.disallow_transfer_to_parent and a.disallow_transfer_to_peers


def test_public_comms_statement_applies_to_every_reply() -> None:
    assert "Every reply you give ends with this statement" in instructions.PUBLIC_COMMS
