# Acil Sipariş Sistemi (Faz 21)

Proje tanımındaki "Acil Sipariş" özelliği üç parçadan oluşur:

1. **Öncelik** — bir siparişin `normal` veya `urgent` olması (Faz 14'te `Order.priority` olarak kuruldu; sipariş oluştururken seçilebiliyordu).
2. **Üst sıraya alma** — acil siparişlerin listede/teslimat ekranında gerçekten en üstte görünmesi (bu faz).
3. **Alarm** — yeni bir acil sipariş için görsel/sesli uyarı (bu fazda yalnız **görsel**; tam bildirim Faz 22).

Faz 21, eksik kalan iki parçayı tamamlar: **gerçek sıralama garantisi** ve **sipariş sonrası öncelik değiştirme**.

---

## 1. Sıralama Garantisi (Bölüm 3)

Faz 15/19/20'de `GET /orders` ve `GET /orders/my-deliveries` veritabanının doğal sırasını (pratikte `created_at DESC`) döndürüyordu; öncelik yalnızca görsel bir rozetti ve sıralamayı **etkilemiyordu**. Proje tanımı ise "acil siparişler teslimat ekranında en üstte görünmelidir" diyor — bu bir **sıralama garantisi**, sadece renk değil.

`order_service.py`'deki her iki liste fonksiyonu (`list_orders`, `list_my_deliveries`) artık ortak bir sıralama anahtarı kullanır:

```python
_PRIORITY_SORT_KEY = case((Order.priority == OrderPriority.URGENT.value, 0), else_=1)
...
stmt.order_by(_PRIORITY_SORT_KEY, Order.created_at.asc())
```

Yani: önce tüm `urgent` siparişler (anahtar = 0), sonra tüm `normal` siparişler (anahtar = 1); her grubun **içinde** `created_at ASC` (en eski önce — teslimat için doğal FIFO).

**Neden enum/alfabetik sıraya güvenilmiyor:** Naif `ORDER BY priority DESC`, `"normal" < "urgent"` alfabetik gerçeğine dayanır ve `urgent`'ı tesadüfen öne alır. Değerler yeniden adlandırılırsa (`"acil"`, `"yuksek"`) veya üçüncü bir öncelik seviyesi eklenirse bu sessizce bozulur. Açık `CASE` ifadesi niyeti kodda görünür kılar ve tek yerde güncellenir (bkz. ADR-037).

---

## 2. Sipariş Sonrası Öncelik Değiştirme — `PATCH /orders/{id}/priority` (Bölüm 4)

Proje tanımı: "Firma panelden istediği siparişi Normal veya Acil olarak işaretleyebilir." Bu, siparişin **oluşturulduktan sonra** da aciliyetinin değiştirilebilmesi gerektiği anlamına gelir. Faz 14'teki genel `PATCH /orders/{id}` yalnızca `NEW`/`CONFIRMED` durumunda adres/not/`deliverer_id` düzenlemeye izin veriyordu ve `priority` bu listede **yoktu**.

- **Endpoint:** `PATCH /orders/{id}/priority`, gövde `{ "priority": "urgent" | "normal" }`.
- **Yetki:** `require_permission("order.manage")` — firma_admini/operator/super_admin. Teslimatçı bir siparişi acil/normal **yapamaz** (`test_order_priority_permissions`).
- **Durum kısıtı:** Öncelik değişikliği `NEW`, `CONFIRMED`, `PREPARING`, `OUT_FOR_DELIVERY` durumlarının **hepsinde** izinlidir; yalnız terminal durumlar (`DELIVERED`, `CANCELLED`) kilitlidir → 409 `ConflictError`.

### AÇIK KARAR: Neden Faz 14'teki genel edit-lock'tan farklı (daha geniş)?

Faz 14'ün genel düzenleme kilidi (`EDITABLE_STATUSES = {NEW, CONFIRMED}`) **adres/not** değişimi içindi: teslimat süreci başladıktan sonra (`PREPARING` ve sonrası) teslimat adresinin değişmesi, hazırlanan/yola çıkan siparişle tutarsızlık yaratır — bu yüzden kilitlenir.

Öncelik değişikliği ise **bilinçli olarak daha geniş** bir kural izler: bir sipariş **hazırlanırken** ya da **yoldayken** bile acil hale getirilip teslimat sırasında öne alınması gerçek bir iş senaryosudur (müşteri arar, "tüpüm bitti, acil lazım" der; sipariş çoktan `PREPARING`/`OUT_FOR_DELIVERY` olmuş olabilir). Öncelik değişikliği adres gibi fiziksel tutarlılığı bozmaz — yalnızca sıralamayı etkiler. Bu nedenle öncelik, terminal durumlar dışında her yerde değiştirilebilir.

Bu, Faz 14 edit-lock kararından **kasıtlı bir sapmadır** ve ayrı bir endpoint (`/priority`) ile genel `PATCH /orders/{id}`'den ayrı tutularak netleştirilmiştir.

---

## 3. "Alarm" — Bu Fazdaki Sınırlı Kapsam (Bölüm 5)

Tam bildirim sistemi (Faz 22) henüz kurulmadığı için, bu fazda "alarm" yalnızca **görsel** ele alınır:

- **Teslimatçı ekranı** (`DeliveryCard`, Faz 20): `urgent` siparişler için kırmızı kenarlık + `ring` + nabız (`animate-pulse`) animasyonlu "ACİL" rozeti.
- **Admin sipariş panosu** (`OrderCard` + `PriorityBadge`): kırmızı kenarlık/ring + nabız animasyonlu "● Acil" rozeti.
- **Sipariş detay sayfası**: "Acil Yap / Normal Yap" toggle butonu (`PATCH /orders/{id}/priority`), terminal durumlarda gizli.

### Faz 22'ye not

Gerçek zamanlı bildirim (yeni acil sipariş geldiğinde ses/push/canlı güncelleme, WebSocket) bu fazda **yapılmadı** — arayüz mevcut sayfa yenileme/polling mekanizmasına (Faz 16'daki AÇIK KARAR) dayanıyor. Faz 22 (Bildirim Sistemi) gerçek bir bildirim altyapısı kurarsa, buradaki görsel uyarıyı da o sisteme bağlayabilir. Ayrıca "önceliğe göre otomatik teslimatçı yeniden atama" proje tanımında yoktur ve bu fazın kapsamı dışındadır.

---

## Testler

`apps/backend/tests/` (gerçek PostgreSQL, `APP_ENV=test`):

- `test_order_priority_sort.py` — `GET /orders` ve `GET /orders/my-deliveries` `urgent`'ları gerçekten önce döndürüyor; aynı öncelik içinde `created_at ASC`.
- `test_order_priority_change.py` — `PATCH /priority` `NEW/CONFIRMED/PREPARING/OUT_FOR_DELIVERY`'de çalışıyor, `DELIVERED/CANCELLED`'da 409.
- `test_order_priority_isolation.py` — cross-tenant izolasyon (Firma B, Firma A'nın siparişinin önceliğini değiştiremez → 404).
- `test_order_priority_permissions.py` — teslimatçı 403, operator 200.
