# Ana Veri Modelleri (Faz 6)

Bu doküman Faz 6'da kurulan üç modeli (`Company`, `User`, `Role`), aralarındaki ilişkileri, kısıtları ve bu fazda alınan iki AÇIK KARAR'ı açıklar. Faz 7 (Authentication) bu modellerin üzerine inşa edilecektir.

## ER Diyagramı (metinsel)

```
┌─────────────────────┐
│      Company        │
│──────────────────────│
│ id (PK)              │
│ name                 │
│ settings (JSONB)     │
│ is_active            │
│ created_at/updated_at│
└──────────┬───────────┘
           │ 1
           │
           │ *  (company_id nullable)
┌──────────┴───────────┐        *        1  ┌──────────────────────┐
│        User          ├────────────────────┤        Role           │
│───────────────────────│  role_id (FK)      │───────────────────────│
│ id (PK)               │                    │ id (PK)               │
│ company_id (FK, null) │                    │ company_id (FK, null) │
│ email                 │                    │ name                  │
│ hashed_password       │                    │ description           │
│ full_name             │                    │ permissions (JSONB[]) │
│ phone                 │                    │ created_at/updated_at │
│ role_id (FK)          │                    └───────────┬───────────┘
│ is_active             │                                │ 1
│ last_login_at         │                                │
│ created_at/updated_at │                                │ *  (company_id nullable)
└───────────────────────┘                     (Role.company_id → Company.id, ayni iliski)
```

`Role.company_id` ve `User.company_id`, ikisi de `Company.id`'ye foreign key'dir (diyagramda tekrar çizilmemiştir); `Company` tarafında bu iki ilişki ayrı ayrı `back_populates` ile tanımlı değildir — sadece `Company.users` (`User.company`) karşılıklı ilişkisi mevcuttur, `Role` tarafı için `Company` üzerinde ayrı bir koleksiyon tanımlanmamıştır (gerek görülmedi, ihtiyaç doğarsa eklenir).

## Model Alanları

### `Company` (`companies` tablosu)

| Alan | Tip | Kısıt |
|---|---|---|
| `id` | UUID | PK (Base'den) |
| `name` | String | NOT NULL |
| `settings` | JSONB | NOT NULL, default `{}` |
| `is_active` | Boolean | NOT NULL, default `true` |
| `created_at`, `updated_at` | DateTime(tz) | Base'den |

**Neden `TenantMixin`'den türemiyor?** `Company`, kiracı sınırının kendisidir — bir kiracıya ait bir veri değildir. `company_id` alanı almaz; `TenantMixin` bu modele **kasıtlı olarak** uygulanmaz. `docs/coding-standards.md` ve `CLAUDE.md`'deki "Company hariç her tablo `company_id` taşır" kuralının istisnası budur.

`settings` alanı Faz 1/2'de kararlaştırıldığı gibi baştan JSONB'dir; AI konuşma ayarları (Faz 9, Faz 26), çalışma saatleri, firma tercihleri gibi genişleyecek alanlar migration'la şema değişikliği gerektirmeden bu alanın içinde evrilir.

### `User` (`users` tablosu)

| Alan | Tip | Kısıt |
|---|---|---|
| `id` | UUID | PK (Base'den) |
| `company_id` | UUID, nullable | FK → `companies.id`, indexed — **`TenantMixin`'in `nullable=False` kuralına istisna** |
| `email` | String | NOT NULL |
| `hashed_password` | String | NOT NULL (sadece kolon; hash'leme Faz 7) |
| `full_name` | String | NOT NULL |
| `phone` | String | nullable |
| `role_id` | UUID | NOT NULL, FK → `roles.id` |
| `is_active` | Boolean | NOT NULL, default `true` |
| `last_login_at` | DateTime(tz) | nullable (Faz 7'de doldurulacak) |
| `created_at`, `updated_at` | DateTime(tz) | Base'den |

Bileşik unique: `(company_id, email)` — farklı firmalarda aynı email'li kullanıcı olabilir, tek firma içinde olamaz.

**`User.company_id` neden nullable? (AÇIK KARAR → ADR-015):** Super Admin, proje tanımına göre tüm firmaları yönetebilir, yani tek bir firmaya bağlı değildir. `TenantMixin`'in genel kuralı (`company_id` zorunlu) burada `User` sınıfının kendi `company_id` kolon tanımıyla `nullable=True` olarak override edilmiştir. Bu esneklik veritabanı seviyesinde sınırlanmamıştır; sadece `role.name == "super_admin"` olan kullanıcılarda `company_id` boş bırakılabilir kuralı **Faz 7'de servis katmanında** doğrulanacaktır (bkz. ADR-015, `docs/security-and-compliance.md`).

### `Role` (`roles` tablosu)

| Alan | Tip | Kısıt |
|---|---|---|
| `id` | UUID | PK (Base'den) |
| `company_id` | UUID, nullable | FK → `companies.id`, indexed — sistem şablonları için NULL |
| `name` | String | NOT NULL |
| `description` | String | nullable |
| `permissions` | JSONB (array) | NOT NULL, default `[]` |
| `created_at`, `updated_at` | DateTime(tz) | Base'den |

Bileşik unique: `(company_id, name)`.

**Neden ayrı bir `Permission` tablosu yok? (AÇIK KARAR → ADR-016):** Proje bu aşamada sabit, küçük bir yetki seti kullanıyor (4 kullanıcı tipi). Tam ilişkisel bir `Permission` + `role_permissions` ara tablosu şimdilik gereksiz karmaşıklık getirir. Bunun yerine `Role.permissions` bir JSONB dizisi olarak tutulur (örn. `["order.create", "stock.manage"]`). İleride (Faz 9 sonrası) daha granüler/dinamik yetkilendirme ihtiyacı doğarsa, bu alan bir migration ile ilişkisel modele geçirilebilir (bkz. ADR-016).

**Firma bazlı özel rol — AÇIK KARAR:** Bu fazda basit tutuldu — sadece 4 sistem geneli şablon rolü (`company_id=NULL`) vardır. Firma bazlı özel rol oluşturma ihtiyacı doğarsa Faz 9'da (Firma Yönetimi) genişletilir.

## İlişkiler ve Kısıtlar Özeti

| Model | company_id | Bileşik Unique | Foreign Key |
|---|---|---|---|
| Company | — (yok) | — | — |
| User | nullable (sadece super_admin için) | `(company_id, email)` | `role_id → roles.id` |
| Role | nullable (sistem şablonları için) | `(company_id, name)` | — |

SQLAlchemy `relationship()` ilişkileri:

- `Company.users` ↔ `User.company` (one-to-many, `back_populates`)
- `Role.users` ↔ `User.role` (one-to-many, `back_populates`)

## Seed Data (Migration ile Eklenen 4 Sistem Rolü)

Migration `79989d67070e_add_company_user_role_models.py`, `company_id=NULL` ile 4 sabit sistem rolü ekler (sabit UUID'lerle, tekrar çalıştırıldığında aynı kayıtları üretir):

| Rol | `permissions` (öneri, başlangıç seti) |
|---|---|
| `super_admin` | `["*"]` (tüm yetkiler) |
| `firma_admini` | `["employee.manage", "product.manage", "stock.manage", "customer.manage", "order.manage", "driver.manage", "finance.view", "ai_settings.manage"]` |
| `operator` | `["order.manage", "customer.manage", "product.view", "stock.view"]` |
| `teslimatci` | `["order.view", "delivery.manage"]` |

Bu listeler bir başlangıç önerisidir; Faz 9'da (Firma Yönetimi) veya gerçek kullanım geri bildirimiyle genişletilebilir/daraltılabilir.

## Migration Durumu (Faz 6)

Bu geliştirme ortamında PostgreSQL kurulu olmadığı için `alembic revision --autogenerate` gerçek bir veritabanı bağlantısı gerektirdiğinden çalıştırılamadı (autogenerate, mevcut şema ile modeller arasında diff çıkarmak için canlı bağlantıya ihtiyaç duyar). Bunun yerine:

- Migration dosyası (`79989d67070e_add_company_user_role_models.py`) **elle**, modellerin DDL karşılığını birebir yansıtacak şekilde yazıldı.
- Statik olarak doğrulandı: dosya hatasız import edildi, `revision`/`down_revision` zinciri doğru (`515ddc489b2d` → `79989d67070e`), `upgrade`/`downgrade` fonksiyonları çağrılabilir.
- `src.models` paketi import edilip `configure_mappers()` çalıştırılarak tüm modellerin ve ilişkilerin hatasız kurulduğu doğrulandı.
- Gerçek `alembic upgrade head` / `alembic downgrade -1` çalıştırması, kullanıcı native bir PostgreSQL kurduktan sonra yapılacaktır. O noktada ayrıca `alembic revision --autogenerate -m "drift check"` çalıştırılıp **boş** bir migration çıktığı (yani bu elle yazılan dosyanın modellerle birebir uyuştuğu) doğrulanmalıdır.

## Faz 7'ye Not

Authentication bu modellerin üzerine inşa edilecektir; `hashed_password` alanı zaten burada tanımlıdır, şifreleme mantığı (bcrypt/argon2) ve `User.company_id`'nin servis katmanında zorunlu kılınması (Super Admin hariç) Faz 7'nin kapsamına girer.
