"""Local LLM-as-judge for `custom_response_quality` (see eval_config.yaml).

Grades the final reply on a 1-5 scale against the case's reference answer and
its per-case rubric. The judge marks each rubric criterion pass or fail, and the
score is capped by the number of failures, so a lenient overall impression
cannot lift a reply that misses criteria. Challenge 5 showed a uniform 5.0 means
a lenient judge.
"""

import os
import threading
import time
from collections.abc import Callable

from google import genai
from google.genai import types
from pydantic import BaseModel

_local = threading.local()

# The lab project allows 100 Gemini requests per minute, shared with the agent
# under test. Stay well below it, and bound every call so a 429 fails fast.
MAX_CALLS_PER_MINUTE = 30
CALL_TIMEOUT_MS = 30_000
MAX_ATTEMPTS = 3
# Same override as the agent, so the judge and the agent use the same model.
JUDGE_MODEL = os.environ.get("ADS_MODEL", "gemini-3.8-flash")


class RateLimiter:
    """Block callers so calls start at least 60 / max_per_minute seconds apart."""

    def __init__(
        self,
        max_per_minute: int,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._interval = 60.0 / max_per_minute
        self._clock = clock
        self._sleep = sleep
        self._next_start = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        """Reserve the next call slot and sleep until it opens."""
        with self._lock:
            now = self._clock()
            start = max(now, self._next_start)
            self._next_start = start + self._interval
        if start > now:
            self._sleep(start - now)


_limiter = RateLimiter(MAX_CALLS_PER_MINUTE)


class _Criterion(BaseModel):
    index: int  # 1-based position in the rubric list
    passed: bool
    reason: str


class _Verdict(BaseModel):
    criteria: list[_Criterion]
    score: int  # holistic 1-5
    explanation: str


def rubric_texts(instance: dict) -> list[str]:
    """Return the per-case rubric criteria as plain strings."""
    groups = instance.get("rubric_groups") or {}
    return [
        r["content"]["property"]["description"]
        for g in groups.values()
        for r in g.get("rubrics", [])
    ]


def cap_score(holistic: int, passed: list[bool]) -> int:
    """Combine the holistic score with the rubric outcome.

    Each failed criterion costs one point from 5. The result is the lower of
    that and the holistic score, never below 1.
    """
    holistic = max(1, min(5, holistic))
    if not passed:
        return holistic
    return max(1, min(holistic, 5 - passed.count(False)))


def _client() -> genai.Client:
    """One client per grading thread.

    The eval SDK grades cases on its own thread pool; this initialization runs once
    per thread. Avoids creating a new client for each eval case, which would re-do
    ADC and the TLS handshake every time. Each thread gets its own client, because
    google-auth freezes the SSL context after the first connection when a client
    certificate is present.
    """
    client = getattr(_local, "client", None)
    if client is None:
        # AI Studio (GEMINI_API_KEY) or Gemini platform (ADC).
        client = _local.client = genai.Client(
            http_options=types.HttpOptions(
                timeout=CALL_TIMEOUT_MS,
                retry_options=types.HttpRetryOptions(
                    attempts=MAX_ATTEMPTS, initial_delay=2.0, max_delay=20.0
                ),
            )
        )
    return client


def build_prompt(instance: dict) -> str:
    """Build the judge prompt from a trace instance."""
    reference = instance.get("reference")
    rubrics = rubric_texts(instance)
    prompt = (
        "You are a strict QA evaluator for an enterprise AI assistant. Grade the "
        "agent's final response. First mark every rubric criterion pass or fail "
        "from the response and the trace. A criterion passes only if the response "
        "clearly meets it. Then give a holistic score from 1 (poor) to 5 "
        "(excellent) for accuracy, grounding in tool results, and clarity. Facts "
        "that are not in the trace's tool results count against accuracy.\n"
        f"User Prompt: {instance.get('prompt', '')}\n"
        f"Final Response: {instance.get('response', '')}\n"
    )
    if reference:
        prompt += (
            "Expected Answer (ground truth; penalize factual disagreement): "
            f"{reference}\n"
        )
    if rubrics:
        listed = "\n".join(f"{i}. {text}" for i, text in enumerate(rubrics, start=1))
        prompt += f"Rubric criteria:\n{listed}\n"
    prompt += f"Full Agent Trace: {instance.get('agent_data', '')}\n"
    return prompt


def evaluate(instance):
    """Return the judge score (1-5) and an explanation listing failed criteria."""
    prompt = build_prompt(instance)
    rubrics = rubric_texts(instance)

    _limiter.wait()
    response = _client().models.generate_content(
        model=JUDGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0,  # deterministic grading
            response_mime_type="application/json",
            response_schema=_Verdict,  # guaranteed schema-valid JSON
        ),
    )
    verdict = response.parsed
    if verdict is None:  # model returned nothing usable
        return {"score": 0, "explanation": response.text or ""}

    by_index = {c.index: c for c in verdict.criteria}
    outcomes = [by_index[i].passed if i in by_index else False for i in range(1, len(rubrics) + 1)]
    failed = [
        f"[{i}] {rubrics[i - 1]} -> {by_index[i].reason if i in by_index else 'not graded'}"
        for i, ok in enumerate(outcomes, start=1)
        if not ok
    ]
    score = cap_score(verdict.score, outcomes)
    explanation = verdict.explanation
    if failed:
        explanation += " FAILED CRITERIA: " + " | ".join(failed)
    return {"score": score, "explanation": explanation}
