# Monorepo Yapısı

Bu doküman, Faz 2'de kurulan dizin iskeletinin neden bu şekilde tasarlandığını ve hangi kodun nereye gideceğini tanımlar.

## Neden Monorepo?

Proje 30 fazda, backend (FastAPI), yönetim paneli (frontend) ve AI/ses servisi olmak üzere birbirine bağımlı birden fazla uygulama içerecek şekilde gelişecek. Tek repo üzerinden ilerlemek:

- 30 fazlık gelişimi tek bir commit geçmişinde takip etmeyi kolaylaştırır.
- Backend ile frontend arasında paylaşılan tip tanımlarını (`packages/shared-types`) senkron tutar; iki ayrı repo arasında versiyon uyumsuzluğu riski oluşmaz.
- Ortak lint/format/tsconfig gibi konfigürasyonların (`packages/shared-config`) tek noktadan yönetilmesini sağlar.
- Faz disiplinini (tek repo, tek `docs/phase-plan.md`, tek `CLAUDE.md`) bozmadan sürdürür.

## Dizin Ağacının Açıklaması

- **`apps/`** — Bağımsız çalıştırılabilir uygulamalar.
  - `apps/backend` — FastAPI ana API servisi (Faz 4+).
  - `apps/web-panel` — Yönetim paneli frontend uygulaması (Next.js App Router + TypeScript + Tailwind, Faz 15'te gerçek uygulama olarak kuruldu).
  - `apps/ai-voice` — AI telefon/ses servisi (Faz 23+). Bu üçüncü uygulama en baştan iskelet olarak açılmıştır; monorepo yapısının başlangıçta bu üç uygulamayı öngörmesi, ileride pahalı bir dizin yeniden yapılandırmasını engeller.
- **`packages/`** — Birden fazla `apps/*` tarafından paylaşılan, bağımsız çalıştırılamayan kod.
  - `packages/shared-types` — backend↔frontend arası ortak API tip tanımları.
  - `packages/shared-config` — ortak lint/format/tsconfig konfigürasyonları.
- **`docker/`** — Her uygulamanın Dockerfile'ı ve `docker-compose` tanımları (Faz 3'te doldurulacak).
- **`infra/`** — Deployment, CI/CD, secret manager, backup/monitoring gibi altyapı dosyaları (Faz 29-30).
- **`scripts/`** — Tek seferlik veya tekrarlanan yardımcı scriptler.
- **`docs/`** — Proje anayasası ve karar dokümanları (Faz 1'den beri mevcut).

## "Hangi Kod Nereye Gider?" Karar Tablosu

| Kod türü | Konum |
|---|---|
| FastAPI endpoint/servis kodu | `apps/backend/src` |
| Yönetim paneli sayfaları (App Router) | `apps/web-panel/src/app` |
| Yönetim paneli React bileşenleri | `apps/web-panel/src/components` |
| BFF proxy / auth route handler'ları | `apps/web-panel/src/app/api` |
| Frontend sunucu-tarafi yardimcilari (cookie, backend fetch) | `apps/web-panel/src/lib` |
| Frontend uçtan uca (Playwright) testleri | `apps/web-panel/e2e` |
| AI/ses/telefon servis kodu | `apps/ai-voice/src` |
| Backend-frontend ortak tip tanımları | `packages/shared-types` |
| Ortak lint/format config | `packages/shared-config` |
| Dockerfile ve compose dosyaları | `docker/` |
| Deployment/CI/CD/altyapı dosyaları | `infra/` |
| Tek seferlik yardımcı scriptler | `scripts/` |

## Büyüme Notu

İleride yeni bir `apps/*` (örn. mobil teslimatçı uygulaması native olarak geliştirilirse) veya yeni bir `packages/*` eklenmesi gerekirse, bu doküman da güncellenmelidir. Bu kural `CLAUDE.md`'deki "Monorepo Yerleşim Kuralı" ile zorunlu kılınmıştır: yukarıdaki tabloda yeri olmayan bir kod türü ortaya çıktığında önce bu tabloya yeni bir satır eklenir, sonra ilgili dosya oluşturulur.

## AÇIK KARAR — Workspace Aracı

`pnpm` workspaces planlanmıştı (bkz. Faz 2 master prompt). Faz 2 sırasında bu ortamda `pnpm` bulunamadı; bu yüzden kök `package.json` **npm workspaces** formatıyla (`workspaces` alanı, hem npm hem pnpm ile uyumlu bir söz dizimi) geçici olarak kuruldu. Bu karar Faz 4'te (Backend Temeli ve araç zinciri netleşmesi ile birlikte) kesinleştirilecektir — bkz. `docs/architecture-decisions.md` ADR-013 ve `docs/phase-plan.md` Faz 4 notu.

`apps/backend` Python tabanlı olduğu için bu JS/TS workspace tanımının kapsamı dışındadır; bağımlılık yönetimi aracı (Poetry/uv/pip-tools) Faz 4'te ayrıca kararlaştırılacaktır (bkz. ADR-013).

**Faz 15 güncellemesi:** Frontend çalışması fiilen bu fazda başladı. Kök `npm workspaces` (`apps/*` + `packages/*`) ile Next.js kurulumu ve `packages/shared-types`'ın `apps/web-panel` tarafından tüketilmesi (`transpilePackages`) gerçek olarak çalıştı — `npm install` bağımlılıkları kök `node_modules`'a hoist etti, `next build` başarıyla derledi. `pnpm` vs `npm` kesin kararı hâlâ AÇIK (ADR-013); ancak npm workspaces bu faz için yeterli olduğundan bir değişikliğe gerek kalmadı. `pnpm`'e geçilmesi gerekirse `workspaces` alanı zaten uyumludur.
