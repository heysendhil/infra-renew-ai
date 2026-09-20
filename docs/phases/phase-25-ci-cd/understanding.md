# Phase 25 — CI/CD

_Status: **PARTIALLY COMPLETE — the workflow is fully written and every step's underlying command was verified locally to actually succeed; the workflow itself has never been run by real GitHub Actions in this environment (no `git remote`/GitHub repository is configured here), and its Docker-build job carries forward Phase 24's identical, disclosed Docker-unavailable blocker. Neither gap is fabricated as passing.**_

## Purpose

Phase 25 is defined in `INFRARENEW_AI_CLAUDE_CODE_TASKS.md`:

- **Task 25.1.** Create GitHub Actions: checkout, Python setup, backend tests, frontend tests, security checks, build.
- **Task 25.2.** Add Docker image build validation. Do not deploy automatically to production yet.

## Task 25.1 — GitHub Actions Workflow

`.github/workflows/ci.yml` defines exactly the named steps, split across two independent jobs plus the Task 25.2 job:

- **`backend`**: checkout → `actions/setup-python@v5` (3.11) → `pip install ".[dev]"` → `python -m pytest -q` (backend tests) → `pip check` → `python -m app.security.secret_scanner` (security checks — Phase 23's own real deliverable, not a new tool).
- **`frontend`**: checkout → `actions/setup-node@v4` (20) → `npm ci` → `npm run lint` → `npx tsc --noEmit` → `npm audit --audit-level=high` (security checks) → `npm run build` (frontend "tests" — see Known Limitations for the honest scoping of this term).
- **`docker-build`** (Task 25.2, depends on both above): `docker build` for both `backend/Dockerfile` and `frontend/Dockerfile` — build validation only, no push to any registry, no deploy step anywhere in the file.

**Every non-Docker step's underlying command was actually run locally before this file was written** (not assumed to work from reading documentation) — see `test.md` for the exact commands and their real output: a clean-venv `pip install ".[dev]"` followed by the full 749-test suite, `pip check`, the secret scanner, `npm ci`/`lint`/`tsc`/`npm audit`/`npm run build` all genuinely executed and passed.

**Honest scoping of "frontend tests"**: no JavaScript test framework is an authorized V1 technology (Playwright is V1.5 per `CLAUDE.md`; Phases 19/20/22/23 all documented this same constraint). "Frontend tests" in this workflow therefore means lint + type-check + a successful production build — the same three checks this session has used as its own local frontend verification method since Phase 19 — never a fabricated unit/E2E test suite that does not exist.

## Task 25.2 — Docker Image Build Validation

Both images' `docker build` commands are present in the workflow exactly as Task 25.2 asks, and no deploy step exists anywhere in the file (satisfying "do not deploy automatically to production yet" trivially, since nothing deploys at all). **This job's actual execution carries forward Phase 24's identical, disclosed constraint**: no Docker installation exists in this development environment, so `docker build` itself was never run here, on either Dockerfile, by this session. What *was* verified locally in Phase 24 (and reconfirmed unchanged in this phase) is each Dockerfile's real underlying install/build/serve sequence, executed directly outside a container — see Phase 24's `test.md` for that evidence, which this phase's workflow file assumes but does not re-fabricate.

## Distinguishing Local vs. Remote CI Validation (Explicit, Per This Session's Rule)

This session's own instructions require distinguishing local from remote CI validation and forbid claiming GitHub Actions succeeded remotely unless it actually ran. **This repository has no `git remote` configured and no GitHub repository exists for it in this environment** (confirmed: `git remote -v` returns nothing; the `gh` CLI is not installed at all). Consequently:

- **What is true**: `.github/workflows/ci.yml` is syntactically valid YAML with the correct GitHub Actions job/step schema (checkout/setup-python/setup-node action versions, `working-directory`, trigger events), and every command it invokes was independently, genuinely run and passed locally in this session, in isolated environments matching what the workflow specifies (a clean Python venv, a real `npm ci`).
- **What is NOT true, and is not claimed**: that GitHub Actions itself has ever parsed, scheduled, or executed this workflow; that any GitHub-hosted runner, its specific OS image, its exact pre-installed tool versions, or its network/registry access behave identically to this local verification; that any commit has ever been pushed to a remote where this workflow could run.

## Consistency With Existing Architecture Documentation

No pre-existing architecture document named a specific CI design — this phase's job split (backend/frontend/docker-build) and step selection are original to this phase, directly reusing Phase 21-24's own already-tested tooling (`pytest`, `app/security/secret_scanner.py`, the Phase 24 Dockerfiles) rather than introducing anything new.

## Actual Files Created

- `.github/workflows/ci.yml`

## Files Modified

None — this phase adds a new, self-contained file and reuses every prior phase's tooling unchanged.

## Known Limitations

1. **The workflow has never been run by real GitHub Actions** — no remote/GitHub repository is configured in this environment (see above). This is the phase's primary, disclosed limitation.
2. **`docker-build`'s two steps were never actually executed** — Docker is not installed in this environment (Phase 24's identical, carried-forward blocker).
3. **"Frontend tests" means lint + type-check + build**, not a unit/E2E test suite — no JavaScript test framework is an authorized V1 technology.
4. **No GitHub Actions-specific linter** (e.g. `actionlint`) was available in this environment to validate the file beyond generic YAML syntax and manual schema review.
5. **No caching/artifact-upload/matrix-build features were added** beyond `actions/setup-node@v4`'s built-in npm cache — kept intentionally minimal, matching exactly what Task 25.1/25.2 ask for, not more.

## Scope

Exactly Tasks 25.1 and 25.2, implemented and locally verified to the maximum extent possible; the remote-execution and Docker-build-execution gaps are both disclosed, not fabricated.

## Out of Scope (confirmed not implemented in this phase)

Production Readiness (Phase 26) and beyond. No image push to any container registry. No deployment of any kind, automatic or otherwise.

## Dependencies

Phase 24 (Docker) — commit `81698a9`; directly reuses both Dockerfiles unmodified. Phase 23 (Security & AI Safety) — commit `e8c5937`; directly reuses `app/security/secret_scanner.py` unmodified as the workflow's security-check step.

## Future Considerations

If this repository is ever connected to a real GitHub remote, the very first, most valuable action is pushing a branch and observing this workflow's real first run — that would be the first genuine confirmation that the GitHub-hosted runner environment (not just this local approximation) actually satisfies every step.

## Validation Pass — 2026-09-20

**Implementation status**: unchanged. **Validation status**: Docker has since become available in this environment - the `docker-build` job's exact two commands were run for real, character-for-character, and both succeeded (see `test.md`). Every other referenced command was re-confirmed against the current tree. **Environment limitations**: this repository still has no `git remote` configured, so the workflow as a whole has never run under real GitHub Actions - this remains true and is not claimed otherwise. **Known gaps**: none newly found; the Docker-build local-execution gap is now closed.
