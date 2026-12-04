"""Unit tests for the judge's rate limiter."""

import importlib.util
from pathlib import Path

_PATH = Path(__file__).parents[1] / "eval" / "response_quality.py"
_spec = importlib.util.spec_from_file_location("response_quality", _PATH)
assert _spec and _spec.loader
response_quality = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(response_quality)


def test_limiter_spaces_back_to_back_calls() -> None:
    """Happy path: 4 calls at 60 per minute start 1 second apart."""
    now = [100.0]
    sleeps: list[float] = []

    def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds

    limiter = response_quality.RateLimiter(
        60, clock=lambda: now[0], sleep=fake_sleep
    )
    for _ in range(4):
        limiter.wait()
    assert sleeps == [1.0, 1.0, 1.0]


def test_limiter_does_not_sleep_after_idle_gap() -> None:
    """Edge case: a call after a long pause starts immediately."""
    now = [0.0]
    sleeps: list[float] = []
    limiter = response_quality.RateLimiter(
        60, clock=lambda: now[0], sleep=sleeps.append
    )
    limiter.wait()
    now[0] = 500.0
    limiter.wait()
    assert sleeps == []
