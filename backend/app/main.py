from fastapi import FastAPI

from app.api.assets import router as assets_router
from app.api.contracts import router as contracts_router
from app.api.dashboard import router as dashboard_router
from app.api.recommendations import router as recommendations_router
from app.api.renewals import router as renewals_router
from app.api.vendors import router as vendors_router
from app.config import get_settings
from app.health import router as health_router
from app.observability.logging_config import configure_logging
from app.observability.middleware import ObservabilityMiddleware
from app.observability.tracing import configure_tracing

settings = get_settings()

configure_logging()
configure_tracing()

app = FastAPI(title=settings.app_name)
app.add_middleware(ObservabilityMiddleware)

app.include_router(health_router)
app.include_router(assets_router)
app.include_router(contracts_router)
app.include_router(vendors_router)
app.include_router(renewals_router)
app.include_router(recommendations_router)
app.include_router(dashboard_router)
