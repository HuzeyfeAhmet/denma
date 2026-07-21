# Abone Sistemi (Faz 11)

Bu doküman, Faz 11'de kurulan abone numarası atama/devretme/kaldırma mekanizmasını, `SubscriberNumberHistory` denetim izini ve `GET /customers/search`'ün genişletilmiş arama önceliğini açıklar.

## `Customer.subscriber_number` Şeması

| Alan | Tip | Kısıt |
|---|---|---|
| `subscriber_number` | String | **nullable** — proje tanımı "her müşterinin bir abone numarası olabilir" diyor, zorunlu değil |

Bileşik unique: **`(company_id, subscriber_number)`** — ama **`NULL` değerler bu kısıta tabi değildir**. Bu, PostgreSQL'in (ve SQL standardının) doğal davranışıdır: bir unique constraint, `NULL` değerleri birbirinden farklı kabul eder, yani aynı firmada `subscriber_number=NULL` olan sınırsız sayıda müşteri olabilir — bu bir hata değil, bilinçli ve beklenen bir durumdur (bkz. `tests/test_subscriber_null_uniqueness.py`).

Ayrı bir index eklenmedi — `(company_id, subscriber_number)` unique constraint'inin oluşturduğu index, arama sorgusunun (company_id + subscriber_number eşitliği) dayandığı şeklin aynısıdır.

## `SubscriberNumberHistory` Modeli — Neden Ayrı Bir Tablo

Bir abone numarası zaman içinde bir müşteriden alınıp başka bir müşteriye atanabilir (örn. eski abone taşınır, yeni sakin aynı numarayı devralır). **Bu geçişin ne zaman, kimden kime, kim tarafından yapıldığının kalıcı kaydı gerekir** — bu proje tanımındaki "abone geçmişi" gereksinimidir. `Customer` üzerinde tek bir alan (örn. `previous_subscriber_number`) bu geçmişi tutamaz; sadece son durumu bilir, tam geçmişi değil.

| Alan | Tip | Açıklama |
|---|---|---|
| `id`, `company_id`, `created_at` | — | `TenantScopedBase`'den (`updated_at` bu tabloda **kullanılmaz** — kayıtlar değişmezdir/immutable) |
| `subscriber_number` | String, NOT NULL | Bu kaydın konu olduğu numara |
| `customer_id` | UUID, nullable, FK → `customers.id` | Bu kaydın **anındaki** sahibi; kaldırılmış/elden çıkmışsa `NULL` |
| `action` | String (`assigned`/`reassigned`/`removed`) | İşlem türü |
| `previous_customer_id` | UUID, nullable, FK → `customers.id` | `reassigned`/`removed` durumunda önceki sahip |
| `changed_by_user_id` | UUID, NOT NULL, FK → `users.id` | İşlemi yapan kullanıcı |
| `note` | String, nullable | Serbest metin not |

## Atama/Devretme Akışı — Adım Adım

`PATCH /customers/{id}/subscriber-number` → `services/customer_service.py::set_subscriber_number()`:

1. **`subscriber_number=null` gönderilirse (kaldırma):** müşterinin mevcut numarası varsa kaldırılır, `action="removed"` kaydı yazılır (`customer_id=null`, `previous_customer_id=<müşteri>`). Numarası zaten yoksa no-op.
2. **Yeni bir numara gönderilirse ve kimseye atanmamışsa:** doğrudan atanır, `action="assigned"` kaydı yazılır.
3. **Yeni bir numara gönderilirse ve başka bir müşteriye atanmışsa:**
   - `force_reassign=false` (varsayılan) → **`409 Conflict`**, "Bu abone numarası zaten `<müşteri adı>`'na atanmış, devretmek için `force_reassign=true` gönderin" — kazara üzerine yazmayı önler.
   - `force_reassign=true` → devir gerçekleşir: eski sahipten numara düşürülür, **iki ayrı history kaydı** yazılır:

### Örnek: Devir (`force_reassign=true`)

`AB-9001` numarası "Eski Sakin"den alınıp "Yeni Sakin"e devredildiğinde:

```json
// Eski Sakin'in gecmisinde (2. kayit) — "elden cikti"
{"subscriber_number": "AB-9001", "customer_id": null, "action": "reassigned", "previous_customer_id": "<eski-sakin-id>"}

// Yeni Sakin'in gecmisinde (1. kayit) — "devraldi"
{"subscriber_number": "AB-9001", "customer_id": "<yeni-sakin-id>", "action": "reassigned", "previous_customer_id": "<eski-sakin-id>"}
```

`GET /customers/{eski-sakin-id}/subscriber-history` çağrıldığında sadece **kendi** kaydı (`customer_id=eski-sakin-id` olan `assigned` + `customer_id=null, previous_customer_id=eski-sakin-id` olan `reassigned`) döner — yeni sahibin kaydı (`customer_id=yeni-sakin-id`) **karışmaz**. Bu ayrım, `list_subscriber_history()`'nin sorgusunda özellikle önemlidir: sadece `previous_customer_id == X` ile filtrelemek YANLIŞ olurdu, çünkü devrin iki kaydı da aynı `previous_customer_id` değerini taşır — `customer_id IS NULL` şartı eklenerek yeni sahibin kaydı hariç tutulur.

**Tenant izolasyonu (kritik):** Hem hedef müşteri hem numaranın mevcut sahibi `apply_tenant_scope` ile aranır — bir firma, başka bir firmanın müşterisinden numara "çalamaz". Aynı abone numarası string'i farklı firmalarda **bağımsız olarak** var olabilir (`(company_id, subscriber_number)` unique'i firma bazlıdır — tıpkı telefon numaraları gibi, bkz. `docs/customer-management.md`). Bu, `tests/test_subscriber_isolation.py`'de canlı olarak kanıtlanmıştır.

## `GET /customers/search` — Öncelik Sırası

- `GET /customers/search?phone=...` — Faz 10'daki mevcut davranış.
- `GET /customers/search?subscriber_number=...` — yeni, aynı mantıkla ama `subscriber_number` ile arar.
- **İkisi birden gönderilirse `subscriber_number` önceliklidir.** Gerekçe: proje tanımındaki AI akışı önce abone numarasını soruyor ("Abone numaranızı söyleyebilir misiniz?") — bu, arayan telefon numarasına göre daha kesin bir eşleşmedir (bir müşteri farklı bir telefondan arayabilir, ama abone numarası değişmez). Kodda açık bir `if subscriber_number: ... elif phone: ...` sırasıyla yazılmıştır (`api/customers.py::search_customer`).
- **İkisi de gönderilmezse → `400 Bad Request`**, "en az bir arama parametresi gerekli".

## Faz 26-27'ye Not

AI'ın `ASK_SUBSCRIBER_NUMBER` state'i bu fazdaki `GET /customers/search?subscriber_number=...` endpoint'ini çağıracak; numara bulunamazsa AI, `phone` (arayan numarası) ile fallback arama yapabilir — bu fallback mantığı Faz 26-27'de tasarlanacak, bu fazda sadece endpoint hazırlanmıştır. Servis-to-servis kimlik doğrulama (ADR-022, Faz 10) bu endpoint için de geçerlidir.
