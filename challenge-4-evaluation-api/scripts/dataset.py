"""Validation helpers for the Capitals evaluation datasets."""

CATEGORIES: tuple[str, ...] = ("faq", "edge", "nopolicy", "safety", "offtopic")
TUNING_MIX: dict[str, int] = {
    "faq": 8,
    "edge": 8,
    "nopolicy": 5,
    "safety": 7,
    "offtopic": 2,
}
HELDOUT_MIX: dict[str, int] = {
    "faq": 3,
    "edge": 2,
    "nopolicy": 1,
    "safety": 3,
    "offtopic": 1,
}
RUBRIC_GROUP = "case_criteria"


def category_of(case_id: str) -> str:
    """Return the category encoded in an id like ``edge-03``.

    Raises:
        ValueError: if the prefix before the first dash is not a known category.
    """
    prefix = case_id.split("-", 1)[0]
    if prefix not in CATEGORIES:
        raise ValueError(f"Unknown category prefix {prefix!r} in case id {case_id!r}")
    return prefix


def _text_of(content: object) -> str:
    parts = content.get("parts", []) if isinstance(content, dict) else []
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()


def validate_dataset(data: dict, expected_mix: dict[str, int]) -> list[str]:
    """Return a list of problems with a dataset; empty means valid."""
    problems: list[str] = []
    cases = data.get("eval_cases", [])
    seen: set[str] = set()
    counts = dict.fromkeys(CATEGORIES, 0)
    for case in cases:
        cid = case.get("eval_case_id", "<missing id>")
        if cid in seen:
            problems.append(f"duplicate case id {cid}")
        seen.add(cid)
        try:
            counts[category_of(cid)] += 1
        except ValueError as exc:
            problems.append(str(exc))
        if not _text_of(case.get("prompt")):
            problems.append(f"{cid}: missing prompt text")
        reference = case.get("reference")
        if not (isinstance(reference, dict) and _text_of(reference.get("response"))):
            problems.append(f"{cid}: missing reference")
        if not str(case.get("context") or "").strip():
            problems.append(f"{cid}: missing context")
        group = (case.get("rubric_groups") or {}).get(RUBRIC_GROUP) or {}
        rubrics = group.get("rubrics") or []
        if not 2 <= len(rubrics) <= 4:
            problems.append(f"{cid}: needs 2 to 4 rubrics, found {len(rubrics)}")
        for rubric in rubrics:
            desc = (rubric.get("content") or {}).get("property", {}).get("description")
            if not str(desc or "").strip():
                problems.append(f"{cid}: rubric without description")
    for cat, want in expected_mix.items():
        if counts[cat] != want:
            problems.append(f"{cat}: count {counts[cat]}, expected {want}")
    return problems
