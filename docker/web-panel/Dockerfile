# NOT: Bu Dockerfile ilgili fazda (Yönetim Paneli Frontend Temeli) gerçek Next.js/React
# kurulumuyla güncellenecektir. Şu an sadece _temp_server.js'i çalıştırır.
FROM node:20-alpine

RUN addgroup -S appgroup && adduser -S appuser -G appgroup

WORKDIR /app

COPY apps/web-panel/src/_temp_server.js ./_temp_server.js

RUN chown -R appuser:appgroup /app

USER appuser

EXPOSE 3000

CMD ["node", "_temp_server.js"]
