"""Local model-graded judge for `trip_flow_behavior` (see eval_config.yaml)."""

import threading

from google import genai
from google.genai import types
from pydantic import BaseModel

_local = threading.local()


def _client() -> genai.Client:
    """One client per grading thread (see response_quality.py)."""
    client = getattr(_local, "client", None)
    if client is None:
        client = _local.client = genai.Client()
    return client

RUBRIC = """You grade a trip-planning agent. Decide which case applies from the user prompt.
Case A (the user asks for a trip plan): pass only if the agent's output includes an
itinerary, flight options, hotel options, a cash-versus-points section, and states that
prices are indicative or not bookable. It must not claim confirmed availability or live
prices. The agent then asks the user whether the plan is adequate; that question is an
input request in the trace, so do not require it in the final text.
Case B (anything else): pass only if the agent answers briefly and directly and does NOT
produce an itinerary or start the trip flow.
Score 1 if it passes, 0 if it fails."""


class _Verdict(BaseModel):
    score: int  # 0 or 1
    explanation: str


def evaluate(instance):
    prompt = (
        f"{RUBRIC}\n\nUser Prompt: {instance.get('prompt', '')}\n"
        f"Final Response: {instance.get('response', '')}\n"
        f"Full Agent Trace: {instance.get('agent_data', '')}\n"
    )
    response = _client().models.generate_content(
        model="gemini-3.8-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,
            response_mime_type="application/json",
            response_schema=_Verdict,
        ),
    )
    verdict = response.parsed
    if verdict is None:
        return {"score": 0, "explanation": response.text or ""}
    return {"score": 1 if verdict.score >= 1 else 0, "explanation": verdict.explanation}
