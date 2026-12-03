"""Unit tests for the corpus setup helpers (no network calls)."""

from pathlib import Path

import pytest

from scripts.corpus_setup import (
    find_corpus_by_display_name,
    list_corpus_files,
    upsert_env_var,
)


def test_list_corpus_files_returns_sorted_markdown(tmp_path: Path) -> None:
    (tmp_path / "02-b.md").write_text("b")
    (tmp_path / "01-a.md").write_text("a")
    (tmp_path / "notes.txt").write_text("ignored")
    assert [p.name for p in list_corpus_files(tmp_path)] == ["01-a.md", "02-b.md"]


def test_list_corpus_files_empty_directory_raises(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        list_corpus_files(tmp_path)


def test_find_corpus_by_display_name_match_and_miss() -> None:
    corpora = [
        {"display_name": "other", "name": "projects/p/locations/l/ragCorpora/1"},
        {"display_name": "target", "name": "projects/p/locations/l/ragCorpora/2"},
    ]
    assert find_corpus_by_display_name(corpora, "target").endswith("/2")
    assert find_corpus_by_display_name(corpora, "missing") is None


def test_upsert_env_var_adds_and_replaces(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    env.write_text("A=1\n")
    upsert_env_var(env, "RAG_CORPUS", "first")
    upsert_env_var(env, "RAG_CORPUS", "second")
    assert env.read_text() == "A=1\nRAG_CORPUS=second\n"


def test_upsert_env_var_creates_missing_file(tmp_path: Path) -> None:
    env = tmp_path / ".env"
    upsert_env_var(env, "RAG_CORPUS", "x")
    assert env.read_text() == "RAG_CORPUS=x\n"
