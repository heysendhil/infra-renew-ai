"""Deterministic CrewAI tools for InfraRenew AI.

Tools in this package access the SQLAlchemy data layer directly
(app.db.session / app.db.models) - never the FastAPI HTTP API
(backend/app/api/). See docs/phases/phase-05-asset-inventory-tool/
for the architectural rationale.
"""
