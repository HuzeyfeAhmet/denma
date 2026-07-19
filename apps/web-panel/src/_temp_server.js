// GEÇİCİ DOSYA — ilgili fazda (Yönetim Paneli Frontend Temeli, gerçek Next.js/React kurulumu) silinecek.
// Bkz. CLAUDE.md "Docker Kuralı". Sadece Faz 3 Docker altyapısının ayakta olduğunu doğrulamak içindir.
const http = require("http");

const server = http.createServer((req, res) => {
  res.writeHead(200, { "Content-Type": "text/plain; charset=utf-8" });
  res.end("Merhaba, Faz 3 altyapisi ayakta");
});

server.listen(3000, "0.0.0.0");
