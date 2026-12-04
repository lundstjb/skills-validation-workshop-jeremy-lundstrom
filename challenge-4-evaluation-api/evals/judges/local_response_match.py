"""Metric response_match: one slice of the merged gemini-2.5-pro judge call."""

import judge_common as jc


def evaluate(instance: dict) -> dict:
    return jc.metric(instance, "response_match")
