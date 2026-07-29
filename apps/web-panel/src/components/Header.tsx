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
    <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-5">
      <div className="min-w-0">
        {company && (
          <p className="truncate text-sm font-semibold text-slate-800">{company.name}</p>
        )}
        <p className="truncate text-xs text-slate-500">
          {user ? user.full_name : "Yükleniyor…"}
        </p>
      </div>

      <div className="flex items-center gap-2">
        <NotificationBell />
        <Link
          href="/change-password"
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          Şifre Değiştir
        </Link>
        <button
          onClick={onLogout}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          Çıkış Yap
        </button>
      </div>
    </header>
  );
}
