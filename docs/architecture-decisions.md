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

---

## ADR-020: Tenant-Scope ve Kimlik Doğrulama Sertleştirmesi (Kapsamlı Kod İncelemesi Bulguları)

**Context:** Faz 9 sonrasında, kullanıcının talebiyle `apps/backend/src` üzerinde beş uzman ajan (code-reviewer, silent-failure-hunter, type-design-analyzer, pr-test-analyzer, comment-analyzer) kullanılarak kapsamlı bir kod incelemesi yapıldı. İnceleme, hiçbirinin tek başına ayrı bir "faz" gerektirmeyen ama proje güvenliği açısından önemli birkaç mimari zayıflığı ortaya çıkardı: (1) bir `super_admin`'in `POST /employees` ile `company_id=NULL` + `firma_admini` olmayan rollü "hayalet" kullanıcı oluşturabilmesi, (2) prod ortamında varsayılan `JWT_SECRET_KEY`/`postgres_password` değerlerinin sessizce kullanılabilmesi, (3) `apply_tenant_scope`'un sadece "convention" ile (çağrılmazsa hiçbir uyarı olmadan) uygulanması, (4) `Company.is_active`'in hiçbir yerde kontrol edilmemesi.

**Decision:**
1. `employee_service.create_employee`, `current_user.company_id is None` ise (yani aktör bir super_admin) `400 BAD_REQUEST` ile reddeder — bu endpoint yapısal olarak bir firma bağlamı gerektirir.
2. `core/config.py::get_settings()`, `app_env == "production"` iken `jwt_secret_key`/`postgres_password` hâlâ varsayılan placeholder değerlerse boot sırasında `RuntimeError` fırlatır.
3. `core/base_model.py`'ye `TenantScopedBase(Base, TenantMixin)` eklendi; `apply_tenant_scope`'un `ModelT` TypeVar'ı artık `Base`'e değil bu sınıfa bağlı — `Company` gibi company_id'si olmayan bir modelle yanlış çağrı artık statik tip kontrolünde (mypy/pyright) yakalanabiliyor, sadece runtime `TypeError`'a bağımlı değil. `User` ve `Role` bu yeni taban sınıfı miras alacak şekilde güncellendi. Ayrıca `tests/test_tenant.py`'ye CI'da her çalışan bir reflection testi eklendi: `Company` hariç her mapped model `TenantMixin`'den türemek zorunda, aksi halde test kırmızı yanar.
4. `Company.is_active=False` olan bir firmanın kullanıcıları hem `auth_service.login` (yeni giriş) hem `core/dependencies.get_current_user` (devam eden oturum, mevcut access token'lar dahil) seviyesinde reddedilir.
5. Ayrıca ele alınan daha küçük bulgular: `employee_service`'e `IntegrityError` → `409 ConflictError` çevirisi (aynı email ile çalışan oluşturma artık anlamlı bir hata veriyor), `register_company`'nin rol sorgusuna `company_id IS NULL` filtresi (ileride firma-bazlı özel rol eklenirse `MultipleResultsFound` riskini önler) ve çıplak `RuntimeError` yerine `ConfigurationError` (yeni `AppException` alt sınıfı), bir `firma_admini`'nin başka bir `firma_admini`/`super_admin` kaydını değiştirememesi (admin'ler arası ele geçirmeyi önler), `verify_password`'ün argon2'nin `InvalidHashError`/`VerificationError`'ını da (ayrı loglanarak) yakalayıp güvenli tarafta (`False`) kalması, ve `core/roles.py::RoleName` (`StrEnum`) ile rol adı string literal'lerinin tek bir merkezi kaynağa taşınması.

**Consequences:** Bu değişiklikler geriye dönük uyumludur (mevcut testlerin hiçbiri kırılmadı, aksine biri — `PATCH /employees/{id}` ile rol değişikliğinin session içinde bayat kalan `role` ilişkisi yüzünden fiilen uygulanmaması — bu sertleştirme turunda yazılan yeni bir test tarafından yakalanıp ayrıca düzeltildi). `apply_tenant_scope`'un session-seviyesinde bir SQLAlchemy `do_orm_execute` event listener ile tam olarak zorlanması (yani fonksiyon hiç çağrılmasa bile filtre dayatılması) bu turda **yapılmamıştır** — mimari karmaşıklığı ve yanlışlıkla meşru sorguları (login öncesi `Company`/`Role` sorguları gibi) kırma riski, `TenantScopedBase` + CI reflection testinin getirdiği kazanca göre bu aşamada orantısız bulunmuştur; ileride ihtiyaç doğarsa AÇIK KARAR olarak değerlendirilebilir.

---

## ADR-021: Operator Rolüne `customer.read`/`customer.create` İzni (Düzeltme Notu)

**Context:** Faz 6 seed data'sında `operator` rolüne tam `customer.manage` izni verilmişti. Proje tanımında "Operatör: sadece sipariş yönetebilir" deniyor, ama sipariş alabilmesi için önce müşteriyi görebilmesi (arayan kişiyi bulmak) ve yeni müşteri oluşturabilmesi (ilk kez arayan biri) gerekiyor — düzenleme/pasifleştirme yetkisi ise gerekmiyor.

**Decision:** Faz 10'da `customer.read` ve `customer.create` iki ayrı izin anahtarı olarak tanımlandı. `operator`'ün `customer.manage` izni **kaldırıldı**, yerine `customer.read` + `customer.create` verildi (veri migration'ı `2f1a6ea3364c`). `firma_admini`, zaten sahip olduğu `customer.manage`'e ek olarak `customer.read` + `customer.create`'i de aldı (`require_permission` tam eşleşme yaptığı için "manage" alt izinleri kapsamıyor — bkz. Bölüm 4 gerekçesi, docs/multi-tenant-architecture.md).

**Consequences:** `POST /customers` → `customer.create`, `GET /customers`(`/search`, `/{id}`) → `customer.read`, `PATCH /customers/{id}`(`/deactivate`) → `customer.manage`. Bu üçlü izin deseni (`resource.read`/`resource.create`/`resource.manage`), Faz 11+'ta yazılacak diğer CRM/iş modülleri (ürün, stok, sipariş) için de referans şablon olarak kullanılabilir.

---

## ADR-022: `GET /customers/search` — Servis-to-Servis Kimlik Doğrulama AÇIK KARAR

**Context:** `GET /customers/search?phone=...`, ileride (Faz 23+) AI telefon sisteminin "LOOKUP_CUSTOMER" adımının doğrudan dayanacağı endpoint'tir. Bu fazda endpoint `require_permission("customer.read")` ile korunmuştur — yani bir insan kullanıcının JWT access token'ını gerektirir.

**Decision:** Faz 23+'ta AI sisteminin bu endpoint'i nasıl çağıracağı (servis-to-servis auth: paylaşılan bir API key, mTLS, dahili bir service-account JWT'si, ya da AI servisinin backend'in aynı süreç içi bir fonksiyonunu çağırması vb.) **henüz tasarlanmamıştır**. Bu bilinçli olarak bir **AÇIK KARAR** olarak işaretlenir ve Faz 22 (Bildirim Sistemi) veya Faz 23 (Asterisk Kurulumu) öncesine bırakılır.

**Consequences:** Bu fazda `GET /customers/search` sadece insan kullanıcılar (mevcut JWT akışıyla) tarafından çağrılabilir durumda kalır. Faz 22/23 öncesi bu ADR'ye dönülüp servis-to-servis kimlik doğrulama mekanizması netleştirilmeden AI entegrasyonuna başlanmayacaktır (bkz. `docs/phase-plan.md` Faz 22/23 notu).

---

## ADR-023: Müşteri Özet Alanları — Denormalize mi, Sorgu Zamanı mı?

**Context:** Proje tanımında CRM için "toplam sipariş sayısı", "son sipariş tarihi", "favori ürünler" gibi türetilmiş alanlar listelenmiş. Bu fazda `Order` modeli henüz yok (Faz 14'te gelecek), bu yüzden bu alanlar hesaplanamaz.

**Decision:** Bu alanlar `Customer` tablosunda **denormalize edilerek saklanmayacak**. Bunun yerine Faz 14+'ta (Order modeli kurulduktan sonra) sorgu zamanında (`JOIN`/aggregate ile) hesaplanacak ve ayrı bir `GET /customers/{id}/summary` endpoint'i olarak sunulacaktır.

**Consequences:** Bu fazda `Customer` şemasında bu alanlar için **hiç yer açılmamıştır** (ne şema seviyesinde ne Pydantic seviyesinde) — YAGNI prensibi, Faz 9'daki "firma bazlı özel rol" kararıyla aynı gerekçe. Gerekçe: denormalize edilmiş alanlar, her sipariş oluştuğunda/güncellendiğinde senkronize edilmesi gereken ek bir tutarlılık yüküdür (hata payı yüksek); sorgu zamanında hesaplama, veri tutarlılığını veritabanı seviyesinde garanti eder ve senkronizasyon karmaşıklığından kaçınır. `docs/phase-plan.md`'deki Faz 14 notuna bu `summary` endpoint'i referansı eklenmiştir.

**KAPANDI (Faz 19.5):** `GET /customers/{id}/summary` endpoint'i Faz 19.5'te eklendi — `customer_service.get_customer_summary`, `total_order_count`/`last_order_date`/`favorite_product_name`'i **sorgu zamanında** (`Order`/`OrderItem` üzerinde `func.count`/`func.max` ve en çok adet sipariş edilen ürün için `GROUP BY` + `ORDER BY sum(quantity) DESC LIMIT 1`) hesaplar; tenant-scoped, denormalize alan yok. Bu, bu ADR'nin AÇIK KARAR'ını kapatır. Doğrulama: `tests/test_customer_summary.py`. Frontend'de CRM müşteri detay ekranında (Faz 19.5) gösterilir.

---

## ADR-024: Abone Numarası Geçmişi — Ayrı Tablo (`SubscriberNumberHistory`)

**Context:** Faz 11'de proje tanımındaki "abone geçmişi" gereksinimi ele alındı. Bir abone numarası zaman içinde bir müşteriden alınıp başka bir müşteriye atanabilir (örn. eski abone taşınır, yeni sakin aynı numarayı devralır); bu geçişin ne zaman, kimden kime, kim tarafından yapıldığının kalıcı kaydı gerekiyor.

**Decision:** `Customer` üzerinde tek bir "önceki numara" alanı yerine, ayrı ve **değişmez (immutable)** bir `SubscriberNumberHistory` tablosu eklendi (`TenantScopedBase`'den türer, `updated_at` kullanılmaz). Her atama/devretme/kaldırma işlemi bu tabloya bir veya iki kayıt olarak yazılır; devretmede (`force_reassign=true`) **iki ayrı kayıt** yazılır (eski sahibin "elden çıktı" kaydı, yeni sahibin "devraldı" kaydı) — böylece her iki tarafın da kendi bakış açısından tam bir geçmişi olur.

`GET /customers/search`'e `subscriber_number` parametresi eklendi; `phone` ile birlikte gönderilirse **`subscriber_number` önceliklidir** (proje tanımındaki AI akışı önce abone numarasını soruyor, daha kesin bir eşleşme).

**Consequences:** `list_subscriber_history()` sorgusu dikkatli yazılmalıdır: sadece `previous_customer_id == X` ile filtrelemek, bir devrin İKİ kaydının da aynı `previous_customer_id`'yi taşıması nedeniyle yanlışlıkla karşı tarafın kaydını da döndürür — `customer_id IS NULL` şartı eklenerek bu düzeltildi (review sırasında yazılan testle bulunan gerçek bir bug, bkz. `docs/subscriber-system.md`). `(company_id, subscriber_number)` unique constraint'i `NULL` değerleri kapsamaz (PostgreSQL'in standart davranışı) — birden fazla müşteri abone numarasız kalabilir.

---

## ADR-025: Para Alanları İçin Numeric/Decimal Kullanımı

**Context:** Faz 12'de `Product` modeline `sales_price`/`purchase_price` (satış/alış fiyatı) eklendi. Bu tür parasal alanlar için Python/SQLAlchemy'de en kolay seçenek `Float`/`float` gibi görünse de, IEEE-754 kayan noktalı sayı temsili ondalık kesirleri (özellikle 0.1, 0.2, 0.3 gibi değerleri) tam olarak temsil edemez. Örnek: Python'da `0.1 + 0.2 == 0.30000000000000004` — `0.3`'e değil. Bir ticaret/faturalama sisteminde, binlerce sipariş kalemi toplanırken bu tür mikro-hatalar birikip fiili banka/kasa mutabakatıyla uyuşmayan tutarlara yol açabilir; bu kabul edilemez bir risktir.

**Decision:** Tüm parasal alanlar (`sales_price`, `purchase_price` ve ileride eklenecek her fiyat/tutar alanı — sipariş toplamı, ödeme tutarı, komisyon vb.) veritabanı seviyesinde `Numeric(10, 2)` (SQLAlchemy `Numeric`, PostgreSQL `numeric(10,2)`), Python tarafında `Decimal` (`decimal.Decimal`) olarak temsil edilir. `Float`/`float` parasal hiçbir alanda kullanılmaz. Pydantic şemalarında da alan tipi `Decimal` olarak tanımlanır (`ge=0` kısıtıyla birlikte); JSON serileştirmede tutarlı bir string temsil (örn. `"45.50"`) elde edilir, kayan nokta yuvarlama belirsizliği API sözleşmesine hiç sızmaz.

`Numeric(10, 2)`: toplam 10 basamak, 2'si ondalık — yani en fazla `99999999.99` (yaklaşık 100 milyon TL) değerine kadar hatasız temsil eder; bu fazın ürün fiyatları için fazlasıyla yeterlidir. Ayrıca `sales_price >= 0` bir `CheckConstraint` ile veritabanı seviyesinde de zorlanır (bkz. `models/product.py`) — sadece Pydantic seviyesinde değil, ORM'i atlayan ham bir SQL de negatif fiyat yazamaz.

**Consequences:** Bu karar geriye dönük olarak `Product` ile sınırlı değildir — Faz 14'te (Sipariş Yönetimi) eklenecek sipariş kalemi/toplam alanları ve sonraki fazlardaki her parasal alan bu ADR'ye uymak zorundadır; yeni bir parasal alan `Float` olarak yazılırsa bu bir kod incelemesi bulgusu (review finding) sayılır. `docs/coding-standards.md`'ye bu kural bir madde olarak eklenmiştir.

---

## ADR-026: Operator Rolüne `product.read` İzni (Düzeltme Notu)

**Context:** Faz 6 seed data'sında `operator` rolüne `product.view` izni verilmişti. Faz 10'da (bkz. ADR-021) `resource.read`/`resource.create`/`resource.manage` adlandırma kuralı netleşti ve bu, `customer.view` → `customer.read` şeklinde düzeltildi; ancak Faz 6'daki `product.view` o sırada henüz kullanılan bir endpoint'e bağlı olmadığından gözden kaçmış ve düzeltilmemişti. Faz 12'de `GET /products` gerçek bir endpoint haline gelince bu tutarsızlık ortaya çıktı.

**Decision:** Veri migration'ı (`ac2e0d37d232`) ile: `operator` rolünden `product.view` **kaldırıldı**, yerine `product.read` eklendi. `firma_admini`, zaten sahip olduğu `product.manage`'e ek olarak `product.read`'i de aldı (`require_permission` tam string eşleşmesi yaptığı için "manage" izni "read" isteğini otomatik kapsamıyor — bkz. ADR-021'deki aynı gerekçe).

**Consequences:** `POST /products`, `PATCH /products/{id}`, `PATCH /products/{id}/deactivate`, tüm `/categories` endpoint'leri → `product.manage` (sadece `firma_admini`). `GET /products`, `GET /products/{id}`, `GET /products/low-stock` → `product.read` (`operator` + `firma_admini`). Bu, ADR-021'deki üçlü izin desenini (read/create/manage) genişletmeden, ürün alanında sadece `read`/`manage` ikilisiyle uygular — operatörün ürün *oluşturma* ihtiyacı proje tanımında belirtilmediği için `product.create` ayrı bir izin olarak eklenmemiştir.

---

## ADR-027: Stok Hareketi Referans Tasarımı — `reference_type`/`reference_id` (Generic Çift)

**Context:** Faz 13'te `StockMovement` modeli, bir stok hareketinin "neden" oluştuğunu (manuel giriş, sipariş karşılama, sayım düzeltmesi vb.) kaydetmek zorunda. En doğal çözüm gibi görünen yaklaşım, `Order` tablosuna doğrudan bir `order_id` foreign key'i eklemek olurdu — ama `Order` modeli bu fazda henüz yok (Faz 14'te gelecek). Bu, bir **ileri referans (forward reference)** sorunu yaratır: henüz var olmayan bir tabloya işaret eden bir sütun yazılamaz, ve Faz 13'ün Faz 14'ü beklemesi (veya Faz 14'ün gelişinde `StockMovement`'a geriye dönük bir migration ile FK eklenmesi) kabul edilebilir bir bağımlılık değil — bu projedeki fazlar birbirinden mümkün olduğunca bağımsız, kendi başına tamamlanabilir olmalı (bkz. `CLAUDE.md` 4.3 "Her faz kendi kapsamı dışına taşmaz").

**Decision:** `StockMovement`'a generic bir referans çifti eklendi: `reference_type` (String, nullable — örn. `"manual"`, `"order_fulfillment"`, `"initial_stock"`) ve `reference_id` (UUID, nullable). Bu alanlar arasında **gerçek bir veritabanı foreign key constraint'i yoktur** — sadece uygulama katmanında anlamlı bir sözleşmedir. Faz 14'te sipariş karşılama akışı `reference_type="order_fulfillment"`, `reference_id=<order.id>` ile kayıt yazacak.

**Consequences:** Veritabanı seviyesinde referans bütünlüğü (örn. bir `Order` silinirse `StockMovement.reference_id`'nin de tutarlı kalması) bu tasarımla **garanti edilmez** — bu bilinçli bir esneklik/basitlik tercihidir, `StockMovement` kayıtları zaten hiçbir zaman silinmez (immutable audit trail) ve `Order` da hard-delete edilmeyecek (proje geneli "hard delete yok" prensibi, bkz. Faz 9). `POST /products/{id}/stock-movements` dışa açık API'sinden bu alanlar **hiç kabul edilmez** (`StockMovementCreateRequest`'te tanımlı değil) — sadece `record_stock_movement()`'in doğrudan Python fonksiyon çağrısı olarak (HTTP katmanını atlayarak) kullanacağı iç parametrelerdir; aksi halde dışarıdan sahte bir `reference_id` ile denetim izi kirletilebilirdi.

---

## ADR-028: Negatif Stok / Backorder Desteği Yasağı

**Context:** Faz 13'te `record_stock_movement()` bir "çıkış" (`out`) hareketi işlerken, mevcut `stock_quantity`'den daha fazla bir miktar talep edilirse ne olacağına karar vermek gerekiyordu: işlemi reddetmek mi, yoksa stoğu negatife düşürüp bunu bir "eksi bakiye"/backorder olarak mı kabul etmek?

**Decision:** Stok asla eksiye düşürülemez. `previous_quantity - quantity < 0` olacaksa işlem `409 Conflict` ile reddedilir, `stock_quantity` **değişmeden kalır** (transaction rollback — hiçbir `StockMovement` kaydı yazılmaz). "Eksi stoka izin ver" gibi bir esneklik/flag bu fazda **eklenmemiştir**.

**Consequences:** Proje tanımında backorder/ön sipariş kavramı hiçbir yerde geçmiyor; bir su/tüp bayii fiziksel olarak elinde olmayan bir ürünü teslim edemez — negatif bir "stok" sayısı gerçek dünyada hiçbir durumu temsil etmez, sadece veri tutarsızlığıdır. Faz 14'te sipariş oluşturma akışı bu kısıtla karşılaştığında (yetersiz stok, 409), siparişi oluşturmadan önce kullanıcıyı net bir şekilde uyaracak — ham `409`'u olduğu gibi göstermek yerine anlamlı bir hata mesajına çevirecektir (bkz. `docs/phase-plan.md` Faz 14 notu, `docs/stock-management.md`).

---

## ADR-029: Sipariş Anlık Görüntüsü — Adres ve Fiyat (Snapshot, Referans Değil)

**Context:** Faz 12'de fiyat için "snapshot mı, canlı referans mı?" sorusu bilinçli olarak Faz 14'e (Sipariş Core) bırakılmış bir AÇIK KARAR'dı. Faz 14'te bir sipariş kalemi hem bir ürüne (fiyat) hem müşterinin adresine dayanır. İkisinde de aynı temel soru var: sipariş oluşturulduktan sonra kaynak veri (ürünün `sales_price`'ı, müşterinin `address`'i) değişirse, geçmiş siparişin gördüğü değer değişmeli mi?

**Decision:** İkisi de **snapshot** (anlık görüntü) olarak siparişe **kopyalanır**, canlı referans tutulmaz:
- `OrderItem.unit_price_snapshot` (`Numeric(10,2)`): sipariş anındaki `Product.sales_price`'ın kopyası. Ürünün fiyatı sonradan değişse bile bu değer sabit kalır. Bu, Faz 12'deki AÇIK KARAR'ı **kapatır**.
- `Order.delivery_address` (String): sipariş anındaki `Customer.address`'in kopyası (kullanıcı isterse sipariş oluştururken farklı bir adres de override edebilir). Müşteri sonradan `PATCH /customers/{id}` ile adresini değiştirse bile bu siparişin teslimat adresi değişmez.

**Consequences:** Geçmiş kayıtların bütünlüğü korunur: "sipariş o gün ne olarak oluşturulduysa öyle kalır." Eğer canlı referans seçilseydi, bir ürünün fiyatı güncellenince geçmiş faturaların tutarı da (yanlışlıkla) değişir, teslim edilmiş bir siparişin adresi müşteri taşınınca geriye dönük bozulurdu — bu, muhasebe (Faz 17 finans/ciro) ve teslimat kayıtları için kabul edilemez. **Bu, Faz 17'yi doğrudan bağlar:** ciro/gün sonu hesaplamaları `OrderItem.unit_price_snapshot * quantity` üzerinden yapılacak, `Product.sales_price`'ın güncel değeri ASLA kullanılmayacak (bkz. `docs/order-management.md` Faz 17 notu). `OrderItem.line_total` ayrı bir sütun olarak **saklanmaz** — `quantity * unit_price_snapshot` her zaman hesaplanır (tek doğruluk kaynağı ilkesi; iki kaynağı senkron tutma yükü/tutarsızlık riski yaratmamak için).

---

## ADR-030: Frontend Token Saklama — BFF / httpOnly Cookie Deseni

**Context:** Faz 15, projenin ilk frontend fazı. Yönetim paneli backend'e (FastAPI) kimlik doğrulamalı istekler atacak; bunun için JWT access/refresh token'larını bir yerde tutması gerekiyor. En yaygın (ve en kolay) yaklaşım token'ı tarayıcının `localStorage`/`sessionStorage`'ında tutmaktır — ama bu, herhangi bir XSS (cross-site scripting) açığında token'ın kötü niyetli bir script tarafından okunup çalınmasına açıktır (`localStorage` JavaScript'e tamamen görünürdür).

**Decision:** JWT'ler tarayıcı JavaScript'ine **asla** doğrudan verilmez. Bunun yerine bir **BFF (Backend-for-Frontend)** katmanı kurulur:
- Next.js route handler'ları (`src/app/api/auth/login|logout/route.ts`) backend'in `/auth/*` uçlarına sunucu-sunucu istek atar; dönen access/refresh token'ları `httpOnly`, `SameSite=Lax` (prod'da `Secure`) cookie olarak yazar (`sb_access` 15dk, `sb_refresh` 7 gün). Token'lar HTTP yanıt gövdesinde tarayıcıya **dönmez**.
- Panelin tüm veri çağrıları backend'e doğrudan gitmez; Next.js'in generic proxy route handler'ına (`src/app/api/backend/[...path]/route.ts`) gider. Bu handler cookie'den token'ı okur, backend'e `Authorization: Bearer` header'ıyla iletir (yine sunucu-sunucu). Tarayıcı backend'in adresini veya token'ı hiç görmez.
- Access token süresi dolduğunda (401), proxy otomatik olarak refresh cookie ile `/auth/refresh`'i çağırır, yeni token'ları cookie'ye yazar ve isteği bir kez yeniden dener (`src/lib/backend.ts`). Cookie mutasyonu yalnızca route handler'da mümkün olduğu için tüm bu mantık orada toplanır.
- `httpOnly` bayrağı, XSS olsa bile script'in `document.cookie` üzerinden token'a erişememesini sağlar — sektör standardı savunma katmanı.

**Consequences:** Bu, Faz 15'ten sonraki **tüm** frontend fazlarının (Dashboard, CRM ekranları, vb.) uyacağı zorunlu desendir — yeni bir auth/API çağrı mekanizması icat edilmez, bu proxy tekrar kullanılır. `middleware.ts`'deki cookie-varlık kontrolü SADECE UX içindir (oturumsuz kullanıcıyı `/login`'e yollar), gerçek yetkilendirme değildir — o her zaman backend'de (`require_permission`, Faz 8). Bu davranış Faz 15'te tarayısız olarak (HTTP istemcisiyle) **canlı doğrulandı**: `/api/auth/login` yanıt gövdesinde JWT yok, `Set-Cookie` başlıkları `HttpOnly` taşıyor, cookie ile proxy çağrısı 200 dönüyor, cookie'siz çağrı 401 dönüyor (bkz. `docs/frontend-architecture.md`).

---

## ADR-031: Paylaşılan TypeScript Tipleri — Elle Tanım (OpenAPI Codegen Değil)

**Context:** Faz 15'te frontend, backend'in Pydantic şemalarına (`Order`, `Customer`, `User` vb.) karşılık gelen TypeScript tiplerine ihtiyaç duydu. İki seçenek vardı: (a) tipleri `packages/shared-types`'ta elle yazmak, (b) backend'in OpenAPI şemasından otomatik üretmek (örn. `openapi-typescript`).

**Decision:** Bu fazda tipler **elle** tutulur (`packages/shared-types/index.ts`). Gerekçe: proje ve API yüzeyi henüz küçük; otomatik codegen bir build adımı, bir araç bağımlılığı ve backend↔frontend arası bir senkronizasyon akışı ekler — bu aşamada getirisinden fazla karmaşıklık. Elle tutulan az sayıda tip, tek bir dosyada, gözden geçirilebilir biçimde durur.

**Consequences:** Backend bir şemayı değiştirdiğinde `packages/shared-types` elle güncellenmelidir — bu, küçük ölçekte kabul edilebilir bir disiplin. API büyüdükçe (örn. Faz 16+ ile Dashboard/CRM/finans şemaları eklendikçe) bu elle senkronizasyon yükü artarsa, OpenAPI'den otomatik tip üretimine geçmek **AÇIK KARAR** olarak işaretlenmiştir — o noktada bu ADR "Superseded by" ile güncellenecektir. JSON serileştirme kuralları tiplerde belgelendi: UUID/datetime → `string`, `Decimal` → `string` (kayan nokta hatası API'ye sızmasın, bkz. ADR-025).

---

## ADR-032: Dashboard Yenileme Stratejisi — Basit Polling (Gerçek Zamanlı Değil)

**Context:** Faz 16'da Dashboard, sürekli değişebilecek operasyonel verileri (bugünkü sipariş/ciro, aktif teslimatlar) gösteriyor. Verinin ne kadar "canlı" olması gerektiği bir karar noktasıydı: gerçek zamanlı push (WebSocket/SSE) mi, yoksa periyodik çekme (polling) mi?

**Decision:** Bu fazda gerçek zamanlı güncelleme **kurulmadı**. `/dashboard` sayfası yüklenince veriyi bir kez çeker, bir "Yenile" butonu sunar ve **60 saniyede bir** basit `setInterval` polling ile arka planda tazeler. Gerekçe: bir su/tüp bayii dashboard'unda saniye-hassasiyetinde canlılık gereksinimi yok; polling basit, sunucuda ek altyapı (WebSocket bağlantı yönetimi, ölçekleme) gerektirmez.

**Consequences:** WebSocket/SSE altyapısı, bağlantı durumu yönetimi ve bununla gelen karmaşıklık bu fazda eklenmedi. Gerçek zamanlı canlı güncelleme ihtiyacı doğarsa (örn. AI telefon sistemi devreye girip siparişler otomatik oluşmaya başladığında, Faz 23+), bu AÇIK KARAR yeniden değerlendirilecektir — o noktada polling'den push'a geçiş, mevcut BFF proxy'nin yanına bir gerçek zamanlı kanal eklenerek yapılabilir.

---

## ADR-033: Dashboard Ciro Rakamının İzin Kısıtı — AÇIK KARAR

**Context:** Faz 16'da `GET /dashboard/summary` `todays_revenue` (günlük ciro) alanını da döndürüyor ve tüm endpoint `order.read` iznine bağlı — yani `operator` da ciroyu görebiliyor. Proje tanımında finans raporlarının ayrıca `finance.view` ile kısıtlanacağı öngörülmüştü (Faz 17). Soru: Dashboard'daki bu özet ciro rakamı da ayrı bir izinle mi kısıtlanmalı?

**Decision:** Bu fazda ciro rakamı **ayrı bir izinle kısıtlanmadı** — dashboard'un geneliyle birlikte `order.read` altında kaldı. Gerekçe: buradaki ciro, ayrıntılı bir finans raporu değil, operasyonel bir özet göstergesidir (günün genel gidişatı). Operatörün günü takip ederken bu özeti görmesi makul kabul edildi.

**Consequences / AÇIK KARAR:** "Dashboard'daki ciro rakamının ayrı bir izinle (örn. `finance.view`) kısıtlanması gerekip gerekmediği" bilinçli olarak **AÇIK KARAR** bırakıldı — gerçek kullanım geri bildirimiyle netleşecek. Eğer bir firma "operatörlerim ciroyu görmesin" derse, çözüm nettir: `dashboard_service` ciro alanını çağıranın izinlerine göre koşullu döndürür (örn. `finance.view` yoksa `null`), veya dashboard iki uca bölünür. Faz 17 (Finans) gelmeden bu tek taraflı kapatılmadı.

---

## ADR-034: Sipariş Geliri Çifte Kayıt Önleme — Kısmi Unique Index

**Context:** Faz 17'de bir sipariş `DELIVERED` olunca otomatik bir `order_revenue` gelir kaydı üretiliyor (`finance_service.record_order_revenue`). Aynı siparişin bu kaydı yanlışlıkla iki kez üretilirse ciro şişer — bu bir finansal veri bütünlüğü riskidir. Durum makinesi (Faz 14) `DELIVERED`'ı zaten terminal ve tek yönlü yaptığı için normal akışta bir sipariş iki kez teslim edilemez; ama uygulama katmanındaki bu garanti tek savunma hattı olarak bırakılmamalı.

**Decision:** `FinanceEntry` üzerinde `(company_id, reference_type, reference_id)` sütunlarında **kısmi unique index** (`WHERE reference_type IS NOT NULL`) tanımlandı. Böylece aynı `(firma, "order", sipariş_id)` üçlüsüyle ikinci bir kayıt veritabanı seviyesinde reddedilir (`IntegrityError`). Index'in **kısmi** olması kritik: `reference_type IS NULL` olan manuel kayıtlar (elle girilen gelir/gider) bu kısıta tabi değildir — aynı kategoriden istenildiği kadar manuel kayıt girilebilir.

**Consequences:** Bu, uygulama katmanı (durum makinesi) ile veritabanı katmanı (unique index) arasında **katmanlı savunma (defense in depth)** sağlar — biri atlansa/bozulsa bile diğeri çifte ciroyu engeller. `record_order_revenue` kendi transaction'ını açmadığı için, olası bir ihlal çağıranın (`update_order_status`) commit'inde `IntegrityError` olarak yüzeye çıkar ve tüm transaction (durum değişikliği dahil) geri alınır — yani "yarım" bir durum oluşmaz. Doğrulama: `tests/test_finance_no_double_entry.py` hem index'in çifte referanslı kaydı reddettiğini hem manuel (referanssız) kayıtların engellenmediğini kanıtlar.

---

## ADR-035: Gün Sonu Raporu — Upsert (Versiyonlama Yok)

**Context:** Faz 18'de `DailyReport` "tek tuşla gün sonu" kaydını saklar. Aynı gün birden çok kez kapatılabilir (örn. gün içinde erken bir kapatma, sonra geç giren bir gider için tekrar kapatma). Soru: her kapatma yeni bir sürüm mü (tarihsel versiyonlama: "saat 15'te böyleydi, saat 18'de böyleydi") yoksa mevcut kaydın üzerine mi yazılmalı?

**Decision:** **Upsert** — `(company_id, report_date)` unique constraint'i ile bir güne **tek** rapor tutulur; aynı gün için ikinci `POST /reports/daily` mevcut kaydı **üzerine yazar**. Tarihsel sürüm versiyonlaması bu fazda **yapılmadı**. Gerekçe: MVP aşamasında raporun yeniden üretilmesi tipik olarak bir düzeltme ihtiyacıdır (geç giren gider, yanlış girilmiş kayıt sonrası storno); kullanıcı "günün son/doğru halini" ister, ara sürümlerin denetim geçmişini değil. Tam versiyonlama (her kapatmanın ayrı satırı + "hangisi geçerli" mantığı) ek karmaşıklıktır ve şu an bir talep yoktur.

**Consequences:** Bir günün yalnızca en son kapatılmış hali saklanır; "saat kaçta hangi rakamlardı" izlenemez. İhtiyaç doğarsa (örn. denetim/uyumluluk gereği ara kapatmaların da saklanması), bu **AÇIK KARAR** olarak yeniden ele alınır: `(company_id, report_date)` unique'i kaldırılıp bir `version`/`superseded_at` alanı eklenerek append-only bir modele geçilebilir — o noktada bu ADR "Superseded by" ile güncellenir. `remaining_stock_snapshot` yine de her kapatmada o **anki** stoğu dondurduğu için, yeniden kapatma snapshot'ı da güncel ana taşır (bu bilinçlidir — "en son ne zaman kapattıysan o anki depo").

---

## ADR-036: Teslimatçı Mobil Ekranı — Ayrı Uygulama Değil, Aynı Panelde Rol-Bazlı Route

**Context:** Faz 20'de teslimatçının kendi telefonundan kullanacağı sade bir ekran gerekiyordu. Seçenekler: (a) ayrı bir mobil uygulama (native, ya da bağımsız bir PWA paketi), (b) mevcut Next.js `apps/web-panel` içinde `teslimatci` rolü için farklı bir route/layout.

**Decision:** **(b)** — ayrı bir uygulama/paket yapılmadı. Aynı `apps/web-panel` içinde bir `(driver)` route grubu ve sade (sidebar'sız, mobil-öncelikli) bir layout eklendi; `/my-deliveries` sayfası bunun altında. Teslimatçı da diğer roller gibi mevcut `/login`'den girer. Rol-bazlı yönlendirme: login (BFF) backend'den rolü alır, `sb_role` (httpOnly, düz metin rol adı — JWT **değil**) cookie'sine yazar ve yanıtta döner; istemci `teslimatci` ise `/my-deliveries`'e yönlendirir; `middleware.ts` sonraki navigasyonlarda `sb_role`'e göre teslimatçıyı mobil ekranda, admin'i panelde tutar.

**Gerekçe:** Faz 15'te kurulan auth/BFF altyapısını (httpOnly cookie proxy, `[...path]` proxy) tekrar kurmamak; tek deployment/bakım yüzeyi; kod paylaşımı (tasarım sistemi, tipler). Ayrı bir app, aynı güvenlik/altyapıyı ikinci kez inşa etmeyi ve iki ayrı dağıtımı gerektirirdi — bu aşamada orantısız.

**Consequences:** `sb_role` cookie'si ve middleware yönlendirmeleri **yalnızca UX**tir; güvenlik kararı bunlara dayanmaz (gerçek yetki backend'de — Faz 8/19). `sb_role`'ü elle değiştiren biri yalnız kendi arayüz yönlendirmesini bozar. Teslimatçının `customer.read`/`product.read` izni olmadığından, `GET /orders/my-deliveries` yanıtı backend'de delivery-scoped olarak zenginleştirildi (müşteri adı/telefon, ürün adları) — teslimatçıya geniş okuma yetkisi vermeden. İleride gerçek bir native/PWA ihtiyacı doğarsa, mevcut BFF API'leri (`/api/backend/*`) olduğu gibi kullanılabilir; bu karar o kapıyı kapatmaz.

---

## ADR-037: Öncelik Sıralaması — Enum Sırasına Değil Açık CASE'e Dayanır

**Context:** Faz 21'de "acil siparişler listede/teslimat ekranında en üstte görünmeli" bir sıralama garantisine dönüştü (önceden yalnızca görsel rozetti). `Order.priority` bir `String` kolonda `"normal"`/`"urgent"` değerlerini tutar. Naif çözüm `ORDER BY priority DESC` olurdu; ancak bu, veritabanının değerleri **alfabetik** sıralamasına güvenir (`"normal"` < `"urgent"` olduğundan `DESC` tesadüfen `urgent`'ı öne alır) — bu kırılgan bir tesadüftür: değerler yeniden adlandırılırsa (örn. `"acil"`, `"yuksek"`) ya da üçüncü bir seviye eklenirse sıralama sessizce bozulur.

**Decision:** Sıralama, alfabetik/enum sırasına **güvenmeyen** açık bir ifadeye dayanır: `CASE WHEN priority = 'urgent' THEN 0 ELSE 1 END` (SQLAlchemy `case()`), ardından `created_at ASC` (aynı öncelik içinde FIFO). `order_service.list_orders` ve `list_my_deliveries` bu ortak `_PRIORITY_SORT_KEY` ifadesini kullanır.

**Consequences:** Öncelik değerleri yeniden adlandırılsa veya araya yeni bir seviye girse bile, sıralama niyeti kodda açıkça görünür ve tek yerde (`_PRIORITY_SORT_KEY`) güncellenir. `created_at` yönü DESC'ten **ASC**'ye çevrildi (acil olmayanlarda da en eski sipariş önce — teslimat için mantıklı FIFO); bu değişiklik mevcut testlerde regresyon üretmedi (264/264). Ayrıntı: `docs/urgent-order-system.md`.

---

## ADR-038: WebSocket Kimlik Doğrulama — Kısa Ömürlü, Tek Kullanımlık Ticket Deseni

**Context:** Faz 22'de panele gerçek zamanlı bildirim için WebSocket eklendi. Faz 15'te (ADR-030) JWT'yi tarayıcı JS'ine **hiç vermeme** kararı almıştık — token yalnız `httpOnly` cookie'de tutulur, tüm veri çağrıları BFF proxy'sinden geçer. Ancak native `WebSocket` API `httpOnly` cookie'leri güvenilir biçimde taşımaz ve özel header (Authorization) ekleyemez. WS'i doğrudan JWT ile bağlamak, token'ı JS'e sızdırmayı gerektirir ve ADR-030'u bozardı; BFF ise WS'i kolayca proxy'leyemez (WS handshake'i Next.js route handler'larından tünellemek pratik değil).

**Decision:** Kısa ömürlü, tek kullanımlık **ticket** deseni. (1) Frontend, WS açmadan önce BFF üzerinden (mevcut `httpOnly` cookie ile doğrulanmış) `POST /ws-ticket` çağırır. (2) Backend, kullanıcı+firma+rol'e bağlı, **60 sn** TTL'li, **tek kullanımlık** opak bir bilet üretir ve Redis'e yazar. (3) Frontend bileti query param olarak WS URL'ine ekler. (4) WS handler bileti **GETDEL** ile atomik doğrular ve **tüketir** (ikinci kullanım başarısız); geçersiz/tüketilmiş/süresi dolmuş bilet `4401` ile reddedilir. Gerçek JWT asla tarayıcıya gitmez.

**Consequences:** ADR-030'un (BFF/httpOnly) prensibi WebSocket dünyasına taşınmış olur. Bilet kısa ömürlü ve tek kullanımlık olduğundan, query string'de görünse/loglansa/çalınsa bile değeri neredeyse sıfırdır (60 sn içinde ve yalnız bir kez kullanılabilir). Redis bu fazda ilk kez gerçek bir amaçla (health-check dışında) kullanılır; bilet deposu ve pub/sub aynı Redis'tir. Tarayıcının WS kök adresi `NEXT_PUBLIC_WS_URL` (public env) ile verilir çünkü `BACKEND_URL` sunucu-özeldir. `core/redis.py` istemcisine `socket_connect_timeout` eklendi (Redis outage'ında istekler 49 sn takılmasın); `socket_timeout` bilerek verilmedi — uzun-ömürlü pub/sub aboneliğini koparırdı. Ayrıntı: `docs/notification-system.md`.

---

## ADR-039: Asterisk Ayrı Bir Container/Servis

**Context:** Faz 23'te telefon altyapısı (Asterisk PBX) eklendi. Asterisk'i backend süreciyle aynı container'da mı yoksa ayrı bir servis olarak mı çalıştıracağımıza karar vermek gerekti.

**Decision:** Asterisk **ayrı bir Docker servisi** (`docker/asterisk/`, docker-compose'da `asterisk`), backend ile aynı ağda ama bağımsız bir konteyner. Backend ona yalnız **ARI** (HTTP 8088 + olay WebSocket) üzerinden bağlanır.

**Consequences:** Telefon katmanı backend'den **bağımsız yeniden başlatılabilir/ölçeklenebilir** — bir backend deploy'u aktif çağrıları düşürmez, Asterisk'in yeniden başlatılması backend API'sini etkilemez. Farklı kaynak profilleri (Asterisk: gerçek-zamanlı medya/RTP; backend: I/O-bound API) ayrı ayrı ölçeklenebilir. Bedeli: iki servis arası ağ sınırı (ARI kimlik doğrulaması, WS bağlantı yönetimi) — ki bu zaten ARI'nin tasarlandığı kullanım biçimidir. SIP/RTP portları (5060/udp, 10000-10200/udp) yalnız Asterisk konteynerinde yayınlanır.

---

## ADR-040: SIP Trunk Sağlayıcısı — AÇIK KARAR (Faz 24 öncesi netleştirilmeli)

**Context:** Gerçek PSTN/GSM çağrılarını almak için bir SIP trunk sağlayıcısı gerekir. Faz 23 başlangıcında gerçek bir sağlayıcı hesabı/kimlik bilgisi yoktu; Faz 0.5 spike'ı resmi olarak tamamlanmamıştı. Faz 1 ADR taslağı "Vodafone SIP trunk" niyetini yazmıştı ama bu bir hesap/sözleşme kararına bağlanmamıştı.

**Decision (AÇIK KARAR):** Bu faz trunk kararıyla **bloklanmadı**. Asterisk, iki dahili PJSIP test endpoint'i (`9001`/`9002`, softphone ile) ile çalışır hale getirildi; gerçek trunk yapılandırması `pjsip_trunk.conf.template`'te **taslak** olarak hazır ve yalnız `SIP_TRUNK_ENABLED=true` iken devreye girer (secret'lar `.env`'den). **Trunk sağlayıcısı seçimi bekliyor** — aday: **Netgsm**, **Twilio Elastic SIP Trunking** veya **yerel bir GSM gateway**. **Faz 24 (Çağrı Yönetimi) öncesi netleştirilmelidir**; üretime taşımadan önce gerçek hesap + numara + faturalandırma modeli kararlaştırılmalıdır. Sessiz varsayım yapılmadı.

**Consequences:** Geliştirme/test tamamen dahili endpoint'lerle ilerleyebilir. Trunk devreye alındığında config şeması **additive**tir (yeni endpoint/aor/auth/registration/identify blokları eklenir), mevcut dahili yapı değişmez — geri dönüşü zor bir karar bu fazda alınmadı. Trunk seçimi netleşince bu ADR "Superseded by" ile kapatılıp gerçek sağlayıcı ADR'ı eklenecek.

---

## ADR-041: SIP/TLS + SRTP — AÇIK KARAR (bu fazda UDP)

**Context:** SIP sinyalleşmesi ve RTP medyası şifrelenmemiş (UDP/plain RTP) taşınabilir veya SIP/TLS + SRTP ile şifrelenebilir. Faz 23 iskeletinde dahili test endpoint'leri kullanılıyor.

**Decision (AÇIK KARAR):** Bu fazda transport **UDP 5060** (şifrelemesiz), dahili/test kapsamı için yeterli. **Üretimde SIP/TLS + SRTP** değerlendirilecek — özellikle trunk (ADR-040) gerçek PSTN'e bağlandığında ve çağrılar internet üzerinden taşındığında. Sertifika yönetimi ve sağlayıcının TLS desteği o noktada netleşecek.

**Consequences:** Dev/test basit kalır. Üretim öncesi (Faz 29 Production Hazırlığı veya trunk devreye alımı, hangisi önce) TLS/SRTP kararı verilmeli; `pjsip.conf` transport bloğu additive olarak `transport-tls` ile genişletilebilir.

## ADR-042: Sipariş Durum Akışı — Esnek/Opsiyonel Hazırlık ("confirmed" kaldırıldı)

**Tarih:** 2026-08-10 · **Kaynak:** Kullanıcı talebi (bu değişiklik checkpoint kapsamı dışında, ayrı bir istek).

**Context:** Faz 14'teki durum makinesi zorunlu, tek-adımlı bir zincir dayatıyordu: `new → confirmed → preparing → out_for_delivery → delivered`. Operatörün her siparişi önce "onayla", sonra "hazırlanıyor" yapması gerçek işletme akışı için gereksiz sürtünme yaratıyordu; çoğu sipariş doğrudan yola çıkıyor, hazırlık yalnız istisnai durumlarda anlamlı.

**Decision:** `confirmed` (Onaylandı) durumu **tamamen kaldırıldı**. Yeni akış esnek: **`new → {preparing (ops.) | out_for_delivery} → delivered`**, her aşamada `cancelled`. Yani yeni bir sipariş doğrudan "Yolda"ya geçebilir; `preparing` (UI etiketi **"Hazırlanacak"**) yalnız gerektiğinde seçilir. `preparing`/`out_for_delivery`/`delivered`/`cancelled` semantiği korunur. `EDITABLE_STATUSES` artık yalnız `{new}` (confirmed gittiği için). `NEW → delivered` gibi teslimat adımını atlayan geçiş hâlâ 409.

**Uygulama:** `core/order_state_machine.py` (ALLOWED_TRANSITIONS, EDITABLE_STATUSES, _STATUS_ORDER), `models/order.py::OrderStatus` (enum'dan CONFIRMED silindi), `dashboard_service` (_PENDING_STATUSES), frontend `shared-types`/`format.ts`/orders. Mevcut `confirmed` siparişler migration `a1b2c3d4e5f7` ile `new`e taşındı (`orders.status` String kolon, DB enum tipi yok → yalnız veri göçü). Frontend durum makinesini tekrar tanımlamaz; `allowed_next_statuses` backend'den gelir (DRY).

**Consequences:** Daha az adım, daha hızlı operasyon. Kırılma yüzeyi: durum makinesi testleri + `confirmed`'i waypoint kullanan entegrasyon testleri güncellendi (backend suite + Playwright e2e yeşil). Geri alım: downgrade veri göçünü geri getirmez (hangi `new`'in eskiden `confirmed` olduğu bilinmez); şema değişmediğinden downgrade no-op.
