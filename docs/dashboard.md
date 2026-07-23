# Dashboard (Faz 16)

Bu doküman, yönetim panelinin ana gösterge ekranını besleyen `GET /dashboard/summary` endpoint'ini ve `/dashboard` sayfasını açıklar.

## 1. `GET /dashboard/summary` Sözleşmesi

**İzin:** `require_permission("order.read")` — hem `firma_admini` hem `operator` erişir (dashboard verisi çoğunlukla operasyonel: sipariş/stok odaklı).

**Yanıt:**

```json
{
  "todays_order_count": 12,
  "pending_order_count": 8,
  "todays_delivered_count": 5,
  "todays_revenue": "1250.00",
  "low_stock_products": [
    {"id": "…", "name": "19L Damacana", "stock_quantity": 3, "min_stock_level": 10}
  ],
  "active_deliveries_count": 3
}
```

Tüm alanlar **sorgu zamanında** hesaplanır — hiçbir yeni tablo/denormalize alan yok (Faz 10/12 prensibiyle tutarlı, `services/dashboard_service.py`). Tüm sorgular `apply_tenant_scope` ile firma-kapsamlıdır.

| Alan | Hesaplama |
|---|---|
| `todays_order_count` | `Order.created_at` bugün olan kayıtların sayısı (tüm durumlar) |
| `pending_order_count` | `status IN (new, confirmed, preparing, out_for_delivery)` — tarihe bakılmaz ("bekleyen" birikmiş olabilir) |
| `todays_delivered_count` | `status=delivered AND delivered_at` bugün |
| `todays_revenue` | Bugün teslim edilen siparişlerin `SUM(OrderItem.quantity * unit_price_snapshot)` — **`Numeric`/`Decimal`**, asla `float` (ADR-025); güncel `Product.sales_price` değil, **snapshot** (ADR-029) |
| `low_stock_products` | `is_active AND stock_quantity <= min_stock_level`, ada göre sıralı, **ilk 10** (kart özeti) |
| `active_deliveries_count` | `status=out_for_delivery` sayısı (tarihe bakılmaz, "şu an yolda") |

**Sorgu sayısı:** Durum bazlı sayımlar (`pending` + `active_deliveries`) tek bir `GROUP BY status` sorgusunda birleştirildi; kalanlar (bugünkü sipariş, bugünkü teslim, ciro, düşük stok) ayrı sorgular — toplam 5 sorgu. Okunabilirlik uğruna aşırı optimize edilmedi.

**Gün sınırı:** "Bugün" UTC gün sınırına göre hesaplanır (`[00:00, 24:00) UTC`). Firma-yerel saat dilimine göre gün sınırı bir **ileri iş**tir — henüz firma timezone ayarı yok; ihtiyaç doğduğunda `Company.settings`'e eklenip burada kullanılabilir.

## 2. Neden Finans Modülüne (Faz 17) Bağımlı Değil

"Günlük ciro" kartı, henüz kurulmamış Finans Modülü'ne (Faz 17) bağımlı **değildir** — doğrudan `Order`/`OrderItem` (Faz 14) ham verisinden hesaplanır. Finans modülü kurulduğunda, o modül kendi defter kayıtlarını yine bu ham veriden türetecek; Dashboard finans katmanını beklemeden çalışabilmeli. Orijinal plan da bu yüzden Dashboard'u (Faz 16) Finans'tan (Faz 17) önce sıralamıştır. Ciro her iki yerde de aynı kaynaktan (`unit_price_snapshot`) türetildiği için tutarlılık korunur.

## 3. Yenileme Stratejisi

Gerçek zamanlı (WebSocket/SSE) güncelleme bu fazda kurulmadı (AÇIK KARAR, bkz. `docs/architecture-decisions.md` **ADR-032**). `/dashboard` sayfası yüklenince bir kez veri çeker, bir **"Yenile"** butonu sunar ve **60 saniyede bir** basit `setInterval` polling ile arka planda tazeler. Gerçek zamanlı ihtiyaç doğarsa (örn. AI telefon sistemi devreye girince, Faz 23+) bu karar yeniden değerlendirilir.

## 4. Veri Çekme — BFF Deseni

Sayfa, Faz 15'teki BFF proxy desenini **aynen** kullanır: client component `fetch("/api/backend/dashboard/summary")` çağırır; generic `[...path]` proxy'si (Faz 15) bunu cookie'deki jetonla backend'e iletir. Yeni bir route handler yazılmadı. Bu akış tarayısız olarak canlı doğrulandı (login → proxy → `todays_revenue: "91.00"` vb.).

## 5. İleri İş Notu — Panel Sayfası Boşluğu (ÖNEMLİ)

Düşük stoklu ürünler kartı şu an **tıklanabilir değil**, çünkü ayrı bir **Ürünler** panel sayfası yok (backend'i Faz 12'de hazır, frontend'i henüz planlanmamış). Aynı durum **CRM, Stok, Kullanıcılar, Finans, Raporlar, Ayarlar** panel sayfaları için de geçerli — bunlar proje tanımında listelenmiş ama 30 fazlık planda **ayrı fazlar olarak numaralandırılmamış**.

Bu bir **plan boşluğudur** ve artık plana **Faz 19.5 — Panel Sayfaları Tamamlama** olarak bağlanmıştır (bkz. `docs/phase-plan.md`). Konumu bilinçlidir: bu sayfaların dayanacağı backend'ler (Finans=Faz 17, Raporlar/Gün Sonu=Faz 18, Teslimatçı=Faz 19) tamamlandıktan **sonra** gelir — böylece her panel sayfası hazır bir backend üzerine kurulur.
