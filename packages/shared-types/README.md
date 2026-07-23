# shared-types

Backend (FastAPI/Pydantic) ile frontend (`apps/web-panel`) arasında paylaşılan TypeScript tip tanımları — API request/response sözleşmeleri.

Faz 15'te dolduruldu: `Order`, `OrderItem`, `Customer`, `Product`, `User`, `Company`, enum'lar (`OrderStatus`, `OrderPriority`) ve `LoginRequest`/`ApiError`.

Tipler bu aşamada **elle** tutulur (OpenAPI'den otomatik üretilmez) — bkz. `docs/architecture-decisions.md` ADR-031. `apps/web-panel` bu paketi `@su-tup-bayii/shared-types` adıyla import eder (`transpilePackages` ile).

Bağımlılıkları: yok.
