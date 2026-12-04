"""Create the ADS policy RAG Engine corpus and upload the corpus files.

Usage (from the project root):
    uv run python -m scripts.create_corpus [--dry-run]

Reads GOOGLE_CLOUD_PROJECT from .env and uses the RAG_REGION below. The script
is idempotent: it reuses a corpus with the same display name and skips files
that were already uploaded. On success it writes RAG_CORPUS to .env.
"""

import argparse
import os
from pathlib import Path

import agentplatform
from agentplatform import types
from dotenv import load_dotenv

from scripts.corpus_setup import (
    find_corpus_by_display_name,
    list_corpus_files,
    upsert_env_var,
)

ROOT = Path(__file__).resolve().parent.parent
CORPUS_DIR = ROOT / "corpus"
ENV_PATH = ROOT / ".env"
RAG_REGION = "us-west1"
CORPUS_DISPLAY_NAME = "ads-policy-corpus"
CORPUS_DESCRIPTION = "ADS (fictional Alaska Department of Snow) policy and procedure documents."


def main() -> None:
    """Create or reuse the corpus, upload files, and record its resource name."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List files only.")
    args = parser.parse_args()

    files = list_corpus_files(CORPUS_DIR)
    if args.dry_run:
        print(f"Would upload {len(files)} files to {CORPUS_DISPLAY_NAME}:")
        for path in files:
            print(f"  {path.name}")
        return

    load_dotenv(ENV_PATH)
    project = os.environ["GOOGLE_CLOUD_PROJECT"]
    client = agentplatform.Client(project=project, location=RAG_REGION)

    existing = [
        {"display_name": c.display_name, "name": c.name}
        for c in (client.rag.list_corpora().rag_corpora or [])
    ]
    corpus_name = find_corpus_by_display_name(existing, CORPUS_DISPLAY_NAME)
    if corpus_name:
        print(f"Reusing corpus {corpus_name}")
    else:
        corpus = client.rag.create_corpus(
            rag_corpus=types.RagCorpus(
                display_name=CORPUS_DISPLAY_NAME, description=CORPUS_DESCRIPTION
            )
        )
        corpus_name = corpus.name
        print(f"Created corpus {corpus_name}")

    uploaded = {
        f.display_name
        for f in (client.rag.list_files(name=corpus_name).rag_files or [])
    }
    for path in files:
        if path.name in uploaded:
            print(f"Skipping {path.name} (already uploaded)")
            continue
        client.rag.upload_file(
            corpus_name=corpus_name, path=str(path), display_name=path.name
        )
        print(f"Uploaded {path.name}")

    present = {
        f.display_name
        for f in (client.rag.list_files(name=corpus_name).rag_files or [])
    }
    missing = sorted({p.name for p in files} - present)
    if missing:
        raise SystemExit(
            f"Upload check failed. Missing from the corpus: {', '.join(missing)}. "
            "Run the script again to upload them."
        )

    upsert_env_var(ENV_PATH, "RAG_CORPUS", corpus_name)
    print(f"RAG_CORPUS={corpus_name} written to {ENV_PATH.name}")


if __name__ == "__main__":
    main()
