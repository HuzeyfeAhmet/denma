# Frontend Mimarisi (Faz 15)

Bu doküman, `apps/web-panel` yönetim panelinin Faz 15'te kurulan temelini açıklar: Next.js proje yapısı, BFF/httpOnly cookie güvenlik deseni, layout/navigasyon deseni ve "iş mantığı backend'den türetilir" ilkesi. **Bundan sonraki tüm frontend fazları (Dashboard, CRM ekranları vb.) buradaki desenlere uyar** — yeni bir auth/API mekanizması icat edilmez.

## 1. Proje Yapısı ve `packages/shared-types`

- **Stack:** Next.js 14 (App Router) + TypeScript + Tailwind CSS. Dış font indirilmez (ağ/CSP bağımlılığı olmasın diye sistem font yığını, bkz. `tailwind.config.ts`).
- **Dizinler** (ayrıca `docs/monorepo-structure.md` tablosu):
  - `src/app` — sayfalar (App Router). `(panel)` route grubu sidebar+header layout'unu paylaşır.
  - `src/app/api` — BFF route handler'ları (auth + generic backend proxy).
  - `src/components` — React bileşenleri (`Sidebar`, `Header`, `OrderCard`, `StatusBadge`).
  - `src/lib` — sunucu-tarafı yardımcılar (`backend.ts`, `cookies.ts`, `config.ts`) + saf yardımcılar (`format.ts`).
  - `e2e` — Playwright uçtan uca testleri.
- **shared-types:** `packages/shared-types` paketi (`@su-tup-bayii/shared-types`), backend Pydantic sözleşmelerine karşılık gelen TS tiplerini tutar. `apps/web-panel` bunu `transpilePackages` ile import eder. Tipler elle tutulur (ADR-031). JSON kuralı: UUID/datetime → `string`, `Decimal` → `string`.

## 2. BFF / httpOnly Cookie Deseni (ZORUNLU — tüm frontend fazları)

Tam gerekçe: `docs/architecture-decisions.md` **ADR-030**. Özet akış:

```
Tarayıcı (React)                Next.js (BFF, sunucu)              FastAPI backend
─────────────────              ─────────────────────              ───────────────
POST /api/auth/login  ───────▶  /auth/login'e proxy       ───────▶  POST /auth/login
                                cookie yazar (httpOnly):
   { ok: true }      ◀───────   sb_access, sb_refresh
   (gövdede JWT YOK)            (Set-Cookie)

fetch('/api/backend/  ───────▶  cookie'den token oku,      ───────▶  Authorization: Bearer
  orders')                      Bearer ile ilet;                     ...
                                401 ise refresh + retry
```

**Neden:** JWT'yi `localStorage`'da tutmak XSS'e açıktır (script token'ı okuyabilir). `httpOnly` cookie'ye JavaScript **erişemez**; token tarayıcıya hiç görünmez, backend'e yalnızca sunucu-sunucu iletilir.

**Anahtar dosyalar:**
- `src/app/api/auth/login/route.ts` — login, cookie yazar (gövdede token dönmez).
- `src/app/api/auth/logout/route.ts` — cookie siler (refresh token stateless olduğu için sunucu-tarafı iptal yok, ADR-019).
- `src/app/api/backend/[...path]/route.ts` — generic proxy; panelin tüm veri çağrıları buradan geçer.
- `src/lib/backend.ts` — `backendFetch`: cookie oku → Bearer → 401'de refresh + tek retry. Cookie mutasyonu yalnızca route handler'da mümkün olduğu için tüm bu mantık orada.
- `src/lib/cookies.ts` — cookie adları/ömürleri/opsiyonları (`httpOnly`, `SameSite=Lax`, prod'da `Secure`).
- `src/middleware.ts` — cookie yoksa `/login`'e yönlendirir. **SADECE UX** — gerçek yetki backend'de.

**Faz 15 canlı doğrulama (tarayısız, HTTP istemcisiyle):**
- `POST /api/auth/login` → HTTP 200, gövde `{"ok":true}` (JWT **yok**); `Set-Cookie` başlıkları `HttpOnly` + `Max-Age` 900/604800 taşıyor.
- Cookie ile `GET /api/backend/orders` → 200, siparişler döndü, `allowed_next_statuses` dahil.
- Cookie'siz `GET /api/backend/orders` → **401**.

## 3. Güvenlik Sınırı İlkesi

> Frontend'deki hiçbir yetki/görünürlük kontrolü gerçek güvenlik sınırı değildir — sadece kullanıcı deneyimi içindir.

Sidebar'da bir öğeyi gizlemek, bir butonu bir role göstermemek veya middleware ile yönlendirmek **güvenlik değildir**. Gerçek yetkilendirme her zaman backend'de `require_permission` (Faz 8) ile uygulanır. Örn. bir operatör tarayıcı devtools'tan `/api/backend/...` çağırsa bile, backend izin kontrolünü uygular.

## 4. Layout / Navigasyon Deseni — Yeni Sayfa Nasıl Eklenir

- `(panel)/layout.tsx` sidebar + header + içerik iskeletini sağlar. Yeni bir modül sayfası bu grubun altına eklenir (örn. `src/app/(panel)/dashboard/page.tsx`).
- `src/components/Sidebar.tsx` içindeki `NAV_ITEMS` listesinde ilgili öğenin `enabled` bayrağı `true` yapılır. Bu fazda **yalnızca "Siparişler" aktif**; diğerleri görünür ama "yakında" (disabled), ilgili faz tamamlandıkça açılır.
- Veri çekimi client bileşenlerinde `fetch('/api/backend/...')` ile yapılır (BFF proxy). Böylece cookie/refresh mantığı tek yerde (route handler) kalır; server bileşenlerinde cookie yazma kısıtına takılınmaz.

## 5. `allowed_next_statuses` — "İş Mantığı Backend'den Türetilir"

Sipariş detayındaki durum güncelleme butonları, backend'in `OrderResponse.allowed_next_statuses` alanından üretilir. Bu alan `core/order_state_machine.py`'deki `ALLOWED_TRANSITIONS`'tan türetilen hesaplanan bir Pydantic alanıdır (Faz 15 Bölüm 8.1). **Frontend durum makinesini kendi başına tekrar tanımlamaz** — sadece backend'in "şu an şu geçişlere izin var" çıktısını gösterir.

Genel ilke: **İş mantığı asla frontend'de tekrar yazılmaz, backend'den türetilir.** Böylece kural tek yerde (backend) yaşar; frontend ile backend'in çelişmesi imkânsız hale gelir. Detay ekranı yine de savunma amaçlı 409'u ele alır (araya başka bir aktör girip durumu değiştirdiyse buton bayatlamış olabilir).

## 6. Sipariş Ekranları

- **`/orders` (liste):** Durumlara göre gruplanmış "todo" panosu. Aktif kolonlar (`new`, `confirmed`, `preparing`, `out_for_delivery`) varsayılan görünür; `delivered`/`cancelled` bir onay kutusuyla açılır. `urgent` siparişler kırmızı kenarlık/rozetle görsel ayrışır (Faz 21 "acil sipariş" davranışı bunun üzerine inşa edilecek). Filtreler: müşteri ad/telefon (istemci tarafı), durum, öncelik, tarih aralığı (backend query paramları).
- **`/orders/[id]` (detay):** Müşteri, kalemler (ürün adı + `unit_price_snapshot` + `line_total`), teslimat adresi/not; durum butonları `allowed_next_statuses`'tan; buton → `PATCH /api/backend/orders/{id}/status`.

**Faz 15 kapsam notu:** Liste sunucu-tarafı sayfalama yerine `limit=200` ile tek seferde çeker; müşteri/ürün adları için ilgili listeler bir kez çekilip istemcide eşlenir. Ölçek büyüdüğünde sunucu-tarafı sayfalama/arama ileri bir iş olarak eklenebilir.

## 7. Uçtan Uca Testler (Playwright)

`e2e/orders.spec.ts` + `playwright.config.ts`: config hem backend'i (venv uvicorn) hem frontend'i (`next start`) yönetir; test API üzerinden benzersiz bir firma seed'ler, sonra tarayıcıdan login → liste → filtre → durum değişimi (`new → confirmed`) akışını doğrular.

**Ortam notu:** Bu geliştirme ortamında (Windows sandbox) Playwright'ın indirdiği Chromium, bir side-by-side çalışma zamanı uyumsuzluğu ("dependent assembly ... not found") nedeniyle **başlatılamadı** (VC++ Redistributable 14.51 kurulu olmasına rağmen). Bu bir kod sorunu değil, ortam kısıtıdır. Testler ve config eksiksiz yazıldı ve commit edildi; Chromium çalışma zamanı düzgün olan bir makinede `npm run test:e2e --workspace web-panel` ile koşar. Güvenlik-kritik BFF/auth akışı bu fazda ayrıca tarayısız (HTTP istemcisiyle) canlı doğrulandı (bkz. Bölüm 2). Bu, `CLAUDE.md` "Araç/Ortam Doğrulama Kuralı" ile aynı ruhta bir erteleme notudur.

## Faz 16'ya Not

Dashboard, bu fazdaki layout/BFF desenini **aynen** kullanacak — yeni bir auth/API çağrı mekanizması icat edilmeyecek. Yeni sayfa `(panel)/dashboard/page.tsx` olarak eklenir, `Sidebar`'daki "Dashboard" öğesi `enabled: true` yapılır, veriler `/api/backend/...` proxy'sinden çekilir.

## Rol-Bazlı Route Grupları (Faz 20)

`teslimatci` rolü, admin panelinden (sidebar'lı `(panel)` grubu) farklı, sade bir mobil ekran kullanır. Bunun için ikinci bir route grubu eklendi: `src/app/(driver)/` — sidebar'sız, tam ekran, mobil-öncelikli bir layout (`(driver)/layout.tsx`), altında `/my-deliveries` sayfası. Aynı BFF/auth altyapısı kullanılır (ayrı app **değil**, ADR-036).

**Rol yönlendirmesi:** BFF login route'u backend'den rolü alıp `sb_role` (httpOnly, UX-only) cookie'sine yazar ve yanıtta döner; login sayfası role göre yönlendirir; `middleware.ts` sonraki navigasyonlarda `sb_role`'e bakarak teslimatçıyı `(driver)` alanında, admin/operatörü `(panel)` alanında tutar. Bu **yalnızca UX**tir — gerçek yetki backend'de (bkz. `docs/mobile-delivery-screen.md`). Detaylı ekran/akış açıklaması orada.

## Faz 19.5 — Panel Sayfaları + Ortak UI Kiti

Bu fazda sidebar'da "yakında" duran tüm modüller gerçek sayfalara dönüştü. Yeni mimari desen icat edilmedi; Faz 15-16-20'nin BFF proxy + tasarım sistemi tekrar kullanıldı. İki yeni paylaşılan altyapı parçası eklendi:

- **`src/lib/api.ts`** — istemci tarafı BFF yardımcısı: `apiGet/apiPost/apiPatch` (path'e `/api/backend` önekini ekler, hata durumunda backend'in `{error:{message}}` zarfından okunabilir bir mesajla `ApiRequestError` fırlatır — `.status`/`.message`/`.code`). Tüm yeni sayfalar ham `fetch` yerine bunu kullanır.
- **`src/components/ui.tsx`** — paylaşılan UI kiti: `Button` (primary/secondary/danger), `PageHeader`, `Card`, `TextField`/`SelectField`/`TextareaField`, `Modal`, `ErrorText`, `EmptyState`, `formatTRY`. Her modül sayfası bunları kullanır — tutarlı tasarım, her sayfanın kendi buton/modal/input'unu icat etmemesi için.

**Eklenen sayfalar:**
- Akış: `/register` (firma kaydı → otomatik giriş, BFF `/api/auth/register`), `/orders` üzerine "Yeni Sipariş" modalı (`NewOrderModal`, çoklu kalem + yetersiz stok 409 mesajı), `/change-password` (header'daki "Şifre Değiştir" linki), sipariş detayında (`/orders/[id]`) "Teslimatçı Ata" kontrolü (aktif teslimatçı listesinden seç → `PATCH /orders/{id}/assign-deliverer`; `order.manage` izni yoksa liste boş kalır ve bölüm gizlenir).
- Modüller: `/customers` (CRM: arama, CRUD, detay = özet + abone geçmişi + abone no atama), `/products` (Ürünler & Stok: kategori filtresi, CRUD, stok hareketi + geçmiş; `stock_quantity` formda YOK — salt-okunur), `/employees` (çalışan CRUD, rol seçimi yalnız operator/teslimatci, teslimatçı için aktif teslimat sayımı), `/finance` (özet/kasa + gelir-gider), `/reports` (gün sonu kapatma + geçmiş + donmuş stok snapshot), `/settings` (firma profili/çalışma saatleri + AI placeholder).

**Sidebar rol filtresi:** `Sidebar` artık `/users/me`'den rolü çekip `finance`/`reports`/`settings`/`employees` öğelerini yalnız `firma_admini`/`super_admin`'e gösterir (adminOnly bayrağı). Bu **UX**tir; gerçek kısıt backend izinlerindedir (`finance.view`/`report.view`/`employee.manage`). Stok, Ürünler sayfasına entegre edildi; ayrı bir "Teslimatlar" sayfası yok — aktif teslimatlar Dashboard kartından `/orders?status=out_for_delivery`'e ve teslimatçı bazında `/employees`'ten görülür.

## Tasarım Yenilemesi — "Vibrant Light" (2026-08-10)

**Kaynak/kapsam:** Bu görsel yenileme, **kullanıcının açık talebiyle** yapılmıştır (Faz 15.5/20.5 checkpoint'inin *kapsamı değildir* — o checkpoint yalnız Docker/e2e doğrulamasıydı; ayrı bir istek olarak ele alınmıştır). Temel: Anthropic **`apple-design` ilke seti** (WWDC "Designing Fluid Interfaces" + "Details of UI Typography" — response/press feedback, translucent materyaller/derinlik, optik tipografi, spring-benzeri hareket, reduced-motion) + kullanıcının sağladığı bir **referans tasarım**. Yön, birkaç seçenek arasından kullanıcı tarafından "canlı-açık" olarak seçilmiştir. Commit: `a4d7899`.

**Değişen katmanlar (işlevsellik/BFF/veri sözleşmesi DEĞİŞMEDİ):**
- **Tasarım temeli** — `src/app/globals.css`: adaptif CSS token'ları, optik tipografi (boyuta-özel tracking/leading), çok-renkli aksan + gradyan token'ları, spring easing, `.press` (pointer-down feedback), `prefers-reduced-motion`/`-transparency`/`-contrast`. `tailwind.config.ts`: katmanlı gölge + radii + easing token'ları.
- **Hız kararı:** Tüm `filter: blur` **animasyonları** ve chrome üzerindeki `backdrop-filter` **kaldırıldı** (statik gradyanlar + yalnız transform/opacity ile). Sebep: kullanıcı ilk (blur'lu) turda yavaşlık bildirdi.
- **Yüzeyler:** login (havadar beyaz + pastel ışıklar, gradyan marka/buton), dashboard (renkli bento `StatCard` `tone`), siparişler (renk-kodlu kanban kolonları), kabuk (solid beyaz sticky sidebar/header), `ui.tsx` primitifleri (gradyan `Button`, gradyan-aksanlı `Modal`, optik `PageHeader`). Tablo sayfalarında `slate-*` sınıfları token'lara eşlendi, tablo başlıkları tint'li/uppercase yapıldı.
- **Korunanlar:** BFF/httpOnly cookie deseni, `data-testid`'ler, e2e sözleşmesi, sistem-font (CSP) ilkesi. Doğrulama: prod build + `tsc` temiz, Playwright e2e prod'da geçti.
