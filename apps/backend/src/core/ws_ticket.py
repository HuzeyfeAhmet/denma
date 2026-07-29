"""WebSocket kimlik doğrulama — kısa ömürlü, tek kullanımlık "ticket" deseni (Faz 22).

Neden gerekli: Faz 15'te (ADR-030) JWT'yi tarayıcı JS'ine hiç vermeme kararı
aldık — token yalnız httpOnly cookie'de. Ama native `WebSocket` API httpOnly
cookie'leri güvenilir şekilde taşımaz ve özel header ekleyemez. WS'i doğrudan
JWT ile bağlamak, token'ı JS'e sızdırmayı gerektirirdi — ADR-030'u bozardı.

Çözüm: WS açmadan önce, mevcut httpOnly cookie ile kimliği doğrulanmış kullanıcı
(BFF üzerinden) `POST /ws-ticket` çağırır; backend rastgele, opak, 60 sn ömürlü,
TEK KULLANIMLIK bir bilet üretip Redis'e kısa TTL ile yazar ve döner. Frontend
bu bileti query param olarak WS URL'ine ekler; WS handler bileti Redis'te
doğrular ve TÜKETİR (GETDEL — bir daha kullanılamaz). Gerçek JWT asla tarayıcıya
gitmez; bilet çok kısa ömürlü ve tek kullanımlık olduğundan çalınsa bile değeri
neredeyse sıfırdır (bkz. ADR-038, docs/notification-system.md Bölüm 8).
"""

from __future__ import annotations

import json
import secrets
import uuid

from src.core.redis import get_redis_client

_TICKET_TTL_SECONDS = 60
_KEY_PREFIX = "ws_ticket:"


def _key(ticket: str) -> str:
    return f"{_KEY_PREFIX}{ticket}"


async def issue_ticket(user_id: uuid.UUID, company_id: uuid.UUID, role_name: str | None) -> str:
    """Kullanıcı+firma(+rol)'a bağlı, 60 sn ömürlü, tek kullanımlık opak bilet
    üretir ve Redis'e TTL ile yazar. Rol, WS handler'ın bildirimi rol-hedefine
    göre filtreleyebilmesi için bilet içinde taşınır (bilet zaten kimliklidir)."""
    ticket = secrets.token_urlsafe(32)
    payload = json.dumps(
        {"user_id": str(user_id), "company_id": str(company_id), "role": role_name}
    )
    client = get_redis_client()
    try:
        await client.set(_key(ticket), payload, ex=_TICKET_TTL_SECONDS)
    finally:
        await client.aclose()
    return ticket


async def consume_ticket(ticket: str) -> dict[str, str | None] | None:
    """Bileti ATOMİK olarak doğrular ve tüketir (GETDEL): geçerliyse payload'ı
    döner ve bileti siler (ikinci kullanım artık başarısız). Geçersiz/süresi
    dolmuş/zaten tüketilmiş bilet için None döner."""
    if not ticket:
        return None
    client = get_redis_client()
    try:
        # GETDEL (Redis 6.2+): oku-ve-sil tek komutta — iki eşzamanlı bağlantının
        # aynı bileti tüketmesini (yarış) önler.
        raw = await client.getdel(_key(ticket))
    finally:
        await client.aclose()
    if raw is None:
        return None
    return json.loads(raw)
