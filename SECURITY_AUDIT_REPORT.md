# Security Audit Report: InfraRenew AI

| | |
|---|---|
| Date | 2026-12-17 |
| Scope | Working tree and full Git history (41 commits). Checked against the public GitHub repository, which matches the local copy. |
| Tools | Gitleaks 8.30.1 (redacted output), `git grep` / `git log -p` pattern searches, `git check-ignore` |
| Result | **No real credentials or personal data are committed.** A weak default database password and a network-exposed database port were fixed. |

No secret values appear in this report.

## 1. Findings

| # | Severity | Finding | Status |
|---|---|---|---|
| I1 | Medium | The local Postgres password defaulted to the same value as the username, in `.env.example` and as a fallback in `docker-compose.yml`. Anyone reading the public repo knows it. | **Fixed**: `POSTGRES_PASSWORD` now has no default; compose stops with a clear error until it is set in `.env`. `.env.example` uses `CHANGE_ME`. |
| I2 | Medium | Postgres was published as `5433:5432`, reachable from any network the machine is on. | **Fixed**: bound to `127.0.0.1:5433:5432`. |
| I3 | Low | `.gitignore` lacked rules for keys and certificates (`*.pem`, `*.key`, `*.p12`, `*.pfx`), credential JSON files, `.envrc` and root `/logs/`. | **Fixed** |
| I4 | Info | Gitleaks flags `backend/app/synthetic_data/scenarios.py:613` (a scenario key name). | False positive; recorded in `.gitleaksignore` |
| I5 | Info | Tests contain `sk-…`, `AKIA…EXAMPLE` and a `BEGIN RSA PRIVATE KEY` block whose body is literally `MIIB...`. They are fixtures for the project's own secret scanner. | False positive; already allowlisted in `backend/app/security/secret_scanner.py` |
| I6 | Info | `backend/app/config.py` falls back to the stock local `postgres:postgres@localhost` URL when `DATABASE_URL` is unset. This is the well-known Postgres default, not a project secret. | No change (local development only) |
| I7 | Info | Commit metadata is public: author name, personal email, and on one commit an email that contains the Mac's hostname. | Manual (section 5) |

### Checks with no findings

- Real API keys, tokens or passwords in source, YAML, JSON or docs: none. `OPENAI_API_KEY` and `AUTH_TOKEN_*` are empty in `.env.example`.
- Absolute local paths, personal emails or phone numbers in tracked files: none. The emails present are `example.com` test addresses.
- `.env` files ever committed: none. Only `.env.example` is tracked.

## 2. Files modified

| File | Change |
|---|---|
| `docker-compose.yml` | `POSTGRES_PASSWORD` is required (`${POSTGRES_PASSWORD:?…}`) in the `postgres` service and the backend `DATABASE_URL`. The Postgres port is bound to `127.0.0.1`. |
| `.env.example` | `POSTGRES_PASSWORD=CHANGE_ME`, with a comment on generating one; header updated to say values are placeholders. |
| `backend/app/security/secret_scanner.py` | Updated the two allowlist explanations for `docker-compose.yml` and `.env.example` so they match the new configuration. No logic change. |
| `.gitignore` | Appended missing rules (keys and certificates, credential JSON, `.envrc`, `.streamlit/secrets.toml`, `/logs/`, `coverage/`). No rule removed. |
| `.gitleaksignore` | New. Records the reviewed false positive (I4). |
| `SECURITY_AUDIT_REPORT.md` | This report (new). |

Nothing was committed or pushed, and Git history was not modified.

## 3. Validation

| Check | Result |
|---|---|
| Gitleaks, full history | No leaks found |
| Gitleaks, all files that would be committed | No leaks found |
| Tracked files hidden by the new ignore rules | None |
| `docker-compose.yml` | Valid YAML |
| Backend test suite | 901 passed (includes the compose-config and secret-scanning tests) |

## 4. Action needed before the next `docker compose up`

Create an untracked `.env` at the repository root:

```
cp .env.example .env
# then replace CHANGE_ME with the output of: openssl rand -hex 24
```

If a `postgres_data` volume already exists, Postgres keeps the password it was created with. Either put the old development password in your local `.env`, or recreate the volume with `docker compose down -v`, which deletes the local database data.

## 5. Remaining items for manual attention

1. **Commit identity:** future commits can use your GitHub no-reply email. Removing the name, email and hostname from existing commits needs a history rewrite and a force-push, which requires your explicit approval.
2. **The old default password stays in Git history.** It was only ever a local development default, so it is not exploitable unless a database still uses it and is reachable. The localhost binding above closes that.
3. **CI:** add a Gitleaks step and enable GitHub secret scanning with push protection.
