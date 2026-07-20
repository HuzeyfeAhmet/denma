# Architecture Decision Records (ADR)

Bu dosya, projenin Faz 1'de sabitlenen teknik kararlarını ADR formatında (Context / Decision / Consequences) belgeler. Belirsiz kalan konular **AÇIK KARAR** olarak işaretlenmiştir; bu konularda ilerleyen fazlarda sessizce varsayım üretilmez, ya kullanıcıya sorulur ya da bu dosyaya yeni bir not düşülür.

Yeni bir mimari karar gerektiğinde buraya yeni bir ADR eklenir, numaralandırma artarak devam eder. Var olan ADR'ler geriye dönük değiştirilmez; bir karar değişirse eski ADR "Superseded by ADR-XXX" notuyla işaretlenir ve yeni bir ADR eklenir.

---

## ADR-001: Backend Dili ve Framework

**Context:** Platformun API katmanı yüksek eşzamanlılık (çağrı merkezi + CRM + sipariş trafiği) altında çalışacak, hızlı geliştirme ve güçlü tip desteği gerektiriyor.

**Decision:** Python 3.12+ ve FastAPI kullanılacak.

**Consequences:** Async-first bir mimari zorunlu hale gelir (bkz. ADR-005). Ekosistemdeki olgun kütüphaneler (Pydantic, SQLAlchemy) doğrudan kullanılabilir. Python'un GIL'i CPU-bound işler için async ile aşılamaz; bu tür işler ileride ayrı worker süreçlerine taşınabilir (bu fazda kapsam dışı).

---

## ADR-002: ORM ve Migration Aracı

**Context:** Veritabanı şeması 30 faz boyunca kademeli olarak evrilecek; her değişikliğin izlenebilir ve geri alınabilir olması gerekiyor.

**Decision:** SQLAlchemy 2.x (async ORM API) + Alembic migrations kullanılacak.

**Consequences:** Her şema değişikliği bir Alembic migration dosyası olarak commit edilir. Migration'sız şema değişikliği yasaktır (bkz. `CLAUDE.md` 4.7). Her migration'ın `downgrade()` fonksiyonu test edilmeden faz tamamlanmış sayılmaz.

---

## ADR-003: Veritabanı

**Context:** İlişkisel veri modeli (Company, User, Order, Subscription, Inventory, Delivery, Finance) ağır JOIN ve transaction bütünlüğü gerektiriyor; JSONB ile esnek alanlara da ihtiyaç var (örn. Company.settings).

**Decision:** PostgreSQL 16+ kullanılacak.

**Consequences:** JSONB alanları (örn. `Company.settings`) şema-esnek konfigürasyon için kullanılabilir, ancak sorgulanabilirlik için gerektiğinde GIN index eklenir. PostgreSQL Row Level Security (RLS) özelliği tenant izolasyonu için değerlendirilebilir — bkz. ADR-008 (AÇIK KARAR).

---

## ADR-004: Cache ve Queue

**Context:** Oturum/token blacklist, oran sınırlama (rate limiting), arka plan işleri (rapor üretimi, bildirim) ve ileride AI telefon pipeline'ının asenkron adımları için hızlı bir ara katman gerekiyor.

**Decision:** Redis kullanılacak (cache + queue/broker olarak).

**Consequences:** Redis bağlantı konfigürasyonu Faz 4'te temel altyapıya eklenir. Queue için somut kütüphane seçimi (örn. Celery, arq, RQ) ilgili fazda (arka plan işleri gerektiren ilk faz) netleştirilecektir — bu fazda kapsam dışı.

---

## ADR-005: Async I/O Stratejisi

**Context:** Telefon asistanı, veritabanı ve dış servis (STT/TTS/LLM) çağrıları eşzamanlı ve I/O-yoğun olacak.

**Decision:** Tüm I/O işlemleri async yazılır: veritabanı için `asyncpg` (SQLAlchemy async engine üzerinden), dış HTTP çağrıları için `httpx` async client.

**Consequences:** Senkron/bloklayan kütüphaneler (örn. `requests`, senkron `psycopg2`) kod tabanına girmez. Yanlışlıkla senkron bir çağrının event loop'u bloklamasını önlemek code review'da kontrol edilecek bir standarttır (bkz. `docs/coding-standards.md`).

---

## ADR-006: Frontend Framework (Yönetim Paneli)

**Context:** Yönetim paneli hem masaüstü (admin/operatör) hem mobil (teslimatçı) kullanımını desteklemeli; SEO önemli değil ama sayfa geçiş hızı ve tip güvenliği önemli.

**Decision:** React + TypeScript. Next.js kullanımı öneriliyor.

**Consequences / AÇIK KARAR:** Next.js vs. saf React + Vite kararı kesinleştirilmemiştir. Faz 2'nin kapsamı monorepo dizin iskeletiyle sınırlandırıldığından bu karar Faz 2'de kapatılmamıştır — **ilerleyen bir fazda (frontend çalışmasının fiilen başladığı fazda) netleştirilecek**. Bu karar routing, SSR/SSG ihtiyacı ve build tooling'i doğrudan etkiler.

---

## ADR-007: Frontend Stil ve Mobil Uyumluluk

**Context:** Teslimatçı ekranı sahada, çoğunlukla mobil cihazdan kullanılacak.

**Decision:** Tailwind CSS kullanılacak. Mobil uyumluluk (responsive tasarım) tüm ekranlarda, özellikle teslimatçı arayüzünde zorunludur.

**Consequences:** Tasarım sistemi Tailwind config üzerinden merkezi tutulur. Teslimatçı ekranları mobile-first yaklaşımla tasarlanır.

---

## ADR-008: Multi-Tenancy Stratejisi

**Context:** Platform birden fazla bayi firmasını (tenant) tek altyapıda barındıracak. Veri sızıntısı (bir firmanın verisinin başka bir firmaya görünmesi) kabul edilemez bir risktir.

**Decision:** Tek veritabanı, `company_id` bazlı satır seviyesi izolasyon (row-level isolation). `Company` tablosu hariç tüm tablolar `company_id` foreign key taşıyacak. Bu kural `CLAUDE.md` 4.6'da "kırmızı çizgi" olarak tanımlıdır.

**Consequences:** İzolasyon **uygulama katmanında** sağlanır (ORM query filtreleri + dependency injection) — Faz 8'de `core/tenant.py`'deki `apply_tenant_scope()` fonksiyonu ve `TenantAwareRepository` taban sınıfı ile uygulanmıştır (bkz. `docs/multi-tenant-architecture.md`). PostgreSQL Row Level Security (RLS) bu fazda **kullanılmamıştır** — savunma-derinliği (defense-in-depth) olarak RLS'in ek bir katman şeklinde eklenmesi ileride (ihtiyaç doğarsa, örn. Faz 29 güvenlik taraması sonrası) değerlendirilebilir, ancak bu şimdilik AÇIK KARAR değil, bilinçli bir "şimdilik yapılmadı" notudur. Bu ADR'nin AÇIK KARAR etiketi Faz 8'de kaldırılmıştır.

---

## ADR-009: Authentication

**Context:** Dört farklı kullanıcı tipi (Super Admin, Firma Admini, Operatör, Teslimatçı) farklı yetki seviyelerinde, hem web hem mobil tarayıcıdan sisteme girecek.

**Decision:** JWT tabanlı authentication, access token + refresh token akışı. Şifreler bcrypt veya argon2 ile hashlenecek.

**Consequences / AÇIK KARAR:** Access/refresh token'ların tam ömür (expiry) süreleri ve refresh token rotasyon/iptal (revocation) stratejisi **Faz 7'de kapatılmıştır** — bkz. ADR-019 "JWT Token Tasarımı". Şifre hashleme algoritması (argon2id) ADR-018'de netleştirilmiştir.

---

## ADR-010: AI Telefon Altyapısı

**Context:** AI telefon asistanı sistemin giriş noktası; Türkçe doğal konuşma, düşük gecikme ve öngörülebilir davranış gerektiriyor. İmplementasyon Faz 23+'ta başlayacak olsa da, bu fazda alınan mimari karar sonraki fazları kısıtlamamalı.

**Decision:**
- SIP altyapısı: Asterisk + PJSIP, Vodafone SIP trunk üzerinden.
- Konuşma motoru: deterministic state machine ana akış, LLM sadece fallback (state machine'in karşılayamadığı durumlarda devreye girer).

**Consequences / AÇIK KARAR:**
- STT/TTS sağlayıcısı **AÇIK KARAR** — Faz 23 öncesi bir teknik spike (bkz. Faz 0.5, `docs/phase-plan.md`) ile bulut sağlayıcı vs. self-hosted seçenekleri karşılaştırılıp netleştirilecek.
- LLM sağlayıcısı ve maliyet modeli **AÇIK KARAR** — aynı spike kapsamında netleştirilecek.

---

## ADR-011: Observability (Gözlemlenebilirlik)

**Context:** Production'da hata ayıklama ve tenant bazlı sorun izleme için loglamanın sona bırakılmaması gerekiyor.

**Decision:** Yapılandırılmış (structured/JSON) loglama Faz 4'te (Backend Temeli) kurulur, sona bırakılmaz.

**Consequences / AÇIK KARAR:** Metrik/monitoring altyapısının somut aracı (örn. Prometheus + Grafana, veya bir SaaS APM) **AÇIK KARAR** — Faz 4'te sadece bir placeholder/arayüz noktası bırakılır, tam kurulum Faz 29'da (Production Hazırlığı) yapılır.

---

## ADR-012: Secrets Yönetimi

**Context:** Ortam değişkenleri (veritabanı şifreleri, JWT secret, SIP trunk kimlik bilgileri, LLM API anahtarları) hiçbir zaman kaynak koduna karışmamalı.

**Decision:** `.env` dosyaları asla commit edilmez (`.gitignore` ile engellenir). `.env.example` her zaman güncel tutulur ve gerçek değer içermez.

**Consequences / AÇIK KARAR:** Production ortamda secrets için bir vault/secret manager (örn. HashiCorp Vault, AWS Secrets Manager, Doppler) kullanımı **AÇIK KARAR** — Faz 29'da (Production Hazırlığı) netleştirilecek.

---

## ADR-013: Monorepo Workspace Aracı

**Context:** Faz 2'de `apps/*` ve `packages/*` altında birbirine bağımlı olacak JS/TS paketleri için kök seviyede bir workspace tanımı gerekiyordu. Plan `pnpm` workspaces kullanmaktı (npm'e göre daha hızlı, daha az disk kullanımı).

**Decision:** Faz 2 sırasında bu geliştirme ortamında `pnpm` kurulu bulunamadı. Bu yüzden kök `package.json`, hem npm hem pnpm ile uyumlu standart `workspaces` alanı kullanılarak **npm workspaces sözdizimiyle geçici olarak** kuruldu.

**Consequences / AÇIK KARAR:** Workspace aracının (`pnpm` vs. `npm`) kesin kararı **AÇIK KARAR** olarak kalmaya devam ediyor — ilerleyen bir fazda (frontend çalışmasının fiilen başladığı fazda) netleştirilecek. Backend tarafının Python bağımlılık yönetim aracı kararı Faz 4'te kapatılmıştır — bkz. ADR-014.

---

## ADR-014: Backend Bağımlılık Yönetimi Aracı

**Context:** Faz 2'de backend bağımlılık yönetimi aracı (Poetry/uv/pip-tools) AÇIK KARAR olarak bırakılmıştı (bkz. ADR-013). Faz 4'te `apps/backend` için gerçek bir `pyproject.toml` ve bağımlılık kurulumu gerekiyor.

**Decision:** `uv` kullanılacak. Gerekçe: hızlı (Rust tabanlı resolver), modern, `pyproject.toml` tabanlı, tek araçla hem sanal ortam hem bağımlılık kilitleme hem script çalıştırma (`uv run`) sağlıyor.

**Consequences:** `apps/backend/pyproject.toml` `uv` ile yönetilir; bağımlılık kurulumu `uv sync`, script/test çalıştırma `uv run <komut>` ile yapılır. `docker/backend/Dockerfile` build stage'i `uv sync` kullanacak şekilde güncellenmiştir (bkz. `docs/backend-architecture.md`). Bu karar ile Poetry/pip-tools seçenekleri kapatılmıştır; AÇIK KARAR etiketi kaldırılmıştır.

---

## ADR-015: User.company_id İstisnası

**Context:** Proje tanımına göre Super Admin "tüm firmaları yönetebilir" — yani herhangi bir tek firmaya (`company_id`) bağlı olmaması gerekir. Ancak `TenantMixin` (bkz. ADR ve `docs/database-architecture.md`), `company_id`'yi `nullable=False` yapan genel bir kural dayatıyor. `User` modeli bu ikisi arasında kalıyor.

**Decision:** `User.company_id` alanı, `TenantMixin`'in genel kuralından **kasıtlı, dokümante edilmiş bir sapma** olarak `nullable=True` şeklinde `User` modelinde override edilir (mixin'in kendisi `nullable=False` tanımlamaya devam eder; sadece `User` sınıfı kendi `company_id` kolonunu `nullable=True` olarak yeniden tanımlar). Sadece `role.name == "super_admin"` olan kullanıcılarda `company_id` boş bırakılabilir.

**Consequences:** Bu esneklik veritabanı seviyesinde bir constraint ile kısıtlanmamıştır — yani veritabanı, `super_admin` olmayan bir kullanıcının `company_id`'sinin dolu olmasını teknik olarak zorlamaz. Bu kuralın uygulanması **Faz 7'de servis katmanı validasyonuna** bırakılmıştır (bkz. `docs/security-and-compliance.md`: "Super Admin dışındaki hiçbir rol için `company_id` boş bırakılamaz; bu Faz 7'de servis katmanında doğrulanacaktır"). Bu, `CLAUDE.md`'deki "kırmızı çizgi" kuralını (tenant izolasyonu) zayıflatmaz çünkü sorgu/endpoint seviyesindeki `company_id` filtresi zorunluluğu farklı bir katmanda (Faz 8, Tenant İzolasyon Katmanı) zaten ele alınmıştır; bu ADR sadece "kimin `company_id`'si boş olabilir" sorusuna cevap verir.

---

## ADR-016: Permission Modeli — JSONB mi, İlişkisel mi?

**Context:** Proje tanımında rol bazlı yetkiler (çalışan ekleme, ürün yönetimi, stok yönetimi vb.) listelenmiş, ancak ayrı bir `permissions` tablosu + `role_permissions` ara tablosu gerekip gerekmediği net değildi.

**Decision:** Bu aşamada **basit tutulacak**: ayrı bir ilişkisel `Permission` tablosu yerine, `Role` modeline bir `permissions` (JSONB array, örn. `["order.create", "order.read", "stock.manage"]`) alanı eklenir. Ayrı bir `Permission` modeli/tablosu bu fazda **oluşturulmamıştır**.

**Consequences / AÇIK KARAR:** Proje bu aşamada sabit, küçük bir yetki seti kullanıyor (4 kullanıcı tipi: Super Admin, Firma Admini, Operatör, Teslimatçı); tam ilişkisel bir yetki modelinin getireceği karmaşıklık (ayrı tablo, ara tablo, migration yükü) şimdilik gereksizdir. JSONB alan basit, sorgulanabilir (PostgreSQL JSONB operatörleriyle) ve yeterlidir. İleride (Faz 9 sonrası) daha granüler/dinamik, firma bazlı özelleştirilebilir yetkilendirme ihtiyacı doğarsa, bu JSONB alan bir migration ile ilişkisel `Permission` + `role_permissions` modeline geçirilebilir — bu geçiş **AÇIK KARAR** olarak işaretlenmiştir, şimdiden karara bağlanmamıştır.

**Firma Bazlı Özel Rol — Faz 9'da Kapatıldı:** Faz 6'da "firma kendi özel rolünü tanımlayabilir mi?" sorusu Faz 9'a bırakılmıştı. Faz 9'da bu **ertelenmeye, kapsam dışı bırakılmaya karar verilmiştir** (kapatılmıştır, artık AÇIK KARAR değildir): proje tanımı 4 sabit rolle (`super_admin`, `firma_admini`, `operator`, `teslimatci`) çalışıyor, hiçbir yerde "firma kendi rolünü tanımlayabilir" ihtiyacı belirtilmemiş. Gerçek bir müşteri talebi doğarsa ayrı bir faz olarak ele alınacak; spekülatif olarak şimdiden inşa edilmeyecek (YAGNI prensibi).

---

## ADR-017: Company.slug ve Login Kapsamlama

**Context:** Faz 6'da `User.email` alanı `(company_id, email)` bileşik unique yapıldı — yani aynı email farklı firmalarda tekrar edebilir. Bu, login sırasında bir sorun yaratır: sistem sadece email ile hangi firmanın kullanıcısından bahsedildiğini bilemez; firma bağlamı (context) olmadan doğru `User` satırı bulunamaz.

**Decision:** `Company` modeline `slug` alanı eklenir (string, global olarak unique, not null; URL-uyumlu, örn. `ahmet-su-bayii`). Firma kaydı sırasında firma adından otomatik türetilir (`slugify`), çakışma varsa sonuna artan bir sayı eklenir (`ahmet-su-bayii-2`, `ahmet-su-bayii-3`, ...). Login isteği artık `company_slug + email + password` üçlüsünü alır: `company_slug` ile önce `Company` bulunur, sonra o firma kapsamında `email` aranır. `company_slug` gönderilmezse (Super Admin akışı, bkz. ADR-015), `company_id IS NULL` olan kullanıcılar arasında email ile arama yapılır.

**Consequences:** `slug`, en basit, subdomain gerektirmeyen çözümdür. **İleri iş notu:** İleride (Faz 30 civarı) subdomain bazlı erişime (`ahmet-su-bayii.platform.com`) geçilirse, `slug` alanı zaten hazır altyapı olarak kullanılabilir; bu fazda subdomain kurulmamıştır, sadece login isteğinde bir alan olarak kullanılmaktadır.

---

## ADR-018: Şifre Hashleme — argon2id

**Context:** Faz 1'de şifre hashleme algoritması "bcrypt/argon2" olarak esnek bırakılmıştı (AÇIK KARAR). Faz 7'de gerçek bir `hash_password`/`verify_password` implementasyonu gerekiyor.

**Decision:** `argon2id` kullanılacak (`argon2-cffi` kütüphanesi ile), bcrypt yerine. Gerekçe: argon2id, modern güvenlik önerilerinde (OWASP Password Storage Cheat Sheet dahil) bcrypt'e göre GPU/ASIC saldırılarına karşı daha dirençli kabul ediliyor ve hem zaman hem bellek maliyeti parametrelerini destekliyor.

**Consequences:** `core/security.py`'deki `hash_password`/`verify_password` fonksiyonları `argon2.PasswordHasher` kullanır. Bu karar, Faz 1'deki "bcrypt/argon2" belirsizliğini kapatır; `CLAUDE.md` ve `docs/coding-standards.md`'deki "bcrypt/argon2" ifadeleri bu ADR'a göre argon2id olarak okunmalıdır.

---

## ADR-019: JWT Token Tasarımı

**Context:** Faz 1'de "access/refresh token ömür süreleri ve refresh token rotasyon/iptal stratejisi Faz 7'de netleştirilecek" olarak AÇIK KARAR bırakılmıştı (bkz. ADR-009, `docs/security-and-compliance.md`).

**Decision:**
- Kütüphane: `PyJWT`. Gerekçe: aktif bakımlı, basit API, `python-jose`'ye göre daha az bağımlılık yüzeyi ve daha güncel güvenlik yaması geçmişi.
- İmzalama algoritması: `HS256`, secret `config.py` üzerinden (`.env`'deki `JWT_SECRET_KEY`).
- Access token: ömür **15 dakika**, payload: `sub` (user id), `company_id` (nullable), `role`, `type: "access"`, `iat`, `exp`.
- Refresh token: ömür **7 gün**, payload: `sub`, `type: "refresh"`, `iat`, `exp` (access token ile karışmasın diye `type` alanı zorunlu ve karşılıklı olarak doğrulanır — `decode_token(expected_type=...)`).
- Refresh akışı **rotating refresh token**: her `/auth/refresh` çağrısı hem yeni access hem yeni refresh token döner.

**Consequences / AÇIK KARAR:** Refresh token'lar **stateless** tutulur — veritabanında saklanmaz, sadece imza/süre doğrulanır. Bunun sonucu: bir refresh token'ı tekil olarak iptal etmenin (örn. şifre değişikliğinde eski oturumları düşürmek) bu fazda bir yolu yoktur. Bu, `docs/security-and-compliance.md`'de açık bir sınırlama olarak not düşülmüştür: token iptali/blacklist mekanizması ihtiyaç doğarsa (Faz 9 civarı) Redis tabanlı bir blacklist ile eklenecektir. Bu ADR, ADR-009'daki token ömrü/rotasyon AÇIK KARAR'ını kapatır.
