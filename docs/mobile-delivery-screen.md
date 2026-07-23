# Teslimat Mobil Ekranı (Faz 20)

Bu doküman, teslimatçının kendi telefonundan eriştiği sade mobil ekranı, rol-bazlı yönlendirmeyi ve "Teslim Edildi" akışını açıklar.

## 1. Rol Bazlı Yönlendirme — Neden Ayrı Mobil App Değil

**Karar (ADR-036):** Ayrı bir mobil uygulama / native / PWA paketi **yapılmadı**. Aynı Next.js `apps/web-panel` içinde, `teslimatci` rolü için farklı bir route grubu (`(driver)`) ve sade layout kullanılır. Gerekçe: Faz 15'te kurulan auth/BFF altyapısını tekrar kurmamak, tek bir deployment/bakım yüzeyi. Teslimatçı da diğer kullanıcılar gibi `/login`'den girer; fark yalnızca giriş sonrası yönlendirilen ekrandır.

**Akış:**
- **Login (BFF):** `POST /api/auth/login`, backend'e login atar, `sb_access`/`sb_refresh` (httpOnly) cookie'lerini yazar; ayrıca backend `GET /users/me`'den **rolü** alır, `sb_role` (httpOnly, düz metin rol adı — JWT değil, hassas değil) cookie'sine yazar ve rolü yanıt gövdesinde döner.
- **İstemci (login sayfası):** yanıttaki `role`'e bakar — `teslimatci` ise `/my-deliveries`'e, diğerleri `/orders`'a yönlendirir.
- **middleware.ts:** her sayfa navigasyonunda `sb_role` cookie'sine bakar:
  - `teslimatci` admin rotalarına (`/orders`, `/dashboard`, ...) gitmeye çalışırsa → `/my-deliveries`'e geri yönlendirilir.
  - admin/operator `/my-deliveries`'e gitmeye çalışırsa → `/orders`'a döner.

> **Güvenlik notu:** `sb_role` cookie'si ve middleware yönlendirmeleri **yalnızca UX içindir**. Gerçek yetkilendirme her zaman backend'dedir (Faz 8 `require_permission`, Faz 19 teslimatçı sahiplik/durum kısıtı). `sb_role`'ü elle değiştiren biri sadece kendi arayüz yönlendirmesini bozar; backend hâlâ jetonun gerçek rolüne göre karar verir.

## 2. Sayfa Tasarımı — Dış Mekân Okunabilirliği

`/my-deliveries` ekranı **mobil-öncelikli, tek sütun, admin sidebar'ı olmayan** sade bir layout kullanır (`(driver)/layout.tsx`). Teslimatçı sahada, çoğunlukla güneş ışığı altında kullanır — bu yüzden:
- **Büyük font + yüksek kontrast:** müşteri adı (xl, bold), teslimat adresi (lg, bold, koyu) — sahada asıl okunan bilgi adrestir.
- **Büyük dokunma alanları:** "Teslim Edildi" butonu tam genişlik, yüksek (py-4), büyük yazı.
- **Telefon → tek dokunuş arama:** telefon numarası `tel:` linki; dokununca telefonun arama ekranı açılır.
- **Öncelik vurgusu:** `URGENT` siparişler kırmızı kenarlık + "ACİL" rozeti.

Her kart: müşteri adı, adres, telefon (`tel:`), kalem özeti (ürün adı + adet), öncelik rozeti.

**Zenginleştirilmiş veri (önemli):** Teslimatçının `customer.read`/`product.read` izni **yoktur**; bu yüzden müşteri adı/telefon ve ürün adları, `GET /orders/my-deliveries` yanıtında **backend tarafından delivery-scoped olarak zenginleştirilir** (yalnız kendine atanan siparişler için). Böylece teslimatçıya geniş bir okuma yetkisi vermeden ekranın ihtiyaç duyduğu bilgi sağlanır (bkz. `order_service.list_my_deliveries`, `DeliveryOrderResponse`). Finansal alanlar (`unit_price_snapshot` vb.) bu yanıtta **yer almaz**.

## 3. "Teslim Edildi" Akışı

1. Teslimatçı kartın "Teslim Edildi" butonuna basar.
2. Buton **hemen devre dışı** bırakılır (çift-tıklama koruması), "Gönderiliyor…" gösterilir.
3. `PATCH /api/backend/orders/{id}/status` (`{"status":"delivered"}`) çağrılır (BFF proxy).
4. Başarılı olursa: kart aktif listeden kaldırılır, kısa bir onay toast'ı ("Teslim edildi ✓") gösterilir, liste arka planda tazelenir (kart "Bugün Teslim Ettiklerim" bölümüne düşer).
5. Başarısız olursa (teorik olarak olmamalı — buton yalnız kendi `OUT_FOR_DELIVERY` siparişinde görünür; savunma amaçlı): hata mesajı gösterilir, kart listede kalır.

Varsayılan olarak yalnız `OUT_FOR_DELIVERY` durumundakiler gösterilir; bir "Bugün Teslim Ettiklerim" toggle'ı ile (`?include_delivered_today=true`, Faz 19) tamamlananlar da **soluk/gri ve işlem yapılamaz** biçimde görülebilir.

## 4. Güvenlik: Backend'e Tam Güven

Bu ekran, **Faz 19'da kurulan backend yetkilendirmesine tamamen güvenir; frontend hiçbir ek güvenlik kontrolü uygulamaz, sadece UX yönlendirmesi yapar.** Somut olarak:
- Teslimatçı yalnız kendine atanan siparişleri görür → `GET /orders/my-deliveries`'in çift-katmanlı filtresi (tenant + `deliverer_id`) sağlar.
- Teslimatçı yalnız `OUT_FOR_DELIVERY→DELIVERED` yapabilir → `order_service._authorize_status_change` (Faz 19) sağlar.
- Buton başka bir siparişte hiç görünmese bile, biri elle `PATCH` çağırsa backend 403/404 döner.

Yani "buton görünürlüğü" bir güvenlik sınırı değildir; sadece iyi bir arayüzdür.

## Doğrulama (Faz 20)

- `npm run build` tip hatasız geçti (`/my-deliveries` route derlendi).
- **Tarayısız BFF akışı canlı doğrulandı:** teslimatçı olarak BFF login → yanıt `role=teslimatci`, `sb_role` HttpOnly cookie set, gövdede JWT yok → `GET /api/backend/orders/my-deliveries` zenginleştirilmiş (müşteri adı/telefon/adres/ürün, fiyat sızıntısı yok) → `PATCH .../status delivered` 200 → liste güncellendi.
- E2e (Playwright tarayıcı): bu Windows sandbox'ında Chromium başlatılamadığı için (Faz 15'te belgelenen ortam kısıtı) tarayıcı e2e'si koşulmadı; build + backend testleri + tarayısız BFF akışı kanıt olarak sunuldu.
