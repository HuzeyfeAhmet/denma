# Backend Mimarisi (Faz 4)

Bu doküman, Faz 4'te kurulan `apps/backend` iskeletinin nasıl çalıştığını açıklar. Faz 5 (Veritabanı Altyapısı), Faz 6 (Ana Veri Modelleri) ve Faz 7 (Authentication) bu iskeletin üzerine inşa edilecektir.

## Klasör Yapısı

```
apps/backend/
├── pyproject.toml       # uv tabanlı proje/bağımlılık tanımı
├── uv.lock              # kilitli bağımlılık sürümleri (commit edilir)
├── src/
│   ├── main.py          # FastAPI uygulama giriş noktası
│   ├── core/
│   │   ├── config.py     # pydantic-settings tabanlı Settings
│   │   ├── logging.py    # structlog JSON loglama kurulumu
│   │   └── exceptions.py # AppException hiyerarşisi + global handler'lar
│   └── api/
│       └── health.py     # GET /health
└── tests/
    ├── test_health.py
    ├── test_config.py
    └── test_exceptions.py
```

**Öngörülebilir büyüme notu:** İlerleyen fazlarda şu klasörler eklenecektir; kod bu yapıya göre yerleştirilecektir:
- `src/models/` — SQLAlchemy ORM modelleri (Faz 5-6)
- `src/schemas/` — Pydantic request/response şemaları (Faz 6+)
- `src/repositories/` — veritabanı erişim katmanı (Faz 6+)
- `src/services/` — iş mantığı katmanı (Faz 6+)
- `src/api/` altına domain bazlı yeni router dosyaları (`companies.py`, `orders.py` vb.)

## Config Yönetimi

`src/core/config.py` içindeki `Settings` sınıfı `pydantic-settings`'ten türer. Ayarlar ortam değişkenlerinden ve **kök dizindeki `.env`** dosyasından okunur (`apps/backend/.env` değil).

**Neden kök `.env`?** Faz 3'te kurulan `docker-compose.yml`, tüm servisler (backend, web-panel, postgres, redis, nginx) için ortak bir kök `.env` dosyası kullanıyor. Backend'e özel ayrı bir `apps/backend/.env` eklemek, aynı değerlerin (örn. `POSTGRES_PORT`) iki farklı dosyada tutulmasına ve senkron kalmasına bağımlı hale getirirdi. Bu yüzden `Settings` sınıfı kök `.env`'i (`Path(__file__).resolve().parents[4] / ".env"`) okuyacak şekilde yapılandırılmıştır.

`Settings` şu alanları içerir: `app_env`, `app_name`, `log_level`, `postgres_user/password/db/host/port`, `redis_host/port`. PostgreSQL ve Redis alanları bu fazda henüz kullanılmasa da (bağlantı kodu yok), Faz 5'te config dosyasına geri dönülmemesi için şimdiden eklenmiştir.

`get_settings()` fonksiyonu `@lru_cache` ile işaretlidir; `Settings` her yerde tekrar tekrar (ve her seferinde `.env`'i yeniden okuyarak) instantiate edilmez, tek bir cache'lenmiş instance kullanılır.

## Loglama Stratejisi

`src/core/logging.py`, `structlog`'u stdlib `logging` ile entegre eder (`structlog.stdlib.ProcessorFormatter` deseni):

- `APP_ENV=development` iken loglar konsola okunaklı/renkli (`ConsoleRenderer`) basılır.
- Diğer ortamlarda (`production`, `test`) saf JSON (`JSONRenderer`) basılır.
- Her log satırı en az `timestamp`, `level`, `event` ve `logger` adını içerir.

**PII maskeleme notu (AÇIK KARAR / ileri iş):** Şu an loglanan hiçbir veri kişisel veri (PII) içermiyor çünkü henüz müşteri/abone modeli yok. Müşteri adı, telefon, adres gibi alanlar sisteme girdiğinde bu alanların loglara ham olarak yazılmaması gerekir (bkz. `docs/security-and-compliance.md`). Bu fazda bir maskeleme/redaction fonksiyonu **yazılmamıştır**; bu iş Faz 10 (CRM) civarında, PII içeren ilk gerçek model ortaya çıktığında ele alınacaktır.

## Hata Yönetimi Sözleşmesi

`src/core/exceptions.py`, tüm hataların tutarlı bir JSON formatında dönmesini sağlar:

```json
{
  "error": {
    "code": "NOT_FOUND",
    "message": "Kayıt bulunamadı",
    "details": null
  }
}
```

Taban sınıf `AppException` (`status_code`, `error_code`, `message`, `details`); türeyen sınıflar: `NotFoundError` (404), `ValidationError` (422), `UnauthorizedError` (401), `ForbiddenError` (403), `ConflictError` (409). `register_exception_handlers(app)` bu sınıflar için ve yakalanmamış tüm istisnalar için (`Exception` taban sınıfı) global handler kaydeder; yakalanmamış istisnalar `structlog` ile loglanır ama kullanıcıya asla stack trace göstermez.

> **Kural:** Bundan sonraki hiçbir endpoint, `exceptions.py`'deki sözleşmeyi bypass eden özel bir hata formatı döndürmeyecektir. Yeni bir hata durumu gerektiğinde önce `AppException`'dan türeyen yeni bir sınıf burada eklenir.

## Bağımlılık Yönetimi

Backend bağımlılıkları `uv` ile yönetilir (bkz. ADR-014). `apps/backend/pyproject.toml` proje metadata'sını ve `dependencies`/`dependency-groups.dev` listelerini tanımlar; `uv.lock` kilitli sürümleri içerir ve commit edilir.

```bash
cd apps/backend
uv sync            # bağımlılıkları kur (.venv oluşturur)
uv run pytest -v   # testleri çalıştır
uv run uvicorn src.main:app --reload   # dev sunucusunu başlat
```

## Docker

`docker/backend/Dockerfile`, Faz 3'teki geçici `_temp_healthcheck.py` tabanlı iskeletin yerine, `uv` ile multi-stage build yapan gerçek bir Dockerfile'a güncellenmiştir (builder stage `uv sync --frozen` ile bağımlılıkları kurar, runtime stage sadece `.venv` ve `src`'yi kopyalar, non-root kullanıcı ile `uvicorn` çalıştırır). Bu Dockerfile'ın gerçekten build alıp aldığı, bu geliştirme ortamında (Docker kurulu değil) doğrulanmamıştır; canlı doğrulama Faz 15.5 checkpoint'inde (Lubuntu ortamı) toplu olarak yapılacaktır — bkz. `CLAUDE.md` "Checkpoint Doğrulama Stratejisi".
