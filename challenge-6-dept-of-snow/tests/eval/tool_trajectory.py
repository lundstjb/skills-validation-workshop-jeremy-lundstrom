"""Code metric: did the agents call the expected tools and avoid forbidden ones?"""

from trace_utils import expectations, tool_names


def missing_tools(expected: list[str], called: list[str]) -> list[str]:
    """Return expected tools not called. ``a|b`` means either one counts."""
    return [
        spec
        for spec in expected
        if not any(alt in called for alt in spec.split("|"))
    ]


def evaluate(instance):
    """Score 1 when every expected tool was called and no forbidden tool was."""
    exp = expectations(instance)
    called = tool_names(instance)
    missing = missing_tools(exp["expected_tools"], called)
    forbidden = [t for t in exp["forbidden_tools"] if t in called]
    ok = not missing and not forbidden
    return {
        "score": 1 if ok else 0,
        "explanation": (
            f"called {called}; missing {missing or 'none'}; "
            f"forbidden used {forbidden or 'none'}"
        ),
    }
