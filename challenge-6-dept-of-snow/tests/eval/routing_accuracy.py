"""Code metric: did the router hand the request to the expected specialist?"""

from trace_utils import SPECIALISTS, expectations, transfers


def evaluate(instance):
    """Score 1 when routing matches ``expected_agent``, else 0.

    ``expected_agent == "none"`` means the router must decline without
    transferring. Otherwise the first transfer must name the expected
    specialist, and the run must not hop to a different specialist afterwards.
    """
    expected = expectations(instance)["expected_agent"]
    hops = [t for t in transfers(instance) if t in SPECIALISTS]
    if expected == "none":
        ok = not hops
        why = "no transfer" if ok else f"transferred to {hops}"
    else:
        ok = bool(hops) and hops[0] == expected and set(hops) == {expected}
        why = f"transfers: {hops or 'none'}"
    return {"score": 1 if ok else 0, "explanation": f"expected {expected}; {why}"}
