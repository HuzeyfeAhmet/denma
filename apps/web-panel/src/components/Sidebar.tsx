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
    // Solid beyaz yan panel (hiz: backdrop-filter yok), sticky, hairline sinir.
    <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-[hsl(var(--hairline))] bg-white md:flex">
      <div className="flex h-16 items-center gap-2.5 px-5">
        <div className="hairline-top flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-[hsl(var(--brand))] to-[hsl(265_70%_55%)] text-sm font-bold text-white shadow-[0_4px_12px_-3px_hsl(var(--brand)/0.6)]">
          SB
        </div>
        <span className="t-heading text-sm text-[hsl(var(--text))]">Bayi Paneli</span>
      </div>

      <nav className="flex-1 space-y-0.5 p-3">
        {items.map((item) => {
          const active = pathname === item.href || pathname.startsWith(item.href + "/");
          return (
            <Link
              key={item.href}
              href={item.href}
              aria-current={active ? "page" : undefined}
              className={
                "press block rounded-xl px-3 py-2 text-sm font-medium " +
                (active
                  ? "bg-[hsl(var(--brand-tint))] text-[hsl(var(--brand-strong))] shadow-[inset_0_0_0_1px_hsl(var(--brand)/0.14)]"
                  : "text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-2))] hover:text-[hsl(var(--text))]")
              }
            >
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 text-[10px] font-medium uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
        Su &amp; Tüp Bayii
      </div>
    </aside>
  );
}
