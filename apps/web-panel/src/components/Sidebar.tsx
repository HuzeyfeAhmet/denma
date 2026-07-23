"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

// Proje tanimindaki tam sayfa listesi. Bu fazda (Faz 15) YALNIZCA "Siparişler"
// aktif; digerleri gorunur ama "yakında" (disabled), ilgili faz tamamlandikca
// aktiflesecek (bkz. docs/frontend-architecture.md — yeni sayfa ekleme deseni).
const NAV_ITEMS: { label: string; href: string; enabled: boolean }[] = [
  { label: "Dashboard", href: "/dashboard", enabled: false },
  { label: "Müşteriler", href: "/customers", enabled: false },
  { label: "Ürünler", href: "/products", enabled: false },
  { label: "Stok", href: "/stock", enabled: false },
  { label: "Siparişler", href: "/orders", enabled: true },
  { label: "Teslimatlar", href: "/deliveries", enabled: false },
  { label: "Finans", href: "/finance", enabled: false },
  { label: "Raporlar", href: "/reports", enabled: false },
  { label: "Kullanıcılar", href: "/users", enabled: false },
  { label: "Ayarlar", href: "/settings", enabled: false },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="hidden w-60 shrink-0 border-r border-slate-200 bg-white md:flex md:flex-col">
      <div className="flex h-16 items-center gap-2 border-b border-slate-200 px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
          SB
        </div>
        <span className="text-sm font-semibold text-slate-800">Bayi Paneli</span>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");

          if (!item.enabled) {
            return (
              <span
                key={item.href}
                className="flex items-center justify-between rounded-lg px-3 py-2 text-sm text-slate-400"
                aria-disabled="true"
                title="Yakında"
              >
                {item.label}
                <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-400">
                  yakında
                </span>
              </span>
            );
          }

          return (
            <Link
              key={item.href}
              href={item.href}
              className={
                "block rounded-lg px-3 py-2 text-sm font-medium transition " +
                (active
                  ? "bg-brand-50 text-brand-700"
                  : "text-slate-700 hover:bg-slate-100")
              }
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
    </aside>
  );
}
