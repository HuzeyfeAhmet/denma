# Veritabanı Mimarisi (Faz 5)

Bu doküman, Faz 5'te kurulan SQLAlchemy async ORM katmanını, `Base`/`TenantMixin` sözleşmesini, Alembic migration altyapısını ve genişletilen `/health` endpoint'ini açıklar. Faz 6 (Ana Veri Modelleri) bu altyapının üzerine ilk domain modellerini (Company, User) ekleyecektir.

## SQLAlchemy Async Kurulumu

`src/core/database.py`:

- `create_async_engine` ile `postgresql+asyncpg://` şemasında bir async engine kurulur. Bağlantı URL'i `build_database_url()` fonksiyonuyla `Settings` (`config.py`) üzerinden inşa edilir; hiçbir yerde hardcoded bağlantı bilgisi yoktur.
- `APP_ENV=test` iken veritabanı adına otomatik `_test` son eki eklenir (`platform_db` → `platform_db_test`), böylece testler gerçek geliştirme veritabanını kirletmez.
- Pool ayarları (`pool_size=5`, `max_overflow=10`) `Settings.db_pool_size` / `Settings.db_max_overflow` üzerinden config'den okunur.
- `get_db()` — FastAPI dependency injection için async generator; her istekte `SessionLocal()` ile yeni bir `AsyncSession` açar, istek bitince (veya hata olsa da) `async with` bloğu sayesinde session'ı kapatır.

## `Base` ve `TenantMixin` Sözleşmesi

`src/core/base_model.py`:

- `Base` — SQLAlchemy 2.x `DeclarativeBase`'den türeyen, `__abstract__ = True` işaretli ortak taban sınıf. Tüm modellerde ortak olacak alanları taşır: `id` (UUID, primary key, `uuid.uuid4` varsayılan), `created_at`, `updated_at` (otomatik server-side timestamp, `updated_at` her `UPDATE`'te yenilenir).
- `TenantMixin` — ayrı bir mixin; `company_id` (UUID, `companies.id`'ye foreign key, `nullable=False`, indexed) alanını tanımlar.

> **KIRMIZI ÇİZGİ:** `Company` modeli hariç, bu projedeki **her domain modeli** hem `Base` hem `TenantMixin`'den türemek zorundadır (`class SomeModel(Base, TenantMixin)`). Bu kural `CLAUDE.md` "Multi-Tenant Güvenlik Kuralı", `docs/security-and-compliance.md` ve bu dosyada tutarlı şekilde tekrarlanır — hiçbir sorgu, endpoint veya servis fonksiyonu `company_id` filtresi olmadan veri döndürmeyecektir.

## Alembic

`apps/backend/alembic/` (`-t async` şablonuyla oluşturuldu) ve kök `apps/backend/alembic.ini`:

- `alembic/env.py`, `config.py`'deki `Settings` üzerinden `build_database_url()` ile bağlantı URL'ini alır ve `config.set_main_option("sqlalchemy.url", ...)` ile çalışma zamanında ayarlar; `alembic.ini` içindeki `sqlalchemy.url` satırı kullanılmaz (placeholder olarak kalır, üzerine bir NOT yorumu eklenmiştir).
- `target_metadata = Base.metadata` olarak ayarlanmıştır; Faz 6'dan itibaren domain modelleri tanımlandıkça (ve `env.py`'de veya bir merkezi `src/models/__init__.py`'de import edildikçe) `autogenerate` bunları görecektir.
- İlk migration (`515ddc489b2d_initial_empty_migration.py`) henüz hiçbir tablo oluşturmaz; sadece Alembic zincirinin doğru kurulduğunu (env.py'nin hatasız import edildiğini, config'in doğru okunduğunu) kanıtlar.

**Komutlar:**

```bash
cd apps/backend
uv run alembic upgrade head                              # migration'ları uygula
uv run alembic revision --autogenerate -m "açıklama"      # yeni migration oluştur
uv run alembic downgrade -1                               # bir migration geri al
```

## `/health` Endpoint'inin Genişletilmiş Sözleşmesi

Faz 4'teki `# TODO(Faz 5): postgres ve redis bağlantı kontrolü eklenecek` notu karşılanmıştır:

```json
{
  "status": "ok",
  "app": "su-tup-bayii-backend",
  "env": "development",
  "checks": {
    "database": "ok",
    "redis": "ok"
  }
}
```

- Veritabanına `SELECT 1` sorgusu atılır (`_check_database`); başarısızsa `checks.database: "error"`.
- Redis'e `PING` atılır (`_check_redis`, `src/core/redis.py::ping_redis`); başarısızsa `checks.redis: "error"`.
- Herhangi bir kontrol başarısızsa genel `status: "degraded"` döner ve HTTP durum kodu **503** olur (500 değil — servis kısmen çalışıyor anlamında). Her iki kontrol de başarılıysa `status: "ok"` ve **200** döner.
- Bu endpoint artık gerçek bağımlılık sağlığını yansıttığı için, Faz 15.5 checkpoint'inde Docker doğrulamasının ana test noktası budur (bkz. `docs/phase-plan.md` Faz 15.5).

## Faz 6'ya Not — Yeni Model Ekleme Akışı

Yeni bir model eklerken sırasıyla:

1. Modeli `TenantMixin` ile tanımla (`class X(Base, TenantMixin)`, `Company` hariç).
2. `uv run alembic revision --autogenerate -m "açıklama"`.
3. Migration dosyasını gözden geçir (autogenerate bazen index/foreign key'i eksik/yanlış çıkarabilir).
4. `uv run alembic upgrade head` ile uygula.
5. `uv run alembic downgrade -1` ile geri alınabildiğini doğrula.

## PostgreSQL Doğrulama Durumu (Faz 5)

Bu geliştirme ortamında (Windows) PostgreSQL kurulu değildir (`psql`/`pg_isready` yok, 5432/5433 portları dinlenmiyor, ilgili servis yok). Bu nedenle:

- `uv run alembic revision -m "initial empty migration"` çalıştırılıp **başarıyla** ilk migration dosyası üretildi — bu, `env.py`'nin hatasız import edildiğini ve Alembic zincirinin doğru kurulduğunu kanıtlar.
- `uv run alembic upgrade head` denenmiş, beklenen şekilde bir bağlantı hatası (`ConnectionRefusedError`, asyncpg katmanından) alınmıştır — bu, kodda bir hata değil, ortamda çalışan bir PostgreSQL sunucusu olmamasının doğal sonucudur.
- Gerçek bir PostgreSQL'e karşı `alembic upgrade head` + `/health` canlı doğrulaması, kullanıcı native bir PostgreSQL kurulumu (https://www.postgresql.org/download/windows/) yaptıktan sonra tamamlanacaktır. Bu, Faz 15.5'e ertelenen Docker doğrulamasından **farklı bir bekleme**dir — Docker'dan bağımsız olarak, bu fazın kendisi PostgreSQL'e yapısal olarak bağımlıdır.
