"""Task 23.4 — Authentication & Authorization, hardened by a dedicated
production-hardening remediation pass: "Verify: Viewer cannot approve,
Engineer cannot approve, Unauthorized user cannot access protected
data, Approval requires authenticated human action" - now against a
genuinely verified bearer-token credential, not a self-declared header.

Every scenario here is exercised against the real FastAPI app and the
real `app/security/authorization.py` dependencies - no mocking of the
authentication/authorization check itself. See that module's docstring
for the explicit, documented judgment call this test suite verifies: a
minimal, real, shared-secret bearer-token check per role, not full
production RBAC/OIDC (a V1.5 technology, correctly not built here) -
but a genuinely verified credential where the previous implementation
had none.
"""

import io
import uuid

import chromadb
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.dependencies import get_job_store, get_rag_tool, get_session_factory
from app.db.models import Asset, AssetCategory, Environment, LifecycleStatus
from app.db.session import get_db
from app.main import app
from app.observability.logging_config import configure_logging
from app.rag.document_loader import DEFAULT_KNOWLEDGE_DIR
from app.rag.ingestion import ingest_knowledge_directory
from app.services.investigation_store import InvestigationJobStore
from app.tools.rag_tool import RAGTool
from conftest import TEST_AUTH_TOKENS

pytestmark = [pytest.mark.security, pytest.mark.api]


def make_asset(**overrides) -> Asset:
    defaults = dict(
        name="Auth Test Asset",
        category=AssetCategory.STORAGE_ARRAY,
        vendor="NetApp",
        environment=Environment.PRODUCTION,
        lifecycle_status=LifecycleStatus.ACTIVE,
    )
    defaults.update(overrides)
    return Asset(**defaults)


@pytest.fixture()
def log_stream():
    stream = io.StringIO()
    configure_logging(stream=stream)
    yield stream


@pytest.fixture()
def populated_rag_tool():
    client = chromadb.EphemeralClient()
    collection = client.get_or_create_collection(name=f"authz_{uuid.uuid4().hex}")
    ingest_knowledge_directory(collection, DEFAULT_KNOWLEDGE_DIR)
    return RAGTool(collection_factory=lambda: collection)


@pytest.fixture()
def base_client(db_session: Session, populated_rag_tool: RAGTool):
    """Yields a factory for TestClients with an explicit authentication
    credential (or none at all) - unlike every other test file's
    `client` fixture, this one deliberately does NOT default to a
    privileged credential, since that is exactly the boundary this
    file tests.

    `make(role)` with a real role name ("viewer"/"engineer"/"approver")
    sends that role's genuine, verifiable test token as a real
    `Authorization: Bearer <token>` credential. `make(None)` sends no
    Authorization header at all (the unauthenticated case).
    `make(raw_header, raw=True)` sends `raw_header` verbatim as the
    Authorization header's value, for the invalid-credential/malformed-
    input cases a real role name cannot represent."""
    job_store = InvestigationJobStore()

    def _override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_session_factory] = lambda: (lambda: db_session)
    app.dependency_overrides[get_rag_tool] = lambda: populated_rag_tool
    app.dependency_overrides[get_job_store] = lambda: job_store

    def make(role_or_raw_header: str | None, *, raw: bool = False):
        if role_or_raw_header is None:
            headers = {}
        elif raw:
            headers = {"Authorization": role_or_raw_header}
        else:
            headers = {"Authorization": f"Bearer {TEST_AUTH_TOKENS[role_or_raw_header]}"}
        return TestClient(app, headers=headers)

    try:
        yield make
    finally:
        for dep in (get_db, get_session_factory, get_rag_tool, get_job_store):
            app.dependency_overrides.pop(dep, None)


@pytest.fixture()
def approver_client(base_client):
    return base_client("approver")


@pytest.fixture()
def completed_job_id(approver_client: TestClient, db_session: Session) -> str:
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()
    return approver_client.post("/renewals/investigate", json={"asset_id": str(asset.id)}).json()["job_id"]


# --- "Viewer cannot approve" ------------------------------------------------


def test_viewer_cannot_approve_a_recommendation(base_client, completed_job_id: str):
    viewer = base_client("viewer")
    response = viewer.post(f"/recommendations/{completed_job_id}/approve", json={"actor": "a.viewer"})
    assert response.status_code == 403
    assert "cannot approve" in response.json()["detail"].lower()


def test_viewer_cannot_reject_a_recommendation(base_client, completed_job_id: str):
    viewer = base_client("viewer")
    response = viewer.post(f"/recommendations/{completed_job_id}/reject", json={"actor": "a.viewer"})
    assert response.status_code == 403


# --- "Engineer cannot approve" ----------------------------------------------


def test_engineer_cannot_approve_a_recommendation(base_client, completed_job_id: str):
    engineer = base_client("engineer")
    response = engineer.post(f"/recommendations/{completed_job_id}/approve", json={"actor": "an.engineer"})
    assert response.status_code == 403
    assert "cannot approve" in response.json()["detail"].lower()


def test_engineer_cannot_reject_a_recommendation(base_client, completed_job_id: str):
    engineer = base_client("engineer")
    response = engineer.post(f"/recommendations/{completed_job_id}/reject", json={"actor": "an.engineer"})
    assert response.status_code == 403


def test_only_approver_can_approve(base_client, completed_job_id: str):
    approver = base_client("approver")
    response = approver.post(f"/recommendations/{completed_job_id}/approve", json={"actor": "an.approver"})
    assert response.status_code == 200
    assert response.json()["action"] == "approved"


# --- "Unauthorized user cannot access protected data" -----------------------
# "Protected data" here = the write/action endpoints (investigate,
# approve, reject) - the ones docs/security-architecture.md already
# names as "the highest-consequence operations in the system" and
# scopes authorization enforcement to explicitly.


def test_unauthenticated_request_with_no_credential_cannot_start_an_investigation(
    base_client, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    unauthenticated = base_client(None)
    response = unauthenticated.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert response.status_code == 401
    assert "required" in response.json()["detail"].lower()


def test_invalid_credentials_that_match_no_configured_role_are_rejected(base_client, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    invalid = base_client("Bearer not-a-real-token-at-all", raw=True)
    response = invalid.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert response.status_code == 401
    assert "invalid" in response.json()["detail"].lower()


@pytest.mark.parametrize(
    "malformed_header",
    [
        "not-a-bearer-token-at-all",  # no scheme at all
        "Basic dXNlcjpwYXNz",  # wrong scheme
        "Bearer",  # scheme with no token
        "Bearer ",  # scheme with an empty/whitespace-only token
    ],
)
def test_malformed_authentication_input_is_rejected_safely(base_client, db_session: Session, malformed_header):
    # Never a 500 - a real, deliberately malformed credential must
    # always be handled as a clean, safe 401, never an uncaught
    # exception reaching the caller.
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    malformed = base_client(malformed_header, raw=True)
    response = malformed.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert response.status_code == 401
    assert "malformed" in response.json()["detail"].lower() or "required" in response.json()["detail"].lower()


def test_unauthenticated_request_with_no_credential_cannot_approve(base_client, completed_job_id: str):
    unauthenticated = base_client(None)
    response = unauthenticated.post(f"/recommendations/{completed_job_id}/approve", json={"actor": "nobody"})
    assert response.status_code == 401


# --- "Credentials are never exposed in a response" ---------------------------


def test_invalid_token_is_never_echoed_back_in_the_response_body(base_client, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()
    secret_looking_token = "Bearer this-exact-string-must-never-appear-in-any-response"  # noqa: S105

    invalid = base_client(secret_looking_token, raw=True)
    response = invalid.post("/renewals/investigate", json={"asset_id": str(asset.id)})

    assert "this-exact-string-must-never-appear-in-any-response" not in response.text


def test_a_real_valid_token_is_never_echoed_back_in_a_successful_response(
    base_client, db_session: Session
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    engineer = base_client("engineer")
    response = engineer.post("/renewals/investigate", json={"asset_id": str(asset.id)})

    assert response.status_code == 202
    assert TEST_AUTH_TOKENS["engineer"] not in response.text


def test_credentials_are_never_written_to_logs_valid_or_invalid(
    base_client, db_session: Session, log_stream: io.StringIO
):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    engineer = base_client("engineer")
    engineer.post("/renewals/investigate", json={"asset_id": str(asset.id)})

    invalid = base_client("Bearer this-token-must-never-reach-a-log-line", raw=True)
    invalid.post("/renewals/investigate", json={"asset_id": str(asset.id)})

    logged_output = log_stream.getvalue()
    assert TEST_AUTH_TOKENS["engineer"] not in logged_output
    assert "this-token-must-never-reach-a-log-line" not in logged_output


def test_viewer_can_still_read_non_protected_data(base_client, db_session: Session):
    # Viewer is explicitly "read-only" (docs/security-architecture.md) -
    # confirms the authorization boundary is scoped correctly (write/
    # action endpoints only) and does not over-restrict genuinely
    # read-only access, which V1's simulated-data-only scope does not
    # require gating (no real production data exists to protect here).
    viewer = base_client("viewer")
    assert viewer.get("/assets").status_code == 200
    assert viewer.get("/dashboard/summary").status_code == 200


# --- Engineer CAN run investigations (the boundary is specific, not blanket) --


def test_engineer_can_start_an_investigation(base_client, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    engineer = base_client("engineer")
    response = engineer.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert response.status_code == 202


def test_viewer_cannot_start_an_investigation(base_client, db_session: Session):
    asset = make_asset()
    db_session.add(asset)
    db_session.commit()

    viewer = base_client("viewer")
    response = viewer.post("/renewals/investigate", json={"asset_id": str(asset.id)})
    assert response.status_code == 403
    assert "cannot start an investigation" in response.json()["detail"].lower()


# --- "Approval requires authenticated human action" -------------------------


def test_approval_without_an_actor_is_rejected(approver_client: TestClient, completed_job_id: str):
    # Even a correctly-authorized (approver) request must still name
    # the real human behind the decision - the role header alone is
    # not sufficient "authenticated human action" on its own.
    response = approver_client.post(f"/recommendations/{completed_job_id}/approve", json={})
    assert response.status_code == 422


def test_approval_with_a_blank_actor_is_rejected(approver_client: TestClient, completed_job_id: str):
    response = approver_client.post(f"/recommendations/{completed_job_id}/approve", json={"actor": ""})
    assert response.status_code == 422


def test_approval_with_a_real_actor_is_recorded_and_returned(approver_client: TestClient, completed_job_id: str):
    response = approver_client.post(
        f"/recommendations/{completed_job_id}/approve", json={"actor": "jane.doe@example.com"}
    )
    assert response.status_code == 200
    assert response.json()["actor"] == "jane.doe@example.com"
