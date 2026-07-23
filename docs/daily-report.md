# Gün Sonu Raporu (Faz 18)

Bu doküman, "tek tuşla gün sonu raporu" (`DailyReport`) sistemini açıklar: nasıl oluşturulur, Dashboard'dan (Faz 16) farkı, yeniden oluşturma (upsert) davranışı ve stok snapshot'ının neden donmuş olduğu.

## 1. `DailyReport` Şeması

`TenantMixin`'den türer. `(company_id, report_date)` unique — bir güne ait tek rapor.

| Alan | Tip | Açıklama |
|---|---|---|
| `report_date` | Date, NOT NULL | Raporun ait olduğu gün (`(company_id, report_date)` unique) |
| `total_order_count` | Integer | O gün **oluşturulan** sipariş sayısı (`created_at`, tüm durumlar) |
| `delivered_order_count` | Integer | O gün **teslim edilen** (`delivered_at`, status=delivered) |
| `cancelled_order_count` | Integer | O gün **iptal edilen** (`cancelled_at`, status=cancelled) |
| `total_sales` | `Numeric(10,2)` | O günün `order_revenue` toplamı (Faz 17) |
| `total_income` | `Numeric(10,2)` | O günün tüm gelirleri |
| `total_expense` | `Numeric(10,2)` | O günün tüm giderleri |
| `net` | `Numeric(10,2)` | `total_income - total_expense` |
| `remaining_stock_snapshot` | JSONB | Rapor anındaki aktif ürünlerin donmuş stok görüntüsü: `[{"product_id","product_name","stock_quantity"}, ...]` |
| `generated_at` | timestamp | Raporun üretildiği an |
| `generated_by_user_id` | UUID FK → users.id | Raporu üreten kullanıcı |

Para alanları **`Numeric`/`Decimal`** (asla float, ADR-025). Gün sınırı **UTC**'ye göre belirlenir (finans/Dashboard ile tutarlı) — sipariş sayımları `created_at`/`delivered_at`/`cancelled_at`'in UTC gününe göre yapılır.

## 2. Dashboard'dan (Faz 16) Farkı — "Canlı" vs "Dondurulmuş Kayıt"

Bu ikisi **aynı görünen ama farklı amaçlı** araçlardır:

| | Dashboard (Faz 16) | Gün Sonu Raporu (Faz 18) |
|---|---|---|
| Veri | **Canlı** — her sayfa açılışında yeniden hesaplanır | **Dondurulmuş** — "kapatıldığı" andaki rakamlar saklanır |
| Depolama | Hiç saklanmaz (sorgu zamanında) | `daily_reports` tablosunda kalıcı kayıt |
| Amaç | Anlık operasyonel durum ("şu an ne durumdayız") | Muhasebe kaydı ("o gün böyle kapandı") |
| Stok | Anlık `stock_quantity` | Rapor anındaki **donmuş** snapshot |

Muhasebede günün kasasının kapatılması gibi düşünün: Dashboard "şu anki kasa"yı gösterir; Gün Sonu Raporu "günü kapattığımızda kasada şu vardı" kaydını dondurur. Bir raporu sonradan açtığınızda, o günkü rakamları görürsünüz — bugünkü canlı durumu değil.

## 3. Yeniden Oluşturma (Upsert) Davranışı

Aynı gün için rapor **birden fazla kez** "kapatılabilir". Her `POST /reports/daily`, o gün için mevcut kaydı **üzerine yazar** (upsert); tarihsel "saat 17'de böyleydi" versiyonlaması bu fazda **yoktur** (bkz. `docs/architecture-decisions.md` **ADR-035**). Gerekçe: MVP aşamasında geç giren bir gider/düzeltme, günün yeniden kapatılmasını gerektirebilir; tam versiyonlama şimdilik gereksiz karmaşıklıktır. `(company_id, report_date)` unique constraint'i "bir güne tek rapor" invariant'ını garanti eder.

## 4. `remaining_stock_snapshot` Neden Tarihe Bağlı Değil

Diğer alanlar (`total_sales`, sipariş sayıları) `report_date` gününe **bağlıdır** — o günün verisini toplar. Ama "kalan stok" doğası gereği **tarihsel değil, anlıktır**: stok bir gün boyunca birikmez, o anki envanterin bir fotoğrafıdır. Bu yüzden `remaining_stock_snapshot`, rapor üretildiği **andaki** tüm aktif ürünlerin stok durumunu JSONB olarak **dondurur**. Rapordan sonra stok değişse bile (mal kabul, satış), geçmiş raporun snapshot'ı **değişmez** — çünkü o, "günü kapattığımızda depoda şu vardı" kaydıdır. Bu davranış `tests/test_daily_report_stock_snapshot.py`'de kanıtlanır (rapor sonrası stok değiştirilir, geçmiş rapor snapshot'ı sabit kalır).

## 5. Endpoint'ler ve İzinler

Gün sonu raporu finans verisi içerdiği için **yalnızca `firma_admini`'ye** açıktır (Faz 17 finans kısıtıyla tutarlı; `operator`'e `report.*` verilmez — `tests/test_daily_report_permissions.py`).

| Endpoint | İzin | Davranış |
|---|---|---|
| `POST /reports/daily?date=YYYY-MM-DD` | `report.manage` | Raporu oluşturur/yeniden oluşturur (date yoksa bugün, UTC), tam raporu döner |
| `GET /reports/daily/{date}` | `report.view` | O günün raporunu döner; **yoksa 404** (otomatik oluşturmaz) |
| `GET /reports/daily` | `report.view` | Tarih aralığı filtresiyle geçmiş raporları listeler (sayfalanmış) |

**`GET` neden otomatik oluşturmaz:** "Tek tuşla kapatma" **bilinçli bir eylem** olmalıdır — bir günü GET etmek sessizce arka planda kapatmamalı. Rapor yoksa 404 döner; kullanıcı `POST` ile açıkça kapatmalıdır.

## 6. Finans Mantığının Tekrar Kullanımı (DRY)

`generate_daily_report`, finans rakamlarını **kopyalamaz** — Faz 17'nin `finance_service.get_finance_summary(date_from=report_date, date_to=report_date)`'ini çağırır. Böylece `total_sales`/`total_income`/`total_expense`/`net` mantığı tek yerde (finans servisi) yaşar; rapor ile finans özeti asla çelişmez (`tests/test_daily_report_generation.py::test_report_finance_matches_get_finance_summary` bunu kanıtlar — Faz 15'teki `allowed_next_statuses` kararıyla aynı ruh).

## Faz 19.5'e Not

Gün Sonu Raporu ekranı (Raporlar sayfası), bu fazdaki `POST /reports/daily` (tek tuşla "günü kapat" butonu) ve `GET /reports/daily` (geçmiş raporlar listesi) + `GET /reports/daily/{date}` (rapor detayı) endpoint'lerini kullanacak. Faz 15-16'daki BFF proxy + tasarım sistemi deseniyle inşa edilecek.
