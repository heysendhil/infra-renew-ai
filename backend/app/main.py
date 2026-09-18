from fastapi import FastAPI

from app.api.assets import router as assets_router
from app.config import get_settings
from app.health import router as health_router

settings = get_settings()

app = FastAPI(title=settings.app_name)

app.include_router(health_router)
app.include_router(assets_router)
