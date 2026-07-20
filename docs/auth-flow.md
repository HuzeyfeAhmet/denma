# Authentication Akışları (Faz 7)

Bu doküman Faz 7'de kurulan kimlik doğrulama (authentication) akışlarını açıklar. **Yetkilendirme (authorization/RBAC) bu fazda yoktur** — bkz. "Faz 8'e Not" altbölümü.

## 1. Firma Kayıt (Onboarding) Akışı — `POST /auth/register-company`

```
İstemci                          API                              DB
   │  POST /auth/register-company │                                │
   │  {company_name, admin_email, │                                │
   │   admin_password,             │                                │
   │   admin_full_name}            │                                │
   ├──────────────────────────────►│                                │
   │                               │  1. slug = slugify(company_name)
   │                               │     (çakışma varsa -2, -3, ...) │
   │                               ├───────────────────────────────►│ (Company.slug kontrolü)
   │                               │  2. Company olustur (settings={})
   │                               │  3. 'firma_admini' rolunu bul  │
   │                               │     (Faz 6 seed data)          │
   │                               │  4. User olustur                │
   │                               │     (hashed_password=argon2id) │
   │                               │  --- tek transaction (adim 2-4) ---
   │                               │  5. access + refresh token uret│
   │  {access_token, refresh_token,│                                │
   │   token_type: "bearer"}       │                                │
   │◄──────────────────────────────┤                                │
```

Company ve User oluşturma **tek bir transaction** içinde yapılır (`async with db.begin():`); User oluşturulamazsa Company de geri alınır. Kullanıcı kayıt olur olmaz otomatik giriş yapmış sayılır (token çifti hemen döner).

## 2. Login Akışı — `POST /auth/login`

```json
{"company_slug": "ahmet-su-bayii", "email": "ahmet@example.com", "password": "..."}
```

**`company_slug` mantığı:**

- **`company_slug` doluysa:** önce `Company` bulunur. Bulunamazsa **404 değil**, genel `401 Gecersiz kimlik bilgileri` döner (firma var mı yok mu bilgisini saldırgana sızdırmamak için). Firma bulunursa, o firma kapsamında (`company_id = company.id`) `email` aranır.
- **`company_slug` boşsa (Super Admin istisnası, ADR-015):** `company_id IS NULL` olan kullanıcılar arasında `email` ile arama yapılır. Bu, `auth_service.login()` içinde açık bir `if company_slug is None:` dalı olarak yazılmıştır.

**Kullanıcı bulunamazsa / `is_active=False` ise / şifre yanlışsa:** hepsi için **aynı** `401 Gecersiz kimlik bilgileri` hatası döner — "kullanıcı yok" ile "şifre yanlış" farklı mesajlarla ayırt edilmez (user enumeration saldırısını önlemek için).

**Başarılıysa:** `last_login_at` güncellenir, access + refresh token döner.

## 3. Token Yenileme Akışı — `POST /auth/refresh`

```json
{"refresh_token": "..."}
```

- Token'ın imzası, süresi ve `type: "refresh"` alanı doğrulanır (`decode_token(expected_type="refresh")`).
- Geçerliyse **hem yeni access hem yeni refresh token** döner (rotating refresh token). Eski refresh token, stateless mimari gereği (bkz. ADR-019) teknik olarak hâlâ geçerlidir — iptal mekanizması yoktur.
- Geçersizse (imza hatalı, süresi dolmuş, `type` yanlış) `401` döner.

## 4. Ertelenen Güvenlik Konuları — Tek Liste (Faz 29'a Kadar Kontrol Edilecek)

Faz 29'a (Production Hazırlığı) yaklaşırken bu liste tek tek kontrol edilmelidir:

| Konu | Durum | Ne zaman ele alınacak |
|---|---|---|
| Refresh token iptali / blacklist | Yok (stateless) | Faz 9 civarı (ihtiyaç doğarsa, Redis tabanlı) |
| Login rate limiting / brute-force koruması | Yok | **Faz 29 (zorunlu, prod öncesi)** |
| Şifre sıfırlama (forgot password) | Planda yok | İleride ayrı faz/alt görev olarak eklenebilir |
| Gelişmiş şifre politikası (özel karakter, sızıntı kontrolü) | Yok (sadece min 8 karakter + 1 rakam) | İhtiyaç doğarsa |
| Prod secret manager (`JWT_SECRET_KEY` dahil) | AÇIK KARAR | Faz 29 |

## 5. Faz 8'e Not

Bu fazda **sadece kimlik doğrulama (authentication)** vardır. `get_current_user()` dependency'si (`core/dependencies.py`) mevcuttur ve bir access token'ı doğrulayıp ilgili `User`'ı döndürür, ancak **hiçbir endpoint henüz rol/izin kontrolü yapmıyor** — `get_current_user()` şu an hiçbir korumalı endpoint tarafından kullanılmıyor (bu fazın kapsamı sadece `/auth/*` endpoint'leriydi). Faz 8 (Tenant İzolasyon Katmanı), bu dependency'nin üzerine rol/izin kontrolü (RBAC) ve `company_id` filtresi zorunluluğunu ekleyecektir.
