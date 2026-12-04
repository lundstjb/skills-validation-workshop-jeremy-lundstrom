"""Draft the ADS eval dataset from the seed cases with Gemini.

Each seed in ``scripts/eval_seeds.py`` carries hand-checked facts. Gemini turns
them into a short reference answer and 3 to 5 pass/fail rubric criteria, using
only the policy corpus and the facts. The output is a draft: read every
reference and rubric against ``corpus/`` and the data file before you trust it.
The script refuses to overwrite an existing file unless ``--force`` is given.

Pass ``--drafts FILE`` to build the dataset from drafts written elsewhere (a JSON
array of ``{"id", "reference", "rubrics"}``) instead of calling Gemini. Use it
when the shared Gemini quota is exhausted.

Usage (from the project root):
    uv run python -m scripts.generate_evalset --output tests/eval/datasets/ads-dataset.json
    uv run python -m scripts.generate_evalset --output ... --drafts drafts.json
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from scripts.eval_seeds import SEEDS, Seed

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "corpus"
GENERATOR_MODEL = "gemini-3.8-flash"
BATCH_SIZE = 8  # 19 seeds take 3 model calls, far below the shared quota

SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {
            "id": {"type": "STRING"},
            "reference": {"type": "STRING"},
            "rubrics": {"type": "ARRAY", "items": {"type": "STRING"}},
        },
        "required": ["id", "reference", "rubrics"],
    },
}


def load_corpus(directory: Path = CORPUS_DIR) -> str:
    """Return all policy documents as one string."""
    return "\n\n".join(p.read_text() for p in sorted(directory.glob("*.md")))


def build_prompt(corpus: str, seeds: list[Seed]) -> str:
    """Build the generator prompt for one batch of seeds."""
    cases = "\n".join(
        f"- id: {s['id']}\n  operator prompt: {s['prompt']}\n  facts: "
        + " | ".join(s["facts"])
        for s in seeds
    )
    return f"""You write evaluation data for a storm-operations assistant for a fictional agency.

Policy documents:
{corpus}

For each case below, write:
- reference: the ideal reply in 2 to 4 plain sentences. Use only the facts given.
  Cite policy as "Policy NN, section X" where a fact gives it. Do not add facts.
- rubrics: 3 to 5 criteria. Each is one claim a grader can mark pass or fail from
  the reply alone, for example "States that PLW-102 was chosen." Include one
  criterion for anything the reply must NOT do or say. Include one criterion
  that every cited rule is attributed to the policy, when a policy applies. Make
  each criterion specific to the case.

Return a JSON array with one object per case: id, reference, rubrics.

Cases:
{cases}"""


def draft_batch(client: genai.Client, prompt: str) -> list[dict[str, Any]]:
    """Call the generator model, retrying on transient errors."""
    for attempt in range(5):
        try:
            out = client.models.generate_content(
                model=GENERATOR_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=SCHEMA,
                    temperature=0.3,
                ),
            )
            return json.loads(out.text)
        except Exception as exc:  # noqa: BLE001 - retry on any transient error
            if attempt == 4:
                raise
            print(f"retry {attempt + 1} after {type(exc).__name__}", file=sys.stderr)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("unreachable")


def to_case(seed: Seed, draft: dict[str, Any]) -> dict[str, Any]:
    """Build one dataset case in the Gemini platform eval format."""
    rubrics = [
        {
            "rubric_id": f"{seed['id']}-r{i}",
            "content": {"property": {"description": text}},
        }
        for i, text in enumerate(draft["rubrics"], start=1)
    ]
    return {
        "eval_case_id": seed["id"],
        "prompt": {"role": "user", "parts": [{"text": seed["prompt"]}]},
        "reference": {
            "response": {"role": "model", "parts": [{"text": draft["reference"]}]}
        },
        "rubric_groups": {"case_criteria": {"rubrics": rubrics}},
        "category": seed["category"],
        "expected_agent": seed["expected_agent"],
        "expected_tools": seed["expected_tools"],
        "forbidden_tools": seed["forbidden_tools"],
    }


def main() -> None:
    """Draft the dataset and write it to ``--output``."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--force", action="store_true", help="Overwrite the file.")
    parser.add_argument(
        "--drafts",
        type=Path,
        help="Build from this drafts file instead of calling Gemini.",
    )
    args = parser.parse_args()
    if args.output.exists() and not args.force:
        raise SystemExit(f"{args.output} exists. Pass --force to overwrite it.")

    drafts: dict[str, dict[str, Any]] = {}
    if args.drafts:
        drafts = {d["id"]: d for d in json.loads(args.drafts.read_text())}
    else:
        load_dotenv(ROOT / ".env")
        client = genai.Client()
        corpus = load_corpus()
        for start in range(0, len(SEEDS), BATCH_SIZE):
            batch = SEEDS[start : start + BATCH_SIZE]
            for item in draft_batch(client, build_prompt(corpus, batch)):
                drafts[item["id"]] = item
            time.sleep(5)

    missing = [s["id"] for s in SEEDS if s["id"] not in drafts]
    if missing:
        raise SystemExit(f"No draft for: {', '.join(missing)}")
    cases = [to_case(s, drafts[s["id"]]) for s in SEEDS]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"eval_cases": cases}, indent=2) + "\n")
    print(f"Wrote {len(cases)} draft cases to {args.output}. Review them by hand.")


if __name__ == "__main__":
    main()
