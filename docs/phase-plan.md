# Faz Planı — AI Destekli Su ve Tüp Bayii Yönetim Platformu

Bu dosya projenin 30 fazının tam listesini, kapsamını ve kabul kriterlerini içerir. Her faz tamamlandığında **Durum** alanı güncellenir. Bir fazın kabul kriterleri karşılanmadan bir sonraki faza geçilmez (bkz. `CLAUDE.md` 4.3).

---

## FAZ 0.5 — Teknik Kararlar Spike (opsiyonel, resmi faz sayılmaz)

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- STT/TTS sağlayıcısı için kısa bir karşılaştırma notu (bulut sağlayıcılar vs. self-hosted; gecikme, Türkçe kalitesi, maliyet)
- SIP trunk sağlayıcısı seçimi için kısa bir karşılaştırma notu
- Bulgular `docs/architecture-decisions.md` (ADR-010) içine not olarak eklenir

**Kapsam Dışı:**
- Gerçek entegrasyon veya kod

**Kabul Kriterleri:**
- [ ] Karşılaştırma notu ADR-010'a eklendi
- [ ] Faz 23 başlamadan önce tamamlandı

**Bağımlılıklar:** Yok (Faz 23 başlamadan önce herhangi bir zamanda yapılabilir)

---

## FAZ 1 — Proje Kontratı

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `CLAUDE.md`, ADR, faz planı, kod standartları, git iş akışı, güvenlik/uyumluluk dokümanları
- `.gitignore`, `.editorconfig`, `README.md`
- İlk git commit

**Kapsam Dışı:**
- Kod, Docker, veritabanı şeması, bağımlılık dosyaları

**Kabul Kriterleri:**
- [x] Tüm Faz 1 dokümanları oluşturuldu
- [x] Tek, temiz bir ilk commit atıldı

**Bağımlılıklar:** Yok

---

## FAZ 2 — Monorepo Yapısı

**Durum:** ✅ Tamamlandı

**Kapsam:**
- Monorepo dizin iskeleti: `apps/` (backend, web-panel, ai-voice), `packages/` (shared-types, shared-config), `docker/`, `infra/`, `scripts/`
- Her `apps/*` ve `packages/*` altında placeholder `README.md` (ne işe yarar, hangi fazda doldurulacak, bağımlılıkları)
- Kök seviye workspace tanımı (`package.json`)
- `scripts/` altında placeholder yardımcı scriptler (`setup.sh`, `dev.sh`)
- `docs/monorepo-structure.md` — dizin yapısının gerekçesi ve "hangi kod nereye gider" tablosu
- `CLAUDE.md`'ye "Monorepo Yerleşim Kuralı" eklenmesi

**Kapsam Dışı (bu fazda yapılmayacak):**
- Gerçek bağımlılık kurulumu (`pip install` / `npm install`)
- Next.js vs. React+Vite kesin kararı (ADR-006 bu fazda kapatılmadı — ayrı bir fazda netleştirilecek, bkz. not aşağıda)
- Backend bağımlılık yönetimi aracının (Poetry/uv/pip-tools) kesinleştirilmesi (Faz 4'e taşındı, bkz. ADR-013)
- Docker dosyaları (gerçek Dockerfile/compose — Faz 3)
- FastAPI/React kodu
- CI/CD pipeline dosyası — **AÇIK KARAR:** ileride ayrı bir fazda ele alınacak, bu plana henüz ayrı bir faz olarak eklenmedi

**Kabul Kriterleri:**
- [x] Dizin ağacı (`apps/`, `packages/`, `docker/`, `infra/`, `scripts/`) birebir oluşturuldu
- [x] Her `apps/*` ve `packages/*` altında 3 satırlık standart README mevcut
- [x] Kök `package.json` workspace tanımını içeriyor (pnpm ortamda bulunamadığı için npm workspaces sözdizimiyle, AÇIK KARAR olarak ADR-013'e not düşüldü)
- [x] `docs/monorepo-structure.md` gerekçe + karar tablosu + büyüme notunu içeriyor
- [x] `CLAUDE.md`'ye "Monorepo Yerleşim Kuralı" eklendi, başka bölüm değiştirilmedi
- [x] Kök `README.md`'ye "Proje Yapısı" bölümü eklendi
- [x] Hiçbir gerçek bağımlılık kurulmadı, hiçbir Dockerfile/FastAPI/React kodu yazılmadı
- [x] `phase/faz-2-monorepo-yapisi` branch'inde çalışıldı, tek commit ile `main`'e merge edildi

**Not:** Bu fazın kapsamı, Faz 1'de ön-taslak olarak yazılmış "Repo İskeleti ve Araç Zinciri" tanımından farklılaşarak, kullanıcının verdiği Faz 2 master promptuna göre netleşmiştir. Next.js kararı ve lint/format araçlarının kurulumu bu fazdan çıkarılmış, ilerleyen bir fazda ele alınacak şekilde işaretlenmiştir.

**Bağımlılıklar:** Faz 1

---

## FAZ 3 — Docker & Local Dev Ortamı

**Durum:** ✅ Tamamlandı (Docker doğrulaması Faz 15.5 checkpoint'inde Linux'ta yapıldı)

**Kapsam:**
- `docker/backend/Dockerfile`, `docker/web-panel/Dockerfile` (geçici health-check/hello-world içerikli)
- Kök `docker-compose.yml` (backend, web-panel, postgres, redis, nginx) ve `docker-compose.override.yml` (dev-only hot-reload mount'ları)
- `docker/nginx/nginx.conf` (temel reverse proxy: `/api/*` → backend, `/*` → web-panel)
- Kök `.env.example`
- `docs/docker-setup.md`

**Kapsam Dışı:**
- Gerçek FastAPI/React uygulama kodu
- PostgreSQL şeması/migration
- Prod'a özel Docker ayarları (multi-stage optimize build, SSL, ölçekleme) — Faz 30'da ele alınacak
- CI/CD entegrasyonu

**Kabul Kriterleri:**
- [x] `docker compose up --build` için gerekli tüm dosyalar oluşturuldu
- [x] **`docker compose up --build` fiilen çalıştırılıp doğrulandı** — Faz 15.5 checkpoint'inde Linux (Docker 29.7.2) ortamında; çekirdek stack (postgres, redis, backend, web-panel, nginx) ayağa kalktı, `GET /api/health` (nginx :8080) → `database: ok, redis: ok`. Bu sırada üç Docker-only bulgu bulundu ve düzeltildi (uv imaj etiketi, backend'e POSTGRES_HOST/REDIS_HOST enjeksiyonu, config.py `.env` yolu container'da IndexError). Asterisk servisi Faz 23/checkpoint 28.5 kapsamındadır, bu turda kasıtlı ertelendi.
- [x] `postgres`/`redis` healthcheck'leri ve `backend`'in `depends_on: condition: service_healthy` ile beklemesi compose dosyasına işlendi (çalışma zamanında doğrulanmadı)
- [x] `.env.example` eksiksiz, `.env` `.gitignore`'da (ayrıca `.gitignore`'daki `docker-compose.override.yml` ignore satırı kaldırıldı — bu dosya artık commit edilen bir şablon)
- [x] `docs/docker-setup.md` port tablosu, mimari şema, çalıştırma/doğrulama adımları, geçici dosya uyarısı ve prod farkı notunu içeriyor
- [x] Geçici dosyalar (`_temp_healthcheck.py`, `_temp_server.js`) açıkça "geçici" olarak işaretlendi
- [x] `CLAUDE.md`'ye Docker Kuralı eklendi

**DOĞRULANDI (Faz 15.5 checkpoint, Linux):** `docker compose up --build` + health-check curl + `docker compose ps` bu checkpoint'te Linux ortamında fiilen çalıştırıldı; tüm çekirdek servisler healthy/up ve health sözleşmesi `database: ok, redis: ok`. Checkpoint stratejisi (bkz. `CLAUDE.md`) böylece Faz 3 için kapandı.

**Bağımlılıklar:** Faz 2

---

## FAZ 4 — Backend Temeli

**Durum:** ✅ Tamamlandı

**Kapsam:**
- Backend bağımlılık yönetimi aracının kesinleştirilmesi: `uv` (ADR-014, ADR-013'teki AÇIK KARAR kapatıldı)
- `apps/backend/pyproject.toml` + `uv.lock`, FastAPI iskeleti (`src/main.py`)
- `src/core/config.py` — pydantic-settings tabanlı `Settings`, kök `.env`'den okuma, `get_settings()` cache
- `src/core/logging.py` — structlog tabanlı JSON/console loglama
- `src/core/exceptions.py` — `AppException` hiyerarşisi + global exception handler'lar
- `src/api/health.py` — gerçek `/health` endpoint'i (Faz 3'teki geçici dosyanın yerini aldı)
- `apps/backend/tests/` — `test_health.py`, `test_config.py`, `test_exceptions.py`
- `docker/backend/Dockerfile` güncellemesi (uv tabanlı multi-stage build, `_temp_healthcheck.py` silindi)
- `docs/backend-architecture.md`

**Kapsam Dışı:**
- Veritabanı bağlantısı, SQLAlchemy, Alembic (Faz 5)
- Domain modelleri — Company, User vb. (Faz 6)
- Authentication/JWT (Faz 7)
- Gerçek iş mantığı endpoint'leri
- Metrik/monitoring altyapısı (ADR-011 AÇIK KARAR olarak Faz 29'a kadar açık kalıyor)

**Kabul Kriterleri:**
- [x] `CLAUDE.md`'ye "Araç/Ortam Doğrulama Kuralı" ve "Checkpoint Doğrulama Stratejisi" eklendi
- [x] `uv` kararı ADR-014 olarak işlendi, ADR-013'teki backend araç AÇIK KARAR'ı kapatıldı
- [x] `main.py`, `core/config.py`, `core/logging.py`, `core/exceptions.py`, `api/health.py` mevcut ve gereksinimleri karşılıyor
- [x] `GET /health` beklenen JSON'u dönüyor — lokal `uv run uvicorn` ile fiilen test edildi: `{"status":"ok","app":"su-tup-bayii-backend","env":"development"}` (HTTP 200)
- [x] Tüm hata yanıtları tutarlı `{"error": {"code", "message", "details"}}` formatını kullanıyor
- [x] `apps/backend/tests/` altında 3 test dosyası mevcut, `uv run pytest -v` ile 11/11 test geçti
- [x] `docker/backend/Dockerfile` güncellendi (statik olarak), `_temp_healthcheck.py` silindi — canlı build doğrulaması Faz 15.5'e bırakıldı
- [x] `docs/backend-architecture.md` oluşturuldu
- [x] Hiçbir veritabanı/model/auth kodu yazılmadı

**Not (Faz 2'den taşındı, kapatıldı):** Backend bağımlılık yönetimi aracı `uv` olarak kesinleşti (ADR-014). JS/TS workspace aracı (pnpm/npm) kararı ise hâlâ AÇIK KARAR (ADR-013), ilerleyen bir frontend fazında netleşecek.

**Not (Faz 3'ten taşındı, kapatıldı):** `docker/backend/Dockerfile` içindeki geçici health-check dosyası silindi, Dockerfile gerçek bağımlılıklarla (uv multi-stage) güncellendi.

**Bağımlılıklar:** Faz 3

---

## FAZ 5 — Veritabanı Altyapısı

**Durum:** ✅ Tamamlandı

**Kapsam:**
- SQLAlchemy 2.x async engine kurulumu (`core/database.py`), Alembic konfigürasyonu (`-t async` şablonu)
- `core/base_model.py` — `Base` (id/created_at/updated_at) + `TenantMixin` (company_id, KIRMIZI ÇİZGİ'nin kod temeli)
- `core/redis.py` — health-check için basit ping istemcisi
- `GET /health` genişletmesi — `checks.database` ve `checks.redis`
- İlk boş migration (`515ddc489b2d_initial_empty_migration.py`)

**Kapsam Dışı:**
- İş modelleri (Company, User, Order vb.) — Faz 6
- Authentication/JWT — Faz 7
- Docker build/compose doğrulaması — Faz 15.5 checkpoint'i

**Kabul Kriterleri:**
- [x] `core/database.py` async engine + `get_db()` dependency içeriyor
- [x] `core/base_model.py` içinde `Base` ve `TenantMixin` gereksinimleri karşılıyor, KIRMIZI ÇİZGİ yorumu eklendi
- [x] Alembic kurulu, async `env.py` `Settings` üzerinden URL okuyor, ilk (boş) migration mevcut ve üretimi sırasında env.py'nin hatasız import edildiği kanıtlandı
- [x] `GET /health` artık `checks.database` ve `checks.redis` döndürüyor (mock'larla test edildi: ok/degraded senaryoları)
- [x] `core/redis.py` mevcut, `ping_redis()` health-check tarafından kullanılıyor
- [x] 21/21 test (`uv run pytest -v`) geçti — `test_database.py`, `test_base_model.py`, `test_health_db_check.py` dahil
- [x] **Gerçek PostgreSQL'e karşı `alembic upgrade head` + `/health` canlı doğrulaması** — kullanıcı native PostgreSQL 18 kurdu (`postgresql-x64-18` servisi); Faz 8 sırasında `alembic upgrade head` → `downgrade base` → `upgrade head` tam döngüsü gerçek DB'ye karşı çalıştırıldı, tablolar (`companies`, `roles`, `users`) ve seed data doğrulandı. `/health` canlı çağrıldığında `checks.database: "ok"` döndü (yalnızca Redis çalışmadığı için `checks.redis: "error"`, bu Faz 5 kapsamı dışında).
- [x] `docs/database-architecture.md` oluşturuldu

**Not (Faz 4'ten taşındı, kapatıldı):** `/health` endpoint'i bu fazda postgres/redis bağlantı kontrolü ile genişletildi.

**Not — canlı doğrulama tamamlandı (Faz 8 sırasında):** Kullanıcı bu ortama native PostgreSQL 18 kurdu (Docker Desktop kullanılmadı, tam da öngörüldüğü gibi). Docker/compose doğrulaması ise ayrı bir konu olarak hâlâ Faz 15.5 checkpoint'ine ertelenmiş durumda (bkz. Faz 3).

**Bağımlılıklar:** Faz 4

---

## FAZ 6 — Ana Veri Modelleri

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Company` modeli — **`TenantMixin`'den türemiyor** (kasıtlı istisna, bkz. `docs/data-model.md`), `settings` JSONB alanı ile
- `User` modeli — `TenantMixin`'den türüyor, `company_id` nullable (Super Admin istisnası, ADR-015), `(company_id, email)` bileşik unique
- `Role` modeli — `TenantMixin`'den türüyor, `company_id` nullable (sistem şablonları), `(company_id, name)` bileşik unique, `permissions` JSONB alanı (ADR-016 — ayrı `Permission` tablosu yok)
- `src/models/__init__.py` merkezi import noktası
- Migration (`79989d67070e_add_company_user_role_models.py`) — elle yazıldı (bkz. not), 4 sistem rolü seed data ile
- `docs/data-model.md`

**Kapsam Dışı:**
- CRM, sipariş, stok gibi domain-spesifik modeller
- JWT/login/şifre doğrulama mantığı (Faz 7)
- API endpoint'leri (Faz 7-9 arası)

**Kabul Kriterleri:**
- [x] `Company.settings` JSONB alanı migration'a işlendi, `Company` `TenantMixin`'den türemiyor
- [x] `User` modeli oluşturuldu: `TenantMixin`'den türüyor, `company_id` nullable, `(company_id, email)` unique
- [x] `Role` modeli oluşturuldu: `permissions` JSONB, `(company_id, name)` unique; ayrı `Permission` tablosu yok
- [x] `Company.users`, `Role.users` ilişkileri kuruldu ve testle doğrulandı
- [x] İki yeni ADR eklendi: ADR-015 "User.company_id İstisnası", ADR-016 "Permission Modeli - JSONB mi, İlişkisel mi?"
- [x] 34/34 test (`uv run pytest -v`) geçti (metadata/şema seviyesinde — gerçek insert yok, PostgreSQL olmadığı için)
- [x] **Gerçek PostgreSQL'e karşı `alembic upgrade head`/`downgrade -1` doğrulaması** — Faz 8 sırasında yapıldı: `upgrade head` → `downgrade base` (tüm zincir geri alındı, tablolar silindi) → `upgrade head` (tekrar oluşturuldu) tam döngüsü gerçek PostgreSQL 18'e karşı çalıştırıldı, sorunsuz. Migration elle yazılmıştı (autogenerate PostgreSQL yokluğu nedeniyle çalıştırılamamıştı); canlı doğrulama bu elle yazılan dosyanın modellerle birebir tutarlı olduğunu kanıtladı.
- [x] `docs/data-model.md` oluşturuldu

**Not (Faz 5'ten taşındı, kapatıldı):** Yeni model eklerken izlenen akış (`TenantMixin` ile tanımla → autogenerate → gözden geçir → upgrade → downgrade doğrula) bu fazda uygulandı; sadece autogenerate adımı PostgreSQL yokluğu nedeniyle elle yapıldı, canlı upgrade/downgrade Faz 8'de doğrulandı.

**Bağımlılıklar:** Faz 5

---

## FAZ 7 — Authentication

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Company.slug` alanı (yeni migration, ADR-017) — login kapsamlama için
- `core/security.py` — argon2id şifre hashleme (ADR-018), JWT üretim/doğrulama (ADR-019)
- `schemas/auth.py`, `services/auth_service.py`, `api/auth.py` — `POST /auth/register-company`, `POST /auth/login`, `POST /auth/refresh`
- `core/dependencies.py` — `get_current_user()` (henüz hiçbir endpoint tarafından kullanılmıyor)
- `docs/auth-flow.md`

**Kapsam Dışı:**
- Rol bazlı yetkilendirme / RBAC (Faz 8'in konusu — bu fazda sadece *kimlik doğrulama* var, *yetkilendirme* yok)
- `logout` endpoint'i (refresh token'lar stateless olduğu için sunucu tarafında "logout" işlemi bu fazda anlamlı değil; istemci token'ı silerek çıkış yapar)
- Şifre sıfırlama (forgot password) — **plana henüz dahil değil**, ihtiyaç doğarsa ileride ayrı bir faz/alt görev olarak eklenecek
- Employee (çalışan) ekleme endpoint'i — Faz 9'un konusu (yetkilendirme gerektiriyor)
- Rate limiting / brute-force koruması — Faz 29 (bkz. not)

**Kabul Kriterleri:**
- [x] `Company.slug` alanı eklendi, migration mevcut (elle yazıldı — bkz. not)
- [x] `core/security.py` argon2id ile şifre hash'liyor (`test_security.py` ile doğrulandı)
- [x] JWT access (15dk) ve refresh (7 gün) token üretimi/doğrulaması çalışıyor (`test_jwt.py`: üretim, süre dolumu, yanlış `type` reddi, imza bozulması reddi)
- [x] `POST /auth/register-company` tek transaction içinde Company+User oluşturuyor, token döndürüyor (kod yolu gerçek TestClient ile doğrulandı, DB adımında beklenen `ConnectionRefusedError`)
- [x] `POST /auth/login` hem firma kullanıcıları hem super_admin için doğru kapsamlama yapıyor, tek tip `401` hatası (user enumeration'a kapalı)
- [x] `POST /auth/refresh` rotating refresh token ile çalışıyor
- [x] `get_current_user()` dependency'si mevcut (henüz hiçbir endpoint kullanmıyor)
- [x] 4 test dosyası (`test_security.py`, `test_jwt.py`, `test_auth_service.py`, `test_auth_api.py`) mevcut, 62/62 test (`uv run pytest -v`) geçti
- [x] **PostgreSQL'e karşı canlı uçtan uca akış (curl ile register→login)** — Faz 8 sırasında gerçek native PostgreSQL 18'e karşı canlı olarak kanıtlandı: iki firma gerçekten kaydedildi (`POST /auth/register-company`), token'lar üretildi ve doğrulandı (bkz. Faz 8 cross-tenant kanıtı)
- [x] `docs/auth-flow.md` oluşturuldu, ertelenen güvenlik konuları tek listede toplandı

**Not — kapsam netleştirmesi:** Bu fazın kapsamı, Faz 1'de ön-taslak olarak yazılmış "Authentication & Authorization" tanımından (RBAC + logout içeriyordu) farklılaşarak, gelen gerçek Faz 7 master promptuna göre "sadece Authentication" olarak netleşmiştir. RBAC Faz 8'e, logout kapsam dışına (stateless token mimarisi nedeniyle anlamsız) taşınmıştır.

**Not (Faz 6'dan taşındı, kapatıldı):** `User.hashed_password` argon2id ile dolduruluyor; `User.company_id`'nin Super Admin dışındaki roller için servis katmanında zorunlu kılınması (ADR-015) `auth_service.register_company`/`login` içinde uygulandı.

**Bağımlılıklar:** Faz 6

---

## FAZ 8 — Multi-Tenant ve Yetkilendirme

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `core/tenant.py` — `apply_tenant_scope()` (otomatik `company_id` filtresi, `allow_cross_tenant` ile bilinçli istisna), `TenantAwareRepository` taban sınıfı
- `core/dependencies.py` genişletmesi — `require_permission()` dependency factory (`super_admin` her zaman geçer, açık kodlanmış)
- `api/users.py` — kanıt amaçlı `GET /users/me`, `GET /users` (`require_permission("employee.manage")` ile korumalı)
- `docs/multi-tenant-architecture.md` — doğru/yanlış kod örneği, izin anahtarları referansı
- `CLAUDE.md`'ye "Uygulama Katmanı Zorunluluğu" eklendi
- `tests/test_tenant_isolation.py` — gerçek PostgreSQL test veritabanına karşı cross-tenant izolasyon testi
- ADR-008'deki AÇIK KARAR (uygulama katmanı vs. RLS) kapatıldı: uygulama katmanı seçildi

**Kapsam Dışı:**
- Gerçek CRM/sipariş/stok endpoint'leri (Faz 10+)
- Firma bazlı özel rol oluşturma UI/endpoint'i (Faz 9)
- Employee ekleme akışı (Faz 9)

**Kabul Kriterleri:**
- [x] `core/tenant.py` — `apply_tenant_scope`, `allow_cross_tenant` mantığı, `TenantAwareRepository` mevcut
- [x] `require_permission()` dependency factory çalışıyor, `super_admin` istisnası açık kodlanmış (erken `return`)
- [x] `GET /users/me`, `GET /users` çalışıyor ve doğru şekilde yetkilendiriliyor
- [x] **Cross-tenant izolasyon canlı olarak kanıtlandı** — gerçek native PostgreSQL 18'e karşı, gerçek `curl` istekleriyle: Firma A ve Firma B kaydedildi, Firma A'nın token'ıyla `GET /users` sadece `admin-a@example.com`'u döndürdü, Firma B'nin token'ıyla `GET /users` sadece `admin-b@example.com`'u döndürdü — birbirinin verisini görmediler (bkz. commit mesajı ve oturum kaydı için yan yana curl çıktıları)
- [x] `test_tenant_isolation.py` otomatik test olarak mevcut ve geçiyor (`APP_ENV=test uv run pytest tests/test_tenant_isolation.py -v` → 1 passed, gerçek `platform_db_test` veritabanına karşı)
- [x] `docs/multi-tenant-architecture.md` doğru/yanlış kod örneğini ve tüm zorunlu içeriği barındırıyor
- [x] `CLAUDE.md`'ye "Uygulama Katmanı Zorunluluğu" eklendi (sadece 4.6'nın altına, başka yer değiştirilmedi)
- [x] `pytest -v` tüm testler geçiyor (63/63 — 62 önceki + `test_cross_tenant_users_are_isolated`, bkz. çıktı)
- [x] Gerçek CRM/sipariş/stok endpoint'i, firma bazlı özel rol, employee ekleme akışı yazılmadı

**Not — Bu faz aynı zamanda Faz 5-6-7'nin bekleyen PostgreSQL doğrulamalarını da kapattı:** Kullanıcı bu ortama native PostgreSQL 18 kurdu (Docker Desktop kullanılmadı). Bu faz sırasında `alembic upgrade head` → `downgrade base` → `upgrade head` tam döngüsü, `/health` canlı kontrolü ve `POST /auth/register-company`/`login` uçtan uca akışı gerçek veritabanına karşı doğrulandı. Faz 5, 6 ve 7 bu doğrulamalarla birlikte ✅ olarak güncellendi.

**Not (Faz 7'den taşındı, kapatıldı):** Faz 7'de sadece kimlik doğrulama (authentication) kurulmuştu; bu faz `get_current_user()`'ın üzerine rol/izin kontrolünü (`require_permission`) ekledi.

**Bağımlılıklar:** Faz 7

---

## FAZ 9 — Firma Yönetimi

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `GET/PATCH /companies/me` — firma profili/ayarları kendi kendine yönetim (`slug` değiştirilemez — yapısal kısıtlama, şemada yok)
- `Company.settings` içinde `WorkingHours`/`AISettingsPlaceholder`/`CompanySettings` Pydantic şemaları (migration gerekmedi, JSONB zaten esnek)
- `POST/GET/PATCH /employees` — çalışan CRUD, `ASSIGNABLE_ROLES_BY_ADMIN = {"operator", "teslimatci"}` kısıtı (privilege escalation önlemi), `company_id` her zaman `current_user`'dan
- Hard delete yok — sadece `is_active` toggle, kendi kendini pasifleştirme engeli
- Yeni veri migration'ı: `b5cade5f05cc` — `firma_admini` rolüne `company.manage` izni eklendi (Faz 6 seed data'sında eksikti)
- `docs/company-management.md`

**Kapsam Dışı:**
- AI konuşma ayarlarının fiilen kullanılması (Faz 26) — bu fazda sadece şema/placeholder
- Firma bazlı özel rol oluşturma (ADR-016'da kapatıldı — bkz. not)
- Ürün/stok/müşteri/sipariş/teslimat/finans modülleri (Faz 10-19)

**Kabul Kriterleri:**
- [x] `GET/PATCH /companies/me` çalışıyor, `slug` değiştirilemiyor, super_admin için `400 BAD_REQUEST` dönüyor
- [x] `POST /employees` çalışıyor, `ASSIGNABLE_ROLES_BY_ADMIN` kısıtı kodlanmış ve test edilmiş (firma_admini/super_admin rolü atama denemesi `403`)
- [x] `company_id` her zaman `current_user`'dan alınıyor, request body'de bu alan hiç yok
- [x] `GET /employees`, `GET/PATCH /employees/{id}` `apply_tenant_scope` kullanıyor
- [x] Hard delete yok, sadece `is_active` toggle; kendi kendini pasifleştirme `400 BAD_REQUEST` ile engellendi
- [x] `Company.settings` için `WorkingHours`/`AISettingsPlaceholder` Pydantic şemaları tanımlı, test edildi
- [x] Firma bazlı özel rol kararı ADR-016'da kapatıldı
- [x] 5 test dosyası (`test_companies_api.py`, `test_employees_api.py`, `test_employees_isolation.py`, `test_employees_self_protection.py`, `test_company_settings_schema.py`) mevcut, gerçek PostgreSQL'e karşı 13/13 geçti (`APP_ENV=test uv run pytest ...`)
- [x] `docs/company-management.md` oluşturuldu
- [x] Ürün/stok/müşteri/sipariş/teslimat/finans modülleri yazılmadı

**Not — kapsam netleştirmesi:** Bu fazın kapsamı, Faz 1'de ön-taslak olarak yazılmış "Company CRUD (Super Admin yetkisiyle)" tanımından farklılaşarak, gelen gerçek Faz 9 master promptuna göre "firma kendi profilini/çalışanlarını yönetir" olarak netleşmiştir. Bu, aşağıdaki Faz 10'un ön-taslağıyla önemli ölçüde örtüşüyor — bkz. Faz 10 notu.

**Not — bu fazda keşfedilen ve düzeltilen bir altyapı hatası:** `pytest-asyncio`'nun varsayılan "function" scope event loop davranışı, process başına tek sefer oluşturulan SQLAlchemy `engine` ile çakışıyordu ("Event loop is closed" / "another operation in progress" hataları — birden fazla gerçek-DB entegrasyon testi art arda çalıştırıldığında ortaya çıktı). `apps/backend/pyproject.toml`'a `asyncio_default_fixture_loop_scope = "session"` ve `asyncio_default_test_loop_scope = "session"` eklenerek düzeltildi.

**Not (Faz 6'dan taşındı, AÇIK KARAR — bu fazda kapatıldı):** Faz 6'da `Role` modeli basit tutulmuştu. Faz 9'da bu karara bağlandı: firma bazlı özel rol **ertelenmeye devam eder** (YAGNI) — bkz. ADR-016.

**Not (Faz 8'den taşındı, ZORUNLU, uygulandı):** Her yeni endpoint/repository/servis fonksiyonu yazılırken önce `docs/multi-tenant-architecture.md`'deki şablon kontrol edilecek — bu faz boyunca `apply_tenant_scope` tutarlı şekilde kullanıldı.

**Bağımlılıklar:** Faz 8

---

## FAZ 10 — CRM Müşteri Modülü

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Customer` modeli (`TenantScopedBase`'den türer): `full_name`, `phone` (normalize edilmiş, `(company_id, phone)` unique), `address`, `neighborhood`, `notes`, `is_active`
- `core/phone_utils.py::normalize_phone_number()` — merkezi telefon normalizasyonu (Türkçe formatlar → `+90XXXXXXXXXX`)
- `POST/GET/PATCH /customers`, `PATCH /customers/{id}/deactivate`, **`GET /customers/search?phone=...`** (AI'ın ileride kullanacağı, en kritik endpoint)
- İzin ayrımı: `customer.read`/`customer.create` (operator) vs `customer.manage` (firma_admini) — veri migration'ı `2f1a6ea3364c` (ADR-021, Faz 6 seed data düzeltmesi)
- Migration `231f3fbd1cc8` (gerçek `alembic revision --autogenerate` ile üretildi — bu projede ilk kez, PostgreSQL artık kalıcı olarak mevcut)
- `docs/customer-management.md`

**Kapsam Dışı:**
- Sipariş geçmişi, toplam sipariş sayısı, favori ürünler (ADR-023 — Faz 14+'a, `GET /customers/{id}/summary` olarak)
- Abone numarası alanı (Faz 11)
- AI telefon entegrasyonunun kendisi (Faz 23+) — sadece arama endpoint'i hazır

**Kabul Kriterleri:**
- [x] `Customer` modeli `TenantMixin`'den türüyor (`TenantScopedBase` üzerinden), `(company_id, phone)` unique constraint mevcut
- [x] `normalize_phone_number()` merkezi fonksiyonu çalışıyor (13 test, farklı formatlar)
- [x] CRUD endpoint'leri çalışıyor, `operator`/`firma_admini` yetki ayrımı doğru ve canlı test edildi
- [x] `GET /customers/search?phone=...` normalize edilmemiş girdiyle bile doğru müşteriyi buluyor — **gerçek curl ile kanıtlandı**
- [x] Hard delete yok, `PATCH .../deactivate` var
- [x] Türetilmiş alanlar bu fazda eklenmedi, karar ADR-023'te dokümante edildi
- [x] 5 test dosyası (`test_customers_api`, `test_phone_normalization`, `test_customers_search`, `test_customers_isolation`, `test_customers_permissions`) mevcut, gerçek PostgreSQL'e karşı 32/32 test geçti (regresyon dahil)
- [x] Cross-tenant izolasyon canlı kanıtlandı: Firma A'nın müşterisini Firma B ne listede ne `GET /{id}`'de ne `search`'te göremedi (404)
- [x] `docs/customer-management.md` oluşturuldu
- [x] Abone numarası, sipariş/stok/ürün modülleri yazılmadı

**Not — kapsam netleştirmesi:** Bu fazın gerçek master promptu, Faz 1'de ön-taslak olarak yazdığım "Kullanıcı ve Rol Yönetimi" kapsamından tamamen farklı çıktı — o kapsam zaten Faz 9'da "çalışan yönetimi" olarak teslim edilmişti (bkz. eski not, kaldırıldı). Gerçek Faz 10, ön-taslakta Faz 11'e ayrılmış olan "Customer modeli" içeriğini kapsadı. Faz 11'in notu buna göre güncellendi (aşağıya bak).

**Bağımlılıklar:** Faz 9

---

## FAZ 11 — Abone Sistemi

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Customer.subscriber_number` (nullable, `(company_id, subscriber_number)` unique — `NULL`'lar hariç) — migration `090862326071`
- `SubscriberNumberHistory` modeli (`TenantScopedBase`, immutable denetim izi) — atama/devretme/kaldırma kayıtları
- `services/customer_service.py::set_subscriber_number()` — atama/devretme (`force_reassign`)/kaldırma mantığı, tenant-scoped
- `PATCH /customers/{id}/subscriber-number`, `GET /customers/{id}/subscriber-history`
- `GET /customers/search`'ün `subscriber_number` parametresiyle genişletilmesi (öncelik: `subscriber_number` > `phone`, ikisi de yoksa `400`)
- `docs/subscriber-system.md`, ADR-024

**Kapsam Dışı:**
- AI telefon entegrasyonunun kendisi (Faz 23+) — sadece arama altyapısı hazır
- Abone numarasına bağlı faturalama/tahsilat mantığı (proje tanımında yok)

**Kabul Kriterleri:**
- [x] `Customer.subscriber_number` eklendi, `(company_id, subscriber_number)` unique (`NULL`'lar hariç), migration gerçek PostgreSQL'de upgrade/downgrade/upgrade ile doğrulandı
- [x] `SubscriberNumberHistory` modeli mevcut, tüm atama/devretme/kaldırma işlemleri kayıt bırakıyor
- [x] `PATCH /customers/{id}/subscriber-number` çalışıyor, çakışmada `409`, `force_reassign=true` ile devir çalışıyor — **canlı curl ile kanıtlandı**
- [x] Devretme tenant-scoped — başka firmanın müşterisine devir mümkün değil (canlı + otomatik test edildi)
- [x] `GET /customers/{id}/subscriber-history` doğru kronolojik listeyi dönüyor (devrin iki kaydı doğru ayrıştırılıyor — bkz. ADR-024'teki bug notu)
- [x] `GET /customers/search` hem `phone` hem `subscriber_number` destekliyor, öncelik sırası doğru, hiçbiri gönderilmezse `400`
- [x] 5 test dosyası (`test_subscriber_assignment`, `test_subscriber_reassignment`, `test_subscriber_search`, `test_subscriber_isolation`, `test_subscriber_null_uniqueness`) mevcut, gerçek PostgreSQL'e karşı 43/43 test geçti (tüm regresyon dahil)
- [x] `docs/subscriber-system.md` oluşturuldu
- [x] AI entegrasyonu, faturalama mantığı yazılmadı

**Not — şeffaflık notu çözüldü:** Bu fazın master promptu, Faz 1'deki ön-taslağın ("Customer/Subscription temel modelleri") yerini aldı ve gerçek kapsamı netleşti (abone numarası + geçmiş sistemi). Kullanıcı, taslak/master-prompt farklarında her zaman master prompt'un esas alınmasını ve `docs/phase-plan.md`'nin buna göre sessizce güncellenmesini talimatlandırdı — bundan sonraki fazlarda bu tür farklar kullanıcıya sorulmadan çözülecektir.

**Not (bu fazda bulunan ve düzeltilen bir altyapı hatası):** `set_subscriber_number` ilk yazımında `async with db.begin():` kullanıyordu; ama FastAPI'nin `require_permission`/`get_current_user` bağımlılık zinciri aynı session'da zaten bir sorgu çalıştırdığı (ve SQLAlchemy'nin "autobegin" davranışıyla bir transaction başlattığı) için bu `"A transaction is already begun on this Session"` hatasına yol açıyordu. Diğer servislerdeki (`create_employee`, `create_customer`) köklü desenle tutarlı hale getirildi: `db.begin()` yok, sadece yazma işlemleri + tek bir `db.commit()`.

**Bağımlılıklar:** Faz 10

---

## FAZ 12 — Ürün Yönetimi

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Category` modeli (opsiyonel, `TenantScopedBase`'den türer, `(company_id, name)` unique)
- `Product` modeli (`TenantScopedBase`'den türer): `name`, `category_id` (nullable FK), `sales_price`/`purchase_price` (`Numeric(10,2)`/`Decimal` — ADR-025), `stock_quantity` (**bu fazda salt-okunur** — bkz. altta), `min_stock_level` (düzenlenebilir), `is_active`
- `alembic revision --autogenerate` ile üretilen gerçek migration (`63414f8c85d3`) — elle gözden geçirildi, gerçek PostgreSQL'e karşı upgrade/downgrade/upgrade döngüsüyle doğrulandı
- `POST/GET/PATCH /categories`, `POST/GET/PATCH /products`, `PATCH /products/{id}/deactivate`, `GET /products/low-stock`
- İzin ayrımı: `product.read` (operator + firma_admini) vs `product.manage` (sadece firma_admini) — veri migration'ı `ac2e0d37d232` (ADR-026, Faz 6 seed data düzeltmesi: `product.view` → `product.read`)
- `docs/product-management.md`, ADR-025 ("Para Alanları İçin Numeric/Decimal Kullanımı"), ADR-026 (izin düzeltmesi)

**Kapsam Dışı:**
- Stok hareketleri (giriş/çıkış, `StockMovement`) — `stock_quantity` bu fazda API'den **hiçbir şekilde** yazılamaz; gerçek stok senkronizasyonu Faz 13'ün işi (bkz. not)
- Sipariş kalemi/fiyat anlık görüntüsü (price snapshot) mantığı — Faz 14, AÇIK KARAR olarak bırakıldı (bkz. not)

**Kabul Kriterleri:**
- [x] `Category`/`Product` modelleri `TenantMixin`'den türüyor (`TenantScopedBase` üzerinden)
- [x] `sales_price`/`purchase_price` `Numeric(10,2)`/`Decimal` — `Float` **hiçbir yerde kullanılmadı** (ADR-025), `sales_price >= 0` `CheckConstraint` ile veritabanı seviyesinde de zorlanıyor
- [x] `stock_quantity` `ProductCreateRequest`/`ProductUpdateRequest` şemalarında **hiç tanımlı değil** — API'den okuma/yazma imkansız; `min_stock_level` ayrı ve düzenlenebilir bir alan olarak doğru şekilde ayrıştırıldı
- [x] Migration gerçek `alembic revision --autogenerate` ile üretildi, elle gözden geçirildi, gerçek PostgreSQL'e karşı upgrade→downgrade→upgrade tam döngüsü ve doğrudan SQL introspection (`numeric`, precision 10, scale 2) ile doğrulandı
- [x] `product.read`/`product.manage` izin ayrımı doğru ve canlı test edildi (operator: sadece read; firma_admini: read+manage); Faz 6 seed data düzeltmesi (`product.view`→`product.read`) veri migration'ı olarak uygulandı ve upgrade/downgrade ile doğrulandı
- [x] `GET /products/low-stock` (`stock_quantity <= min_stock_level AND is_active`) çalışıyor ve tenant-scoped
- [x] Hard delete yok, `PATCH .../deactivate` var (hem category hem product için — category'de ayrı deactivate endpoint'i yok, `PATCH /categories/{id}` ile `is_active` güncellenir)
- [x] 6 test dosyası (`test_products_api`, `test_products_stock_readonly`, `test_products_price_precision`, `test_products_permissions`, `test_products_isolation`, `test_products_low_stock`) mevcut, gerçek PostgreSQL'e karşı 23/23 test geçti; tam regresyon paketi (`APP_ENV=test uv run pytest -v`) 157/157 geçti
- [x] **`stock_quantity`'nin PATCH ile değiştirilemediği canlı curl ile kanıtlandı**: `PATCH /products/{id}` gövdesine `stock_quantity: 999` eklendi, yanıt `stock_quantity: 0` olarak döndü (değişmedi) — bkz. commit/oturum kaydındaki curl çıktısı
- [x] Cross-tenant izolasyon canlı kanıtlandı: Firma A'nın ürününü Firma B ne listede ne `GET /{id}`'de ne `low-stock`'ta göremedi (404/boş liste)
- [x] `docs/product-management.md`, ADR-025, ADR-026 oluşturuldu
- [x] Stok hareketleri, sipariş fiyat anlık görüntüsü mantığı yazılmadı

**Not — kapsam netleştirmesi:** Bu fazın gerçek master promptu "Ürün Yönetimi" oldu; bu, Faz 1'deki ön-taslakta Faz 12'ye yazılmış "CRM Özellikleri" (müşteri notları/etiketleme/iletişim geçmişi) tanımından tamamen farklıdır — o taslak, Faz 10'da zaten `Customer.notes` alanıyla kısmen karşılanmıştı; etiketleme ve ayrı bir iletişim geçmişi modeli şu an planda **yer almıyor**, ihtiyaç doğarsa ileride ayrı bir görev olarak ele alınacaktır. Ayrıca ön-taslakta Faz 13'e yazılmış "Product modeli" içeriği bu faza taşınmıştır — Faz 13'ün kalan kapsamı (stok hareketleri) için bkz. aşağıdaki not.

**Bağımlılıklar:** Faz 9

---

## FAZ 13 — Stok Hareketleri

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `StockMovement` modeli (giriş/çıkış hareketleri, `TenantScopedBase`, immutable denetim izi — Faz 11'deki `SubscriberNumberHistory` deseniyle tutarlı), generic `reference_type`/`reference_id` çifti (ADR-027, `Order` henüz yok — ileri referans sorunundan kaçınmak için)
- `services/stock_service.py::record_stock_movement()` — `Product.stock_quantity`'yi **SADECE bu servis, transaction içinde ve `SELECT ... FOR UPDATE` satır kilidiyle** günceller
- `POST/GET /products/{id}/stock-movements` — `reference_type`/`reference_id` dışa açık API'den kabul edilmiyor, her zaman `"manual"`/`None`
- Negatif stok/backorder yasağı: yetersiz stokta çıkış `409` ile reddediliyor, `stock_quantity` değişmiyor (ADR-028)
- `stock.manage`/`stock.read` izinleri seed data'ya eklendi (`d3f9a1c4b6e2`) — Faz 6'daki hatalı `stock.view` de bu migration'la düzeltildi (`stock.read`'e dönüştürüldü)
- `docs/stock-management.md`, ADR-027, ADR-028

**Kapsam Dışı:**
- `Product`/`Category` modelleri — **Faz 12'de tamamlandı**, bu fazda tekrar oluşturulmadı
- Sipariş modülü ve sipariş akışıyla fiili entegrasyon (Faz 14/15'in konusu) — bu fazda sadece manuel stok girişi/çıkışı (mal kabul, sayım düzeltmesi, hasar/kayıp) ele alındı
- Negatif stok/backorder desteği — bilinçli olarak eklenmedi (ADR-028, AÇIK KARAR değil, kapatılmış bir karar)

**Kabul Kriterleri:**
- [x] `StockMovement` modeli mevcut, `reference_type`/`reference_id` generic tasarımı doğru (ADR-027), her hareket kalıcı bir kayıt bırakıyor
- [x] `record_stock_movement()` `FOR UPDATE` satır kilidi kullanıyor (`apply_tenant_scope(...).with_for_update()`) — `Product.stock_quantity`'yi güncelleyen **tek** yol bu fonksiyon, `product_service.py::update_product()` bu alana hâlâ dokunmuyor
- [x] Yetersiz stokta çıkış `409 Conflict` ile reddediliyor, `stock_quantity` değişmiyor (transaction rollback, hiçbir `StockMovement` kaydı yazılmıyor) — canlı ve otomatik test edildi
- [x] `POST /products/{id}/stock-movements` dışarıdan `reference_type`/`reference_id` kabul etmiyor — gönderilse bile yok sayılıp `"manual"`/`None` olarak kaydediliyor (test edildi)
- [x] `stock.manage`/`stock.read` izinleri seed data'ya eklendi (`operator` + `firma_admini`, ikisi de tam yetkili — müşteri/ürün modüllerinden farklı bir desen, gerekçe `docs/stock-management.md`'de); Faz 6'daki hatalı `stock.view` düzeltildi
- [x] 6 test dosyası (`test_stock_movement_in`, `test_stock_movement_out`, `test_stock_insufficient`, `test_stock_concurrency`, `test_stock_history_isolation`, `test_stock_permissions`) mevcut, gerçek PostgreSQL'e karşı 14/14 test geçti; **`test_stock_concurrency.py` iki ayrı senaryoyla (2 ve 10 eşzamanlı istek) `FOR UPDATE` kilidinin gerçekten çalıştığını kanıtladı** — hiçbir koşuda `stock_quantity` negatife düşmedi; tam regresyon paketi (`APP_ENV=test uv run pytest -v`) 171/171 geçti
- [x] `docs/stock-management.md` Bölüm 7'deki tüm zorunlu içeriği barındırıyor (şema, `FOR UPDATE` gerekçesi somut senaryoyla, negatif stok yasağı, Faz 14/16 notları)
- [x] Sipariş modülü, negatif stok/backorder desteği yazılmadı
- [x] **Canlı akış kanıtlandı**: 100 adet giriş → `stock_quantity=100` → 30 adet çıkış → `stock_quantity=70` → mevcut stoktan fazla (999) çıkış denemesi → `409`, `stock_quantity` hâlâ `70` → `GET .../stock-movements` tam geçmişi (2 kayıt) doğru döndü
- [x] `phase/faz-13-stok-sistemi` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not (Faz 12'den taşındı, ZORUNLU — bu fazda kapatıldı):** Faz 12'de `Product.stock_quantity` bilinçli olarak salt-okunur bırakılmıştı. Bu fazın temel görevi buydu: `stock_quantity`'yi gerçek stok hareketleriyle **transaction içinde, satır kilidiyle** senkronize etmek — tamamlandı.

**Bağımlılıklar:** Faz 12

---

## FAZ 14 — Sipariş Core

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Order` modeli (`TenantScopedBase`): `customer_id`, `status` (6 durumlu enum), `priority` (`normal`/`urgent`), `delivery_address` (snapshot), `note`, `deliverer_id` (nullable, atama Faz 19), `created_via` (`panel`/`phone_ai`, Faz 23+ için hazır), `delivered_at`/`cancelled_at`
- `OrderItem` modeli (`TenantScopedBase`, immutable): `order_id`, `product_id`, `quantity` (`CHECK > 0`), `unit_price_snapshot` (`Numeric(10,2)`); `line_total` saklanmaz, property olarak hesaplanır
- Gerçek `alembic revision --autogenerate` migration (`7025ac1ce96c`) + izin migration'ı (`a1b2c3d4e5f6`)
- `core/order_state_machine.py` — `ALLOWED_TRANSITIONS` + `EDITABLE_STATUSES`
- `services/order_service.py` — `create_order` (tek transaction'da stok düşümü + fiyat/adres snapshot, kısmi başarısızlıkta tam rollback), `list_orders`, `get_order`, `update_order` (edit-lock), `update_order_status` (durum makinesi + iptalde stok iadesi)
- `POST/GET /orders`, `GET/PATCH /orders/{id}`, `PATCH /orders/{id}/status`
- İzinler: `order.create`/`order.read`/`order.manage` — hem `firma_admini` hem `operator` (proje tanımı: "Operatör sadece sipariş yönetebilir")
- `docs/order-management.md`, ADR-029 (adres+fiyat snapshot, Faz 12 AÇIK KARAR'ını kapattı)

**Kapsam Dışı (yazılmadı):**
- AI telefon sisteminin sipariş oluşturması (Faz 23-28) — `created_via` alanı hazır ama hep `panel`
- Panel UI (Faz 15+)
- Finans/ciro hesaplamaları (Faz 17)
- Teslimatçı atama iş akışı (Faz 19) — sadece `deliverer_id` alanı şema seviyesinde var

**Kabul Kriterleri:**
- [x] `Order`/`OrderItem` modelleri doğru; `unit_price_snapshot` ve `delivery_address` snapshot mantığı çalışıyor (canlı + `test_order_price_snapshot`/`test_order_address_snapshot` ile kanıtlandı)
- [x] Sipariş oluşturma her kalem için `apply_stock_movement`'ı (Faz 13, `FOR UPDATE` kilidi) doğru çağırıyor; kısmi başarısızlıkta (bir kalem yetersiz stok) TAM rollback yapıyor — hiçbir stok düşmüyor, hiçbir `Order`/`OrderItem`/`StockMovement` kaydı kalmıyor (`test_order_create_partial_failure`)
- [x] Durum makinesi geçersiz geçişleri (atlama, terminal durumdan çıkış) `409` ile reddediyor
- [x] İptal, düşülen stoğu tam geri yüklüyor (her kalem için `movement_type="in"`, `reference_type="order_cancellation"`) — hem `new`'den hem `preparing`'den (`test_order_cancellation_restores_stock`)
- [x] `PREPARING`+ durumunda adres/not/deliverer düzenleme kilidi çalışıyor (409, `test_order_edit_lock`)
- [x] Yetersiz stok 409 mesajı hangi ürün/kaç adet/mevcut stok bilgisini içeriyor
- [x] 9 test dosyası mevcut, gerçek PostgreSQL'e karşı 20/20 test geçti; tam regresyon (`APP_ENV=test uv run pytest -v`) 191/191 (Faz 13 `record_stock_movement` → `apply_stock_movement` refactoru dahil, hiçbir regresyon yok)
- [x] Migration gerçek autogenerate ile üretildi, upgrade→downgrade→upgrade döngüsü doğrulandı, `company_id` izolasyonu (`test_order_isolation`)
- [x] `docs/order-management.md` (Bölüm 9 içeriği + Faz 15/17/19/21 notları), ADR-029 oluşturuldu
- [x] AI entegrasyonu, panel UI, finans hesaplamaları, teslimatçı atama iş akışı yazılmadı
- [x] `phase/faz-14-siparis-core` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not — kapsam netleştirmesi:** Bu fazın gerçek master promptu, ön-taslaktan farklı olarak sipariş **durum makinesini de** (ön-taslakta Faz 15'e ayrılmıştı) kapsadı — durum makinesi, stok entegrasyonuyla (iptal → stok iadesi) ayrılamaz biçimde bağlı olduğu için birlikte teslim edildi. Faz 15'in kalan kapsamı (durum geçişlerinin panel/UI tarafı, rol bazlı geçiş yetkisi) buna göre güncellendi (aşağıya bak).

**Not (Faz 10'dan taşındı, ADR-023 — hâlâ açık):** `GET /customers/{id}/summary` endpoint'i (toplam sipariş sayısı, son sipariş tarihi, favori ürünler) bu fazda **eklenmedi** — master prompt kapsamına almadı. `Order`/`OrderItem` artık mevcut olduğundan teknik önkoşul karşılandı; bu endpoint ileride (Faz 17 finans veya ayrı bir görev) sorgu zamanında `JOIN`/aggregate ile eklenebilir.

**Bağımlılıklar:** Faz 11, Faz 12, Faz 13

---

## FAZ 15 — Sipariş Paneli (ilk frontend fazı)

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `apps/web-panel`: Next.js 14 (App Router) + TypeScript + Tailwind gerçek uygulama (Faz 3 geçici dosyaları silindi)
- BFF auth proxy: httpOnly cookie + Next route handler'ları (login/logout + generic backend proxy), 401→refresh→retry (ADR-030)
- Login ekranı (generic hata), layout/sidebar (yalnız "Siparişler" aktif), header (`GET /users/me` + `/companies/me`, çıkış)
- Sipariş listesi (todo panosu + filtreler + öncelik vurgusu), sipariş detayı (durum butonları `allowed_next_statuses`'tan)
- Backend eklentisi: `OrderResponse.allowed_next_statuses` hesaplanan alanı (durum makinesinden türetilir, DRY) + testi
- `packages/shared-types` (elle TS tipleri, ADR-031), Playwright e2e (spec + config)
- `docs/frontend-architecture.md`, ADR-030, ADR-031

**Kapsam Dışı:**
- Dashboard (Faz 16), CRM/ürün/stok/finans/teslimat panel ekranları (ilgili fazlar), mobil teslimatçı ekranı (Faz 20)

**Kabul Kriterleri:**
- [x] Next.js + TS + Tailwind gerçek uygulama, Faz 3 geçici dosyaları silindi, `next build` **tam TypeScript tip kontrolüyle** başarılı
- [x] JWT'ler tarayıcı JS'ine hiç expose edilmiyor — **tarayısız canlı doğrulandı**: `/api/auth/login` gövdesinde token yok, `Set-Cookie` `HttpOnly`, cookie'siz proxy çağrısı 401 (bkz. `docs/frontend-architecture.md` Bölüm 2)
- [x] Login çalışıyor, hatalı girişte generic mesaj (user-enumeration korunur)
- [x] Layout/sidebar iskeleti mevcut, yalnız Siparişler aktif
- [x] Sipariş listesi todo görünümünde, filtreler çalışıyor, `urgent` görsel ayrışıyor
- [x] Sipariş detayında durum butonları `allowed_next_statuses`'tan dinamik (frontend'de durum makinesi tekrar yazılmadı); alan uçtan uca doğrulandı (proxy → `[confirmed, cancelled]`)
- [x] Backend'e `allowed_next_statuses` eklendi, regresyon temiz (**193/193** backend testi geçti, +2 yeni order testi)
- [x] e2e test yazıldı, commit edildi **ve Faz 20.5 checkpoint'inde Linux'ta gerçek Chromium ile çalıştırıldı: `2 passed`** (aşağıdaki nota bakınız); güvenlik-kritik BFF akışı ayrıca tarayısız doğrulandı
- [x] `docs/frontend-architecture.md` + ADR-030/031 oluşturuldu
- [x] Dashboard/diğer modül ekranları yazılmadı
- [x] `phase/faz-15-siparis-paneli` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not — kapsam netleştirmesi (master prompt esas):** Ön-taslakta Faz 15 = "Sipariş İş Akışı" idi; gerçek master prompt Faz 15 = "Sipariş Paneli" (ilk frontend fazı). Sipariş durum makinesinin çekirdeği zaten Faz 14'te backend'de tamamlanmıştı; bu faz onun **panel/UI tarafını** teslim etti (durum butonları `allowed_next_statuses`'tan türer). Granüler rol-bazlı geçiş yetkisi (örn. yalnız teslimatçı `out_for_delivery → delivered`) bu master prompt'un kapsamında değildi; ileride bir rafineleştirme olarak ele alınabilir (bkz. `CLAUDE.md` 4.3).

**Not — e2e DOĞRULANDI (Faz 20.5 checkpoint, Linux):** Playwright Chromium önceki Windows sandbox'ında bir side-by-side çalışma zamanı hatasıyla başlatılamıyordu (kod değil ortam sorunu). Bu checkpoint'te Linux ortamında `npm run test:e2e` gerçek Chromium ile çalıştı ve **`2 passed`** verdi (login reddi + doğru kimlikle `/orders`; filtre + `NEW → CONFIRMED` durum geçişi). Bu sırada test kodundaki iki Windows-özgü bulgu düzeltildi: `playwright.config.ts` backend komutu (`.venv\Scripts\python.exe` → platforma göre), `e2e/orders.spec.ts` içindeki sabit `C:\Users\...` screenshot yolu (→ `os.tmpdir()`).

**Bağımlılıklar:** Faz 14

---

## FAZ 15.5 — Çekirdek Sistem Testi (checkpoint)

**Durum:** ✅ Tamamlandı (Linux, Docker 29.7.2 — 2026-08-09)

**Kapsam:**
- Faz 1-15 arası biriken tüm Docker doğrulamaları Lubuntu ortamında toplu yapılır: `docker compose up --build`, multi-tenant izolasyon testi, uçtan uca sipariş akışı
- Bu noktaya kadar `🟨 Devam Ediyor (doğrulama bekliyor)` olarak biriken fazların Docker doğrulaması bu checkpoint'te kapatılır

**Kapsam Dışı:**
- Yeni özellik geliştirme

**Kabul Kriterleri:**
- [x] `docker compose up --build` Linux ortamında hatasız ayağa kalkıyor — çekirdek stack (postgres, redis, backend, web-panel, nginx) build + up; `docker compose ps` hepsi running, postgres/redis healthy. (Asterisk Faz 23/checkpoint 28.5 kapsamında, kasıtlı ertelendi.) Build sırasında bulunan Docker-only kusurlar düzeltildi — bkz. "Checkpoint bulguları" notu.
- [x] `GET /health` `checks.database: "ok"` ve `checks.redis: "ok"` dönüyor — hem doğrudan backend `:8000/health` hem nginx üzerinden `:8080/api/health`
- [x] Multi-tenant izolasyon uçtan uca doğrulandı — `APP_ENV=test uv run pytest` tam suite gerçek PostgreSQL+Redis'e karşı **281 passed, 1 skipped** (`test_tenant_isolation.py` dahil)
- [x] `tests/test_tenant_isolation.py` (Faz 8) tekrar çalıştırılıp geçtiği teyit edildi (yukarıdaki `APP_ENV=test` suite içinde) — regresyon yok
- [x] Uçtan uca sipariş akışı (sipariş oluşturma → durum geçişleri → stok düşümü) doğrulandı — gerçek Chromium e2e `orders.spec.ts` (2 passed): sipariş seed → panoda görünüm → `NEW → CONFIRMED` geçişi
- [x] Bu checkpoint'e kadar `🟨` durumunda biriken fazlar (Faz 3, Faz 15 e2e) ✅ olarak güncellendi

**Checkpoint bulguları (düzeltildi, ayrı commit'te belgelendi):**
1. `docker/backend/Dockerfile` — geçersiz uv imaj etiketi `ghcr.io/astral-sh/uv:0.11-python3.12-bookworm-slim` (ghcr'de yok) → `python3.12-bookworm-slim`.
2. `docker-compose.yml` (backend) — container içi `POSTGRES_HOST/PORT` ve `REDIS_HOST/PORT` enjekte edilmiyordu; `config.py` varsayilanları (localhost) container içinde hatalıydı → servis adı + dahili port eklendi. (Bu olmadan health `database/redis: error`.)
3. `apps/backend/src/core/config.py` — `.env` yolu sabit `parents[4]` indeksi container yerleşiminde (`/app/src/...`) `IndexError` → backend import'ta çöküyordu → yukarı doğru `.env` arayan sağlam yardımcı.
4. `docker/web-panel/Dockerfile` — silinmiş placeholder `_temp_server.js`'i COPY ediyordu (Faz 16'da güncellenmemiş) → gerçek Next.js çok-aşamalı build; `.dockerignore` eklendi; `docker-compose.override.yml`'deki imajı ezen web-panel volume mount'u kaldırıldı.
5. `docker/nginx/nginx.conf` + `docker-compose.yml` (web-panel) — nginx tüm `/api/*`'i backend'e yönlendirip Next.js **BFF**'ini (ADR-030) gölgeliyordu: `:8080` üzerinden login httpOnly session cookie'si yazamıyor, veri katmanı (`/api/backend/*`) çalışmıyordu; ayrıca web-panel container'ında `BACKEND_URL` yoktu (varsayılan `127.0.0.1:8000` container'ın kendisi). Düzeltildi: nginx yalnız `/api/health`'i backend'e, gerisini web-panel'e; web-panel'e `BACKEND_URL=http://backend:8000` + `COOKIE_SECURE=false`. Doğrulama: `:8080/api/auth/login` → `Set-Cookie sb_access/refresh/role` (gövdede token yok), `:8080/api/backend/companies/me` cookie ile 200.

**Bağımlılıklar:** Faz 1–15'in tamamı

---

## FAZ 16 — Dashboard

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `GET /dashboard/summary` (`order.read`): altı özet alanı — bugünkü sipariş, bekleyen, bugün teslim, günlük ciro (`Numeric`/`Decimal`), düşük stok (ilk 10), aktif teslimat — hepsi sorgu zamanında, `apply_tenant_scope` ile
- `schemas/dashboard.py`, `services/dashboard_service.py` (durum sayımları tek `GROUP BY status` ile), `api/dashboard.py`
- Frontend `(panel)/dashboard/page.tsx` — 6 kart grid'i, BFF proxy fetch, "Yenile" + 60s polling; Sidebar'da "Dashboard" aktifleştirildi
- `packages/shared-types`'a `DashboardSummary`/`DashboardLowStockProduct`
- `docs/dashboard.md`, ADR-032 (yenileme stratejisi), ADR-033 (ciro izni AÇIK KARAR)

**Kapsam Dışı:**
- CRM/Ürünler/Stok/Kullanıcılar/Finans/Raporlar/Ayarlar panel sayfaları (sidebar'da hâlâ "yakında") — bkz. panel sayfası boşluğu notu
- Gerçek zamanlı (WebSocket/SSE) güncelleme (ADR-032), finans defter kayıtları (Faz 17)

**Kabul Kriterleri:**
- [x] `GET /dashboard/summary` altı alanı da doğru hesaplıyor, `apply_tenant_scope` kullanıyor (canlı: `todays_revenue=91.00`, pending/delivered/active doğru)
- [x] Ciro `Numeric`/`Decimal` (asla `float`), teslim edilen siparişlerin `unit_price_snapshot` toplamı (ADR-029)
- [x] Frontend `/dashboard` kartları gösteriyor, Faz 15 BFF proxy'sini kullanıyor (yeni mekanizma icat edilmedi); `next build` tam tip kontrolüyle geçti
- [x] Sidebar'da "Dashboard" aktif
- [x] 4 backend test dosyası (`test_dashboard_summary`, `_low_stock`, `_isolation`, `_permissions`) gerçek PostgreSQL'e karşı 9/9 geçti
- [x] Regresyon temiz: tam suite **202/202** (`APP_ENV=test`)
- [x] `docs/dashboard.md` Bölüm 6'daki içerik + panel sayfası boşluğu notu mevcut
- [x] Diğer panel sayfaları yazılmadı
- [x] `phase/faz-16-dashboard` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not — panel sayfası boşluğu → Faz 19.5 olarak bağlandı:** Düşük stok kartı tıklanabilir değil çünkü ayrı bir **Ürünler** panel sayfası yok (backend Faz 12'de hazır, frontend planlanmamış). Aynı boşluk **CRM, Stok, Kullanıcılar, Finans, Raporlar, Ayarlar** için de geçerliydi — proje tanımında listeli ama 30 fazlık ön-planda numaralandırılmamış. Bu plan boşluğu artık **Faz 19.5 — Panel Sayfaları Tamamlama** olarak plana eklendi (bkz. yukarıda). Konumu bilinçli: Finans (17)/Raporlar (18)/Teslimatçı (19) backend'leri tamamlandıktan sonra gelir.

**Not — e2e ortam kısıtı (Faz 15 emsali):** Playwright Chromium bu Windows sandbox'ında başlatılamıyor (Faz 15'te belgelendi); Dashboard için tarayıcı e2e'si koşulmadı. Bunun yerine build/tip-kontrol + backend testleri + BFF proxy üzerinden tarayısız canlı doğrulama (login → `/api/backend/dashboard/summary` → `todays_revenue: "91.00"`) kanıt olarak sunuldu.

**Bağımlılıklar:** Faz 15 (frontend temeli); veri için Faz 12/13/14 uçları

---

> **Faz 17–21 kanonik numaralandırma (kullanıcı kararı):** Bu blok, kullanıcının belirlediği kanonik sıraya göre düzenlenmiştir: **Faz 17 = Finans Modülü, Faz 18 = Gün Sonu Raporu, Faz 19 = Teslimatçı Sistemi, Faz 20 = Teslimat Mobil Ekranı, Faz 21 = Acil Sipariş Sistemi**. Ön-taslaktaki eski sıralama (17=Teslimat, 19=Finans) terk edilmiştir; bundan sonraki her master prompt bu numaralandırmayı esas alır. Bu düzeltme, Faz 14 master prompt'unun varsaydığı numaralandırmayla (Finans=17, Teslimatçı=19) da örtüşür — dolayısıyla Faz 14'te eklenen finans/teslimatçı notları artık kendi fazlarında, ek "numara notu" olmadan durur.

## FAZ 17 — Finans Modülü

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `FinanceEntry` modeli (immutable gelir/gider defteri, `Numeric`/`Decimal`, `amount > 0`) + `(company_id, reference_type, reference_id)` kısmi unique index (ADR-034)
- `finance_service.py`: manuel kayıt, otomatik sipariş geliri (`record_order_revenue`, commit etmez), `get_finance_summary`, `get_cash_balance` (hepsi sorgu zamanında, `apply_tenant_scope`)
- `order_service.update_order_status` genişletmesi — `DELIVERED` geçişinde aynı transaction'da otomatik gelir kaydı
- `schemas/finance.py`, `api/finance.py` (`POST/GET /finance/entries`, `GET /finance/summary`, `/finance/cash-balance`)
- `finance.manage`/`finance.view` izinleri **yalnız firma_admini** (migration `c1d2e3f4a5b6`, operator'e verilmez)
- `docs/finance-management.md`, ADR-034 (çifte kayıt önleme)

**Kapsam Dışı:**
- Gün Sonu Raporu "tek tuşla" akışı (Faz 18), panel UI, fatura/e-fatura entegrasyonu (proje tanımında yok)

**Kabul Kriterleri:**
- [x] `FinanceEntry` mevcut, çifte kayıt önleme kısmi unique index'i çalışıyor (canlı + `test_finance_no_double_entry`)
- [x] `record_order_revenue`, `DELIVERED` geçişinde **aynı transaction** içinde otomatik tetikleniyor (canlı: 3×45.50=136.50 gelir kaydı, `reference_type=order`)
- [x] `get_finance_summary`/`get_cash_balance` doğru hesaplıyor, sorgu zamanında (`total_sales` vs `total_income` ayrımı; kasa kümülatif); `Numeric`/`Decimal`, asla `float`
- [x] `finance.manage`/`finance.view` yalnız `firma_admini`'de, `operator`'de yok (canlı: operator → 403; `test_finance_permissions`)
- [x] 7 test dosyası gerçek PostgreSQL'e karşı 19/19 geçti
- [x] Faz 14 sipariş testleri regresyon göstermiyor — tam suite **221/221** (`order_service.py` değişti, özellikle kontrol edildi)
- [x] `docs/finance-management.md` Bölüm 8'deki içerik mevcut
- [x] Gün Sonu raporu / panel UI yazılmadı
- [x] `phase/faz-17-finans-modulu` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not (Faz 14'ten taşındı, ADR-029 — uygulandı):** Ciro, `delivered` siparişlerin `OrderItem.unit_price_snapshot * quantity` toplamı üzerinden hesaplanır — güncel `Product.sales_price` değil, snapshot (bkz. `docs/finance-management.md`).

**Not — master prompt Bölüm 9 tutarsızlığı:** Faz 17 master prompt'unun Bölüm 9'u "Faz 15-16'yı ⬜ Başlanmadı olarak işaretle" diyordu; ancak Faz 15 ve 16 zaten **✅ Tamamlandı** (master prompt'un kendi girişi de bunu kabul ediyor). Bu, master prompt'ta kalmış bayat bir talimattı; gerçeğe aykırı olduğu için Faz 15-16'nın ✅ durumu değiştirilmedi.

**İleri iş notu (opsiyonel, Faz 17 kapsamı dışında):** Dashboard'un (Faz 16) "günlük ciro" kartı şu an doğrudan `Order`/`OrderItem`'dan hesaplıyor; ileride istenirse `finance_service.get_finance_summary(date_from=date_to=bugün)`'ün `total_sales`'ine bağlanabilir. İkisi de aynı snapshot kaynağından türediği için sonuç aynıdır; bu yalnız bir tek-kaynak sadeleştirmesidir, gerekli değildir.

**Bağımlılıklar:** Faz 14 (Order/OrderItem)

---

## FAZ 18 — Gün Sonu Raporu

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `DailyReport` modeli (`(company_id, report_date)` unique, dondurulmuş kayıt), `remaining_stock_snapshot` JSONB
- `daily_report_service.generate_daily_report` — sipariş sayıları + Faz 17 `get_finance_summary`'nin **tekrar kullanımı** (kopya değil) + o anki stok snapshot + upsert; `get_daily_report`, `list_daily_reports`
- `schemas/daily_report.py`, `api/daily_reports.py` (`POST /reports/daily`, `GET /reports/daily`, `GET /reports/daily/{date}`)
- `report.manage`/`report.view` izinleri **yalnız firma_admini** (migration `d4e5f6a7b8c9`, operator'e verilmez — Faz 17 finans kısıtıyla tutarlı)
- `docs/daily-report.md`, ADR-035 (upsert/versiyonlama yok)

**Kapsam Dışı:**
- Panel UI (Raporlar sayfası) — Faz 19.5'e bırakıldı
- Otomatik/zamanlanmış (cron) kapatma — sadece manuel "tek tuşla"; PDF/Excel dışa aktarma ileri iş

**Kabul Kriterleri:**
- [x] `DailyReport` mevcut, `(company_id, report_date)` unique
- [x] `generate_daily_report` Faz 17'nin `get_finance_summary`'sini tekrar kullanıyor (mantığı kopyalamıyor) — canlı: rapor finans rakamları `GET /finance/summary` ile birebir aynı
- [x] `remaining_stock_snapshot` donmuş JSONB — rapor sonrası stok 95→145 değişse bile snapshot **95'te dondu** (canlı + `test_daily_report_stock_snapshot`)
- [x] Yeniden oluşturma (upsert) çalışıyor — aynı gün ikinci kapatma aynı kaydın üzerine yazıyor (ADR-035)
- [x] `GET /reports/daily/{date}` otomatik oluşturmuyor, yoksa 404
- [x] `report.manage`/`report.view` yalnız `firma_admini`'de (canlı: operator → 403)
- [x] 6 test dosyası gerçek PostgreSQL'e karşı 9/9 geçti
- [x] Faz 14/17 regresyon yok — tam suite **230/230** (`APP_ENV=test`)
- [x] `docs/daily-report.md` Bölüm 7 içeriği + Dashboard farkı net
- [x] Panel UI yazılmadı (Faz 19.5)
- [x] `phase/faz-18-gun-sonu-raporu` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Bağımlılıklar:** Faz 16, Faz 17

---

## FAZ 19 — Teslimatçı Sistemi

**Durum:** ✅ Tamamlandı

**Kapsam:**
- Yeni dar-kapsamlı izinler: `delivery.view_own`, `delivery.mark_delivered` — **yalnız `teslimatci`** (migration `e5f6a7b8c9d0`); `teslimatci` rolüne ilk kez gerçek yetki
- `order_service.assign_deliverer` — atanan kullanıcının aynı-firma + aktif + `teslimatci` olduğunu doğrular; atama durum geçişinden ayrı (NEW iken bile atanabilir)
- `order_service.update_order_status` **rol-kapsamlı genişletme** — teslimatci yalnız kendine atanan + `OUT_FOR_DELIVERY→DELIVERED`; başka her şey 403
- `core/dependencies.require_any_permission` (OR-izin), `order_service.list_my_deliveries` (çift katman: tenant + sahiplik)
- `api/orders.py`: `PATCH /orders/{id}/assign-deliverer`, `GET /orders/my-deliveries`, `PATCH /orders/{id}/status` (require_any_permission)
- `docs/delivery-system.md`, `docs/multi-tenant-architecture.md`'ye "Rol-Kapsamlı Durum Geçişi" deseni

**Kapsam Dışı:**
- Mobil teslimatçı ekranı UI (Faz 20), panelde "teslimatçı ata" butonu (Faz 19.5), teslimatçı yönetimi (Faz 9'da `POST /employees` ile zaten var)

**Kabul Kriterleri:**
- [x] `delivery.view_own`/`delivery.mark_delivered` yalnız `teslimatci`'de
- [x] `assign_deliverer` atanan kullanıcının aktif+teslimatci+aynı-firma olduğunu doğruluyor (canlı: operator/başka-firma/yok → 422)
- [x] `update_order_status` teslimatci için sahiplik + `OUT_FOR_DELIVERY→DELIVERED` dışında her şeyi reddediyor (canlı: iptal → 403, başkasının siparişi → 403, ara geçiş → 403)
- [x] `GET /orders/my-deliveries` çift katmanlı filtreleme (tenant + `deliverer_id == current_user.id`)
- [x] `firma_admini`/`operator` yetkisi bu değişiklikten etkilenmiyor (regresyon: `test_delivery_admin_still_works` + tam suite)
- [x] 6 test dosyası (18 test) gerçek PostgreSQL'e karşı geçti
- [x] Faz 14/17 regresyon yok — tam suite **248/248** (`APP_ENV=test`)
- [x] `docs/delivery-system.md` + `docs/multi-tenant-architecture.md` deseni mevcut
- [x] Mobil/panel UI yazılmadı
- [x] `phase/faz-19-teslimatci-sistemi` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not (Faz 14'ten taşındı — kapatıldı):** `Order.deliverer_id` (Faz 14 şema) bu fazda gerçek atama/görünürlük mantığına bağlandı. `teslimatci` rolündeki eski `order.view` izni kaldırılmadı ama **kullanılmıyor** — teslimatçının görünürlüğü artık `delivery.view_own` + `my-deliveries`'in çift-katman filtresiyle sağlanıyor (tüm firma siparişlerini değil, yalnız kendine atananları görür).

**Not — kritik entegrasyon (Faz 17 zinciri):** Teslimatçının `DELIVERED` işlemi, Faz 17'nin otomatik gelir kaydını da tetikler (aynı transaction); `test_delivery_mark_delivered.py` bunu doğrular.

**Bağımlılıklar:** Faz 15 (sipariş akışı), Faz 9 (çalışan yönetimi)

---

## FAZ 19.5 — Panel Sayfaları Tamamlama

**Durum:** ✅ Tamamlandı

**Kapsam:**
- CRM (müşteri) panel sayfası — Faz 10/11 backend'i üzerine
- Ürünler panel sayfası — Faz 12 backend'i üzerine
- Stok panel sayfası — Faz 13 backend'i üzerine (hareket geçmişi görünümü dahil)
- Kullanıcılar (çalışan) panel sayfası — Faz 9 backend'i üzerine
- Finans panel sayfası — Faz 17 backend'i üzerine
- Raporlar sayfası — Faz 18 (Gün Sonu) raporlarının geçmişini gösterir
- Ayarlar sayfası — Faz 9'daki firma ayarları (çalışma saatleri vb.) + AI ayarları placeholder'ı (Faz 26'da gerçek işlev kazanacak)

**Kapsam Dışı:**
- Teslimat mobil ekranı (ayrı bir faz, Faz 20)
- AI ayarlarının gerçek davranışı (Faz 26)

**Kabul Kriterleri:**
- [x] Yedi sayfa da Faz 15-16'daki BFF proxy + tasarım sistemi desenini kullanıyor (yeni bir mekanizma icat edilmemiş) — ortak `lib/api.ts` + `components/ui.tsx` kiti üzerinden
- [x] Sidebar'daki tüm modüller artık aktif, hiçbiri "yakında" durumunda değil; `finance/reports/settings/employees` rol-filtreli (UX)
- [x] Sayfalar birbirinden bağımsız olduğu için 4 paralel subagent ile inşa edilmiş (CRM, Ürünler&Stok, Kullanıcılar, Finans/Raporlar/Ayarlar)
- [x] Her sayfa ilgili backend yetki kurallarına uygun görünürlük/buton kısıtlaması içeriyor (rol seçici yalnız operator/teslimatci; adminOnly sidebar filtresi) — hatırlatma: bu sadece UX, gerçek güvenlik backend'de
- [x] Build/tip kontrolü geçiyor — `npm run build` 19 route tip hatasız derlendi
- [x] `docs/frontend-architecture.md` güncellenmiş, Faz 19.5 bölümü + sayfa özetleri eklenmiş
- [x] Ek: backend `POST /auth/change-password` + `GET /customers/{id}/summary` (ADR-023 kapandı) — 7 yeni test, tam regresyon 256/256
- [x] Akış tamamlayıcıları: `/register` (firma kaydı), sipariş oluşturma modalı, `/change-password`, sipariş detayında "Teslimatçı Ata" kontrolü (Faz 19'dan taşınan not kapatıldı)

**Not — kökeni (Faz 16'da işaretlenen plan boşluğu):** Bu faz, Faz 16'da (Dashboard) resmen not düşülen "panel sayfası boşluğu"nun karşılığıdır: proje tanımında listeli ama 30 fazlık ön-planda numaralandırılmamış modül sayfaları (CRM, Ürünler, Stok, Kullanıcılar, Finans, Raporlar, Ayarlar). Kullanıcı bu boşluğu **Faz 19.5** olarak plana bağladı — konumu bilinçlidir: backend bağımlılıkları (Finans=Faz 17, Raporlar/Gün Sonu=Faz 18, Teslimatçı=Faz 19) tamamlandıktan **sonra** gelir, böylece her sayfanın dayanacağı backend hazır olur. Bkz. `docs/dashboard.md` Bölüm 5.

**Not — Faz 22 ile ilişki:** Faz 22 "Yönetim Paneli Frontend Temeli"nin çekirdeği (Next.js iskeleti, layout, BFF/auth, login, token saklama) zaten Faz 15'te teslim edildi; domain sayfaları ise bu faz (19.5) ile tamamlanıyor. Dolayısıyla Faz 22'nin kalan özgün kapsamı (varsa "rol bazlı sayfa erişimi"nin daha granüler bir refine'ı) Faz 22'nin gerçek master prompt'u geldiğinde netleşecek; bu bir AÇIK KARAR olarak duruyor.

**Not (Faz 18'den taşındı):** Raporlar sayfası, Faz 18'deki `POST /reports/daily` (tek tuşla "günü kapat" butonu) ve `GET /reports/daily` (geçmiş raporlar listesi) + `GET /reports/daily/{date}` (rapor detayı) endpoint'lerini kullanacak; BFF proxy deseniyle (bkz. `docs/daily-report.md` "Faz 19.5'e Not").

**Not (Faz 19'dan taşındı):** Sipariş detay sayfasına bir "Teslimatçı Ata" kontrolü eklenecek (`PATCH /orders/{id}/assign-deliverer`); ayrıca bir "Teslimatçılar" özet sayfası (her teslimatçının aktif teslimat sayısı) düşünülebilir (bkz. `docs/delivery-system.md` "Faz 19.5'e Not").

**Bağımlılıklar:** Faz 9, 10, 11, 12, 13, 15, 16, 17, 18, 19

---

## FAZ 20 — Teslimat Mobil Ekranı

**Durum:** ✅ Tamamlandı

**Kapsam:**
- Rol-bazlı yönlendirme: login (BFF) rolü backend'den alır, `sb_role` (httpOnly, UX-only) cookie'sine yazar + yanıtta döner; teslimatçı → `/my-deliveries`, diğerleri → `/orders`; `middleware.ts` navigasyonlarda rolü zorlar
- `apps/web-panel/src/app/(driver)/` — sidebar'sız, mobil-öncelikli sade layout + `/my-deliveries` sayfası (büyük font/yüksek kontrast, `tel:` linki, öncelik rozeti)
- "Teslim Edildi" akışı (çift-tıklama korumalı, toast, "bugün teslim ettiklerim" toggle)
- Backend eklentileri: `UserResponse.role` (+ `GET /users` eager-load düzeltmesi), `GET /orders/my-deliveries` yanıtının **delivery-scoped zenginleştirilmesi** (`DeliveryOrderResponse`: müşteri adı/telefon, ürün adları — teslimatçıya geniş okuma yetkisi vermeden)
- `docs/mobile-delivery-screen.md`, ADR-036

**Kapsam Dışı:**
- Ayrı mobil app/PWA paketi (ADR-036), konum takibi/harita/bildirim

**Kabul Kriterleri:**
- [x] Rol-bazlı yönlendirme çalışıyor (teslimatçı → `/my-deliveries`) — canlı: BFF login `role=teslimatci`, `sb_role` HttpOnly, gövdede JWT yok
- [x] `/my-deliveries` sade, mobil-öncelikli, admin sidebar'ı yok
- [x] "Teslim Edildi" butonu çalışıyor, çift-tıklama korumalı — canlı: PATCH delivered → 200, liste güncellendi
- [x] `npm run build` tip hatasız geçiyor (`/my-deliveries` route derlendi)
- [x] `docs/mobile-delivery-screen.md` Bölüm 7 içeriği mevcut
- [x] Ayrı mobil app/paket oluşturulmadı (ADR-036)
- [x] Backend regresyon yok — tam suite **249/249** (`APP_ENV=test`); `my-deliveries` zenginleştirmesi + `/users` rol düzeltmesi test edildi
- [x] `phase/faz-20-teslimat-mobil-ekrani` branch'inde çalışıldı, commit atıldı, `main`'e merge edildi

**Not — kapsam netleştirmesi (master prompt esas):** Ön-taslakta Faz 20 "Teslimatçı Mobil Arayüz Backend API" idi (yalnız backend uçları). Gerçek master prompt Faz 20 = "Teslimat Mobil Ekranı" (frontend). Teslimatçı backend API'leri zaten Faz 19'da (`my-deliveries`, rol-kapsamlı `status`) kurulmuştu; bu faz onların **mobil arayüzünü** teslim etti. Ekran, Faz 19 backend yetkilendirmesine tamamen güvenir (frontend ek güvenlik yapmaz).

**Not — e2e (Faz 20.5 checkpoint, Linux):** Operasyon akışının tarayıcı e2e'si (`orders.spec.ts`) Faz 20.5'te gerçek Chromium ile Linux'ta koştu (`2 passed`) — Faz 15'teki Windows Chromium kısıtı Linux'ta ortadan kalktı. Teslimatçı mobil ekranının kendine özgü akışı ayrıca Faz 20'deki **tarayısız BFF canlı doğrulaması** (teslimatçı login → rol yönlendirme → zenginleştirilmiş my-deliveries → teslim) ile kapsandı; `/my-deliveries` route'u prod build'de derlenip container'da servis edildi (`docker compose` web-panel, nginx `:8080`).

**Bağımlılıklar:** Faz 19

---

## FAZ 20.5 — Operasyon Akışı Testi (checkpoint)

**Durum:** ✅ Tamamlandı (Linux — 2026-08-09)

**Kapsam:**
- Faz 16-20 arası (dashboard, finans, gün sonu, teslimatçı sistemi, teslimat mobil) toplu doğrulanır
- Mobil ekran (teslimatçı arayüzü) gerçek tarayıcıda test edilir

**Kapsam Dışı:**
- Yeni özellik geliştirme

**Kabul Kriterleri:**
- [x] Faz 16-20 arası Docker/uçtan uca doğrulamaları Linux ortamında toplu yapıldı — web-panel (Faz 16-20 tüm sayfaları: dashboard, finans, raporlar, teslimat) prod build alıp container'da servis edildi; nginx `:8080` üzerinden frontend + `/api/health` doğrulandı; backend tam suite `APP_ENV=test` **281 passed**
- [x] Operasyon akışı gerçek bir tarayıcıda (Chromium, Linux) test edildi — `orders.spec.ts` `2 passed`; teslimatçı mobil ekranı prod build + route düzeyinde derlendi ve Faz 20'deki tarayısız BFF canlı akışıyla doğrulandı (bkz. Faz 20 e2e notu)
- [x] Bu checkpoint'e kadar `🟨` durumunda biriken fazlar ✅ olarak güncellendi

**Not:** Bu checkpoint, Faz 15.5 ile aynı turda çalıştırıldı; oradaki dört Docker/e2e bulgusu (bkz. Faz 15.5 "Checkpoint bulguları") web-panel imajı ve Playwright config/spec düzeltmelerini de kapsar.

**Bağımlılıklar:** Faz 16–20'nin tamamı

---

## FAZ 21 — Acil Sipariş Sistemi

**Durum:** ✅ Tamamlandı

**Kapsam:**
- `Order.priority` alanının (Faz 14'te eklendi) fiilen kullanılması: sıralama, filtreleme, görsel vurgulama
- **Bu fazda şema değişikliği yapılmaz**, sadece davranış/UI eklenir

**Kapsam Dışı:**
- Yeni alan/migration
- Gerçek zamanlı bildirim (ses/push/WebSocket) → Faz 22 (Bildirim Sistemi)
- Önceliğe göre otomatik teslimatçı yeniden atama (proje tanımında yok)

**Kabul Kriterleri:**
- [x] `GET /orders` ve `GET /orders/my-deliveries` `URGENT` siparişleri gerçekten önce döndürüyor — açık `CASE` ifadesiyle (enum sırasına güvenmeden), `test_order_priority_sort` ile kanıtlandı
- [x] `PATCH /orders/{id}/priority` çalışıyor; `NEW/CONFIRMED/PREPARING/OUT_FOR_DELIVERY`'de izinli, terminal durumlarda 409 (`test_order_priority_change`)
- [x] Şema değişikliği yapılmadığı doğrulandı (migration yok)
- [x] Frontend: acil siparişler admin panosunda (`OrderCard`/`PriorityBadge`) ve teslimatçı ekranında (`DeliveryCard`) nabız (`animate-pulse`) + kırmızı vurguyla öne çıkıyor
- [x] Sipariş detayında "Acil Yap / Normal Yap" toggle kontrolü var (terminal durumlarda gizli)
- [x] Cross-tenant izolasyon + izin testleri (teslimatçı 403, operator 200) geçiyor
- [x] Faz 14/19 regresyon yok — tam suite 264/264 (`APP_ENV=test`, gerçek PostgreSQL)
- [x] `npm run build` tip hatasız (19 route)
- [x] `docs/urgent-order-system.md` + ADR-037 yazıldı; gerçek bildirim Faz 22'ye devredildi

**Not (Faz 14'ten taşındı):** `Order.priority` alanı (`normal`/`urgent`) Faz 14'te eklendi ve `GET /orders?priority=urgent` ile filtrelenebiliyor — bu fazda **şema değişikliği/migration gerekmedi**, sadece acil sipariş davranışı/UI'ı (listede üstte gösterme, görsel alarm, sipariş sonrası öncelik değiştirme) eklendi (bkz. `docs/urgent-order-system.md`, ADR-037).

**Bağımlılıklar:** Faz 14

---

## FAZ 22 — Bildirim Sistemi

**Durum:** ✅ Tamamlandı

**Not — başlık çözümü:** Bu taslakta Faz 22 önceden "Yönetim Paneli Frontend Temeli" idi; ancak o çekirdek (Next.js iskeleti/auth/BFF/login) zaten Faz 15'te, domain sayfaları Faz 19.5'te teslim edilmişti. Faz 22 master prompt'u fazı **kanonik olarak "Bildirim Sistemi — iç bildirimler, event altyapısı"** olarak tanımladı ve "eski taslağınla çelişiyorsa bu prompt esas alınır" dedi. Bu yüzden başlık/kapsam buna göre güncellendi (Faz 19.5'te işaretlenen isim-uyumsuzluğu AÇIK KARAR'ı böylece kapandı).

**Kapsam:**
- Genişletilebilir event altyapısı: `core/events.py` — Redis pub/sub event bus (`publish_event`/`subscribe_events`)
- `Notification` modeli (kullanıcı/rol XOR hedefleme) + migration
- `notification_service` (oluştur/listele/okundu, hedef+tenant kapsamı)
- İki somut entegrasyon: acil sipariş (Faz 14/21) + düşük stok eşiği (Faz 13)
- REST: `GET /notifications`, `/unread-count`, `PATCH /{id}/read`
- WebSocket katmanı: `/ws/notifications` + kısa ömürlü **WS ticket** deseni (ADR-038)
- Frontend: zil/rozet, canlı WS, toast, açık sayfa auto-refresh

**Kapsam Dışı:**
- E-posta/SMS/push (mobil native) — proje tanımında yok
- Her olay türü için entegrasyon (event bus genişletilebilir; bu fazda yalnız iki olay)
- AI'a özel event türleri (Faz 23+)

**Kabul Kriterleri:**
- [x] Event bus (Redis pub/sub) çalışıyor — canlı akışta abone→yayın→teslim kanıtlandı
- [x] `Notification` modeli, kullanıcı/rol XOR (servis validasyonu + DB CheckConstraint)
- [x] Acil sipariş + düşük stok event'leri uçtan uca bildirim üretiyor (spam koruması dahil)
- [x] WS ticket deseni güvenli: JWT tarayıcıya gitmiyor, ticket tek kullanımlık + 60sn TTL (test edildi, handshake accept/reject kanıtlandı)
- [x] Frontend zil/rozet/toast; `npm run build` tip hatasız (21 route)
- [x] Bölüm 10'daki altı test dosyası gerçek PostgreSQL+Redis'e karşı geçiyor (14 test)
- [x] Faz 13/14/21 regresyon yok — tam suite **278/278**
- [x] `docs/notification-system.md` + ADR-038 yazıldı; Faz 23'e devir notu net
- [x] E-posta/SMS/push ve AI'a özel event YAZILMADI (Faz 23+'a bırakıldı)

**Bağımlılıklar:** Faz 13, Faz 14, Faz 21, Faz 15 (BFF/httpOnly — ADR-030/038)

---

## FAZ 23 — Asterisk Kurulumu (SIP, PJSIP, Telefon bağlantısı)

**Durum:** 🟨 Devam Ediyor (kod/config/test tamam; Asterisk/Docker runtime + softphone doğrulaması Faz 28.5 checkpoint'ine bırakıldı — bu makinede Docker yok)

**Not — kanonik başlık:** Faz 23 master prompt'u fazı "Asterisk Kurulumu — SIP, PJSIP, Telefon bağlantısı" olarak kanonikleştirdi (eski taslak "Asterisk/SIP Altyapı Kurulumu" ile aynı kapsam).

**Kapsam:**
- `docker/asterisk/` — Asterisk container (Dockerfile + entrypoint envsubst secret enjeksiyonu)
- PJSIP (UDP 5060) + dahili test endpoint'leri 9001/9002 + trunk taslağı (env-driven)
- Dialplan (dahili arama + `100` AI giriş noktası → Stasis) + KVKK kayıt yer tutucusu
- ARI (8088) + `core/asterisk_client.py` (REST health + olay WebSocket dinleyici, Faz 23'te yalnız log)
- docker-compose `asterisk` servisi (5060/udp, 10000-10200/udp RTP, 8088/tcp, healthcheck)
- `docs/telephony-architecture.md`, KVKK notu, ADR-039/040/041

**Kapsam Dışı:**
- STT/TTS (Faz 27), AI conversation engine (Faz 26), `Call`/`CallLog` + gerçek kayıt (Faz 24)
- Gerçek PSTN trunk'a canlı bağlanma zorunluluğu (dahili endpoint doğrulaması yeterli)

**Not (Faz 22'den — Bölüm 11.4):** AI telefon sisteminin ileride üreteceği olaylar (örn. "yeni çağrı geldi") Faz 22'de kurulan aynı `publish_event()` / `Notification` altyapısını kullanabilir; Faz 22'de AI'a özel **hiçbir şey** kurulmadı, yalnız genişletilebilir bir temel atıldı (bkz. `docs/notification-system.md` "Genişletilebilirlik").

**Kabul Kriterleri:**
- [x] Dahili PJSIP endpoint'leri (9001/9002) tanımlı, softphone kayıt/arama için hazır — manuel test adımları `docker/asterisk/README.md`'de (canlı softphone testi 🟨 Faz 28.5)
- [x] `core/asterisk_client.py` ARI REST health + olay WebSocket dinleyicisi (StasisStart/End log); event bus'a taşıma Faz 24'e bırakıldı
- [x] Otomatik test: `test_asterisk_ari.py` — WS URL üretimi/encode (birim, geçiyor) + ARI health ping (Asterisk yoksa SKIP)
- [x] Regresyon: önceki fazların testleri bozulmadı (**278/278 + 3 yeni birim = 281 pass, 1 skip**)
- [x] KVKK: çağrı kaydı bu fazda başlamıyor (Faz 24); dialplan'da anons/kayıt yer tutucusu yorumla hazır (bkz. `docs/security-and-compliance.md`)
- [ ] 🟨 `docker compose up --build` + iki softphone ile canlı test araması + ARI health (Faz 28.5, Lubuntu)
- [ ] 🟨 SIP trunk üzerinden gerçek test araması (trunk sağlayıcısı AÇIK KARAR — ADR-040)

**AÇIK KARARLAR (bu fazda net şekilde işaretlendi):**
- **ADR-040** — SIP trunk sağlayıcısı seçimi bekliyor (aday: Netgsm / Twilio Elastic SIP Trunking / yerel GSM gateway); Faz 24 öncesi netleştirilmeli.
- **ADR-041** — SIP/TLS + SRTP üretimde değerlendirilecek; bu fazda UDP.
- **ADR-022 (devam)** — AI'nın backend'e servis-to-servis kimlik doğrulaması (aşağıdaki not) Faz 24 öncesi netleştirilmeli.

**Not (Faz 10'dan taşındı, ADR-022 — AÇIK KARAR):** AI telefon sisteminin `GET /customers/search?phone=...`'u nasıl çağıracağı (servis-to-servis kimlik doğrulama: API key, mTLS, dahili service-account JWT'si vb.) bu faz başlamadan önce netleştirilmelidir; bu faza kadar bırakılan bir AÇIK KARAR'dır (bkz. `docs/customer-management.md`). Not: Faz 1'deki ön-taslak plan bu notu "Faz 22 (Bildirim Sistemi)" için öngörmüştü, ama mevcut plandaki Faz 22 "Yönetim Paneli Frontend Temeli" — bu yüzden not doğrudan buraya (Faz 23) eklendi.

**Not (Faz 10'dan taşındı, ADR-022 — AÇIK KARAR):** AI telefon sisteminin `GET /customers/search?phone=...`'u nasıl çağıracağı (servis-to-servis kimlik doğrulama: API key, mTLS, dahili service-account JWT'si vb.) bu faz başlamadan önce netleştirilmelidir; bu faza kadar bırakılan bir AÇIK KARAR'dır (bkz. `docs/customer-management.md`). Not: Faz 1'deki ön-taslak plan bu notu "Faz 22 (Bildirim Sistemi)" için öngörmüştü, ama mevcut plandaki Faz 22 "Yönetim Paneli Frontend Temeli" — bu yüzden not doğrudan buraya (Faz 23) eklendi.

**Bağımlılıklar:** Faz 0.5 (spike tamamlanmış olmalı)

---

## FAZ 24 — Çağrı Yönetimi & Çağrı Kaydı

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Çağrı kaydı (recording) altyapısı, kayıtların tenant'a göre izole saklanması
- Çağrı meta verisinin (süre, numara, sonuç) CRM'e işlenmesi

**Kapsam Dışı:**
- Konuşma içeriğinin analiz edilmesi (Faz 25+)

**Kabul Kriterleri:**
- [ ] Çağrı kaydı başlatılmadan önce KVKK kapsamında bilgilendirme anonsu oynatılır ve bu davranış test edilir
- [ ] Kayıtlar `company_id` bazlı izole saklanıyor
- [ ] İlgili testler yazıldı ve geçiyor

**Bağımlılıklar:** Faz 23

---

## FAZ 25 — Deterministic State Machine (Telefon Konuşma Akışı)

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Sipariş alma, abonelik sorgulama gibi öngörülebilir senaryolar için durum makinesi
- State machine'in karşılayamadığı durumları tespit edip fallback'e yönlendiren mekanizma

**Kapsam Dışı:**
- LLM fallback'in fiilen entegrasyonu (Faz 26)

**Kabul Kriterleri:**
- [ ] En az bir uçtan uca senaryo (örn. su siparişi alma) state machine ile tamamlanıyor
- [ ] İlgili testler yazıldı ve geçiyor

**Bağımlılıklar:** Faz 24, Faz 14

---

## FAZ 26 — LLM Fallback Entegrasyonu

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- State machine'in karşılayamadığı durumlarda LLM'e devretme mekanizması
- `Company.settings.ai_settings` şemasının (`AISettingsPlaceholder`, `src/schemas/company.py`, Faz 9'da tanımlandı — şu ana kadar `enabled`/`greeting_message` alanlarıyla sadece iskelet) gerçek konuşma davranışına bağlanması ve gerekirse genişletilmesi (ek alanlar eklenirse şema güncellenir, migration gerekmez çünkü JSONB)
- LLM sağlayıcısı seçimi (ADR-010 AÇIK KARAR'ının kapatılması, Faz 0.5 spike bulgularına dayanarak)

**Kapsam Dışı:**
- STT/TTS entegrasyonu (Faz 27)

**Kabul Kriterleri:**
- [ ] ADR-010'daki LLM sağlayıcısı AÇIK KARAR'ı kapatıldı
- [ ] Fallback senaryosu uçtan uca çalışıyor
- [ ] İlgili testler yazıldı ve geçiyor

**Not (Faz 11'den taşındı):** AI'ın `ASK_SUBSCRIBER_NUMBER` state'i `GET /customers/search?subscriber_number=...` endpoint'ini (Faz 11, ADR-024) çağıracak; numara bulunamazsa `phone` (arayan numarası) ile fallback arama yapılabilir — bu fallback mantığı burada tasarlanacak, endpoint'in kendisi zaten hazır (bkz. `docs/subscriber-system.md`).

**Bağımlılıklar:** Faz 25, Faz 9

---

## FAZ 27 — STT/TTS Entegrasyonu

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Konuşmadan metne (STT) ve metinden konuşmaya (TTS) entegrasyonu
- ADR-010'daki STT/TTS AÇIK KARAR'ının kapatılması (Faz 0.5 spike bulgularına dayanarak)

**Kapsam Dışı:**
- Uçtan uca akış testleri (Faz 28)

**Kabul Kriterleri:**
- [ ] ADR-010'daki STT/TTS AÇIK KARAR'ı kapatıldı
- [ ] Türkçe konuşma → metin → konuşma round-trip çalışıyor
- [ ] İlgili testler yazıldı ve geçiyor

**Bağımlılıklar:** Faz 26

---

## FAZ 28 — Uçtan Uca AI Telefon Akışı Testleri

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Telefon → state machine → LLM fallback → STT/TTS → sipariş oluşturma zincirinin uçtan uca test edilmesi
- Gerçekçi senaryo setinin (mutlu yol + hata durumları) test kapsamına alınması

**Kapsam Dışı:**
- Yeni özellik geliştirme

**Kabul Kriterleri:**
- [ ] En az 3 uçtan uca senaryo (mutlu yol + 2 hata durumu) otomatik test ile doğrulandı
- [ ] İlgili testler yazıldı ve geçiyor

**Bağımlılıklar:** Faz 27

---

## FAZ 28.5 — AI Gecikme Testi (checkpoint)

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Faz 23-28 arası (Asterisk, ses pipeline, state machine, LLM fallback) toplu doğrulanır
- Gerçek bir telefon araması ile uçtan uca gecikme ölçülür (p95 hedefi < 1.5sn)

**Kapsam Dışı:**
- Yeni özellik geliştirme

**Kabul Kriterleri:**
- [ ] Faz 23-28 arası Docker/altyapı doğrulamaları Lubuntu ortamında toplu yapıldı
- [ ] Gerçek telefon araması ile uçtan uca gecikme ölçüldü, p95 < 1.5sn hedefi karşılandı (veya karşılanmadıysa not düşüldü)
- [ ] Bu checkpoint'e kadar `🟨` durumunda biriken fazlar ✅ Tamamlandı olarak güncellendi

**Bağımlılıklar:** Faz 23–28'in tamamı

---

## FAZ 29 — Production Hazırlığı

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Kapsamlı güvenlik taraması (dependency audit, tenant izolasyon penetrasyon testi, secrets sızıntı kontrolü)
- Yük testi (load testing) — özellikle sipariş ve telefon akışı için
- Monitoring/backup kurulumu (ADR-011 metrik AÇIK KARAR'ının kapatılması, ADR-012 secret manager AÇIK KARAR'ının kapatılması)

**Kapsam Dışı:**
- **Yeni birim testi yazımı** — birim testleri her fazda zaten yazılmış olacağından bu faz yeni test yazma fazı değildir; bu faz güvenlik + yük testi + operasyonel altyapı fazıdır

**Kabul Kriterleri:**
- [ ] Güvenlik taraması tamamlandı, kritik bulgular kapatıldı
- [ ] Yük testi sonuçları belgelenmiş bir eşik değeri karşılıyor
- [ ] Monitoring ve backup çalışır durumda
- [ ] ADR-011 ve ADR-012'deki ilgili AÇIK KARAR'lar kapatıldı
- [ ] **Login rate limiting / brute-force koruması eklendi** (Faz 7'den taşındı — Redis tabanlı, IP+email bazlı; prod'a çıkmadan önce zorunlu, bkz. `docs/auth-flow.md` "Ertelenen Güvenlik Konuları")
- [ ] **Refresh token iptali/blacklist ihtiyacı gözden geçirildi** (Faz 7'den taşındı — mevcut durumda stateless, ihtiyaç varsa Redis tabanlı blacklist eklenir)

**Bağımlılıklar:** Faz 1–28'in tamamı

---

## FAZ 30 — Go-Live & Dokümantasyon Kapanışı

**Durum:** ⬜ Başlanmadı

**Kapsam:**
- Production ortamına ilk canlıya alma
- Kurulum, operasyon ve runbook dokümantasyonunun tamamlanması (`README.md`'nin Faz 1'deki placeholder'ının doldurulması)

**Kapsam Dışı:**
- Yeni özellik geliştirme

**Kabul Kriterleri:**
- [ ] Production'a canlıya alma tamamlandı
- [ ] `README.md` kurulum bölümü tamamlandı
- [ ] Tüm faz durumları `docs/phase-plan.md` içinde "Tamamlandı" olarak işaretli

**Bağımlılıklar:** Faz 29
