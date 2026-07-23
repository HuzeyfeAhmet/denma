# Multi-Tenant Mimarisi ve Yetkilendirme (Faz 8)

Bu doküman, `CLAUDE.md`'deki "Multi-Tenant Güvenlik Kuralı" (kırmızı çizgi) kuralının kod seviyesindeki uygulamasını açıklar: `TenantMixin` (Faz 6), `apply_tenant_scope` (bu faz) ve `require_permission` (bu faz) üçlüsü birlikte nasıl çalışır, ve Faz 9'dan itibaren yazılacak her repository/servis fonksiyonunun uyması gereken zorunlu desen nedir.

## Üçlü Nasıl Birlikte Çalışır

1. **`TenantMixin`** (`core/base_model.py`, Faz 6) — `Company` hariç her domain modeline `company_id` (FK → `companies.id`) alanını dayatır. Bu, veritabanı şemasındaki temeldir.
2. **`apply_tenant_scope`** (`core/tenant.py`, Faz 8) — bir SQLAlchemy `select()` ifadesine otomatik `.where(model.company_id == current_user.company_id)` ekler. Bu, sorgu katmanındaki uygulamadır.
3. **`require_permission`** (`core/dependencies.py`, Faz 8) — bir endpoint'e erişimi, kullanıcının rolündeki (`Role.permissions`, Faz 6 seed data) izin listesine göre kısıtlar. Bu, endpoint katmanındaki uygulamadır.

Üçü birlikte: `TenantMixin` verinin *sahibini* işaretler, `apply_tenant_scope` sorgunun *sadece sahibinin verisini* döndürmesini garanti eder, `require_permission` de o sorguya *kimin erişebileceğini* kısıtlar.

## Yeni Repository/Servis Fonksiyonu Yazma Şablonu (Faz 9+ için ZORUNLU)

```python
# YANLIŞ — company_id filtresi elle yazılmış, apply_tenant_scope kullanılmamış:
async def list_orders_WRONG(db: AsyncSession, current_user: User) -> list[Order]:
    stmt = select(Order).where(Order.company_id == current_user.company_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


# DOĞRU — apply_tenant_scope kullanılıyor:
async def list_orders(db: AsyncSession, current_user: User) -> list[Order]:
    stmt = apply_tenant_scope(select(Order), Order, current_user)
    result = await db.execute(stmt)
    return list(result.scalars().all())
```

Fark küçük görünebilir ama önemlidir: `apply_tenant_scope`, `model`'in `TenantMixin`'den türediğini **runtime'da doğrular** (türemiyorsa `TypeError` fırlatır — örn. biri yanlışlıkla `Company` modeliyle çağırırsa hemen patlar), ve Super Admin/`allow_cross_tenant` mantığını tek bir merkezi yerden yönetir. Elle yazılan `where(Model.company_id == ...)` bu garantilerin hiçbirini vermez ve gelecekte biri bu filtreyi unutursa (örn. yeni bir endpoint'te) hiçbir şey bunu yakalamaz.

**Alternatif — `TenantAwareRepository` miras alma:**

```python
class OrderRepository(TenantAwareRepository):
    model = Order


repo = OrderRepository(db, current_user)
orders = await repo.list_all()   # otomatik olarak apply_tenant_scope kullanır
order = await repo.get_by_id(order_id)
```

## Super Admin'in Bilinçli Cross-Tenant Sorgusu

Varsayılan davranış (Super Admin dahil) her zaman filtrelemektir — bu güvenli taraftır. Bir Super Admin panelinin (Faz 9 sonrası) gerçekten tüm firmaların verisini görmesi gerektiği tek durumda, `allow_cross_tenant=True` **bilinçli olarak** geçilir:

```python
# Sadece gercek bir Super Admin-only endpoint'te, bilincli olarak:
async def list_all_companies_orders_for_super_admin(
    db: AsyncSession, current_user: User
) -> list[Order]:
    if current_user.role.name != "super_admin":
        raise ForbiddenError("Bu islem sadece super_admin icin.")

    stmt = apply_tenant_scope(select(Order), Order, current_user, allow_cross_tenant=True)
    result = await db.execute(stmt)
    return list(result.scalars().all())
```

`allow_cross_tenant=True` asla varsayılan değer olarak bırakılmaz; her kullanımı code review'da özellikle gerekçelendirilmelidir.

## İzin Anahtarları Referansı (Faz 6 Seed Data)

`require_permission("...")` ile kullanılabilecek izin anahtarları, Faz 6'da seed data olarak eklenen 4 sistem rolünün `permissions` alanlarından gelir (bkz. `docs/data-model.md` "Seed Data"):

| Rol | `permissions` |
|---|---|
| `super_admin` | `["*"]` — ayrıca `require_permission` içinde her zaman geçer (permission listesine bakılmaksızın, açık kod) |
| `firma_admini` | `employee.manage`, `product.manage`, `stock.manage`, `customer.manage`, `order.manage`, `driver.manage`, `finance.view`, `ai_settings.manage` |
| `operator` | `order.manage`, `customer.manage`, `product.view`, `stock.view` |
| `teslimatci` | `order.view`, `delivery.manage` |

Yeni bir izin anahtarı gerektiğinde, önce ilgili rolün `permissions` JSONB alanına bir migration ile eklenir, sonra `require_permission("yeni.izin")` ile endpoint korunur.

## Faz 9'a Not

Her yeni endpoint yazılırken önce bu dosyadaki şablon kontrol edilecek; `apply_tenant_scope` kullanmayan bir sorgu code review'da reddedilir. Bu, `CLAUDE.md`'deki "Uygulama Katmanı Zorunluluğu" maddesiyle desteklenir.

## Enforcement Sertleştirmesi (ADR-020)

Faz 9 sonrası yapılan bir kod incelemesi, `apply_tenant_scope`'un "convention" ile (yani sadece geliştiricinin onu çağırmayı hatırlamasıyla) uygulanmasının tek başına yeterli bir güvence olmadığını ortaya çıkardı. İki ek katman eklendi:

1. **Statik tip güvencesi — `TenantScopedBase`:** `core/base_model.py`'deki `TenantScopedBase(Base, TenantMixin)`, `apply_tenant_scope`'un `ModelT` TypeVar'ının bağlandığı tiptir (`Base` değil). `User`, `Role` gibi tüm tenant-scoped modeller artık `(Base, TenantMixin)` yerine `TenantScopedBase`'i miras alır. Sonuç: `apply_tenant_scope(stmt, Company, ...)` gibi yanlış bir çağrı — `Company`'nin `company_id`'si olmadığı için — artık runtime'da bir `TypeError` beklemek yerine, **statik tip kontrolünde (mypy/pyright)** yakalanabilir hale gelir. Runtime `TypeError` kontrolü savunma-derinliği olarak hâlâ yerinde durur.
2. **CI reflection testi:** `apps/backend/tests/test_tenant.py::test_every_concrete_model_except_company_inherits_tenant_mixin`, `Base.registry.mappers` üzerinde gezinip `Company` dışındaki her concrete model'in `TenantMixin`'den türediğini doğrular. Yeni bir model eklenip `TenantScopedBase`/`TenantMixin` unutulursa, bu test **her `pytest` çalıştırmasında** kırmızı yanar — kural artık sadece bir yorum satırı değil, otomatik doğrulanan bir invaryanttır.

**Bilinçli olarak yapılmayan bir sertleştirme:** SQLAlchemy `do_orm_execute` event listener ile session seviyesinde "her `TenantMixin` sorgusu `company_id` filtresi içermek zorunda" kuralını runtime'da global olarak dayatmak değerlendirildi ama bu turda uygulanmadı — mimari karmaşıklığı ve login öncesi (`Company`/`Role` sorguları gibi) meşru filtresiz sorguları yanlışlıkla kırma riski, mevcut kazanca göre orantısız bulundu. İleride ihtiyaç doğarsa ayrı bir AÇIK KARAR olarak ele alınabilir.

## Rol-Kapsamlı Durum Geçişi (Faz 19)

`require_permission("...")` (ve `require_any_permission(...)`) dependency'si tek bir soruya cevap verir: **"Bu kullanıcının bu endpoint'e genel erişimi var mı?"** Bazı durumlarda bu yeterli değildir — ek, **satır-seviyesi** bir sahiplik/kapsam kontrolü gerekir. Bu ikinci katman **her zaman servis fonksiyonunun içinde**, dependency'nin dışında yaşar.

Somut örnek (Faz 19, `order_service._authorize_status_change`): `PATCH /orders/{id}/status` hem `order.manage` (firma_admini/operator) hem `delivery.mark_delivered` (teslimatci) sahiplerine açıktır (kaba filtre: `require_any_permission("order.manage", "delivery.mark_delivered")`). Ama bir teslimatçı, endpoint'e girebilse bile:
- yalnız **kendine atanan** siparişi (`order.deliverer_id == current_user.id`), ve
- yalnız **`OUT_FOR_DELIVERY → DELIVERED`** geçişini

yapabilir; başka her şey `403 Forbidden`. Bu ince-taneli kısıt endpoint dependency'sinde ifade edilemez (siparişin durumuna ve `deliverer_id`'sine bağlı, yani veriyi yükledikten sonra kontrol edilebilir) — bu yüzden servis fonksiyonunun içinde uygulanır.

**Genel prensip:** "Bu endpoint'e girebilir mi?" → dependency (`require_permission`). "Bu **spesifik satıra/işleme** izni var mı?" → servis fonksiyonu içi kontrol. İkincisi, Faz 9'daki `ASSIGNABLE_ROLES_BY_ADMIN` (bir admin'in atayabileceği roller) ve Faz 11'deki tenant-scoped abone devri kısıtıyla aynı felsefedir. Tam açıklama: `docs/delivery-system.md` Bölüm 3.
