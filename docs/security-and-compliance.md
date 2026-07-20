# Güvenlik ve Uyumluluk (KVKK) Notları

## Tenant İzolasyon Prensibi

Platform çok kiracılıdır (multi-tenant); bir firmanın (tenant) verisinin başka bir firmaya sızması kabul edilemez bir güvenlik ihlalidir.

> **Kırmızı çizgi:** Hiçbir sorgu, endpoint veya servis fonksiyonu `company_id` filtresi olmadan veri döndürmeyecek. Bu kural test edilmeden bir faz tamamlanmış sayılmaz. (bkz. `CLAUDE.md` 4.6)

- `Company` tablosu hariç her tablo `company_id` foreign key taşır (bkz. ADR-008, `docs/coding-standards.md`).
- İzolasyonun uygulama katmanında mı, PostgreSQL Row Level Security (RLS) ile mi, yoksa her ikisiyle savunma-derinliği olarak mı sağlanacağı **AÇIK KARAR** — Faz 8'de netleştirilecek.
- Tenant izolasyonunu değiştiren her kod değişikliği, bir tenant'ın diğerinin verisine erişemediğini kanıtlayan integration testle gelir.
- **İstisna — `User.company_id`:** `User` modelinde `company_id` alanı `nullable=True`'dur (bkz. ADR-015, Faz 6). Bu, sadece `role.name == "super_admin"` olan kullanıcılar için geçerli kasıtlı bir istisnadır. Super Admin dışındaki hiçbir rol için `company_id` boş bırakılamaz; bu kural veritabanı constraint'i ile değil, **Faz 7'de servis katmanında** doğrulanacaktır.

## Secrets Yönetimi

- `.env` dosyaları asla git'e commit edilmez; `.gitignore` bu dosyaları kapsar.
- `.env.example` her zaman güncel tutulur ve **gerçek değer içermez** (placeholder değerler kullanılır: `DATABASE_URL=postgresql://user:password@localhost:5432/dbname`).
- Prod ortamda secrets için bir vault/secret manager (örn. HashiCorp Vault, AWS Secrets Manager, Doppler) kullanımı **AÇIK KARAR** — Faz 29'da (Production Hazırlığı) netleştirilecek.
- Varsayılan/placeholder secret değerlerinin production'a taşınması yasaktır.

## KVKK — Çağrı Kaydı Notu

- AI telefon asistanı çağrı kaydı yapacaksa, **arama başında bilgilendirme anonsu zorunludur** (örn. "Bu görüşme kalite ve eğitim amacıyla kaydedilmektedir").
- Açık rıza/aydınlatma metninin tam hukuki içeriği **AÇIK KARAR** — Faz 23-24'te (Asterisk/Çağrı Yönetimi) netleştirilecek.
- Faz 23-24 kabul kriterlerinde bu davranış zorunlu test kapsamındadır: "Çağrı kaydı başlatılmadan önce KVKK kapsamında bilgilendirme anonsu oynatılır ve bu davranış test edilir."
- Çağrı kayıtları `company_id` bazlı izole saklanır; bir firmanın çağrı kayıtlarına başka bir firma erişemez.

## Şifre ve Token Güvenliği

- Şifreler bcrypt veya argon2 ile hashlenir; düz metin şifre hiçbir yerde (log, veritabanı, önbellek) saklanmaz.
- JWT access + refresh token akışı kullanılır.
- Access/refresh token ömür (expiry) süreleri ve refresh token rotasyon/iptal (revocation) stratejisi **AÇIK KARAR** — Faz 7'de (Authentication & Authorization) netleştirilecek.

## PII (Kişisel Veri) Alanları — Ön Liste

Aşağıdaki alanlar kişisel veri (PII) olarak değerlendirilir ve özel dikkat gerektirir:

| Tablo (öngörülen) | PII Alanı |
|---|---|
| `customers` | ad-soyad, telefon numarası, adres |
| `users` | ad-soyad, e-posta, telefon numarası |
| `deliveries` | teslimat adresi, teslimatçı konum verisi |
| çağrı kayıtları | arayan telefon numarası, ses kaydı içeriği |

**Kural:** PII alanları loglara **asla ham (plain text) olarak yazılmaz**. Loglama gerektiğinde maskeleme (örn. telefon numarasının son 4 hanesi) veya referans ID kullanılır. Bu liste ilgili modüller (Faz 11+) geliştirildikçe güncellenir.

## Genel Güvenlik İlkeleri

- Bağımlılık güvenlik taraması (dependency audit) düzenli aralıklarla yapılır; kapsamlı tarama Faz 29'da (Production Hazırlığı) resmileştirilir.
- Production ortamına özgü monitoring/backup kurulumu Faz 29'da tamamlanır.
