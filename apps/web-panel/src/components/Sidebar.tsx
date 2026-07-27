"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";

import type { RoleName } from "@su-tup-bayii/shared-types";

// Faz 19.5: tüm modüller AKTİF (hiçbiri "yakında" değil). Bazı modüller yalnız
// firma_admini'ye görünür (finance/reports/settings/employees) — bu SADECE UX;
// gerçek kısıt backend'de (finance.view/report.view/employee.manage). Stok,
// Ürünler sayfasına entegre edildi; teslimat yönetimi sipariş akışı üzerinden
// (ayrı sayfa yok) — bkz. docs/frontend-architecture.md.
const NAV_ITEMS: { label: string; href: string; adminOnly?: boolean }[] = [
  { label: "Dashboard", href: "/dashboard" },
  { label: "Siparişler", href: "/orders" },
  { label: "Müşteriler", href: "/customers" },
  { label: "Ürünler & Stok", href: "/products" },
  { label: "Kullanıcılar", href: "/employees", adminOnly: true },
  { label: "Finans", href: "/finance", adminOnly: true },
  { label: "Raporlar", href: "/reports", adminOnly: true },
  { label: "Ayarlar", href: "/settings", adminOnly: true },
];

export function Sidebar() {
  const pathname = usePathname();
  const [role, setRole] = useState<RoleName | null>(null);

  useEffect(() => {
    (async () => {
      const res = await fetch("/api/backend/users/me");
      if (res.ok) setRole(((await res.json()) as { role: RoleName | null }).role);
    })();
  }, []);

  const isAdmin = role === "firma_admini" || role === "super_admin";
  const items = NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin);

  return (
    <aside className="hidden w-60 shrink-0 border-r border-slate-200 bg-white md:flex md:flex-col">
      <div className="flex h-16 items-center gap-2 border-b border-slate-200 px-5">
        <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-bold text-white">
          SB
        </div>
        <span className="text-sm font-semibold text-slate-800">Bayi Paneli</span>
      </div>

      <nav className="flex-1 space-y-1 p-3">
        {items.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              className={
                "block rounded-lg px-3 py-2 text-sm font-medium transition " +
                (active ? "bg-brand-50 text-brand-700" : "text-slate-700 hover:bg-slate-100")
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
