# Bildirim Sistemi (Faz 22)

İç bildirimler + genişletilebilir bir event altyapısı + panelde gerçek zamanlı
teslim (WebSocket). E-posta/SMS/push **yoktur** (proje tanımı "iç bildirimler").

## 1. Event Bus Akışı (Redis pub/sub)

Event bus **kim dinliyor bilmez**, sadece yayınlar (`core/events.py`). Bildirim
kalıcılaştırma ve gerçek zamanlı teslim ayrı katmanlardır.

```
Servis (order_service / stock_service)
      │  notification_service.create_notification(...)
      ▼
  ┌───────────────────────────────┐
  │ notification_service           │
  │  1. DB'ye Notification yazar   │  (aynı transaction — atomik)
  │  2. publish_event(             │
  │       "notification_created")  │
  └──────────────┬────────────────┘
                 ▼
        Redis kanalı: company:{company_id}:events   (PUBLISH)
                 ▼
  ┌───────────────────────────────┐
  │ WebSocket handler (/ws/notif.) │  subscribe_events(company_id)
  │  hedefe (user/rol) uyanları    │  → SUBSCRIBE
  │  bağlı istemciye iletir        │
  └──────────────┬────────────────┘
                 ▼
             Frontend (zil/rozet/toast + açık sayfa auto-refresh)
```

**Tasarım notu — neden "listener DB'ye yazar" değil de "servis DB'ye yazar +
publish":** Doküman şeması kavramsal olarak "servis event basar → bir köprü
dinleyip DB'ye yazar" gösterebilir; ancak DB yazımını ayrı bir async dinleyiciye
taşımak, bildirimin kendisini tetikleyen işlemle (örn. sipariş oluşturma)
**aynı transaction'da atomik** olmasını imkânsız kılardı (ayrı bir session,
ayrı commit). Bu yüzden `create_notification` DB'ye **senkron ve transactional**
yazar, sonra publish eder; WS handler yalnızca **canlı teslim** için dinler.
Kayıt zaten REST'te de görünür olduğundan, WS bir "en iyi çaba" canlı kanaldır.

**Genişletilebilirlik (Faz 23+):** AI telefon sistemi ileride aynı
`publish_event()`'i kullanarak (örn. `"call_incoming"`) bu altyapıya olay
basabilir; `Notification` modeli de yeni `notification_type`'larla kullanılabilir.
Bu fazda AI'a özel **hiçbir şey** kurulmadı — yalnız genişletilebilir temel atıldı.

## 2. `Notification` Şeması ve Hedefleme (XOR)

`TenantScopedBase`'den türer (`id`, `company_id`, `created_at`, `updated_at` mixin'den).

| Alan | Açıklama |
|------|----------|
| `recipient_user_id` | Belirli bir kullanıcıya hedef (nullable) |
| `recipient_role` | Bir role hedef, örn. `"firma_admini"` (nullable) |
| `notification_type` | `"order_urgent"`, `"low_stock"`, … |
| `title`, `message` | Görüntülenen metin |
| `reference_type` / `reference_id` | Generic referans (Faz 13/17 deseni), örn. `"order"` |
| `is_read` | Okundu bayrağı (default `false`) |

**XOR kısıtı:** `recipient_user_id` ve `recipient_role`'den **tam olarak biri**
dolu olmalı. İki katmanla korunur:
- **Servis validasyonu** (`notification_service.create_notification`) — çağırana
  net bir hata (`ValidationError`) verir.
- **DB CheckConstraint** `(recipient_user_id IS NULL) <> (recipient_role IS NULL)`
  — **atlanamaz son savunma**: servis katmanını atlayan herhangi bir kod yolu
  (toplu import, migration script, elle SQL) bile tutarsız bir satır yazamaz.

**Tek-rol hedefleme (bilinçli kısıt):** `recipient_role` tek bir string olduğundan
bir bildirimle iki role birden hedef verilemez. Acil sipariş iki role gider
(`firma_admini` + `operator`) → **iki ayrı kayıt** oluşturulur. Çoklu-rol yayın
gerçek kullanımda ihtiyaç olursa `recipient_roles` (array) olarak genişletilebilir
(şu an YAGNI).

**Görme/işaretleme kapsamı:** Bir kullanıcı, `recipient_user_id == kendisi`
**veya** `recipient_role == kendi rolü` olan bildirimleri görür ve yalnız bunları
okundu işaretleyebilir (Faz 19 rol-kapsamlı sahiplik felsefesi). Tümü
`apply_tenant_scope` ile firma-izole.

## 3. İki Somut Event Entegrasyonu

- **Acil sipariş** (`order_service`): sipariş `URGENT` oluşturulunca **veya**
  `change_priority` ile `NORMAL→URGENT` geçişinde → `firma_admini` ve `operator`
  rollerine `order_urgent` bildirimi (`reference_type="order"`). Zaten acil olanı
  tekrar acil yapmak yeni bildirim üretmez.
- **Düşük stok** (`stock_service.record_stock_movement`): işlem sonrası stok
  eşiği **ilk kez** geçildiyse (`previous > min_stock_level >= new`) →
  `firma_admini`'ye `low_stock` bildirimi (`reference_type="product"`). Eşiğin
  altındayken yapılan ek çıkışlar **tekrar bildirim üretmez** (spam koruması).

## 4. WebSocket Kimlik Doğrulama — Kısa Ömürlü Ticket Deseni (Bölüm 8, ADR-038)

**Sorun:** Faz 15 (ADR-030) JWT'yi tarayıcı JS'ine hiç vermeme kararı aldı —
token yalnız `httpOnly` cookie'de. Ama native `WebSocket` API `httpOnly`
cookie'leri güvenilir taşımaz ve özel header ekleyemez; WS'i doğrudan JWT ile
bağlamak token'ı JS'e sızdırmayı gerektirirdi.

**Çözüm — kısa ömürlü, tek kullanımlık ticket:**
1. Frontend, WS açmadan önce BFF üzerinden (mevcut `httpOnly` cookie ile
   doğrulanmış) `POST /api/backend/ws-ticket` çağırır.
2. Backend `POST /ws-ticket`: kullanıcı+firma(+rol)'a bağlı, **60 sn** ömürlü,
   **tek kullanımlık** opak bir bilet üretir, Redis'e kısa TTL ile yazar, döner.
3. Frontend bileti query param olarak ekler: `wss://…/ws/notifications?ticket=…`.
4. WS handler bileti Redis'te **GETDEL** ile doğrular **ve tüketir** (atomik;
   ikinci kullanım artık başarısız). Geçersiz/tüketilmiş/süresi dolmuş bilet →
   `4401` ile handshake reddi.
5. **Gerçek JWT hiçbir zaman tarayıcıya gitmez**; bilet çok kısa ömürlü ve tek
   kullanımlık olduğundan çalınsa bile değeri neredeyse sıfırdır.

Bu, ADR-030'un (BFF/httpOnly) doğal devamıdır — bkz. `docs/architecture-decisions.md`
ADR-038.

**Frontend WS kök adresi:** `BACKEND_URL` sunucu-özeldir (tarayıcıya sızmaz);
WS için tarayıcı backend'e **doğrudan** bağlanır, adres `NEXT_PUBLIC_WS_URL`
(public env) ile verilir. e2e Windows'ta çalışmadığından bu fazda frontend yalnız
`npm run build` ile tip/derleme doğrulandı (bilinen kısıtlama, Faz 15'ten beri).

## 5. REST Endpoint'leri (`api/notifications.py`)

- `GET /notifications?unread_only=…` — herkes **kendi** bildirimlerini görür (ayrı
  izin yok; kapsam servis+tenant filtresiyle).
- `GET /notifications/unread-count` — rozet için hafif sayaç.
- `PATCH /notifications/{id}/read` — yalnız kendi bildirimini işaretler (404 aksi).

## 6. Frontend (Bölüm 9)

- Header (panel) ve teslimatçı ekranında **zil + okunmamış rozeti** (`NotificationBell`).
- Zile tıklayınca **açılır liste**, tıklanınca okundu işaretleme.
- WS'ten yeni bildirim gelince **toast** + sayaç/liste anlık güncelleme.
- **Tek soket:** `NotificationsProvider` (context) tüm alt ağaç için tek bir WS
  bağlantısı paylaşır; hem zil hem açık sayfalar aynı akışı kullanır.
- **Auto-refresh:** yeni `order_urgent` bildiriminde açık sipariş panosu ve
  teslimatçı listesi `onOrderUrgent` ile **tam sayfa yenilemeden** ilgili veriyi
  yeniden çeker — Faz 21'deki `animate-pulse` görsel vurgusu böylece gerçek
  zamanlı tetiklenir.

## 7. Faz 16 Polling ADR'ına Not

Bu fazdan sonra gerçek zamanlı güncelleme mümkündür; Dashboard'un 60 sn polling'i
**isteğe bağlı** olarak WS'e taşınabilir — bu fazın kapsamında **zorunlu değildir**
(Faz 16'daki "polling yeterli" AÇIK KARAR'ı geçerli kalır, artık bir üst yol var).

## 8. Testler (gerçek PostgreSQL + Redis)

`test_notification_creation` (XOR servis+DB), `test_notification_urgent_order`,
`test_notification_low_stock` (eşik + spam koruması), `test_notification_mark_read`
(sahiplik), `test_notification_isolation` (cross-tenant), `test_ws_ticket`
(üretim/tek-kullanım/expiry/endpoint). Bağlantı dayanıklılığı: `core/redis.py`
istemcisine `socket_connect_timeout` eklendi (Redis erişilemezse istek 49 sn
takılmak yerine hızlıca başarısız olur; `socket_timeout` bilerek verilmedi —
uzun-ömürlü pub/sub aboneliğini koparırdı).
