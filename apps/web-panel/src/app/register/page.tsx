"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

export default function RegisterPage() {
  const router = useRouter();
  const [companyName, setCompanyName] = useState("");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await fetch("/api/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          company_name: companyName,
          admin_full_name: fullName,
          admin_email: email,
          admin_password: password,
        }),
      });
      if (!res.ok) {
        if (res.status === 409) setError("Bu firma adı veya e-posta zaten kayıtlı.");
        else if (res.status === 422) setError("Bilgileri kontrol edin (şifre en az 8 karakter ve 1 rakam).");
        else setError("Kayıt başarısız. Lütfen tekrar deneyin.");
        return;
      }
      // Kayıt otomatik giriş yapar (firma_admini) → panele.
      router.push("/orders");
      router.refresh();
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="flex min-h-screen items-center justify-center bg-[hsl(var(--surface-2))] px-4">
      <div className="w-full max-w-sm">
        <div className="mb-8 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-lg font-bold text-white">
            SB
          </div>
          <h1 className="text-xl font-semibold text-[hsl(var(--text))]">Firma Kaydı</h1>
          <p className="mt-1 text-sm text-[hsl(var(--text-secondary))]">Su &amp; Tüp Bayii Yönetim Paneli</p>
        </div>

        <form onSubmit={onSubmit} className="space-y-4 rounded-2xl bg-white p-6 shadow-sm">
          <div>
            <label htmlFor="company_name" className="mb-1 block text-sm font-medium text-[hsl(var(--text))]">
              Firma Adı
            </label>
            <input
              id="company_name"
              type="text"
              required
              value={companyName}
              onChange={(e) => setCompanyName(e.target.value)}
              className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="full_name" className="mb-1 block text-sm font-medium text-[hsl(var(--text))]">
              Yönetici Adı Soyadı
            </label>
            <input
              id="full_name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-[hsl(var(--text))]">
              E-posta
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="username"
              className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
          </div>
          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-[hsl(var(--text))]">
              Şifre
            </label>
            <input
              id="password"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="new-password"
              className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
            />
            <p className="mt-1 text-xs text-[hsl(var(--text-tertiary))]">En az 8 karakter ve en az 1 rakam.</p>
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
            {loading ? "Kayıt yapılıyor…" : "Kayıt Ol"}
          </button>
        </form>

        <p className="mt-4 text-center text-sm text-[hsl(var(--text-secondary))]">
          Zaten hesabın var mı?{" "}
          <Link href="/login" className="font-medium text-brand-700 hover:underline">
            Giriş yap
          </Link>
        </p>
      </div>
    </main>
  );
}
