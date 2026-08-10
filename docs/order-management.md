# Sipariş Yönetimi (Faz 14)

Bu doküman, Faz 14'te kurulan `Order`/`OrderItem` modellerini, adres+fiyat snapshot kararını, sipariş durum makinesini, sipariş oluşturmanın stok entegrasyonunu ve iptaldeki stok iadesini açıklar. Bu faz, Müşteri (Faz 10), Ürün (Faz 12) ve Stok (Faz 13) modüllerinin ilk kez bir araya geldiği entegrasyon noktasıdır.

## 1. `Order` / `OrderItem` Şemaları

### `Order` (`orders` tablosu)

| Alan | Tip | Açıklama |
|---|---|---|
| `id`, `company_id`, `created_at`, `updated_at` | — | `TenantScopedBase`'den |
| `customer_id` | UUID, NOT NULL, FK → `customers.id` | Sipariş sahibi müşteri |
| `status` | String (enum) | `new`/`preparing`/`out_for_delivery`/`delivered`/`cancelled`, default `new` (ADR-042: `confirmed` kaldırıldı) |
| `priority` | String (enum) | `normal`/`urgent`, default `normal` (Faz 21 sadece davranış/UI ekleyecek) |
| `delivery_address` | String, NOT NULL | Müşterinin o anki adresinin **snapshot**'ı (bkz. Bölüm 2) |
| `note` | Text, nullable | Serbest sipariş notu |
| `deliverer_id` | UUID, nullable, FK → `users.id` | Teslimatçı — atama iş akışı Faz 19'da |
| `created_via` | String (enum) | `panel`/`phone_ai`, default `panel` (Faz 23+ AI için hazır) |
| `delivered_at` | timestamp, nullable | `delivered`'a geçince otomatik dolar |
| `cancelled_at` | timestamp, nullable | `cancelled`'a geçince otomatik dolar |

### `OrderItem` (`order_items` tablosu)

| Alan | Tip | Açıklama |
|---|---|---|
| `id`, `company_id`, `created_at` | — | `TenantScopedBase`'den (`updated_at` **kullanılmaz** — kalemler değişmez) |
| `order_id` | UUID, NOT NULL, FK → `orders.id` | Ait olduğu sipariş |
| `product_id` | UUID, NOT NULL, FK → `products.id` | Ürün |
| `quantity` | Integer, NOT NULL, `CHECK > 0` | Adet |
| `unit_price_snapshot` | `Numeric(10,2)`, NOT NULL | Sipariş anındaki `Product.sales_price`'ın **snapshot**'ı |

`line_total` (= `quantity * unit_price_snapshot`) veritabanında **ayrı bir sütun değildir** — her zaman hesaplanır (`OrderItem.line_total` property'si). Tek doğruluk kaynağı `quantity` ve `unit_price_snapshot`'tır; denormalize bir `line_total` sütunu tutarsızlık riski yaratırdı.

## 2. Adres + Fiyat Snapshot Kararı (ADR-029)

Hem `OrderItem.unit_price_snapshot` hem `Order.delivery_address`, sipariş oluşturulduğu andaki kaynak değerin **kopyasıdır** — canlı referans değil. Ürünün fiyatı (`PATCH /products/{id}`) veya müşterinin adresi (`PATCH /customers/{id}`) sonradan değişse bile, geçmiş siparişler etkilenmez.

**Gerekçe:** "Sipariş o gün ne olarak oluşturulduysa öyle kalmalı." Canlı referans olsaydı, bir ürünün fiyatı güncellenince geçmiş faturaların tutarı da değişir, teslim edilmiş bir siparişin adresi müşteri taşınınca geriye dönük bozulurdu — bu muhasebe (Faz 17) ve teslimat kayıtları için kabul edilemez. Bu, Faz 12'de bilinçli olarak Faz 14'e bırakılan AÇIK KARAR'ın cevabıdır (bkz. `docs/architecture-decisions.md` ADR-029). `test_order_price_snapshot.py` ve `test_order_address_snapshot.py` bunu canlı olarak kanıtlar.

## 3. Sipariş Durum Makinesi

`core/order_state_machine.py::ALLOWED_TRANSITIONS`:

**ADR-042 (2026-08-10) — esnek/opsiyonel hazırlık:** `confirmed` (Onaylandı) durumu kaldırıldı; hazırlık artık opsiyonel. `preparing` UI'da **"Hazırlanacak"** etiketiyle gösterilir.

```
        ┌──────────────────── cancelled (terminal) ────────────────────┐
        │                       ▲            ▲            ▲             │
        │                       │            │            │             │
      new ──────► preparing ──────► out_for_delivery ──► delivered (terminal)
        └──────────────────────────► ▲   (preparing atlanabilir)
```

- `new` doğrudan `preparing` **veya** `out_for_delivery`'ye geçebilir (hazırlık opsiyonel).
- Her durumdan (`delivered`/`cancelled` hariç) `cancelled`'a geçilebilir.
- Teslimat adımını atlamak YASAK: `new → delivered` / `preparing → delivered` → 409 (araya `out_for_delivery` girmeli).
- `delivered` ve `cancelled` **terminaldir** — hiçbir yere geçilemez.
- Geçersiz bir geçiş → `409 Conflict`, "Gecersiz durum gecisi: 'X' -> 'Y'".
- `delivered`'a geçişte `delivered_at = now()`, `cancelled`'a geçişte `cancelled_at = now()` otomatik set edilir.

Ayrıca `EDITABLE_STATUSES = {new}`: sadece bu durumda `PATCH /orders/{id}` ile adres/not/`deliverer_id` düzenlenebilir; `preparing` ve sonrası kilitlenir (hazırlık/teslimat süreci başlamış bir siparişin adresi değişmemeli) → 409 (bkz. `test_order_edit_lock.py`).

## 4. Sipariş Oluşturma Akışı — Stok Entegrasyonu

`POST /orders` → `order_service.create_order()`, **tek transaction** içinde:

1. `Customer`'ı `apply_tenant_scope` ile bul (yoksa 404).
2. `delivery_address` verilmemişse `customer.address`'i kopyala; o da yoksa 422 (adres zorunlu).
3. `Order`'ı `status=new` ile oluştur, `flush()` ile `order.id` al.
4. Her kalem için: `stock_service.apply_stock_movement(movement_type="out", reference_type="order_fulfillment", reference_id=order.id)` çağrılır. Bu, Faz 13'ten gelen `FOR UPDATE` satır kilidini ve yetersiz stokta 409 mantığını içerir. Kilitlenen `Product`'ın `sales_price`'ı `OrderItem.unit_price_snapshot`'a kopyalanır.
5. `OrderItem` kayıtları eklenir.
6. Tek `commit`.

**Kritik — kısmi başarısızlıkta tam rollback:** Herhangi bir kalemde stok yetersizse (veya başka bir hata), `except` bloğunda `db.rollback()` çağrılır ve **hiçbir** `Order`/`OrderItem`/`StockMovement` kaydı kalmaz, hiçbir ürünün stoğu düşmez. "Bazı kalemleri düşülmüş, bazıları düşülmemiş yarı sipariş" durumu **asla oluşmaz** (bkz. `test_order_create_partial_failure.py`).

**Neden `record_stock_movement` değil `apply_stock_movement`:** Faz 13'ün `record_stock_movement()`'ı kendi içinde `commit` eder — bu, sipariş oluşturmada her kalemden sonra commit anlamına gelirdi ve sonraki bir kalemin yetersiz stoğu, önceki kalemlerin düşümünü geri alamazdı. Bu yüzden Faz 13'te commit **etmeyen** bir `apply_stock_movement()` yardımcısı ayrıldı; `record_stock_movement()` onu çağırıp commit eder (manuel endpoint için), `create_order()` ise onu çağırıp tüm kalemlerden sonra bir kez commit eder (atomik sipariş için).

**Hata mesajı netliği:** Yetersiz stokta 409 mesajı hangi ürünün, kaç adet istendiğini ve mevcut stoğu içerir (örn. `"Yetersiz stok: '19L Damacana' urununden 99 adet cikis istendi ama mevcut stok 3."`) — kullanıcı/AI hangi ürünü çıkarması/azaltması gerektiğini bilir.

## 5. İptal Akışında Stok İadesi

Bir sipariş `cancelled`'a geçirildiğinde (hangi ara durumdan olursa olsun), tüm kalemleri için stok **geri yüklenir**: her `OrderItem` için `apply_stock_movement(movement_type="in", reference_type="order_cancellation", reference_id=order.id)` çağrılır (çünkü stok, sipariş `new` olarak oluşturulurken zaten düşülmüştü). Bu da tek transaction içindedir; `cancelled_at` set edilir. `test_order_cancellation_restores_stock.py` hem `new`'den hem `preparing`'den iptalde stoğun tam geri geldiğini kanıtlar.

## 6. İzinler

Proje tanımında "Operatör: sadece sipariş yönetebilir" dendiği için `operator`, `order.create`/`order.read`/`order.manage` üçünün de tamamına sahiptir (müşteri/ürün modüllerindeki read-only kısıtının aksine — `stock.manage` ile aynı desen). Migration `a1b2c3d4e5f6`.

| Endpoint | İzin |
|---|---|
| `POST /orders` | `order.create` |
| `GET /orders` (filtreler: `status`, `customer_id`, `priority`, tarih aralığı, sayfalama) | `order.read` |
| `GET /orders/{id}` (kalemleriyle) | `order.read` |
| `PATCH /orders/{id}` (adres/not/deliverer, sadece new) | `order.manage` |
| `PATCH /orders/{id}/status` | `order.manage` |

## Faz 15'e Not

Sipariş paneli bu fazdaki `GET /orders` filtrelerini (`status`, `priority`) doğrudan kullanacak; `PATCH /orders/{id}/status` panelin durum güncelleme butonlarının arkasındaki endpoint olacak. Durum makinesinin kuralları (geçerli geçişler) panelde hangi butonların aktif olacağını belirleyecek.

## Faz 17'ye Not (Finans Modülü)

Finans/ciro hesaplamaları, `delivered` durumundaki siparişlerin `OrderItem.unit_price_snapshot * quantity` (yani `line_total`) toplamları üzerinden yapılacak — `Product.sales_price`'ın **güncel** değeri değil, **snapshot** kullanılacak (ADR-029). Bu, fiyat sonradan değişse bile geçmiş cironun sabit kalmasını garanti eder.

## Faz 19'a Not (Teslimatçı Sistemi)

`Order.deliverer_id` alanı bu fazda tanımlı ama atama iş akışı (kim kime nasıl atanır, teslimatçının SADECE kendi siparişlerini görmesi) Faz 19'da (Teslimatçı Sistemi) kurulacak. Not: `teslimatci` rolündeki eski `order.view` izni bu fazda bilinçli olarak `order.read`'e dönüştürülMEDİ — teslimatçının tüm firma siparişlerini değil sadece kendi atanmış siparişlerini görmesi gerektiği için, bu izin teslimatçı sistemi fazında ayrıca ele alınacak (bkz. migration `a1b2c3d4e5f6` notu).

## Faz 21'e Not (Acil Sipariş Sistemi)

`Order.priority` alanı (`normal`/`urgent`) bu fazda tanımlı ve `GET /orders?priority=urgent` ile filtrelenebiliyor; acil sipariş UI/davranışı (listede üstte gösterme, görsel alarm) Faz 21'de eklenecek — **şema değişikliği gerekmeyecek**.
