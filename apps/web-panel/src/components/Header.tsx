"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import type { Company, User } from "@su-tup-bayii/shared-types";

import { NotificationBell } from "@/components/NotificationBell";

export function Header() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [company, setCompany] = useState<Company | null>(null);

  useEffect(() => {
    let active = true;
    (async () => {
      const [meRes, companyRes] = await Promise.all([
        fetch("/api/backend/users/me"),
        fetch("/api/backend/companies/me"),
      ]);
      if (!active) return;
      if (meRes.ok) setUser(await meRes.json());
      // Super Admin'de /companies/me 400 doner — sessizce yok sayilir.
      if (companyRes.ok) setCompany(await companyRes.json());
    })();
    return () => {
      active = false;
    };
  }, []);

  async function onLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
    router.refresh();
  }

  return (
    // Sticky solid beyaz bar (hiz: backdrop-filter yok), hairline alt sinir.
    <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-[hsl(var(--hairline))] bg-white/95 px-5">
      <div className="min-w-0">
        {company && (
          <p className="truncate text-sm font-semibold text-[hsl(var(--text))]">{company.name}</p>
        )}
        <p className="t-caption truncate text-xs text-[hsl(var(--text-secondary))]">
          {user ? user.full_name : "Yükleniyor…"}
        </p>
      </div>

      <div className="flex items-center gap-2">
        <NotificationBell />
        <Link
          href="/change-password"
          className="press rounded-xl border border-[hsl(var(--hairline-strong))] bg-white/60 px-3 py-1.5 text-sm font-medium text-[hsl(var(--text-secondary))] hover:bg-white hover:text-[hsl(var(--text))]"
        >
          Şifre Değiştir
        </Link>
        <button
          onClick={onLogout}
          className="press rounded-xl border border-[hsl(var(--hairline-strong))] bg-white/60 px-3 py-1.5 text-sm font-medium text-[hsl(var(--text-secondary))] hover:bg-white hover:text-[hsl(var(--text))]"
        >
          Çıkış Yap
        </button>
      </div>
    </header>
  );
}
