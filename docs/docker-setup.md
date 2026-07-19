# Docker Geliştirme Ortamı

Bu doküman, Faz 3'te kurulan Docker altyapısının nasıl çalıştığını, hangi portların hangi servise ait olduğunu ve altyapının nasıl doğrulanacağını açıklar.

> **Doğrulama durumu:** Bu altyapı Faz 3'te dosya olarak oluşturulmuştur, ancak geliştirme ortamında Docker kurulu olmadığı için `docker compose up --build` bu makinede fiilen çalıştırılıp doğrulanamamıştır. Docker kurulu bir makinede aşağıdaki "Nasıl Doğrulanır" adımları çalıştırılıp sonuç teyit edilene kadar bu altyapı "canlıda doğrulanmadı" kabul edilmelidir (bkz. `docs/phase-plan.md` Faz 3 notu).

## Genel Mimari

```
                    ┌─────────────┐
   istemci  ──────► │    nginx    │  (host:8080 → 80)
                    └──────┬──────┘
                           │
              ┌────────────┼────────────┐
              │ /api/*                  │ /*
              ▼                         ▼
       ┌─────────────┐           ┌──────────────┐
       │   backend   │           │  web-panel   │
       │ (host:8000) │           │ (host:3000)  │
       └──────┬──────┘           └──────────────┘
              │
      ┌───────┴───────┐
      ▼               ▼
┌───────────┐   ┌───────────┐
│ postgres  │   │   redis   │
│(host:5433)│   │(host:6380)│
└───────────┘   └───────────┘
```

Tüm servisler `platform-network` adlı ortak bir Docker network'ünde çalışır ve birbirine container adıyla erişir (örn. `backend` → `postgres:5432`).

## Port Planı

| Servis | Container İçi Port | Host Port | Açıklama |
|---|---|---|---|
| `backend` | 8000 | 8000 | FastAPI (Faz 4'te gerçek kod gelecek; şu an geçici health-check) |
| `web-panel` | 3000 | 3000 | React/Next.js dev server (şu an geçici "hello world" sunucusu) |
| `postgres` | 5432 | 5433 | Host'ta zaten çalışan bir PostgreSQL ile çakışmasın diye 5433'e map edilir |
| `redis` | 6379 | 6380 | Host'ta zaten çalışan bir Redis ile çakışmasın diye 6380'e map edilir |
| `nginx` | 80 | 8080 | Tüm servislere tek giriş noktası (reverse proxy) |

**Neden host portları farklı?** Geliştiricinin lokal makinesinde zaten çalışan bir PostgreSQL (5432) veya Redis (6379) olabilir. Bu container'ların standart portlarını host'a olduğu gibi map etmek, geliştiricinin kendi lokal servisleriyle çakışmaya yol açar. Bu çakışmayı baştan engellemek için `postgres` ve `redis` standart olmayan host portlarına (`5433`, `6380`) map edilmiştir. Container içi portlar standarttır; sadece host tarafı farklıdır.

## Nasıl Çalıştırılır

```bash
cp .env.example .env
docker compose up --build
```

`docker-compose.override.yml` dev ortamına özgü ayarları (kaynak kod volume mount'ları, hot-reload için) otomatik olarak `docker-compose.yml` ile birleştirir; ayrıca bir bayrak belirtmeye gerek yoktur.

## Nasıl Doğrulanır (Faz 3 Kabul Testi)

1. `curl http://localhost:8080/api/health` → `{"status": "ok", "phase": 3}` dönmeli.
2. `docker compose ps` → tüm servisler (`postgres`, `redis`, `backend`, `web-panel`, `nginx`) `healthy`/`running` durumda görünmeli.
3. `curl http://localhost:8080/` → web-panel'in geçici "Merhaba, Faz 3 altyapisi ayakta" mesajını dönmeli.

## Geçici Dosyalar Uyarısı

Aşağıdaki dosyalar **geçicidir** ve ilgili fazda silinecektir (bkz. `CLAUDE.md` "Docker Kuralı"):

- `apps/backend/src/_temp_healthcheck.py` — Faz 4'te (Backend Temeli) gerçek FastAPI uygulamasıyla değiştirilip silinecek.
- `apps/web-panel/src/_temp_server.js` — Yönetim Paneli Frontend Temeli fazında gerçek Next.js/React kurulumuyla değiştirilip silinecek.

Bu dosyalar sadece Docker altyapısının uçtan uca ayakta olduğunu doğrulamak için vardır; iş mantığı içermezler.

## Prod Farkı Notu

Bu `docker-compose.yml` + `docker-compose.override.yml` ikilisi **sadece geliştirme ortamı** için tasarlanmıştır:

- Multi-stage optimize build, SSL/TLS, yatay ölçekleme gibi production'a özgü konular bu fazda ele alınmamıştır.
- Prod ortamına özgü Docker/deployment ayarları Faz 30'da (Go-Live & Dokümantasyon Kapanışı) ayrıca ele alınacaktır.
- `docker-compose.override.yml` prod'da kullanılmaz; prod deployment'ı ayrı bir compose dosyası veya orkestrasyon aracı (Faz 30'da netleşecek) ile yapılacaktır.
