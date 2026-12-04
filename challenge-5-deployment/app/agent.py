"""Fictional, unofficial Washington Capitals ticket office agent.

The instruction is the v4 prompt file followed by the shared policies file.
"""

from pathlib import Path

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

APP_DIR = Path(__file__).parent
INSTRUCTION_PATH = APP_DIR / "instructions" / "v4.md"
POLICIES_PATH = APP_DIR / "policies.md"

MODEL: str = "gemini-3.8-flash"


def load_instruction() -> str:
    """Return the v4 prompt text followed by the policy text."""
    prompt = INSTRUCTION_PATH.read_text(encoding="utf-8")
    policies = POLICIES_PATH.read_text(encoding="utf-8")
    return f"{prompt.rstrip()}\n\n{policies}"


root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml.
    name="challenge_5_deployment",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=5),
    ),
    description=(
        "Answers fan questions about a fictional Washington Capitals ticket "
        "office: exchanges, transfers, renewals, parking, flex plans and resale."
    ),
    instruction=load_instruction(),
)

app = App(
    root_agent=root_agent,
    name="app",
)
