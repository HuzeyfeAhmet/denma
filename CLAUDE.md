# CLAUDE.md — AI Destekli Su ve Tüp Bayii Yönetim Platformu

Bu dosya, projenin tüm fazlarında (Faz 1 → Faz 30) Claude Code'un her oturumda okuyup uyacağı **kalıcı kural dosyasıdır**. Bu dosyadaki kurallar, herhangi bir faz talimatıyla çelişirse öncelik bu dosyadadır.

## 4.1 Proje Özeti

AI Destekli Su ve Tüp Bayii Yönetim Platformu, su ve tüp bayilerine yönelik çok kiracılı (multi-tenant) bir SaaS işletme yönetim sistemidir. AI telefon asistanı (Türkçe, deterministic state machine + LLM fallback) sistemin sadece giriş noktasıdır; asıl ürün CRM, sipariş yönetimi, abone yönetimi, stok takibi, teslimat yönetimi, finans ve gün sonu raporlarını tek merkezde birleştiren, Super Admin / Firma Admini / Operatör / Teslimatçı rollerine hizmet eden production-ready bir platformdur. Proje 30 fazda, her faz kendi kabul kriterleriyle kapanacak şekilde geliştirilir.

## 4.2 Değişmez Mimari Kararlar (özet — detay: `docs/architecture-decisions.md`)

- Backend: Python 3.12+, FastAPI, tüm I/O async (asyncpg, httpx async)
- ORM/Migration: SQLAlchemy 2.x + Alembic
- Veritabanı: PostgreSQL 16+
- Cache/Queue: Redis
- Frontend: React + TypeScript, Tailwind CSS, mobil uyumluluk zorunlu (kesin framework kararı Faz 2)
- Multi-tenancy: tek veritabanı, `company_id` bazlı row-level isolation (PostgreSQL RLS kullanımı AÇIK KARAR)
- Auth: JWT (access + refresh), şifreler bcrypt/argon2
- AI telefon altyapısı: Asterisk + PJSIP, deterministic state machine önce, LLM sadece fallback (STT/TTS ve LLM sağlayıcısı AÇIK KARAR)
- Observability: yapılandırılmış (JSON) loglama Faz 4'te kurulur, tam monitoring Faz 29'da
- Secrets: `.env` asla commit edilmez, `.env.example` güncel tutulur, prod secret manager AÇIK KARAR

AÇIK KARAR olarak işaretlenmiş konular tartışmaya kapalı değildir ama bu fazlarda **sessizce** karara bağlanamaz — bkz. 4.7.

## 4.3 Faz Disiplini Kuralları

- Her faz, önceki fazın kabul kriterleri karşılanmadan başlamaz.
- Her faz kendi kapsamı dışına taşmaz. Bir sonraki fazın işi şimdiden yapılmaz.
- Her faz sonunda: (1) ilgili testler yazılır ve geçer, (2) `docs/phase-plan.md` içindeki ilgili faz "tamamlandı" olarak işaretlenir, (3) tek bir git commit atılır.
- Bir faz sırasında mimari bir karar değişikliği gerekiyorsa, önce `docs/architecture-decisions.md`'ye yeni bir ADR eklenir, sonra koda geçilir.
- Test yazımı sona bırakılmaz — her faz kendi test kapsamını içerir (unit + gerekiyorsa integration).

### Monorepo Yerleşim Kuralı

Yeni bir kod dosyası oluşturmadan önce `docs/monorepo-structure.md` içindeki karar tablosuna bakılır. Tabloda yeri olmayan bir kod türü ortaya çıkarsa, önce tabloya yeni bir satır eklenir, sonra dosya oluşturulur. Kod, "nereye koyayım" belirsizliğiyle rastgele bir dizine yazılmaz.

### Docker Kuralı

Faz 4'ten itibaren backend'e gerçek bağımlılık eklendiğinde, `docker/backend/Dockerfile` aynı faz içinde güncellenir ve `_temp_healthcheck.py` silinir. Aynı prensip web-panel için de geçerlidir. Geçici/placeholder dosyalar bir sonraki ilgili fazda mutlaka temizlenir, projede kalıcı "geçici" dosya bırakılmaz.

### Araç/Ortam Doğrulama Kuralı

Bir fazın kabul kriterleri, o ortamda bulunmayan bir araca (Docker, pnpm, belirli bir CLI vb.) bağımlıysa ve o araç ortamda kurulu değilse:

1. İlgili dosyalar/konfigürasyonlar yine de eksiksiz yazılır.
2. `docs/phase-plan.md`'de o fazın durumu asla `✅ Tamamlandı` olarak işaretlenmez; `🟨 Devam Ediyor (doğrulama bekliyor)` olarak işaretlenir ve hangi doğrulamanın eksik olduğu bir cümleyle not düşülür.
3. Kullanıcıya durum açıkça bildirilir.
4. "Muhtemelen çalışır", "büyük ihtimalle sorun olmaz" gibi ifadelerle bir fazı tamamlanmış saymak yasaktır.

### Checkpoint Doğrulama Stratejisi

Geliştirme ortamı (Windows) ile altyapı doğrulama ortamı (Lubuntu VM/VPS) bilinçli olarak ayrılmıştır. Bu nedenle Docker/compose doğrulaması her fazda tek tek yapılmaz, birikmesine izin verilir. Doğrulama şu checkpoint fazlarında topluca yapılır:

- Faz 15.5 — Çekirdek Sistem Testi: Faz 1-15 arası biriken tüm Docker doğrulamaları (`docker compose up --build`, multi-tenant izolasyon testi, uçtan uca sipariş akışı) Lubuntu ortamında toplu yapılır.
- Faz 20.5 — Operasyon Akışı Testi: Faz 16-20 arası (dashboard, finans, gün sonu, teslimat) toplu doğrulanır, mobil ekran gerçek tarayıcıda test edilir.
- Faz 28.5 — AI Gecikme Testi: Faz 23-28 arası (Asterisk, ses pipeline, state machine, LLM fallback) toplu doğrulanır; gerçek bir telefon araması ile uçtan uca gecikme (p95 hedefi < 1.5sn) ölçülür.
- Faz 30 — Production Launch Testi: Nihai, kapsamlı doğrulama.

Bu checkpoint'lere kadar bir fazın Docker doğrulaması eksik olması, o fazın kod/test tarafının tamamlanmasını bloklamaz. Kod yazımı ve `pytest` gibi araca bağımlı olmayan testler her fazda normal şekilde tamamlanır ve commit edilir; sadece Docker/compose doğrulaması ilgili checkpoint fazına kadar `🟨` olarak birikir.

## 4.4 Kod Standartları Referansı

Tam detay: `docs/coding-standards.md`. En kritik 5 kural:

1. Tüm backend fonksiyonları tip anotasyonlu (type hints) ve async-first yazılır.
2. Pydantic şemaları (API sözleşmesi) ile SQLAlchemy ORM modelleri asla aynı sınıf olmaz, ayrı tutulur.
3. `company_id` filtresiz hiçbir sorgu yazılmaz (bkz. 4.6).
4. Her migration geri alınabilir (downgrade) olmak zorundadır.
5. Her yeni endpoint/servis fonksiyonu için en az bir unit test yazılır; tenant izolasyonu değiştiren kod için integration test zorunludur.

## 4.5 Git ve Commit Kuralları

Tam detay: `docs/git-workflow.md`. Özet:

- Branch: `main` (her zaman deploy edilebilir) + `phase/faz-N-<kisa-aciklama>`
- Commit formatı (Conventional Commits): `<tip>(<kapsam>): <açıklama>` + gövdede `Faz: N`
- Her faz sonunda tek, temiz bir commit (veya mantıksal alt commit'ler)
- Yarım kalan/çalışmayan kod commit edilmez

## 4.6 Multi-Tenant Güvenlik Kuralı (KIRMIZI ÇİZGİ)

> Hiçbir sorgu, endpoint veya servis fonksiyonu `company_id` filtresi olmadan veri döndürmeyecek. Bu kural test edilmeden bir faz tamamlanmış sayılmaz.

**Uygulama Katmanı Zorunluluğu:** Faz 8'den itibaren, hiçbir yeni repository/servis fonksiyonu `core/tenant.py`'deki `apply_tenant_scope` veya `TenantAwareRepository` kullanmadan ham bir `company_id` filtresi yazamaz. Bir fazın kabul kriterlerinde artık şu kontrol standarttır: "Bu fazda yazılan tüm sorgular `core/tenant.py` yardımcılarını kullanıyor mu?" Bu maddeye uymayan kod, kırmızı çizgi ihlali sayılır ve düzeltilmeden faz tamamlanmış sayılmaz.

## 4.7 Yasaklar

- Faz kapsamı dışına çıkan kod üretme
- Varsayılan/placeholder secrets'ı commit etme
- Migration'sız şema değişikliği yapma
- AÇIK KARAR olarak işaretlenmiş konularda tek taraflı, sessiz karar alma — bunun yerine kullanıcıya sor veya dokümana AÇIK KARAR olarak not düş

## 4.8 Her Faz Başlangıcında Yapılacaklar Checklist'i

- [ ] `docs/phase-plan.md`'den bu fazın kabul kriterlerini oku
- [ ] Önceki fazın testlerinin geçtiğini doğrula
- [ ] Bu fazın kapsamını kullanıcıyla teyit et (belirsizlik varsa)
- [ ] Değişiklikleri yap
- [ ] Testleri yaz/çalıştır
- [ ] `docs/phase-plan.md`'yi güncelle
- [ ] Commit at

## İlgili Dokümanlar

- `docs/architecture-decisions.md` — ADR'ler
- `docs/phase-plan.md` — 30 fazın tam planı
- `docs/coding-standards.md` — kod standartları
- `docs/git-workflow.md` — git iş akışı
- `docs/security-and-compliance.md` — güvenlik ve KVKK notları
