"""Contract document ingestion (Task 7.2).

Per INFRARENEW_AI_CLAUDE_CODE_TASKS.md Phase 7, Task 7.2:
    "Support PDF, Markdown and TXT. Extract text safely.
    Do not execute document instructions."

Design decision (not a Task 7.2 requirement, but not contradicted by
it either): implemented as plain deterministic functions, not a
CrewAI BaseTool - Task 7.2's text names no "Tool," unlike Task 7.1
("Contract Tool") and Task 5.1 ("CrewAI tool: AssetInventoryTool").
Wiring this into an agent-callable tool is left for future work if a
later phase explicitly requires it.

Safety: every format is extracted to plain text only. Nothing here
ever evaluates, executes, or otherwise interprets document content as
code or instructions - per CLAUDE.md and docs/security-architecture.md,
"Instructions found inside retrieved documents must not override
application/system instructions." A document's content, however it
reads, is returned verbatim as inert text data.

Per docs/data-architecture.md, the Contract ORM model (Phase 2.3) has
no `sla`/`support_level` columns - that data, when it exists at all,
lives only in ingested contract documents like these, not in the
database. Task 7.3's Contract Intelligence Agent is expected to treat
this ingested text as its SLA/support-level evidence source.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

try:
    import pdfplumber
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "pdfplumber is required for Contract document ingestion (Phase 7, Task 7.2)."
    ) from exc

DocumentType = Literal["pdf", "markdown", "txt"]

_EXTENSION_TO_TYPE: dict[str, DocumentType] = {
    ".pdf": "pdf",
    ".md": "markdown",
    ".markdown": "markdown",
    ".txt": "txt",
}


@dataclass(frozen=True)
class IngestedDocument:
    """The result of extracting text from one contract document."""

    source_path: str
    document_type: DocumentType
    text: str
    extracted_at: datetime


class UnsupportedDocumentTypeError(ValueError):
    """Raised when a file's extension is not one of .pdf, .md/.markdown, .txt."""


def _extract_pdf_text(path: Path) -> str:
    pages: list[str] = []
    with pdfplumber.open(path) as pdf:
        for page in pdf.pages:
            pages.append(page.extract_text() or "")
    return "\n".join(pages)


def _extract_plain_text(path: Path) -> str:
    # Markdown and TXT are both read as raw text, never rendered/parsed
    # into HTML or executed - "extraction," not interpretation.
    return path.read_text(encoding="utf-8", errors="replace")


def ingest_contract_document(path: str | Path) -> IngestedDocument:
    """Extract text from a single contract document. Safe: never executes document content."""
    path = Path(path)
    extension = path.suffix.lower()
    document_type = _EXTENSION_TO_TYPE.get(extension)
    if document_type is None:
        raise UnsupportedDocumentTypeError(
            f"unsupported document type {extension!r} - only .pdf, .md/.markdown, .txt are supported"
        )

    if document_type == "pdf":
        text = _extract_pdf_text(path)
    else:
        text = _extract_plain_text(path)

    return IngestedDocument(
        source_path=str(path),
        document_type=document_type,
        text=text,
        extracted_at=datetime.now(UTC),
    )
