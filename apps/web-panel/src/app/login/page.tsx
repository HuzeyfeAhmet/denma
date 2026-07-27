"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function LoginPage() {
  const router = useRouter();
  const [companySlug, setCompanySlug] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await fetch("/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ company_slug: companySlug, email, password }),
      });
      if (!res.ok) {
        // Backend'in user-enumeration korumasi frontend'de de korunur:
        // "kullanici yok" ile "sifre yanlis" ayni generic mesaji gosterir.
        setError("Firma kodu, e-posta veya şifre hatalı.");
        return;
      }
      // Rol-bazlı yönlendirme (Faz 20): teslimatçı sade mobil ekrana, diğerleri
      // tam panele. Bu yalnız UX; gerçek yetki backend'de.
      const data = (await res.json()) as { ok: boolean; role: string | null };
      router.push(data.role === "teslimatci" ? "/my-deliveries" : "/orders");
      router.refresh();
    } catch {
      setError("Bağlantı hatası. Lütfen tekrar deneyin.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold text-white">
            SB
          </div>
          <h1 className="text-xl font-semibold text-slate-900">Yönetim Paneli</h1>
          <p className="mt-1 text-sm text-slate-500">Su &amp; Tüp Bayii</p>
        </div>

        <form
          onSubmit={onSubmit}
          className="space-y-4 rounded-2xl bg-white p-6 shadow-card"
        >
          <div>
            <label htmlFor="company_slug" className="mb-1 block text-sm font-medium text-slate-700">
              Firma Kodu
            </label>
            <input
              id="company_slug"
              type="text"
              value={companySlug}
              onChange={(e) => setCompanySlug(e.target.value)}
              placeholder="ornek-su-bayii"
              autoComplete="organization"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-slate-700">
              E-posta
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-slate-700">
              Şifre
            </label>
            <input
              id="password"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="current-password"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={loading}
            className="w-full rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-brand-700 disabled:opacity-60"
          >
            {loading ? "Giriş yapılıyor…" : "Giriş Yap"}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-slate-500">
          Hesabın yok mu?{" "}
          <Link href="/register" className="font-medium text-brand-700 hover:underline">
            Kayıt ol
          </Link>
        </p>
        <p className="mt-2 text-center text-xs text-slate-400">
          Süper Admin girişi için firma kodunu boş bırakın.
        </p>
      </div>
    </main>
  );
}
