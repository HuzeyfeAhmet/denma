# Ürün Yönetimi (Faz 12)

Bu doküman, Faz 12'de kurulan `Category`/`Product` modellerini, `Numeric`/`Decimal` fiyat kararını, `stock_quantity`'nin neden salt-okunur bırakıldığını, izin ayrımını ve `GET /products/low-stock` endpoint'ini açıklar.

## 1. `Category` Modeli

Opsiyonel, hafif bir gruplama katmanı. `TenantScopedBase`'den türer.

| Alan | Tip | Kısıt |
|---|---|---|
| `name` | String | `(company_id, name)` bileşik unique |
| `is_active` | Boolean | varsayılan `true` |

Bir ürünün kategorisi olmak **zorunda değildir** (`Product.category_id` nullable) — proje tanımında kategorisiz ürün (örn. tek bir "19L Damacana" ürünü olan küçük bir bayi) yaygın bir senaryo.

## 2. `Product` Modeli ve Para Alanları — Neden `Numeric`/`Decimal`, Neden Asla `Float`

`sales_price` ve `purchase_price` `Numeric(10, 2)` (veritabanı) / `Decimal` (Python, Pydantic) olarak tanımlanmıştır. `Float`/`float` **hiçbir parasal alanda kullanılmamıştır**. Tam gerekçe ve genel proje kuralı için bkz. `docs/architecture-decisions.md` **ADR-025**.

**Somut tehlike örneği:** Python'da kayan noktalı sayı aritmetiği şu şekilde davranır:

```python
>>> 0.1 + 0.2
0.30000000000000004
>>> 0.1 + 0.2 == 0.3
False
```

Bir bayi, günde yüzlerce "0.10 TL'lik yuvarlama farkı" içeren sipariş kalemi işlerse, bu mikro-hatalar birikip gün sonu raporundaki toplam tutarın gerçek kasa/banka mutabakatıyla uyuşmamasına yol açar — bu bir "SaaS'ta hoş görülebilir kozmetik hata" değil, **muhasebe/güven sorunudur**. `Decimal("0.1") + Decimal("0.2") == Decimal("0.3")` her zaman `True`'dur; bu yüzden proje genelinde her parasal alan `Decimal`/`Numeric` kullanır.

| Alan | Tip | Kısıt |
|---|---|---|
| `name` | String | `(company_id, name)` bileşik unique |
| `category_id` | UUID, nullable, FK → `categories.id` | Opsiyonel |
| `sales_price` | `Numeric(10,2)` | `>= 0` (hem Pydantic `ge=0` hem veritabanı `CheckConstraint` seviyesinde) |
| `purchase_price` | `Numeric(10,2)`, nullable | `>= 0` (girilirse) |
| `stock_quantity` | Integer | **salt-okunur bu fazda** — bkz. Bölüm 3 |
| `min_stock_level` | Integer | **düzenlenebilir**, varsayılan `0` |
| `is_active` | Boolean | varsayılan `true`, hard delete yok |

## 3. `stock_quantity` Neden Salt-Okunur — Faz 11'deki `subscriber_number`/`SubscriberNumberHistory` Deseniyle Paralellik

Faz 11'de `Customer.subscriber_number` alanı doğrudan serbestçe üzerine yazılabilir bir alan **değildi** — her değişiklik (`set_subscriber_number()` servis fonksiyonu üzerinden, `assigned`/`reassigned`/`removed` action'larıyla) ayrı bir `SubscriberNumberHistory` tablosuna kalıcı bir denetim izi olarak kaydedilmişti (bkz. `docs/subscriber-system.md`). Sebep: bir abone numarasının kimden kime, ne zaman geçtiğinin izlenebilir olması gerekiyordu — "şu an ne" tek başına yeterli değildi, "nasıl buraya gelindi" de gerekliydi.

`stock_quantity` için de **aynı mimari gerekçe** geçerlidir: bir ürünün stok miktarının "şu an kaç adet" bilgisi tek başına yeterli değildir — "bu miktara nasıl gelindi" (kaç adet girdi, kaç adet çıktı, hangi siparişten düştü, kim/ne zaman elle düzeltti) de izlenebilir olmalıdır. Bu yüzden Faz 12'de `stock_quantity` **bilinçli olarak** hiçbir API'den doğrudan yazılabilir bırakılmamıştır:

- `ProductCreateRequest`'te bu alan **hiç tanımlı değildir** — her yeni ürün `stock_quantity=0` ile başlar, istemci farklı bir değer gönderse bile (Pydantic bilinmeyen alanı sessizce yok sayar) hiçbir etkisi olmaz.
- `ProductUpdateRequest`'te bu alan **hiç tanımlı değildir** — `PATCH /products/{id}` gövdesine `stock_quantity` eklense bile servis katmanına hiç ulaşmaz, `product_service.update_product()` bu alanı okumaz/yazmaz.
- `models/product.py`'nin en üstünde, gelecekte bu modeli değiştirecek herkesin göreceği bir uyarı yorumu vardır.

Faz 11'in aksine, Faz 12'de henüz ayrı bir "StockMovement" (hareket) tablosu **kurulmamıştır** — bu, kasıtlı olarak Faz 13'e bırakılmıştır (bkz. `docs/phase-plan.md` Faz 13 notu). Bu fazda `stock_quantity` sadece "0'da donmuş, salt-okunur bir önbellek" durumundadır; Faz 13'ten sonra bu alan yine doğrudan API'den yazılamayacak, ama artık `stock_service.py`'nin `StockMovement` kayıtları üzerinden, transaction içinde güncellediği gerçek bir değer olacaktır.

`min_stock_level` ise bunun **tam tersi bir doğaya sahiptir**: bu bir stok hareketi değil, ürünün statik bir özelliğidir ("bu üründen kaç adetin altına düşülünce uyarılmalıyım"). Bu yüzden `min_stock_level` `ProductUpdateRequest`'te normal, düzenlenebilir bir alan olarak yer alır — `stock_quantity` ile karıştırılmamalıdır.

## 4. Migration

`63414f8c85d3_add_category_and_product_models.py`, bu projede **ikinci kez** gerçek `alembic revision --autogenerate` ile üretildi (ilki Faz 10'daki `Customer` migration'ıydı — artık PostgreSQL kalıcı olarak mevcut). Elle gözden geçirilerek `Numeric(precision=10, scale=2)` ve `ck_products_sales_price_non_negative` `CheckConstraint`'inin doğru üretildiği doğrulandı. `downgrade()` FK sırasına uygun şekilde önce `products` sonra `categories` tablosunu düşürüyor. Gerçek PostgreSQL 18'e karşı `upgrade head` → `downgrade base` → `upgrade head` tam döngüsü ve doğrudan `information_schema` sorgusuyla kolon tiplerinin (`numeric`, precision 10, scale 2) doğruluğu kanıtlandı.

`ac2e0d37d232_product_permissions.py` ayrı bir **veri** migration'ıdır (bkz. Bölüm 5) — Faz 9/10/11'deki köklü `_roles_table`/`_get_permissions`/`_set_permissions` desenini kullanır.

## 5. İzin Ayrımı: `product.read` vs `product.manage`

Faz 6 seed data'sında `operator` rolüne hatalı bir şekilde `product.view` verilmişti (Faz 10'daki `resource.read`/`resource.create`/`resource.manage` adlandırma kuralı henüz netleşmemişken yazılmıştı — bkz. ADR-021). Faz 12'de gerçek `GET /products` endpoint'i eklenince bu tutarsızlık düzeltildi: `ac2e0d37d232` veri migration'ı ile `operator`'den `product.view` kaldırıldı, `product.read` eklendi (bkz. ADR-026).

| Endpoint | Gerekli İzin | Kim erişebilir |
|---|---|---|
| `POST /categories` | `product.manage` | firma_admini |
| `GET /categories` | `product.manage` | firma_admini |
| `PATCH /categories/{id}` | `product.manage` | firma_admini |
| `POST /products` | `product.manage` | firma_admini |
| `GET /products` | `product.read` | operator, firma_admini |
| `GET /products/{id}` | `product.read` | operator, firma_admini |
| `GET /products/low-stock` | `product.read` | operator, firma_admini |
| `PATCH /products/{id}` | `product.manage` | firma_admini |
| `PATCH /products/{id}/deactivate` | `product.manage` | firma_admini |

Kategori yönetimi tamamen `product.manage`'e bağlıdır — operatörün kategori oluşturma/düzenleme ihtiyacı proje tanımında yok, sadece ürünleri görebilmesi (sipariş alırken) yeterli.

## 6. `GET /products/low-stock`

`stock_quantity <= min_stock_level AND is_active = true` koşuluyle, tenant-scoped bir liste döner. Yeni oluşturulan bir ürün `stock_quantity=0` ile başladığından, `min_stock_level > 0` verilen her yeni ürün otomatik olarak bu listeye girer — bu **beklenen** bir davranıştır (henüz hiç stok girişi yapılmamış bir ürün gerçekten "düşük stokta"dır).

## Faz 13'e Not

Bu fazda kasıtlı olarak eksik bırakılan tek şey `stock_quantity`'nin gerçek değerlerle güncellenmesidir. Faz 13 ("Stok Hareketleri"), `StockMovement` modelini ve `stock_service.py`'yi ekleyerek bu alanı transaction içinde senkronize edecek — `product_service.py::update_product()` bu alana asla dokunmayacaktır (bkz. `docs/phase-plan.md` Faz 13 notu).

## Faz 14'e Not — AÇIK KARAR: Fiyat Anlık Görüntüsü (Price Snapshot)

Sipariş kalemleri `Product.sales_price`'a nasıl referans verecek — sipariş anındaki fiyatın sipariş kalemine **kopyalanması (snapshot)** mı, yoksa `product_id` üzerinden `Product`'a **canlı referans** mı — bu fazda kasıtlı olarak karara bağlanmamıştır. Muhtemel doğru yaklaşım fiyat anlık görüntüsüdür (bir ürünün fiyatı sonradan değişse bile geçmiş siparişlerin tutarı sabit kalmalı), ama bu Faz 14'ün gerçek master promptu geldiğinde netleştirilecektir (bkz. `docs/phase-plan.md` Faz 14 notu, `CLAUDE.md` 4.7 "AÇIK KARAR'larda sessizce karar alınmaz").
