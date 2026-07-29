"""Faz 22: bildirim oluşturma + recipient_user_id/recipient_role XOR kısıtı
(hem servis validasyonu hem DB CheckConstraint).

APP_ENV=test uv run pytest tests/test_notification_creation.py -v
"""

import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import selectinload

from src.core.database import SessionLocal
from src.core.exceptions import ValidationError
from src.models.notification import Notification
from src.models.user import User
from src.services import notification_service
from tests.conftest import register_company, require_test_database


@pytest.fixture(scope="module", autouse=True)
def _require_test_env():
    require_test_database()


async def _load_admin(email: str) -> User:
    async with SessionLocal() as db:
        return (
            await db.execute(
                select(User).options(selectinload(User.role)).where(User.email == email)
            )
        ).scalar_one()


async def test_service_xor_validation(client):
    unique = uuid.uuid4().hex[:8]
    email = f"admin-{unique}@example.com"
    await register_company(client, company_name=f"F {unique}", admin_email=email)
    admin = await _load_admin(email)

    async with SessionLocal() as db:
        # İkisi de None → ValidationError.
        with pytest.raises(ValidationError):
            await notification_service.create_notification(
                db, company_id=admin.company_id, notification_type="x", title="t", message="m"
            )
        # İkisi de dolu → ValidationError.
        with pytest.raises(ValidationError):
            await notification_service.create_notification(
                db,
                company_id=admin.company_id,
                notification_type="x",
                title="t",
                message="m",
                recipient_user_id=admin.id,
                recipient_role="operator",
            )
        # Tam olarak biri dolu → başarılı.
        n = await notification_service.create_notification(
            db,
            company_id=admin.company_id,
            notification_type="order_urgent",
            title="t",
            message="m",
            recipient_user_id=admin.id,
        )
        await db.commit()
        assert n.id is not None
        assert n.is_read is False


async def test_db_check_constraint_rejects_both_null(client):
    unique = uuid.uuid4().hex[:8]
    email = f"admin-{unique}@example.com"
    await register_company(client, company_name=f"F {unique}", admin_email=email)
    admin = await _load_admin(email)

    # Servis katmanını atlayıp DOĞRUDAN geçersiz bir satır eklemeye çalış:
    # DB CheckConstraint atlanamaz son savunmadır → IntegrityError.
    async with SessionLocal() as db:
        db.add(
            Notification(
                company_id=admin.company_id,
                recipient_user_id=None,
                recipient_role=None,
                notification_type="x",
                title="t",
                message="m",
            )
        )
        with pytest.raises(IntegrityError):
            await db.flush()
