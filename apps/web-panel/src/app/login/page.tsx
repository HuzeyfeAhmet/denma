"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";

// "Vibrant light" — beyaz/havadar zemin, canli pastel isiklar, buyuk tipografi,
// gradyan aksan. Eski duz slate karttan bilincli kopus. Hiz: backdrop/blur YOK
// (statik gradientler ucuz), giris animasyonu yalniz transform+opacity.
// e2e ID'leri (#company_slug/#email/#password) + BFF fetch korunur.

const fieldClass =
  "w-full rounded-xl border border-[hsl(var(--hairline-strong))] bg-white px-4 py-3 text-sm text-[hsl(var(--text))] " +
  "placeholder:text-[hsl(var(--text-tertiary))] outline-none transition duration-200 ease-apple " +
  "focus:border-[hsl(var(--brand))] focus:ring-4 focus:ring-[hsl(var(--brand)/0.16)]";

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
        setError("Firma kodu, e-posta veya şifre hatalı.");
        return;
      }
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
    <main
      className="relative flex min-h-screen items-center justify-center overflow-hidden px-4 py-10"
      style={{
        // Canli ama ACIK — beyaz uzerine pastel radial isiklar (statik, ucuz).
        background:
          "radial-gradient(42rem 42rem at 8% -6%, hsl(243 100% 70% / 0.20), transparent 55%)," +
          "radial-gradient(38rem 38rem at 100% 4%, hsl(330 100% 72% / 0.16), transparent 55%)," +
          "radial-gradient(44rem 44rem at 88% 104%, hsl(189 100% 60% / 0.16), transparent 58%)," +
          "radial-gradient(40rem 40rem at 20% 110%, hsl(38 100% 62% / 0.12), transparent 60%)," +
          "#fbfbfe",
      }}
    >
      <div className="animate-sheet relative w-full max-w-sm">
        <div className="mb-8 text-center">
          {/* Gradyan marka orbu — canli aksan. */}
          <div
            className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-[1.25rem] text-xl font-bold text-white shadow-[0_12px_30px_-8px_hsl(255_85%_60%/0.65)]"
            style={{ background: "var(--grad-brand)" }}
          >
            SB
          </div>
          <h1 className="text-[1.9rem] font-extrabold leading-[1.05] tracking-[-0.024em] text-[hsl(var(--text))]">
            Tekrar hoş geldiniz
          </h1>
          <p className="mt-2 text-sm text-[hsl(var(--text-secondary))]">
            Su &amp; Tüp Bayii · Yönetim Paneli
          </p>
        </div>

        {/* Beyaz kart + ustte ince gradyan aksan seridi. */}
        <div className="overflow-hidden rounded-3xl border border-[hsl(var(--hairline))] bg-white shadow-xl">
          <div className="h-1.5 w-full" style={{ background: "var(--grad-brand)" }} />
          <form onSubmit={onSubmit} className="space-y-3.5 p-6">
            <div className="flex flex-col gap-1.5">
              <label htmlFor="company_slug" className="px-0.5 text-xs font-semibold text-[hsl(var(--text-secondary))]">
                Firma Kodu
              </label>
              <input
                id="company_slug"
                type="text"
                value={companySlug}
                onChange={(e) => setCompanySlug(e.target.value)}
                placeholder="ornek-su-bayii"
                autoComplete="organization"
                className={fieldClass}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="email" className="px-0.5 text-xs font-semibold text-[hsl(var(--text-secondary))]">
                E-posta
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="username"
                className={fieldClass}
              />
            </div>

            <div className="flex flex-col gap-1.5">
              <label htmlFor="password" className="px-0.5 text-xs font-semibold text-[hsl(var(--text-secondary))]">
                Şifre
              </label>
              <input
                id="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                className={fieldClass}
              />
            </div>

            {error && (
              <p
                role="alert"
                className="animate-rise rounded-xl border border-red-100 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-[hsl(var(--danger))]"
              >
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="press mt-1 w-full rounded-xl py-3 text-sm font-semibold text-white shadow-[0_10px_28px_-8px_hsl(255_85%_58%/0.6)] disabled:opacity-50"
              style={{ background: "var(--grad-brand)" }}
            >
              {loading ? "Giriş yapılıyor…" : "Giriş Yap"}
            </button>
          </form>
        </div>

        <p className="mt-6 text-center text-sm text-[hsl(var(--text-secondary))]">
          Hesabın yok mu?{" "}
          <Link href="/register" className="font-semibold text-[hsl(var(--brand-strong))] hover:underline">
            Kayıt ol
          </Link>
        </p>
        <p className="mt-2 text-center text-xs text-[hsl(var(--text-tertiary))]">
          Süper Admin girişi için firma kodunu boş bırakın.
        </p>
      </div>
    </main>
  );
}
