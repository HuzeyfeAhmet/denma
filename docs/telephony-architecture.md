# Telefon Altyapısı (Faz 23 — Asterisk Kurulumu)

Platformun AI telefon asistanının **giriş noktası** Asterisk PBX'tir. Bu faz yalnız
**iskeleti** kurar: bir çağrı Asterisk'e ulaşır, dialplan'a göre karşılanır ve
`Stasis` üzerinden **ARI**'ye devredilir; backend bu çağrıdan haberdar olur. Ses
işleme / STT-TTS / AI konuşma mantığı bu fazda **yoktur** (Faz 25-27).

## Akış şeması

```
  PSTN / SIP Trunk                 (trunk AÇIK KARAR — ADR-040; şimdilik kapalı)
        │
        ▼   veya   Test SIP client (Zoiper/Linphone, ext 9001/9002)
┌────────────────────┐
│  Asterisk (PJSIP)  │  UDP 5060 sinyalleşme, RTP 10000-10200 medya
└─────────┬──────────┘
          ▼
┌────────────────────┐
│ Dialplan           │  extensions.conf: [internal] 9001/9002 dahili arama;
│ (extensions.conf)  │  ext 100 = AI giriş noktası → Answer() → Stasis(${ARI_APP})
└─────────┬──────────┘
          ▼
┌────────────────────┐
│  Stasis app        │  Asterisk, çağrının kontrolünü ARI'ye bırakır
└─────────┬──────────┘
          ▼   ARI: REST (8088) + olay WebSocket (/ari/events)
┌──────────────────────────────┐
│ backend: asterisk_client.py  │  StasisStart/StasisEnd olaylarını dinler
│  (Faz 23: yalnız LOG)        │
└─────────┬────────────────────┘
          ▼   (Faz 24)
   publish_event("call_...")  →  Redis event bus (Faz 22)  →  Notification / WS
```

## Bileşenler (bu faz)

- **Asterisk container** (`docker/asterisk/`): Debian + asterisk 20.x. Config
  dosyaları template'lerden entrypoint tarafından (envsubst, secret'lar `.env`'den)
  üretilir. Ayrı bir servis olması bilinçli (ADR-039): telefon katmanı backend'den
  bağımsız yeniden başlatılabilir/ölçeklenebilir.
- **PJSIP** (`pjsip.conf`): UDP 5060 transport + dahili test endpoint'leri
  `9001`/`9002`. TLS zorunlu değil (AÇIK KARAR, ADR-041). Trunk taslağı
  `pjsip_trunk.conf.template`'te, yalnız `SIP_TRUNK_ENABLED=true` iken eklenir.
- **Dialplan** (`extensions.conf`): dahili arama + `100` AI giriş noktası (Stasis'e
  devir). KVKK anons/kayıt yer tutucusu yorumda hazır (Faz 24'te etkinleşir).
- **ARI** (`ari.conf` + `http.conf`, port 8088): backend'in Asterisk'i
  gözlemleyeceği/kontrol edeceği arayüz. `asterisk_client.py` REST health +
  olay WebSocket dinleyicisi sağlar (Faz 23: yalnız loglar).

## Bu temelin üzerine gelenler (yol haritası)

| Faz | Ekleyeceği |
|-----|-----------|
| **24** | `Call`/`CallLog` modelleri + çağrı kaydı (MixMonitor) + KVKK anonsu; ARI olayları `publish_event()` ile event bus'a (Faz 22) taşınır |
| **25** | Ses pipeline: RTP/medya akışının backend'e taşınması, konuşma tamponlama |
| **26** | Deterministic state machine + LLM fallback (intent/entity) — sipariş oluşturma zinciri |
| **27** | STT/TTS entegrasyonu (ADR-010 AÇIK KARAR'ı kapanır) |

## Manuel test (softphone)

`docker/asterisk/README.md` "Manuel test" bölümüne bakınız: iki softphone'u
`9001`/`9002` ile kaydet, biri diğerini arasın; `100`'ü arayınca çağrı Stasis'e
devredilir ve `asterisk_client` çalışıyorsa logda `call_started` görünür.

## Otomatik test

`tests/test_asterisk_ari.py`: olay WebSocket URL üretimi/encode (birim, canlı
sunucu gerekmez) + ARI health ping (Asterisk yoksa SKIP — Docker gerektirir,
Faz 28.5'te doğrulanır).

## Doğrulama durumu

Docker bu Windows geliştirme makinesinde kurulu olmadığından `docker compose up`
+ softphone doğrulaması **Faz 28.5 checkpoint'ine** (Lubuntu) bırakıldı (CLAUDE.md
"Checkpoint Doğrulama Stratejisi": Faz 23-28 arası telefon doğrulamaları orada
toplu yapılır). Config + ARI istemci kodu + Docker'sız `pytest` bu fazda tamamlandı.
