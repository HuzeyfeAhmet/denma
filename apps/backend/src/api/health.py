# TODO(Faz 5): postgres ve redis baglanti kontrolu eklenecek
from fastapi import APIRouter

from src.core.config import get_settings

router = APIRouter()


@router.get("/health")
async def health() -> dict:
    settings = get_settings()
    return {"status": "ok", "app": settings.app_name, "env": settings.app_env}
