"""Pure helpers for building the private RAG corpus (no network calls)."""

from collections.abc import Iterable, Mapping
from pathlib import Path


def list_corpus_files(directory: Path) -> list[Path]:
    """Return the markdown files in `directory`, sorted by name.

    Raises:
        ValueError: if the directory holds no markdown files.
    """
    files = sorted(Path(directory).glob("*.md"))
    if not files:
        raise ValueError(f"No markdown files found in {directory}")
    return files


def find_corpus_by_display_name(
    corpora: Iterable[Mapping[str, str]], display_name: str
) -> str | None:
    """Return the resource name of the corpus with `display_name`, if any."""
    for corpus in corpora:
        if corpus.get("display_name") == display_name:
            return corpus.get("name")
    return None


def upsert_env_var(env_path: Path, key: str, value: str) -> None:
    """Set `key=value` in a dotenv file, replacing an existing line."""
    env_path = Path(env_path)
    lines = env_path.read_text().splitlines() if env_path.exists() else []
    new_line = f"{key}={value}"
    for i, line in enumerate(lines):
        if line.startswith(f"{key}="):
            lines[i] = new_line
            break
    else:
        lines.append(new_line)
    env_path.write_text("\n".join(lines) + "\n")
