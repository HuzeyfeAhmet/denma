"""Faz 23: Asterisk ARI istemci testleri.

- Birim testler (canlı sunucu GEREKMEZ): olay WebSocket URL üretimi, şema/encode.
- Bağlantı testi: canlı ARI'ye (Docker'daki Asterisk) health ping. Asterisk
  ayakta değilse (bu Windows dev makinesinde Docker yok) test SKIP edilir —
  gerçek doğrulama Faz 28.5 checkpoint'inde (Lubuntu) yapılır.

    uv run pytest tests/test_asterisk_ari.py -v
"""

import pytest

from src.core.asterisk_client import build_events_ws_url, check_ari_health
from src.core.config import Settings


def _settings(**overrides) -> Settings:
    base = dict(
        ari_base_url="http://asterisk:8088",
        ari_user="backend",
        ari_password="s3cret",
        ari_app="su-tup-bayii",
    )
    base.update(overrides)
    return Settings(**base)


def test_events_ws_url_basic():
    url = build_events_ws_url(_settings())
    assert url.startswith("ws://asterisk:8088/ari/events?")
    assert "api_key=backend%3As3cret" in url  # ':' encode edilir
    assert "app=su-tup-bayii" in url


def test_events_ws_url_https_maps_to_wss():
    url = build_events_ws_url(_settings(ari_base_url="https://pbx.example.com"))
    assert url.startswith("wss://pbx.example.com/ari/events?")


def test_events_ws_url_encodes_special_chars_in_password():
    url = build_events_ws_url(_settings(ari_password="p@ss:word/1"))
    # '@', ':', '/' hepsi encode edilmeli — query'yi bozmamalı.
    assert "p%40ss%3Aword%2F1" in url
    assert " " not in url


async def test_ari_health_check_or_skip():
    """Canlı ARI'ye health ping. Erişilemezse (Asterisk çalışmıyor) SKIP —
    Docker/Asterisk gerektirir, Faz 28.5'te doğrulanır."""
    healthy = await check_ari_health(timeout=2.0)
    if not healthy:
        pytest.skip(
            "ARI erişilemez (Asterisk container çalışmıyor). Docker gerektirir; "
            "canlı doğrulama Faz 28.5 checkpoint'inde (Lubuntu) yapılacak."
        )
    assert healthy is True
