"""Fictional, unofficial Washington Capitals ticket office agent.

The instruction is a prompt file chosen by PROMPT_VERSION plus the shared
policies file. AGENT_MODEL chooses the model. Only these two variables change
between evaluation runs.
"""

import os
from pathlib import Path

from google.adk.agents import Agent
from google.adk.apps import App
from google import genai
from google.adk.models import Gemini
from google.genai import types

APP_DIR = Path(__file__).parent
INSTRUCTIONS_DIR = APP_DIR / "instructions"
POLICIES_PATH = APP_DIR / "policies.md"

DEFAULT_MODEL: str = "gemini-2.5-flash"
DEFAULT_PROMPT_VERSION: str = "v2"
ALLOWED_MODELS: tuple[str, ...] = ("gemini-2.5-flash", "gemini-2.5-pro")
PROMPT_FILES: dict[str, str] = {
    "v1": "v1_baseline.md",
    "v2": "v2_revised.md",
    "v3": "v3_revised.md",
}


def load_policies() -> str:
    """Return the text of the fictional policies file."""
    return POLICIES_PATH.read_text(encoding="utf-8")


def load_instruction(version: str) -> str:
    """Return the prompt text for a version followed by the policy text.

    Raises:
        ValueError: if the version is not one of the known prompt versions.
    """
    if version not in PROMPT_FILES:
        raise ValueError(
            f"Unknown prompt version {version!r}; expected one of {sorted(PROMPT_FILES)}"
        )
    prompt = (INSTRUCTIONS_DIR / PROMPT_FILES[version]).read_text(encoding="utf-8")
    return f"{prompt.rstrip()}\n\n{load_policies()}"


def resolve_model(name: str | None) -> str:
    """Return a validated model name, or the default when name is None.

    Raises:
        ValueError: if the name is not in ALLOWED_MODELS.
    """
    if name is None:
        return DEFAULT_MODEL
    if name not in ALLOWED_MODELS:
        raise ValueError(f"Unsupported model {name!r}; expected one of {ALLOWED_MODELS}")
    return name


def build_agent(version: str | None = None, model: str | None = None) -> Agent:
    """Build the agent, reading PROMPT_VERSION and AGENT_MODEL when arguments are None."""
    version = version or os.environ.get("PROMPT_VERSION") or DEFAULT_PROMPT_VERSION
    model = resolve_model(model or os.environ.get("AGENT_MODEL") or None)
    retry = types.HttpRetryOptions(attempts=5)
    client = None
    api_key = os.environ.get("PRO_GEMINI_API_KEY")
    if model == "gemini-2.5-pro" and api_key:
        # gemini-2.5-pro is rate limited on this project's Vertex quota, so when a key is
        # set the pro agent calls the Gemini API instead. Flash and the judge stay on Vertex.
        client = genai.Client(vertexai=False, api_key=api_key, http_options=types.HttpOptions(retry_options=retry))
    return Agent(
        # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml.
        name="capitals_ticket_office",
        model=Gemini(model=model, retry_options=retry, client=client),
        instruction=load_instruction(version),
    )


root_agent = build_agent()

app = App(
    root_agent=root_agent,
    name="app",
)
