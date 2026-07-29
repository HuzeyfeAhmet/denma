from fastapi import FastAPI

from src.api.auth import router as auth_router
from src.api.categories import router as categories_router
from src.api.companies import router as companies_router
from src.api.customers import router as customers_router
from src.api.daily_reports import router as daily_reports_router
from src.api.dashboard import router as dashboard_router
from src.api.employees import router as employees_router
from src.api.finance import router as finance_router
from src.api.health import router as health_router
from src.api.notifications import router as notifications_router
from src.api.orders import router as orders_router
from src.api.products import router as products_router
from src.api.users import router as users_router
from src.api.ws import router as ws_router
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
app.include_router(companies_router)
app.include_router(employees_router)
app.include_router(customers_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(orders_router)
app.include_router(dashboard_router)
app.include_router(finance_router)
app.include_router(daily_reports_router)
app.include_router(notifications_router)
app.include_router(ws_router)
