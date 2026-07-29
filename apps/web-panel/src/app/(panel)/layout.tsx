import { Header } from "@/components/Header";
import { NotificationsProvider } from "@/components/NotificationsProvider";
import { Sidebar } from "@/components/Sidebar";

// Panel iskeleti: sol sidebar + ust header + icerik. Yeni bir modul sayfasi
// (Faz 16+: Dashboard, CRM vb.) bu grubun altina eklenir ve Sidebar'daki
// ilgili ogenin `enabled` bayragi true yapilir — auth/veri cagri mekanizmasi
// yeniden icat edilmez (bkz. docs/frontend-architecture.md).
export default function PanelLayout({ children }: { children: React.ReactNode }) {
  return (
    <NotificationsProvider>
      <div className="flex min-h-screen">
        <Sidebar />
        <div className="flex min-w-0 flex-1 flex-col">
          <Header />
          <main className="flex-1 overflow-x-auto p-5">{children}</main>
        </div>
      </div>
    </NotificationsProvider>
  );
}
