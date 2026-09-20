"""Task 23.5 — Secret scanning.

Master file, Task 23.5: "Verify no API keys, passwords, tokens or
production credentials are committed."

Scans every file Git actually tracks in the repository (`git
ls-files`) - the same set that would be pushed to a remote - for
secret-*shaped* values, reusing the same "match a real secret value,
never a bare keyword" design already established and bug-fixed in
`app/observability/logging_config.py`'s `SECRET_VALUE_PATTERN` (Phase
21): a keyword-only scan would flag this very module's own docstrings
and comments (which legitimately discuss "API keys" and "passwords"
as concepts) as false positives.

`ALLOWLISTED_FILES` is a short, explicit, individually-justified list
of the only files in this repository that legitimately contain
secret-*shaped* (never real, never functional) text: Phase 21's
redaction unit tests and this module's own positive-control tests
(`tests/test_secret_scanning.py`), both of which must construct
literal secret-shaped strings to prove their respective detection
logic actually catches them. Every entry names why. Also usable
directly as a CI check (Phase 25): `python -m app.security.secret_scanner`
exits non-zero if any un-allowlisted finding exists.
"""

from __future__ import annotations

import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

# Secret-*value*-shaped patterns, not bare keyword mentions - mirrors
# app/observability/logging_config.py's SECRET_VALUE_PATTERN design
# and its documented, empirically-found bug (an earlier keyword-only
# version redacted the harmless diagnostic message "OPENAI_API_KEY is
# required").
SECRET_PATTERNS: dict[str, re.Pattern[str]] = {
    "openai_api_key": re.compile(r"\bsk-[A-Za-z0-9_-]{10,}\b"),
    "aws_access_key_id": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "private_key_block": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
    "generic_credential_assignment": re.compile(
        r"(?:api[_-]?key|password|secret|token)\s*[=:]\s*['\"]?[A-Za-z0-9_/+.-]{8,}['\"]?",
        re.IGNORECASE,
    ),
}

# path (relative to the repo root, forward slashes) -> justification.
ALLOWLISTED_FILES: dict[str, str] = {
    "backend/tests/test_observability.py": (
        "Task 21.1 redaction unit tests construct literal, synthetic "
        "OpenAI-style-key and key-value-assignment shaped strings to "
        "prove SECRET_VALUE_PATTERN actually catches them - never a "
        "real or functional credential."
    ),
    "backend/tests/test_mcp_client.py": (
        "Phase 27's hardening-pass redaction test "
        "(test_query_storage_platform_redacts_a_secret_shaped_error_"
        "before_returning_it) constructs a literal, synthetic "
        "OpenAI-style-key-shaped string to prove query_storage_"
        "platform()'s error field is genuinely redacted before being "
        "returned to a caller - never a real or functional credential."
    ),
    "backend/tests/test_a2a_client.py": (
        "Phase 28's identical redaction test "
        "(test_call_a2a_skill_redacts_a_secret_shaped_error_before_"
        "returning_it) constructs the same literal, synthetic "
        "OpenAI-style-key-shaped string to prove call_a2a_skill()'s "
        "error field is genuinely redacted before being returned to a "
        "caller - never a real or functional credential."
    ),
    "backend/tests/test_secret_scanning.py": (
        "Task 23.5's own positive-control tests construct literal, "
        "synthetic secret-shaped strings (an OpenAI-style key, an AWS "
        "example key, a placeholder private-key block) in temporary "
        "files to prove this scanner's patterns actually detect them - "
        "never a real or functional credential, and never written to a "
        "file this scanner itself would otherwise scan."
    ),
    "docker-compose.yml": (
        "Task 24.2's local-only Postgres service uses the same "
        "throwaway, non-secret default already established by "
        "app/config.py's pre-existing DATABASE_URL default "
        "(postgres/postgres@localhost) - a real production deployment "
        "must override POSTGRES_PASSWORD via its own untracked .env, "
        "never this committed default."
    ),
    ".env.example": (
        "Documents the same non-secret default named above, by design "
        "(it is the template for the untracked .env a real deployment "
        "would fill in) - never a real credential, and the `.env.*` / "
        "`!.env.example` .gitignore rule already exists specifically "
        "to allow only this one example file to be committed."
    ),
}

# Extensions unlikely to be meaningfully text-scannable, or noisy/
# binary - skipped rather than mis-decoded.
_SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2", ".pdf", ".db", ".sqlite"}


@dataclass(frozen=True)
class SecretFinding:
    file: str
    line_number: int
    pattern_name: str


def tracked_files(repo_root: Path) -> list[Path]:
    """The exact set of files Git would push - `git ls-files`, not a
    filesystem walk, so build artifacts / .gitignore'd files (which
    could include a real, never-committed .env) are never scanned or
    mistaken for something that reached the remote."""
    output = subprocess.run(
        ["git", "ls-files"],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [repo_root / line for line in output.splitlines() if line]


def scan_file(path: Path) -> list[SecretFinding]:
    if path.suffix.lower() in _SKIP_SUFFIXES:
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []  # not scannable as text - never a place a text secret could be legibly stored either

    findings: list[SecretFinding] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        for pattern_name, pattern in SECRET_PATTERNS.items():
            if pattern.search(line):
                findings.append(SecretFinding(file=str(path), line_number=line_number, pattern_name=pattern_name))
    return findings


def scan_repository(repo_root: Path) -> list[SecretFinding]:
    """All findings across every tracked file, excluding
    `ALLOWLISTED_FILES` entries. Each finding's `file` is relative to
    `repo_root`."""
    findings: list[SecretFinding] = []
    for path in tracked_files(repo_root):
        relative = path.relative_to(repo_root).as_posix()
        if relative in ALLOWLISTED_FILES:
            continue
        for finding in scan_file(path):
            findings.append(SecretFinding(file=relative, line_number=finding.line_number, pattern_name=finding.pattern_name))
    return findings


def _main() -> int:  # pragma: no cover - exercised via test_secret_scanning.py's subprocess-free calls
    repo_root = Path(__file__).resolve().parents[3]
    findings = scan_repository(repo_root)
    if not findings:
        print("Secret scan: no findings.")
        return 0
    print(f"Secret scan: {len(findings)} finding(s):")
    for finding in findings:
        print(f"  {finding.file}:{finding.line_number} ({finding.pattern_name})")
    return 1


if __name__ == "__main__":  # pragma: no cover
    sys.exit(_main())
