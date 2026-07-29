# Güvenlik ve Uyumluluk (KVKK) Notları

## Tenant İzolasyon Prensibi

Platform çok kiracılıdır (multi-tenant); bir firmanın (tenant) verisinin başka bir firmaya sızması kabul edilemez bir güvenlik ihlalidir.

> **Kırmızı çizgi:** Hiçbir sorgu, endpoint veya servis fonksiyonu `company_id` filtresi olmadan veri döndürmeyecek. Bu kural test edilmeden bir faz tamamlanmış sayılmaz. (bkz. `CLAUDE.md` 4.6)

- `Company` tablosu hariç her tablo `company_id` foreign key taşır (bkz. ADR-008, `docs/coding-standards.md`).
- İzolasyon **uygulama katmanında** sağlanır (`core/tenant.py::apply_tenant_scope`, `TenantScopedBase`) — PostgreSQL Row Level Security (RLS) kullanılmamıştır; bu karar Faz 8'de kapatılmıştır (bkz. ADR-008, ADR-020).
- Tenant izolasyonunu değiştiren her kod değişikliği, bir tenant'ın diğerinin verisine erişemediğini kanıtlayan integration testle gelir. Ayrıca `tests/test_tenant.py`'deki CI reflection testi, `Company` hariç her modelin `TenantMixin`'den türediğini her test çalıştırmasında otomatik doğrular (ADR-020).
- **İstisna — `User.company_id`:** `User` modelinde `company_id` alanı `nullable=True`'dur (bkz. ADR-015, Faz 6). Bu, sadece `role.name == "super_admin"` olan kullanıcılar için geçerli kasıtlı bir istisnadır. Super Admin dışındaki hiçbir rol için `company_id` boş bırakılamaz; bu kural veritabanı constraint'i ile değil, oluşturma akışlarının (register_company, create_employee) her zaman `current_user.company_id` kullanmasıyla **yapısal olarak** sağlanır. `employee_service.create_employee`, `current_user.company_id is None` (yani aktör bir super_admin) ise `400` ile reddeder — bu, super_admin'in `company_id=NULL` + firma_admini-olmayan rollü "hayalet" kullanıcı oluşturmasını önler (ADR-020).
- **`Company.is_active=False` enforcement:** Pasifleştirilen bir firmanın kullanıcıları hem yeni girişte (`auth_service.login`) hem devam eden oturumlarda (`core/dependencies.get_current_user` — mevcut, süresi dolmamış access token'lar dahil) reddedilir (ADR-020).
- **Admin'ler arası ele geçirme (lateral takeover) koruması:** Bir `firma_admini`, kendisi dışında başka bir `firma_admini`/`super_admin` kaydını (rol veya aktiflik durumu dahil) değiştiremez (`employee_service._assert_can_modify_peer`, ADR-020). `super_admin` bu kısıta tabi değildir.

## Secrets Yönetimi

- `.env` dosyaları asla git'e commit edilmez; `.gitignore` bu dosyaları kapsar.
- `.env.example` her zaman güncel tutulur ve **gerçek değer içermez** (placeholder değerler kullanılır: `DATABASE_URL=postgresql://user:password@localhost:5432/dbname`).
- Prod ortamda secrets için bir vault/secret manager (örn. HashiCorp Vault, AWS Secrets Manager, Doppler) kullanımı **AÇIK KARAR** — Faz 29'da (Production Hazırlığı) netleştirilecek.
- Varsayılan/placeholder secret değerlerinin production'a taşınması yasaktır. **Bu artık sadece bir kural değil, kod seviyesinde de zorlanır:** `core/config.py::get_settings()`, `app_env == "production"` iken `jwt_secret_key`/`postgres_password` hâlâ varsayılan placeholder değerlerse boot sırasında `RuntimeError` fırlatıp uygulamanın ayağa kalkmasını engeller (ADR-020, review bulgusu).

## KVKK — Çağrı Kaydı Notu

- AI telefon asistanı çağrı kaydı yapacaksa, **arama başında bilgilendirme anonsu zorunludur** (örn. "Bu görüşme kalite ve eğitim amacıyla kaydedilmektedir").
- Açık rıza/aydınlatma metninin tam hukuki içeriği **AÇIK KARAR** — Faz 23-24'te (Asterisk/Çağrı Yönetimi) netleştirilecek.
- Faz 23-24 kabul kriterlerinde bu davranış zorunlu test kapsamındadır: "Çağrı kaydı başlatılmadan önce KVKK kapsamında bilgilendirme anonsu oynatılır ve bu davranış test edilir."
- Çağrı kayıtları `company_id` bazlı izole saklanır; bir firmanın çağrı kayıtlarına başka bir firma erişemez.

**Faz 23 durumu — kayıt HENÜZ başlamıyor:** Asterisk kurulumunda (Faz 23) çağrı **kaydı yapılmaz**; bu Faz 24'e (Çağrı Yönetimi) bırakıldı. Ancak dialplan'da (`docker/asterisk/extensions.conf.template`, `exten => 100`) kayıt öncesi bilgilendirme anonsunun ve `MixMonitor` kaydının nereye gireceği **yorum satırı yer tutucusu** olarak bırakıldı: `Answer()` sonrası, `Stasis(${ARI_APP})`'ten **önce**, `Playback(kvkk-bilgilendirme-tr)` + `MixMonitor(...)` satırları Faz 24'te etkinleştirilecek. Böylece "anons → (rıza) → kayıt başlar" sırası kod düzeyinde garanti altına alınır (arayan, kaydın başladığını duymadan kayıt başlamaz).

## Şifre ve Token Güvenliği

- Şifreler **argon2id** ile hashlenir (bkz. ADR-018); düz metin şifre hiçbir yerde (log, veritabanı, önbellek) saklanmaz. `verify_password`, yanlış şifre (`VerifyMismatchError`) ile bozuk/parse edilemeyen bir hash (`InvalidHashError`/`VerificationError`) durumlarını ayırt eder: ikincisi ayrıca loglanır (veri bütünlüğü sorununa işaret eder) ama güvenlik açısından ikisi de `False` (fail closed) döner — 500 değil (ADR-020).
- Şifre politikası (Faz 7): minimum 8 karakter, en az 1 rakam. **İleri iş notu:** daha gelişmiş politika (özel karakter zorunluluğu, bilinen sızıntı listesi kontrolü vb.) bu fazda uygulanmamıştır, ihtiyaç doğarsa ileride eklenecektir.
- JWT access (15dk) + refresh (7 gün) token akışı kullanılır (bkz. ADR-019). İmzalama `HS256`, secret `.env`'deki `JWT_SECRET_KEY`'den.
- **Refresh token'lar stateless'tir** — veritabanında saklanmaz, iptal/blacklist mekanizması bu fazda yoktur. Token iptali (örn. şifre değişikliğinde eski oturumları düşürmek) ihtiyacı doğarsa (Faz 9 civarı, kullanıcı yönetimi genişlerken) Redis tabanlı bir blacklist eklenecektir.
- **Login brute-force koruması bu fazda yoktur.** Rate limiting/hesap kilitleme (Redis tabanlı, IP+email bazlı) **Faz 29 (Production Hazırlığı)** kapsamında eklenecektir — bu, prod'a çıkmadan önce mutlaka kapatılması gereken bir açıktır.
- **Şifre sıfırlama (forgot password) akışı** plana henüz dahil değildir; gerekirse ileride ayrı bir faz/alt görev olarak eklenecektir (bkz. `docs/phase-plan.md` Faz 7 notu).
- Login user enumeration'a karşı korumalıdır: "kullanıcı yok", "şifre yanlış", "firma yok" durumlarının hepsi aynı genel `401 Gecersiz kimlik bilgileri` hatasını döner; hangi durumun gerçekleştiği saldırgana sızdırılmaz.

## PII (Kişisel Veri) Alanları — Ön Liste

Aşağıdaki alanlar kişisel veri (PII) olarak değerlendirilir ve özel dikkat gerektirir:

| Tablo (öngörülen) | PII Alanı |
|---|---|
| `customers` | ad-soyad, telefon numarası, adres |
| `users` | ad-soyad, e-posta, telefon numarası |
| `deliveries` | teslimat adresi, teslimatçı konum verisi |
| çağrı kayıtları | arayan telefon numarası, ses kaydı içeriği |

**Kural:** PII alanları loglara **asla ham (plain text) olarak yazılmaz**. Loglama gerektiğinde maskeleme (örn. telefon numarasının son 4 hanesi) veya referans ID kullanılır. Bu liste ilgili modüller (Faz 11+) geliştirildikçe güncellenir.

## Kullanıcı Kayıtları — Hard Delete Yok

**Kullanıcı kayıtları asla silinmez, sadece `is_active=False` yapılır** — denetim izi (audit trail) korunur. Bu prensip Faz 9'da `PATCH /employees/{id}` ile uygulanmıştır; hiçbir `DELETE /employees/{id}` endpoint'i yoktur ve olmayacaktır. Bir kullanıcı kendi hesabını bu endpoint ile pasifleştiremez (kendi kendini kilitlemesini önlemek için).

## Genel Güvenlik İlkeleri

- Bağımlılık güvenlik taraması (dependency audit) düzenli aralıklarla yapılır; kapsamlı tarama Faz 29'da (Production Hazırlığı) resmileştirilir.
- Production ortamına özgü monitoring/backup kurulumu Faz 29'da tamamlanır.
