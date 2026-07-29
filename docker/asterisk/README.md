# Asterisk (Faz 23)

Platformun telefon altyapısı — SIP/PJSIP + ARI. Bu container gelen/giden
çağrıları karşılar; backend ona **ARI** (Asterisk REST Interface) üzerinden bağlanır.

## Dosyalar

| Dosya | Ne yapar |
|-------|----------|
| `Dockerfile` | Debian bookworm + asterisk (20.x) + envsubst (gettext-base) |
| `entrypoint.sh` | Secret'ları .env'den template'lere enjekte eder (envsubst), sonra Asterisk'i foreground çalıştırır |
| `pjsip.conf.template` | UDP transport + dahili test endpoint'leri 9001/9002 |
| `pjsip_trunk.conf.template` | SIP trunk taslağı — yalnız `SIP_TRUNK_ENABLED=true` iken eklenir (AÇIK KARAR, ADR-040) |
| `extensions.conf.template` | Dialplan: dahili arama + `100` = AI giriş noktası → `Stasis(${ARI_APP})` |
| `ari.conf.template` | ARI kullanıcı/parola (backend bağlantısı) |
| `http.conf` | Gömülü HTTP (8088) — ARI + olay WebSocket |
| `rtp.conf` | RTP port aralığı 10000-10200 (compose ile eşleşir) |

## Secret yönetimi

`.conf` dosyaları imaja **düz metin secret ile girmez**. Parolalar (`EXT_9001_PASSWORD`,
`ARI_PASSWORD`, `SIP_TRUNK_*`) `.env`'den gelir ve entrypoint `envsubst` ile
**çalışma anında** üretilen `/etc/asterisk/*.conf` içine yazar. `envsubst` bir
whitelist ile çağrılır; Asterisk'in kendi `${EXTEN}` gibi değişkenleri korunur.

## Manuel test (softphone)

1. `.env`'de `EXT_9001_PASSWORD` / `EXT_9002_PASSWORD` güçlü değerlerle doldurulur.
2. `docker compose up -d asterisk` (Redis/PostgreSQL ile aynı ağda).
3. İki softphone (Zoiper/Linphone):
   - Hesap 1: kullanıcı `9001`, parola `$EXT_9001_PASSWORD`, sunucu `<host>:5060` (UDP).
   - Hesap 2: kullanıcı `9002`, parola `$EXT_9002_PASSWORD`.
4. 9001'den `9002` aranır → çalar, açılır, çift yönlü ses (RTP 10000-10200).
5. `100` aranır → karşılanır ve `Stasis` uygulamasına devredilir; backend
   `asterisk_client` çalışıyorsa logda `call_started` görülür.

> Not: Docker bu Windows geliştirme makinesinde kurulu değil; compose/softphone
> doğrulaması CLAUDE.md checkpoint stratejisi gereği **Faz 28.5**'e bırakıldı.
> Config + ARI istemcisi + `pytest` (Docker'sız kısım) bu fazda tamamlandı.
