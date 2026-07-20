from fastapi import FastAPI

from src.api.auth import router as auth_router
from src.api.health import router as health_router
from src.api.users import router as users_router
from src.core.config import get_settings
from src.core.exceptions import register_exception_handlers
from src.core.logging import configure_logging

configure_logging()

settings = get_settings()

app = FastAPI(title=settings.app_name)

register_exception_handlers(app)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
