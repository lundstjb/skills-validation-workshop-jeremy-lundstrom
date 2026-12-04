#!/usr/bin/env bash
# Usage: scripts/run_eval.sh <prompt_version> <model> <dataset: tuning|heldout>
# Runs one cell of the evaluation matrix. Exits non-zero on a CLI error or if any
# case is missing from the results. Does not fail on score thresholds.
set -euo pipefail

if [ "$#" -ne 3 ]; then
  echo "usage: $0 <prompt_version: v1|v2> <model> <dataset: tuning|heldout>" >&2
  exit 2
fi
PROMPT_VERSION="$1"
AGENT_MODEL="$2"
DATASET="$3"
export PROMPT_VERSION AGENT_MODEL

cd "$(dirname "$0")/.."
# agents-cli reuses a running local server, which keeps the environment it started with.
# Stop any leftover one so PROMPT_VERSION and AGENT_MODEL take effect for this run.
pkill -f "uvicorn app.fast_api_app" 2>/dev/null || true
sleep 1
# The pro agent calls the Gemini API with a key kept in .env (see app/agent.py). The local
# server does not read this variable from .env itself, so export it here without printing it.
if [ -z "${PRO_GEMINI_API_KEY:-}" ] && [ -f .env ]; then
  PRO_GEMINI_API_KEY="$(grep '^PRO_GEMINI_API_KEY=' .env | cut -d= -f2- | tr -d "\"'" || true)"
  export PRO_GEMINI_API_KEY
fi
DATA="evals/capitals-${DATASET}.json"
OUT="artifacts/runs/${PROMPT_VERSION}-${AGENT_MODEL}-${DATASET}"
[ -f "$DATA" ] || { echo "missing dataset $DATA" >&2; exit 2; }

rm -rf "$OUT"
agents-cli eval run \
  --dataset "$DATA" \
  --config evals/eval_config.yaml \
  --output "$OUT" \
  --concurrency "${EVAL_CONCURRENCY:-2}" \
  --qps "${EVAL_QPS:-1}"

# Every dataset case must appear in the results.
python3 - "$DATA" "$OUT" <<'PY'
import glob, json, sys
data = json.load(open(sys.argv[1]))
files = sorted(glob.glob(sys.argv[2] + "/results_*.json"))
if not files:
    sys.exit("no results file written")
res = json.load(open(files[-1]))
want, got = len(data["eval_cases"]), len(res["eval_case_results"])
if want != got:
    sys.exit(f"expected {want} cases in results, found {got}")
print(f"ok: {got} cases in {files[-1]}")
PY
