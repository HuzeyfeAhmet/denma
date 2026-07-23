# Teslimatçı Sistemi (Faz 19)

Bu doküman, siparişlere teslimatçı atamayı, "benim teslimatlarım" görünümünü ve teslimatçının dar yetkili durum-geçiş kısıtını açıklar. Bu faz, `teslimatci` rolüne (Faz 6'dan beri var ama izinsiz) **ilk kez gerçek yetki** tanımlar.

## 1. Yeni İzinler (Yalnız `teslimatci`)

| İzin | Anlam |
|---|---|
| `delivery.view_own` | Kendine atanan siparişleri görebilir (`GET /orders/my-deliveries`) |
| `delivery.mark_delivered` | Kendine atanan, `OUT_FOR_DELIVERY` durumundaki bir siparişi `DELIVERED` yapabilir |

`firma_admini`/`operator`'ün mevcut `order.manage` izni **değişmedi** — zaten her şeyi yapabiliyorlar (teslimatçı ataması dahil). Migration: `e5f6a7b8c9d0`.

## 2. Atama Akışı — `PATCH /orders/{id}/assign-deliverer`

`require_permission("order.manage")` (firma_admini/operator). Body: `{"deliverer_id": UUID}`.

`assign_deliverer()` **atlanamaz bir doğrulama** yapar: `deliverer_id`, aynı firmada (`apply_tenant_scope`), **aktif** ve rolü **`teslimatci`** olan bir kullanıcı olmalıdır — aksi halde bir sipariş yanlışlıkla bir operatöre veya başka firmanın kullanıcısına "atanabilirdi" (400/422 `ValidationError`). Atama, **durum geçişinden ayrı** bir işlemdir: bir sipariş `NEW` durumundayken bile önceden (planlama amaçlı) teslimatçı atanabilir; atama siparişin durumunu değiştirmez.

## 3. Rol-Kapsamlı Durum Geçişi (Bu Fazın En Kritik Deseni)

`PATCH /orders/{id}/status` artık **iki** çağıran türüne açık:
- **Genel yöneticiler** (`firma_admini`/`operator`, `order.manage`): her geçişi yapabilir (mevcut davranış, değişmedi).
- **Teslimatçı** (`delivery.mark_delivered`): yalnız **kendine atanan** (`order.deliverer_id == current_user.id`) ve **`OUT_FOR_DELIVERY → DELIVERED`** geçişini yapabilir; başka hiçbir şey (iptal, ara geçiş, başkasının siparişi) yapamaz → `403 Forbidden`.

**İki katmanlı yetki:**
1. **Endpoint (kaba filtre):** `require_any_permission("order.manage", "delivery.mark_delivered")` — "bu ikisinden birine sahip değilsen hiç girme".
2. **Servis (ince-taneli asıl kısıt):** `order_service._authorize_status_change()` — satır-seviyesi sahiplik + tek geçiş kısıtı. Bu ikinci katman **her zaman servis fonksiyonunun içinde**, dependency'nin dışında yaşar.

```python
def _authorize_status_change(current_user, order, current_status, target_status):
    role_name = current_user.role.name
    if role_name == RoleName.TESLIMATCI:
        if order.deliverer_id != current_user.id:
            raise ForbiddenError("Bu siparis size atanmamis.")
        if not (current_status == OUT_FOR_DELIVERY and target_status == DELIVERED):
            raise ForbiddenError("Teslimatcilar sadece 'teslim edildi' islemini yapabilir.")
    elif role_name not in (FIRMA_ADMINI, OPERATOR, SUPER_ADMIN):
        raise ForbiddenError("Bu islem icin yetkiniz yok.")
```

Bu genel prensip (`require_permission` "genel erişim var mı", ek servis-içi kontrol "bu satıra/kapsama erişim var mı") `docs/multi-tenant-architecture.md`'ye "Rol-Kapsamlı Durum Geçişi" olarak eklendi — Faz 9'daki `ASSIGNABLE_ROLES_BY_ADMIN` kısıtıyla aynı felsefe.

Teslimatçı teslim ettiğinde, Faz 17'nin otomatik gelir kaydı da **aynı zincirde** tetiklenir (teslimat → `DELIVERED` → `record_order_revenue`); `created_by_user_id` teslimatçı olur. `tests/test_delivery_mark_delivered.py` bu regresyon zincirini doğrular.

## 4. `GET /orders/my-deliveries` — Çift Katmanlı Filtreleme

`require_permission("delivery.view_own")`. Sorgu **iki** filtre uygular:
1. `apply_tenant_scope` — firma (KIRMIZI ÇİZGİ, Faz 8).
2. `Order.deliverer_id == current_user.id` — sahiplik.

İkisi birlikte: biri unutulsa/atlansa diğeri güvenlik ağı olur. Varsayılan olarak yalnız `OUT_FOR_DELIVERY` durumundaki siparişler döner; `?include_delivered_today=true` ile teslimatçının **bugün** teslim ettikleri de (referans amaçlı, UTC gün sınırı) eklenir. Bir teslimatçı asla başka teslimatçının siparişini bu listede göremez (`tests/test_delivery_my_deliveries.py`).

## Faz 20'ye Not

Mobil teslimatçı ekranı, `GET /orders/my-deliveries` ile listeyi çeker, "Teslim Edildi" butonu `PATCH /orders/{id}/status` (body: `{"status": "delivered"}`) çağırır — bu fazda kurulan yetki kısıtı sayesinde frontend'in **ekstra bir güvenlik kontrolüne ihtiyacı yok**, backend zaten sahiplik/durum kısıtını uyguluyor (frontend kontrolleri yalnız UX içindir, Faz 15 prensibi).

## Faz 19.5'e Not

Sipariş detay sayfasına (Faz 15) bir "Teslimatçı Ata" kontrolü eklenecek (`PATCH /orders/{id}/assign-deliverer`'i çağıran, teslimatçı listesini `GET /employees?role=teslimatci` benzeri bir kaynaktan dolduran bir seçim). Ayrıca bir "Teslimatçılar" özet sayfası (her teslimatçının o anki aktif teslimat sayısı) düşünülebilir.
