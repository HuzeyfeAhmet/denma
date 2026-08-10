import { NotificationsProvider } from "@/components/NotificationsProvider";

// Teslimatçı mobil ekranı için SADE layout — admin sidebar YOK, tam ekran tek
// sütun (Faz 20). Aynı BFF/auth altyapısını (Faz 15) kullanır; ayrı bir mobil
// uygulama değildir (bkz. docs/mobile-delivery-screen.md, ADR-036).
// Faz 22: NotificationsProvider ile teslimatçı da canlı bildirim alır (kendi
// header'ındaki zil bu tek soketi paylaşır).
export default function DriverLayout({ children }: { children: React.ReactNode }) {
  return (
    <NotificationsProvider>
      <div className="min-h-screen bg-[hsl(var(--surface-2))]">{children}</div>
    </NotificationsProvider>
  );
}
