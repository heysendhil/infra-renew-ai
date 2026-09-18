"""Safe document loading for the RAG knowledge base (Task 11.2).

Loads knowledge/**/*.md files, parsing a simple `---`-delimited
frontmatter block for metadata (document_type, vendor, policy_area,
source) and the remaining text as content. Never evaluates or
executes file content - purely text parsing, the same "extract text
safely" principle Task 7.2's document ingestion already established.
"""

from dataclasses import dataclass
from pathlib import Path

DEFAULT_KNOWLEDGE_DIR = str(Path(__file__).resolve().parents[3] / "knowledge")


@dataclass(frozen=True)
class LoadedDocument:
    document_id: str
    document_type: str
    vendor: str
    policy_area: str
    source: str
    text: str


def _parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    """Split a `---\\nkey: value\\n---\\n\\nbody` file into (metadata, body).

    Line-based key:value parsing only - never a general YAML parser -
    since this content is our own simulated knowledge base, not
    externally-supplied data requiring a hardened parser.
    """
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, raw

    metadata: dict[str, str] = {}
    body_start = None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            body_start = i + 1
            break
        if ":" in line:
            key, _, value = line.partition(":")
            metadata[key.strip()] = value.strip()

    if body_start is None:
        return {}, raw

    body = "\n".join(lines[body_start:]).strip()
    return metadata, body


def load_knowledge_documents(knowledge_dir: str | Path) -> list[LoadedDocument]:
    """Load every .md file under `knowledge_dir`, recursively, deterministically ordered."""
    knowledge_dir = Path(knowledge_dir)
    documents: list[LoadedDocument] = []

    for path in sorted(knowledge_dir.rglob("*.md")):
        raw = path.read_text(encoding="utf-8", errors="replace")
        metadata, body = _parse_frontmatter(raw)
        relative = path.relative_to(knowledge_dir).as_posix()
        documents.append(
            LoadedDocument(
                document_id=relative,
                document_type=metadata.get("document_type", ""),
                vendor=metadata.get("vendor", ""),
                policy_area=metadata.get("policy_area", ""),
                source=metadata.get("source", f"knowledge/{relative}"),
                text=body,
            )
        )

    return documents
