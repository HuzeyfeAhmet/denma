# Firma Yönetimi (Faz 9)

Bu doküman, Faz 9'da kurulan firma profili/ayarları yönetimi ve çalışan (employee) yönetimi akışlarını açıklar.

## `Company.settings` Şeması

Faz 6'da `Company.settings` JSONB olarak `default={}` bırakılmıştı (veritabanı şeması esnek). Faz 9'da bu alanın **uygulama katmanında** doğrulanan Pydantic şeması tanımlandı (`src/schemas/company.py`) — migration gerekmedi:

```python
class DayHours(BaseModel):
    open: str | None = None
    close: str | None = None
    is_closed: bool = False


class WorkingHours(BaseModel):
    monday: DayHours | None = None
    tuesday: DayHours | None = None
    # ... diğer günler


class AISettingsPlaceholder(BaseModel):
    # Bu fazda KULLANILMIYOR, sadece şema iskeleti — Faz 26'da devreye girecek.
    enabled: bool = False
    greeting_message: str | None = None


class CompanySettings(BaseModel):
    working_hours: WorkingHours | None = None
    ai_settings: AISettingsPlaceholder | None = None
    contact_info: dict | None = None
```

`PATCH /companies/me` çağrıldığında, `settings` alanı **shallow (üst seviye) merge** ile güncellenir: gönderilen `working_hours`/`ai_settings`/`contact_info` anahtarları mevcut `settings` sözlüğünün üzerine yazılır, gönderilmeyen anahtarlar korunur. Alt seviyede (örn. sadece `monday`'i güncelleyip diğer günleri koruma) derin birleştirme bu fazda yapılmaz — ihtiyaç doğarsa ileride eklenebilir.

## `GET /companies/me`, `PATCH /companies/me`

- `GET /companies/me`: herhangi bir aktif kullanıcı (`get_current_user()` yeterli) kendi firmasını görebilir. **Super Admin için `current_user.company_id` boş olduğundan `400 "Super admin'in kendi bir firması yoktur."` hatası döner** — açıkça kodlanmıştır (`services/company_service.py::get_my_company`).
- `PATCH /companies/me`: `require_permission("company.manage")` gerektirir (firma_admini ve super_admin). **`company.manage` izni, Faz 6 seed data'sında firma_admini'nin `permissions` listesinde yoktu; Faz 9'da bir veri migration'ı (`b5cade5f05cc_add_company_manage_permission.py`) ile eklendi.**

**Neden `slug` bu endpoint'ten değiştirilemez?** `CompanyUpdateRequest` şemasında `slug` alanı **bilerek yoktur** — yapısal olarak değiştirilemez. Gerekçe: `slug` login akışında firma kapsamlaması için kullanılıyor (bkz. ADR-017); değişmesi mevcut kullanıcıların bildiği login URL'lerini/entegrasyonları bozar. İleride kontrollü bir slug-değiştirme akışı gerekirse (örn. eski slug'a geçici yönlendirme ile), bu ayrı bir endpoint/faz olarak eklenir.

## Çalışan (Employee) Yönetimi

### `ASSIGNABLE_ROLES_BY_ADMIN` Kısıtı — Neden Var

`POST /employees` ve `PATCH /employees/{id}` (rol değişikliği), `services/employee_service.py`'deki `ASSIGNABLE_ROLES_BY_ADMIN = {"operator", "teslimatci"}` kümesiyle sınırlıdır. **Bir `firma_admini`, yeni çalışan oluştururken veya bir çalışanın rolünü değiştirirken sadece `operator` veya `teslimatci` atayabilir — `firma_admini` veya `super_admin` rolünü kendisine veya başkasına ATAYAMAZ.**

Bu, bir firma_admini'nin **yetki yükseltmesini (privilege escalation)** önleyen kritik bir güvenlik kontrolüdür: bu kısıt olmasaydı, kötü niyetli veya hatalı bir istekle bir firma_admini kendi firmasında sınırsız sayıda "firma_admini" veya (daha kötüsü) "super_admin" kullanıcı oluşturabilirdi. `super_admin` rolündeki kullanıcılar bu kısıta tabi değildir (`_assert_role_assignable` içinde açık bir erken `return`).

**İki ek koruma (ADR-020, kod incelemesi bulguları):**
- **Admin'ler arası ele geçirme koruması:** `_assert_can_modify_peer`, bir `firma_admini`'nin kendisi dışında başka bir `firma_admini`/`super_admin` kaydını (rol veya `is_active` dahil) değiştirmesini engeller — aksi halde ikinci bir firma_admini, kurucu admin'i `operator`'e düşürüp firmayı tek başına ele geçirebilirdi.
- **`super_admin`'in company_id=NULL "hayalet" kullanıcı oluşturması engellendi:** `super_admin`'in kendisi `ASSIGNABLE_ROLES_BY_ADMIN` kısıtına tabi olmadığı için `POST /employees`'i çağırabiliyordu, ama `current_user.company_id` (super_admin için `None`) yeni kullanıcıya doğrudan atandığında `company_id=NULL` + `operator`/`teslimatci` rollü, hiçbir tenant'ta görünmeyen bozuk bir kayıt oluşuyordu. `create_employee` artık `current_user.company_id is None` ise `400` ile reddediyor.

### `company_id` Her Zaman `current_user`'dan Gelir

`POST /employees` request body'sinde `company_id` alanı **yoktur** (`EmployeeCreateRequest` şemasında bilerek tanımlanmamıştır). Yeni çalışanın `company_id`'si her zaman `current_user.company_id`'den atanır (`services/employee_service.py::create_employee`). Bu, `docs/multi-tenant-architecture.md`'deki "client input'a asla güvenme, tenant bilgisi her zaman kimlik doğrulanmış kullanıcıdan gelir" ilkesinin somut uygulamasıdır — aksi halde bir firma_admini, request body'ye başka bir `company_id` yazarak başka bir firmaya kullanıcı ekleyebilirdi (ciddi bir izolasyon ihlali).

**Aynı email ile ikinci bir çalışan oluşturma denemesi** (`(company_id, email)` unique constraint ihlali), artık `IntegrityError`'ın sızdığı bir `500` değil, anlamlı bir `409 Conflict` ("Bu e-posta adresi zaten kayitli.") döner (ADR-020).

### `GET /employees`, `GET/PATCH /employees/{id}`

Tümü `apply_tenant_scope` kullanır (`services/employee_service.py`); sadece kendi firmasının çalışanları görülür/güncellenir.

### Neden Hard Delete Yok

**Kullanıcı kayıtları asla silinmez, sadece `is_active=False` yapılır** (bkz. `docs/security-and-compliance.md`). `DELETE /employees/{id}` endpoint'i **yoktur ve olmayacaktır** — bu bilinçli bir tasarım kararıdır, denetim izini (audit trail) korumak içindir (kim ne zaman hangi siparişi oluşturdu gibi geçmiş kayıtlar, kullanıcı silinirse anlamsızlaşır/kaybolur).

### Kendi Kendini Pasifleştirme Engeli

Bir kullanıcı, kendi `id`'sine `PATCH /employees/{id}` ile `is_active=False` gönderemez — `400` hatası döner (`services/employee_service.py::update_employee`). Bu, bir kullanıcının yanlışlıkla (veya bir arayüz hatası sonucu) kendi hesabını kilitlemesini önler.

## Firma Bazlı Özel Rol — Karar (Bölüm 6)

Faz 6'da ertelenen "firma kendi özel rolünü tanımlayabilir mi?" sorusu Faz 9'da **kapsam dışı bırakılarak kapatılmıştır** (bkz. ADR-016 "Firma Bazlı Özel Rol — Faz 9'da Kapatıldı"). Gerekçe: proje tanımı 4 sabit rolle çalışıyor, gerçek bir ihtiyaç belirtilmemiş; YAGNI prensibi gereği spekülatif olarak inşa edilmemiştir. Gerçek bir müşteri talebi doğarsa ayrı bir faz olarak ele alınacaktır.

## Faz 10'a Not

CRM/ürün/stok/sipariş modülleri bu fazdaki `apply_tenant_scope` + `require_permission` desenini birebir takip edecek; her yeni modül için önce bu dosyadaki ve `docs/multi-tenant-architecture.md`'deki şablonlar kontrol edilecek. Özellikle: (1) tenant bilgisi (`company_id`) her zaman `current_user`'dan gelir, request body'den asla okunmaz, (2) yetki yükseltmesine izin verecek rol/izin atamaları için `ASSIGNABLE_ROLES_BY_ADMIN` benzeri açık bir izin listesi kullanılır, (3) hard delete yerine `is_active` toggle tercih edilir.
