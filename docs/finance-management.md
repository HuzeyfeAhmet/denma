# Finans Modülü (Faz 17)

Bu doküman, gelir/gider defterini (`FinanceEntry`), sipariş teslimatında otomatik gelir kaydını, özet/kasa sorgularını ve çifte kayıt önlemeyi açıklar.

## 1. `FinanceEntry` Şeması ve Önerilen Kategoriler

`TenantMixin`'den türer. `updated_at` **kullanılmaz** (kayıtlar değişmez — bkz. Bölüm 2).

| Alan | Tip | Açıklama |
|---|---|---|
| `entry_type` | String (`income`/`expense`) | Yön |
| `category` | String, NOT NULL | Serbest string; önerilen liste aşağıda |
| `amount` | `Numeric(10,2)`, `CHECK > 0` | Her zaman pozitif; yön `entry_type`'tan gelir. **Asla `float`** (ADR-025) |
| `entry_date` | Date, NOT NULL (default bugün) | `created_at`'ten farklı — geçmiş tarihli gider girilebilir (dünkü yakıt faturası bugün girilir). "Bugün" **UTC gün sınırına** göre belirlenir (`_today()`), sistemin geri kalanıyla (UTC `created_at`/`delivered_at`, Dashboard'un UTC "bugün" hesabı) tutarlı olsun diye — firma-yerel gün sınırı ileri bir iştir |
| `description` | String, nullable | Serbest metin |
| `reference_type` | String, nullable | Otomatik kayıtlar için (örn. `"order"`) |
| `reference_id` | UUID, nullable | İlgili kaydın id'si |
| `created_by_user_id` | UUID, FK → `users.id` | Kaydı giren kullanıcı |

**Önerilen kategoriler** (serbest string, ama tutarlılık için):
- Gelir: `order_revenue` (otomatik, sipariş geliri), `manual_income` (elle girilen diğer gelirler)
- Gider: `fuel` (yakıt), `salary` (maaş), `rent` (kira), `maintenance` (bakım), `other_expense` (diğer)

## 2. Neden Kayıtlar Düzenlenmez — Storno Mantığı

Finans kayıtları oluşturulduktan sonra **asla düzenlenmez veya silinmez**. Hatalı bir kayıt için, onu iptal eden ters yönlü bir **düzeltme (storno) kaydı** girilir (örn. yanlış girilmiş 100 TL'lik bir gider için, 100 TL'lik bir "düzeltme geliri" kaydı). Bu, standart muhasebe pratiğidir: defterin bütünlüğü ve denetlenebilirliği için geçmiş asla değiştirilmez, yalnızca yeni kayıtlarla düzeltilir. Bu yüzden `FinanceEntry`'de `updated_at` anlamsızdır ve API'de bir `PATCH`/`DELETE` endpoint'i yoktur.

## 3. `total_sales` vs `total_income` Farkı

- **`total_sales`** — yalnızca `category="order_revenue"` olan kayıtların toplamı. Yani teslim edilen siparişlerden gelen **satış cirosu**.
- **`total_income`** — `entry_type="income"` olan **tüm** kayıtların toplamı: satış cirosu (`order_revenue`) **artı** elle girilen diğer gelirler (`manual_income` vb.).

Örnek: gün içinde 100 TL sipariş geliri + 30 TL elle girilmiş başka gelir varsa → `total_sales=100`, `total_income=130`. Bu ayrım, "ne kadar sattık" (operasyonel) ile "toplam ne kadar para girdi" (finansal) sorularını ayırır.

## 4. Kasa Neden Kümülatif (Dönemsel Değil)

`get_cash_balance()`, `SUM(income) - SUM(expense)`'i **tüm zamanlar** üzerinden hesaplar (opsiyonel `as_of_date` ile o tarihe kadar). Gerekçe: "Kasa", firmanın **o an elindeki gerçek nakit pozisyonunu** temsil eder — bu doğası gereği kümülatiftir, bir döneme sığmaz. Dönemsel bakış (örn. "bu ayki gelir/gider") için `get_finance_summary(date_from, date_to)` kullanılır. İkisi farklı sorulara cevap verir ve karıştırılmamalıdır.

## 5. Otomatik Sipariş Geliri — Kritik Entegrasyon

Bir sipariş `DELIVERED` durumuna geçtiğinde (`order_service.update_order_status`), **aynı transaction içinde** otomatik bir gelir kaydı oluşur:

```python
elif target_status == OrderStatus.DELIVERED:
    order.delivered_at = _now()
    await finance_service.record_order_revenue(db, order, current_user)  # AYNI transaction
order.status = target_status
await db.commit()  # durum + gelir birlikte commit/rollback
```

`record_order_revenue`, siparişin tüm kalemlerinin `quantity * unit_price_snapshot` toplamını (yani **snapshot** fiyatı — güncel `Product.sales_price` değil, ADR-029) `order_revenue` kategorili bir gelir kaydı olarak yazar. Bu fonksiyon **kendi transaction'ını açmaz/commit etmez** — çağıran yönetir (Faz 13 `apply_stock_movement` deseniyle aynı). Bağımlılık tek yönlüdür: `order_service → finance_service` (asla tersi), böylece dairesel import olmaz.

## 6. Çifte Kayıt Önleme (Katmanlı Savunma)

Bir siparişin gelir kaydının yanlışlıkla iki kez oluşmasını önlemek için `(company_id, reference_type, reference_id)` üzerinde **kısmi unique index** vardır (`WHERE reference_type IS NOT NULL`) — bkz. `docs/architecture-decisions.md` **ADR-034**. Durum makinesi zaten `DELIVERED`'ı terminal ve tek yönlü yaptığı için (Faz 14) normal akışta çifte kayıt **zaten olamaz**; bu index bir **katmanlı savunma (defense in depth)** güvenlik ağıdır. Kısmi olması önemli: `reference_type IS NULL` olan manuel kayıtlar bu kısıta tabi değildir, yani aynı kategoriden istenildiği kadar manuel kayıt girilebilir (`tests/test_finance_no_double_entry.py`).

## 7. İzinler

Finans modülü **yalnızca `firma_admini`'ye** açıktır (`operator`'e `finance.*` verilmez — proje tanımı "Operatör: sadece sipariş yönetebilir"). `POST /finance/entries` → `finance.manage`; `GET /finance/entries|summary|cash-balance` → `finance.view`. Operatörün tüm finans uçlarında **403** aldığı `tests/test_finance_permissions.py`'de doğrulanır.

> **Önemli kapsam notu (dolaylı gelir kaydı):** `finance.manage`/`finance.view` izinleri sadece doğrudan finans endpoint erişimini kısıtlar; `order.manage` iznine sahip her rol, sipariş teslimatı yoluyla dolaylı olarak gelir kaydı oluşturabilir — bu kasıtlıdır. Yani bir `operator` bir siparişi `DELIVERED` yaptığında, `record_order_revenue` otomatik bir `order_revenue` gelir kaydı yazar (`created_by_user_id` o operatör olur). Operatör bu kaydı **göremez** (`GET /finance/*` → 403) ve elle finans kaydı **giremez** (`POST /finance/entries` → 403); yalnızca teslimat aksiyonunun doğal bir yan etkisi olarak sistemin otomatik gelir kaydını tetikler.

## Faz 18'e Not

Gün Sonu Raporu, bu fazdaki `get_finance_summary()` ve `get_cash_balance()` fonksiyonlarını `entry_date=bugün` (yani `date_from=date_to=bugün`) ile çağıracak; ayrıca Faz 14'ten toplam sipariş/iptal sayısını ve Faz 13'ten kalan stok özetini birleştirerek "tek tuşla gün sonu" raporunu üretecek. Finans verisi ve endpoint'leri bu fazda hazır; raporun kendisi (birleştirme + dışa aktarma) Faz 18'in işidir.
