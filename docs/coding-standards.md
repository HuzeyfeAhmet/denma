# Kod Standartları

Bu doküman backend, frontend, veritabanı ve test yazımı için zorunlu standartları tanımlar. `CLAUDE.md` 4.4'te bu dosyanın en kritik 5 kuralı özetlenmiştir; burada tam detay yer alır.

## Backend (Python / FastAPI)

- **Tip anotasyonları zorunlu.** Tüm fonksiyon imzaları (parametre + dönüş tipi) tip anotasyonlu olacak. `Any` sadece gerçekten kaçınılmazsa kullanılır.
- **Async-first.** Tüm I/O işlemleri (veritabanı, dış HTTP çağrıları, dosya erişimi) async yazılır. Senkron/bloklayan kütüphaneler event loop'u bloklar; kullanılmaz (bkz. ADR-005).
- **Katman ayrımı:** Pydantic şemaları (API request/response sözleşmesi) ile SQLAlchemy ORM modelleri asla aynı sınıf olmaz. Endpoint → servis fonksiyonu → repository/ORM katmanı ayrımı korunur.
- **`company_id` filtresi zorunlu.** Tenant verisine erişen her sorgu, endpoint veya servis fonksiyonu `company_id` ile filtrelenir (bkz. `CLAUDE.md` 4.6 — kırmızı çizgi). Bu kural için code review'da özel dikkat gösterilir.
- **Lint/format:** `ruff` (lint) + `black` (format) kullanılır; kesin konfigürasyon Faz 2'de sabitlenir.
- **Hata yönetimi:** Beklenen hata durumları (örn. "kayıt bulunamadı") özel exception sınıflarıyla modellenir ve FastAPI exception handler'larında tutarlı bir hata gövdesine çevrilir. Beklenmeyen istisnalar yutulmaz, loglanır.
- **Loglama:** Yapılandırılmış (JSON) loglama kullanılır; ham PII (isim, telefon, adres) loglara asla düz metin olarak yazılmaz (bkz. `docs/security-and-compliance.md`).
- **Dependency injection:** FastAPI'nin `Depends` mekanizması kimlik doğrulama, tenant context ve veritabanı session'ı için tutarlı şekilde kullanılır; bu mantık endpoint gövdesine kopyalanmaz.
- **Docstring:** Sadece davranışı kod okuyarak anlaşılamayan, non-obvious durumlarda (gizli kısıt, iş kuralı istisnası) kısa bir açıklama yazılır. Ne yaptığını anlatan gereksiz docstring yazılmaz.

## Monorepo Paket Standartları

- **Dizin isimlendirme:** `apps/*` ve `packages/*` altındaki dizin isimleri `kebab-case` (örn. `web-panel`, `shared-types`).
- **Python paket isimleri** `snake_case` (örn. `apps/backend` içindeki modüller).
- **TypeScript/React dosya isimleri:** component dosyaları `PascalCase`, fonksiyon/hook dosyaları `camelCase`.
- **Zorunlu README:** Her `apps/*` ve `packages/*` alt dizini kendi `README.md`'sine sahip olur ve şu 3 satırı içerir:
  1. Bu paket ne işe yarar (1 cümle)
  2. Hangi fazda doldurulacağı
  3. Hangi paketlere bağımlı olacağı (varsa, yoksa "yok")
- **Yerleşim kararı:** Yeni bir kod dosyası oluşturmadan önce `docs/monorepo-structure.md` içindeki "hangi kod nereye gider" tablosuna bakılır; tabloda yeri olmayan bir kod türü ortaya çıkarsa önce tabloya yeni satır eklenir, sonra dosya oluşturulur (bkz. `CLAUDE.md` — Monorepo Yerleşim Kuralı).

## Frontend (React / TypeScript)

- **Strict mode zorunlu.** `tsconfig.json` içinde `strict: true`.
- **Bileşen yapısı:** Sunum (presentational) ve veri/mantık (container) bileşenleri ayrıştırılır; kesin dizin yapısı Faz 2'de sabitlenir.
- **Stil:** Tailwind CSS utility sınıfları kullanılır; inline stil veya ayrı CSS dosyası yalnızca Tailwind'in karşılayamadığı durumlarda kullanılır.
- **State management:** Global state aracı (Context API, Zustand, Redux vb.) kararı **AÇIK KARAR** — ilk gerçek ihtiyaç doğduğunda (muhtemelen Faz 22) netleştirilir.
- **Erişilebilirlik (a11y):** Formlar ve etkileşimli elemanlar semantic HTML ve uygun `aria-*` etiketleriyle yazılır; özellikle teslimatçı mobil ekranında.
- **Mobil uyumluluk:** Tüm ekranlar responsive tasarlanır; teslimatçı ekranı mobile-first yazılır.

## Veritabanı

- **İsimlendirme:** Tablo isimleri çoğul, `snake_case` (örn. `orders`, `delivery_routes`). Sütun isimleri `snake_case`.
- **`company_id` zorunluluğu:** `Company` tablosu hariç her tablo `company_id` foreign key taşır; bu alan index'lenir.
- **Migration disiplini:** Her migration hem `upgrade()` hem `downgrade()` içerir; downgrade test edilmeden faz tamamlanmış sayılmaz (bkz. `CLAUDE.md` 4.7).
- **JSONB kullanımı:** Şema-esnek alanlar (örn. `Company.settings`) JSONB olarak tutulur; sorgulanabilirlik gerektiğinde GIN index eklenir. JSONB, ilişkisel bütünlük gerektiren veriler için kullanılmaz.
- **Foreign key ve cascade davranışı:** Silme davranışı (`CASCADE`, `RESTRICT`, `SET NULL`) her ilişki için bilinçli seçilir, varsayılana bırakılmaz.

## Test Standartları

- **Framework:** `pytest` (backend), frontend test aracı Faz 2'de sabitlenir.
- **Unit / integration ayrımı:** Saf iş mantığı unit test ile, veritabanı/dış servis etkileşimi olan akışlar integration test ile kapsanır.
- **Tenant izolasyon testleri zorunlu.** `company_id` filtresi ekleyen/değiştiren her değişiklik, bir tenant'ın diğerinin verisine erişemediğini kanıtlayan en az bir testle gelir.
- **İsimlendirme:** Test dosyaları `test_<modül>.py`; test fonksiyonları davranışı tanımlayan isimlerle yazılır (örn. `test_order_creation_fails_without_company_id`).
- **Kapsam beklentisi:** Her faz kendi test kapsamını içerir; test yazımı bir sonraki faza veya Faz 29'a ertelenmez (Faz 29 yeni test yazma fazı değildir, bkz. `docs/phase-plan.md`).
- **Migration testleri:** Şema değişikliği içeren her faz, migration'ın hem `upgrade` hem `downgrade` yönünde çalıştığını doğrulayan bir test/adımla kapanır.
