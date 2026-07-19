# AI Destekli Su ve Tüp Bayii Yönetim Platformu

Su ve tüp bayilerine yönelik, çok kiracılı (multi-tenant) bir SaaS işletme yönetim platformu. AI telefon asistanı (Türkçe, deterministic state machine + LLM fallback) sistemin giriş noktasıdır; platform CRM, sipariş yönetimi, abone yönetimi, stok takibi, teslimat yönetimi, finans ve gün sonu raporlarını tek merkezde birleştirir.

## Proje Durumu

Proje 30 fazda geliştirilmektedir. Güncel faz durumu için bkz. [`docs/phase-plan.md`](docs/phase-plan.md).

Şu anda: **Faz 1 — Proje Kontratı** tamamlandı.

## Proje Yapısı

Proje bir monorepo olarak organize edilmiştir (bkz. [`docs/monorepo-structure.md`](docs/monorepo-structure.md)):

```
.
├── apps/
│   ├── backend/       # FastAPI ana API servisi (Faz 4+)
│   ├── web-panel/      # Yönetim paneli frontend uygulaması (Faz 22+)
│   └── ai-voice/       # AI telefon/ses servisi (Faz 23+)
├── packages/
│   ├── shared-types/   # Backend-frontend arası ortak tip tanımları
│   └── shared-config/  # Ortak lint/format/tsconfig konfigürasyonları
├── docker/             # Dockerfile ve compose dosyaları (Faz 3)
├── infra/              # Deployment/CI-CD/altyapı dosyaları (Faz 29-30)
├── scripts/            # Yardımcı scriptler
└── docs/               # Proje anayasası ve karar dokümanları
```

**Hangi kod nereye gider?**

| Kod türü | Konum |
|---|---|
| FastAPI endpoint/servis kodu | `apps/backend/src` |
| Yönetim paneli React kodu | `apps/web-panel/src` |
| AI/ses/telefon servis kodu | `apps/ai-voice/src` |
| Backend-frontend ortak tip tanımları | `packages/shared-types` |
| Ortak lint/format config | `packages/shared-config` |
| Dockerfile ve compose dosyaları | `docker/` |
| Deployment/CI/CD/altyapı dosyaları | `infra/` |
| Tek seferlik yardımcı scriptler | `scripts/` |

## Dokümantasyon

- [`CLAUDE.md`](CLAUDE.md) — kalıcı proje kuralları
- [`docs/architecture-decisions.md`](docs/architecture-decisions.md) — mimari kararlar (ADR)
- [`docs/phase-plan.md`](docs/phase-plan.md) — 30 fazın tam planı
- [`docs/coding-standards.md`](docs/coding-standards.md) — kod standartları
- [`docs/git-workflow.md`](docs/git-workflow.md) — git iş akışı
- [`docs/security-and-compliance.md`](docs/security-and-compliance.md) — güvenlik ve KVKK notları

## Kurulum

> Bu bölüm henüz doldurulmamıştır. Kurulum ön koşulları, bağımlılıklar ve çalıştırma adımları **Faz 2 ve sonrasında** eklenecektir.
