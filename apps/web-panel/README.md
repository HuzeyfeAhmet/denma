# web-panel

Yönetim paneli — Next.js (App Router) + TypeScript + Tailwind CSS.

Faz 15'te gerçek uygulama olarak kuruldu: BFF auth proxy (httpOnly cookie), giriş ekranı, layout/sidebar ve sipariş listesi/detay ekranları. Sonraki modül ekranları (Dashboard, CRM, ürün/stok vb.) ilgili fazlarda aynı desen üzerine eklenecektir.

## Geliştirme

Kök dizinde bağımlılıklar kurulur (npm workspaces):

```bash
npm install
```

`apps/web-panel/.env.local` oluşturun (`.env.example`'dan kopyalayın), `BACKEND_URL`'i çalışan FastAPI backend'e yönlendirin. Sonra:

```bash
npm run dev --workspace web-panel     # gelistirme
npm run build --workspace web-panel   # production derleme + tip kontrolu
npm run start --workspace web-panel   # derlenmis uygulamayi servis et
```

## Uçtan uca test (Playwright)

```bash
npx playwright install chromium              # ilk sefer (Chromium calisma zamani gerekir)
npm run test:e2e --workspace web-panel       # backend + frontend'i baslatir, e2e kosar
```

Tam mimari için: `docs/frontend-architecture.md`.

Bağımlılıkları: `packages/shared-types`.
