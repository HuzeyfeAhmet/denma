"""drop confirmed order status (ADR-042 — esnek/opsiyonel hazırlık akışı)

'confirmed' (Onaylandı) durumu kaldırıldı. Yeni akış: Yeni → {Hazırlanacak
(ops.) / Yolda} → Teslim. Mevcut 'confirmed' siparişler 'new'e taşınır (yeni
modelde en yakın anlam: henüz hazırlığa/teslimata girmemiş bekleyen sipariş).
order.status bir String kolonudur (DB enum tipi yok), bu yüzden yalnız veri
göçü gerekir.

Revision ID: a1b2c3d4e5f7
Revises: 0154fa7d4cd8
Create Date: 2026-08-10

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f7"
down_revision: Union[str, Sequence[str], None] = "0154fa7d4cd8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("UPDATE orders SET status = 'new' WHERE status = 'confirmed'")


def downgrade() -> None:
    # Geri alınamaz: hangi 'new' siparişlerin eskiden 'confirmed' olduğu
    # bilgisi taşınmaz. Şema değişmediğinden downgrade no-op'tur.
    pass
