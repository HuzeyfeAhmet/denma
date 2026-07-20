# Müşteri (CRM) Yönetimi (Faz 10)

Bu doküman, Faz 10'da kurulan müşteri kartı (CRM) modelini, telefon normalizasyon mantığını ve AI telefon entegrasyonu (Faz 23+) için hazırlanan arama endpoint'ini açıklar.

## `Customer` Modelinin Tam Şeması

| Alan | Tip | Kısıt |
|---|---|---|
| `id` | UUID | PK (`TenantScopedBase`'den) |
| `company_id` | UUID | NOT NULL, FK → `companies.id`, indexed (`TenantMixin`'den) |
| `full_name` | String | NOT NULL |
| `phone` | String | NOT NULL — **normalize edilmiş halde** (`+90XXXXXXXXXX`) saklanır |
| `address` | String | nullable |
| `neighborhood` | String | nullable — proje tanımındaki "mahalle" alanı |
| `notes` | Text | nullable |
| `is_active` | Boolean | NOT NULL, default `true` — hard delete yok (Faz 9 prensibi) |
| `created_at`, `updated_at` | DateTime(tz) | `TenantScopedBase`'den |

Bileşik unique: **`(company_id, phone)`** — aynı telefon numarası farklı firmalarda tekrar edebilir (her firma kendi müşterisini bağımsız kaydeder), ama tek firma içinde aynı numara iki kez kayıtlı olamaz. Bu constraint'in oluşturduğu index, `GET /customers/search`'un dayandığı sorgu şeklini (company_id + phone eşitliği) zaten kapsadığı için ayrıca tekil bir `phone` index'i eklenmemiştir.

`Customer`, `TenantScopedBase`'den türer (bkz. ADR-020) — `apply_tenant_scope` ile tüm sorgularda otomatik `company_id` filtrelenir.

## Telefon Normalizasyon Mantığı

`core/phone_utils.py::normalize_phone_number()`, Türkçe telefon numaralarını her zaman **`+90XXXXXXXXXX`** kanonik formatına çevirir:

| Girdi | Çıktı |
|---|---|
| `0532 123 45 67` | `+905321234567` |
| `5321234567` | `+905321234567` |
| `+90 532 123 45 67` | `+905321234567` |
| `905321234567` | `+905321234567` |
| `0532-123-45-67` | `+905321234567` |
| `(0532) 123 45 67` | `+905321234567` |

Mantık: önce tüm rakam-olmayan karakterler temizlenir, sonra kalan rakam dizisinin uzunluğuna/önekine göre (11 hane + `0` öneki, 10 hane çıplak, veya 12 hane `90` önekiyle) ulusal numara çıkarılır ve `+90` ile birleştirilir. Tanınmayan bir format `ValidationError` (422) fırlatır.

**Bu fonksiyon merkezidir:** hem CRM (`services/customer_service.py`) hem ileride (Faz 23+) AI telefon entegrasyonu **aynı** fonksiyonu kullanacaktır — böylece "AI'ın aradığı numara" ile "CRM'de kayıtlı numara" farklı normalizasyon mantıkları yüzünden eşleşmez hale gelmez.

## `GET /customers/search?phone=...` — AI Entegrasyonu İçin Önemi

Bu endpoint, ileride (Faz 23+) AI telefon sisteminin **"LOOKUP_CUSTOMER"** adımının doğrudan dayanacağı yerdir: arayan numara `normalize_phone_number()` ile normalize edilir, `(company_id, phone)` üzerinden tek bir müşteri aranır (bulunamazsa `404`).

**AÇIK KARAR (ADR-022):** Faz 23+'ta AI sisteminin bu endpoint'i nasıl çağıracağı (servis-to-servis auth: API key, mTLS, dahili service-account JWT'si vb.) henüz tasarlanmamıştır. Bu fazda endpoint sadece `require_permission("customer.read")` ile, yani bir insan kullanıcının JWT'siyle korunmaktadır. Bu karar Faz 22 (Bildirim Sistemi) veya Faz 23 (Asterisk Kurulumu) öncesine bırakılmıştır.

## Türetilmiş Alanlar Kararı (ADR-023)

Proje tanımındaki "toplam sipariş sayısı", "son sipariş tarihi", "favori ürünler" gibi alanlar bu fazda `Customer` tablosuna **eklenmemiştir** (`Order` modeli henüz yok, Faz 14'te gelecek). Bu alanlar Faz 14+'ta sorgu zamanında (`JOIN`/aggregate ile) hesaplanacak ve ayrı bir `GET /customers/{id}/summary` endpoint'i olarak sunulacaktır — denormalize edilmiş, sipariş her oluştuğunda senkronize edilmesi gereken alanlardan kaçınmak için (bkz. ADR-023).

## İzin Ayrımı (ADR-021)

`operator` sadece müşteri **görebilir ve oluşturabilir** (`customer.read`, `customer.create`) — düzenleme/pasifleştirme **sadece `firma_admini`** (`customer.manage`):

| Endpoint | Gereken izin |
|---|---|
| `POST /customers` | `customer.create` |
| `GET /customers`, `GET /customers/search`, `GET /customers/{id}` | `customer.read` |
| `PATCH /customers/{id}`, `PATCH /customers/{id}/deactivate` | `customer.manage` |

Bu, Faz 6 seed data'sında `operator`'e yanlışlıkla verilmiş tam `customer.manage` izninin düzeltilmesidir (veri migration'ı `2f1a6ea3364c`) — proje tanımındaki "Operatör: sadece sipariş yönetebilir" ile tutarlı hale getirildi, ama sipariş alabilmesi için müşteriyi görebilmesi/oluşturabilmesi gerektiği için tam kısıtlama da yapılmadı.

## Faz 11'e Not

Abone numarası alanı, bu fazdaki `Customer` modeline yeni bir migration ile eklenecek; telefon numarası zaten birincil arama anahtarı olduğu için abone numarası ikincil/opsiyonel bir eşleme olarak düşünülebilir.
