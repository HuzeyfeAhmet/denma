# Stok Sistemi (Faz 13)

Bu doküman, Faz 13'te kurulan `StockMovement` denetim izini, `record_stock_movement()`'in eşzamanlılık güvenliğini (`FOR UPDATE` satır kilidi), negatif stok yasağını ve izin ayrımını açıklar.

## 1. `StockMovement` Şeması ve `reference_type`/`reference_id` Neden Generic

| Alan | Tip | Açıklama |
|---|---|---|
| `id`, `company_id`, `created_at` | — | `TenantScopedBase`'den (`updated_at` **kullanılmaz** — kayıtlar değişmezdir, bkz. Faz 11'deki `SubscriberNumberHistory` ile aynı felsefe) |
| `product_id` | UUID, NOT NULL, FK → `products.id` | Hangi ürün |
| `movement_type` | String (`"in"`/`"out"`) | Yön |
| `quantity` | Integer, NOT NULL, `CHECK > 0` | Her zaman pozitif — yön `movement_type` ile belirtilir |
| `previous_quantity` | Integer, NOT NULL | Hareket öncesi `stock_quantity` |
| `new_quantity` | Integer, NOT NULL | Hareket sonrası `stock_quantity` |
| `reference_type` | String, nullable | `"manual"`, `"order_fulfillment"`, `"initial_stock"` vb. |
| `reference_id` | UUID, nullable | İlgili kaydın id'si (varsa) |
| `note` | String, nullable | Serbest metin |
| `changed_by_user_id` | UUID, NOT NULL, FK → `users.id` | İşlemi yapan kullanıcı |

`previous_quantity`+`new_quantity` birlikte, geçmişte herhangi bir anda stoğun ne olduğunun migration'sız yeniden inşa edilebilmesini sağlar (her kaydın `new_quantity`'si bir sonraki kaydın `previous_quantity`'sine eşit olmalıdır — bir tutarlılık invariant'ı).

**`reference_type`/`reference_id` neden generic bir çift, `Order` tablosuna gerçek bir FK değil:** `Order` modeli bu fazda henüz yok (Faz 14'te gelecek). Eğer `StockMovement.order_id` diye gerçek bir FK sütunu yazılsaydı, bu bir **ileri referans (forward reference)** sorunu yaratırdı — henüz var olmayan bir tabloya işaret eden bir sütun. Bunun yerine `reference_type` (string) + `reference_id` (UUID, nullable) generic çifti kullanıldı — bu karar `docs/architecture-decisions.md`'de ayrı bir ADR olarak belgelenmiştir (bkz. ADR-027). Faz 14'te sipariş karşılama akışı bu alanları `reference_type="order_fulfillment"`, `reference_id=<order.id>` ile dolduracak; gerçek bir veritabanı FK constraint'i **olmayacak** (bilinçli bir esneklik/basitlik tercihi — bkz. ADR-027'deki tam gerekçe).

## 2. `FOR UPDATE` Satır Kilidi — Neden Atlanamaz

`record_stock_movement()`, ürün satırını `SELECT ... FOR UPDATE` ile kilitleyerek okur (`apply_tenant_scope(...).with_for_update()`). Bu, projenin ilk gerçek eşzamanlılık (concurrency) riskiyle karşılaştığı yerdir.

**Somut senaryo:** Bir üründen elde tam **1 adet** kaldığını düşünün. İki operatör (veya iki farklı sipariş süreci), aynı anda bu son adedi kendi işlemlerine düşürmeye çalışıyor:

- **Kilit OLMASAYDI:** İki istek de neredeyse aynı anda `stock_quantity=1`'i okur. İkisi de "1 - 1 = 0, yeterli stok var" diye düşünüp kendi güncellemesini yazar. Son yazan kazanır, ama her iki hareket kaydı da (`StockMovement`) veritabanına "previous_quantity=1, new_quantity=0" olarak girer — halbuki gerçekte sadece **bir tanesi** gerçek stoğu tüketebilirdi. Sonuç: `stock_quantity` veritabanında `0`'da kalabilir ama **iki farklı sipariş** "başarıyla" 1'er adet düştüğünü sanır — fiilen olmayan bir ürünü iki kez "sattınız" demektir. Daha kötü senaryolarda (üç+ eşzamanlı istek) `stock_quantity` doğrudan **negatife** düşebilir.
- **Kilit VARKEN:** İlk isteğin `SELECT ... FOR UPDATE`'i satırı kilitler. İkinci istek aynı satırı okumaya çalıştığında, PostgreSQL bu isteği **beklemeye alır** (bloklar) — birincinin transaction'ı `COMMIT` veya `ROLLBACK` olana kadar. Birincisi commit olduğunda (`stock_quantity=0`), ikinci istek artık güncel `0` değerini okur, `0 - 1 < 0` olduğu için `409 Conflict` ile reddedilir. Sonuç: tam olarak **bir** hareket başarılı olur, `stock_quantity` asla tutarsız bir değere düşmez.

Bu davranış `tests/test_stock_concurrency.py`'de `asyncio.gather` ile gerçek eşzamanlı istekler tetiklenerek **canlı olarak kanıtlanmıştır** — mock'lanmamış, gerçek PostgreSQL'e karşı çalışan bu fazın asıl kabul testidir.

## 3. Negatif Stok / Backorder Yasağı — ADR-028

Stok asla eksiye düşürülemez; mevcut stoktan fazla bir çıkış işlemi `409 Conflict` ile reddedilir, `stock_quantity` **değişmeden kalır** (transaction geri alınır — hiçbir `StockMovement` kaydı yazılmaz). Tam gerekçe için bkz. `docs/architecture-decisions.md` **ADR-028**. Özet: proje tanımında backorder/ön sipariş kavramı yok; bir su/tüp bayii fiziksel olarak stoğu olmayan bir ürünü teslim edemez — negatif bir "stok" sayısı hiçbir gerçek durumu temsil etmez, sadece bir muhasebe hatasıdır.

## 4. İzin Ayrımı: `stock.manage` vs `stock.read`

Faz 10/12'deki `customer.read`/`product.read` desenlerinden **farklı olarak**, bu fazda `operator` sadece okuma değil, **tam `stock.manage`** iznine de sahiptir:

| Endpoint | Gerekli İzin | Kim erişebilir |
|---|---|---|
| `POST /products/{id}/stock-movements` | `stock.manage` | operator, firma_admini |
| `GET /products/{id}/stock-movements` | `stock.read` | operator, firma_admini |

**Gerekçe:** Operatörün günlük operasyonun doğal bir parçası olarak mal kabul (giriş) ve sayım düzeltmesi/hasar-kayıp (çıkış) kaydedebilmesi gerekir — bu proje tanımındaki "operatör sipariş yönetebilir" günlük iş akışının bir parçasıdır (bkz. ADR-021'deki `customer.create` ile aynı sınıf gerekçe: operatör *bazı* yazma işlemlerini yapabilir, sadece tamamen salt-okunur değildir).

**Faz 6 seed data düzeltmesi:** Faz 6'da `operator`'e hatalı bir `stock.view` izni verilmişti (Faz 10/ADR-021 ve Faz 12/ADR-026'daki `product.view`/`customer.view` ile aynı sınıf, `resource.read` adlandırma kuralı netleşmeden yazılmış tutarsızlık). Bu, `d3f9a1c4b6e2` veri migration'ı ile düzeltildi: `stock.view` kaldırıldı, doğru adlandırılmış `stock.manage`/`stock.read` eklendi.

## 5. `POST /products/{id}/stock-movements` — `reference_type`/`reference_id` Neden Dışa Kapalı

`StockMovementCreateRequest` şemasında `reference_type`/`reference_id` **hiç tanımlı değildir** — bu endpoint her zaman `reference_type="manual"`, `reference_id=None` ile kayıt yazar. İstemci bu alanları POST gövdesine eklese bile (örn. sahte bir `reference_id` ile "order_fulfillment" görünümü vermeye çalışsa) Pydantic bilinmeyen alanları sessizce yok sayar, servis katmanına hiç ulaşmaz — bkz. `tests/test_stock_movement_in.py::test_reference_type_and_id_cannot_be_injected_from_api`. Bu alanlar **sadece** Faz 14'ün iç servis çağrısı (`record_stock_movement()`'in doğrudan Python fonksiyon çağrısı olarak, HTTP katmanını atlayarak) için vardır.

## Faz 14'e Not

Sipariş oluşturma/iptal akışı, `record_stock_movement(movement_type="out", reference_type="order_fulfillment", reference_id=order.id, ...)` çağıracak. Yetersiz stok durumunda (409) sipariş oluşturulamayacak, kullanıcıya bu net şekilde bildirilecek — sipariş akışı bu hatayı yakalayıp anlamlı bir mesaja çevirmelidir, ham 409'u olduğu gibi geçirmemelidir.

## Faz 16'ya Not

Dashboard'daki stok kartları hem `GET /products/low-stock` (Faz 12) hem bu fazdaki `GET /products/{id}/stock-movements` hareket geçmişini kullanabilir (örn. "son 7 günde en çok hareket gören ürünler" gibi bir özet için).
