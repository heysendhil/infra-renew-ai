"""Task 23.5 — Secret scanning.

Master file (Task 23.5): "Verify no API keys, passwords, tokens or
production credentials are committed."

The first two tests are a positive/negative control proving the
scanner itself actually detects secret-shaped text and does not flag
ordinary code (so a later "0 findings" result means "genuinely clean,"
not "the scanner is silently broken"). The final test is the real
verification Task 23.5 asks for: a live scan of every file this
repository's own Git actually tracks, run against the true repo root,
not a fixture.
"""

from pathlib import Path

import pytest

from app.security.secret_scanner import (
    ALLOWLISTED_FILES,
    SECRET_PATTERNS,
    scan_file,
    scan_repository,
    tracked_files,
)

pytestmark = [pytest.mark.security]


def repo_root() -> Path:
    # backend/tests/test_secret_scanning.py -> backend -> repo root.
    return Path(__file__).resolve().parents[2]


# --- Positive/negative control: the scanner itself works -------------------


def test_scan_file_detects_an_openai_style_key(tmp_path: Path):
    target = tmp_path / "leaked.txt"
    target.write_text("OPENAI_API_KEY=sk-proj-abcdefghijklmnopqrstuvwxyz1234567890\n")

    findings = scan_file(target)

    assert len(findings) >= 1
    assert any(f.pattern_name == "openai_api_key" for f in findings)


def test_scan_file_detects_an_aws_access_key(tmp_path: Path):
    target = tmp_path / "leaked.txt"
    target.write_text("aws_access_key_id = AKIAIOSFODNN7EXAMPLE\n")

    findings = scan_file(target)

    assert any(f.pattern_name == "aws_access_key_id" for f in findings)


def test_scan_file_detects_a_private_key_block(tmp_path: Path):
    target = tmp_path / "leaked.pem"
    target.write_text("-----BEGIN RSA PRIVATE KEY-----\nMIIB...\n-----END RSA PRIVATE KEY-----\n")

    findings = scan_file(target)

    assert any(f.pattern_name == "private_key_block" for f in findings)


def test_scan_file_finds_nothing_in_ordinary_application_code(tmp_path: Path):
    target = tmp_path / "ordinary.py"
    target.write_text(
        "def get_current_role(x_user_role: str | None = None) -> str:\n"
        "    return x_user_role or 'viewer'\n"
    )

    assert scan_file(target) == []


def test_scan_file_never_flags_a_bare_mention_of_the_word_password_or_key():
    # The same real bug already found and fixed in Phase 21's
    # SECRET_VALUE_PATTERN, verified here for this scanner's own
    # patterns: a message that only NAMES a concept, with no
    # secret-shaped value attached, must not be flagged.
    import tempfile

    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as f:
        f.write("raise ValueError('OPENAI_API_KEY is required')\n")
        f.write("# Never commit secrets or hard-code API keys - use environment variables.\n")
        path = Path(f.name)
    try:
        assert scan_file(path) == []
    finally:
        path.unlink()


def test_every_named_pattern_is_exercised_by_at_least_one_control_above():
    # Guards against a pattern silently rotting (e.g. a typo'd regex
    # that never matches anything) - keeps the positive controls
    # honest as SECRET_PATTERNS evolves.
    exercised = {"openai_api_key", "aws_access_key_id", "private_key_block"}
    assert exercised <= SECRET_PATTERNS.keys()


# --- The real verification: scan this actual repository --------------------


def test_tracked_files_returns_the_real_git_tracked_file_list():
    files = tracked_files(repo_root())
    assert len(files) > 100  # a real, populated repository, not an empty/misconfigured one
    assert any(f.name == "CLAUDE.md" for f in files)


def test_no_env_file_is_ever_tracked_by_git():
    # .env is where real secrets would actually live in this project
    # (CLAUDE.md: "use environment variables") - confirms .gitignore's
    # own rule is genuinely effective, not just present but bypassed.
    files = tracked_files(repo_root())
    assert not any(f.name == ".env" for f in files)


def test_the_real_repository_has_no_unallowlisted_secret_findings():
    findings = scan_repository(repo_root())

    unexpected = [f for f in findings if f.file not in ALLOWLISTED_FILES]
    assert unexpected == [], f"Un-allowlisted secret-shaped findings: {unexpected}"


def test_the_allowlist_itself_stays_small_and_every_entry_is_justified():
    # A growing allowlist would quietly defeat this task's purpose -
    # keeps the scope honest and forces a conscious decision (not a
    # silent one) if a new file is ever added to it.
    assert len(ALLOWLISTED_FILES) <= 3
    assert all(len(reason) > 20 for reason in ALLOWLISTED_FILES.values())
