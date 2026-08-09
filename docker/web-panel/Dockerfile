# Faz 16 yonetim paneli (Next.js 14) production imaji.
#
# Faz 15.5/20.5 checkpoint bulgusu: bu Dockerfile onceki halinde yalnizca Faz 3
# iskeletindeki `_temp_server.js` placeholder'ini calistiriyordu. Gercek panel
# Faz 16'da eklendi ama Dockerfile guncellenmedi; _temp_server.js silindiginden
# `docker compose build web-panel` "file not found" ile kiriliyordu (CLAUDE.md
# "geciti/placeholder dosya birakma" kuralinin ihlali). Asagida gercek build var.
#
# Monorepo npm workspace'i: build context repo kokudur (docker-compose.yml'de
# context: .). Bagimliliklar kok package-lock.json'dan npm ci ile kurulur;
# web-panel, @su-tup-bayii/shared-types workspace paketini transpile eder.

FROM node:20-alpine AS builder
WORKDIR /app

# Once yalniz manifest'ler kopyalanir: bagimlilik degismedikce `npm ci` katmani
# cache'ten gelir. shared-config bir npm paketi degildir (package.json'i yoktur),
# bu yuzden yalniz shared-types manifest'i gerekir.
COPY package.json package-lock.json ./
COPY apps/web-panel/package.json ./apps/web-panel/
COPY packages/shared-types/package.json ./packages/shared-types/
RUN npm ci

# Kaynaklar ve uretim build'i.
COPY packages ./packages
COPY apps/web-panel ./apps/web-panel
RUN npm run build --workspace apps/web-panel


FROM node:20-alpine AS runtime
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
WORKDIR /app
ENV NODE_ENV=production

# Workspace node_modules'i kok /app'te hoist edilir; .next apps/web-panel altinda.
# Butun agac kopyalanir ki `next start` bagimliliklari ve build ciktisini bulsun.
COPY --from=builder /app ./
RUN chown -R appuser:appgroup /app
USER appuser

WORKDIR /app/apps/web-panel
EXPOSE 3000

# next start varsayilan olarak 0.0.0.0:3000'e baglanir; nginx web-panel:3000'e
# proxy'ler (docker/nginx/nginx.conf upstream web_panel_upstream).
CMD ["npm", "run", "start"]
