"use client";

import { useCallback, useEffect, useState } from "react";

import type { DashboardSummary } from "@su-tup-bayii/shared-types";

import { StatCard } from "@/components/StatCard";
import { formatCurrency } from "@/lib/format";

// Otomatik yenileme aralığı. Gerçek zamanlı (WebSocket/SSE) güncelleme bu
// fazda kurulmadı — basit polling yeterli (AÇIK KARAR, ADR-032).
const REFRESH_INTERVAL_MS = 60_000;

export default function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch("/api/backend/dashboard/summary");
      if (!res.ok) {
        setError("Özet yüklenemedi.");
        return;
      }
      setSummary(await res.json());
      setUpdatedAt(new Date());
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
    // Basit polling: 60 saniyede bir arka planda tazele.
    const id = setInterval(load, REFRESH_INTERVAL_MS);
    return () => clearInterval(id);
  }, [load]);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between gap-4">
        <div>
          <h1 className="t-display text-[hsl(var(--text))]">Dashboard</h1>
          {updatedAt && (
            <p className="t-caption text-xs text-[hsl(var(--text-tertiary))]">
              Son güncelleme: {updatedAt.toLocaleTimeString("tr-TR")}
            </p>
          )}
        </div>
        <button
          onClick={load}
          className="press rounded-xl border border-[hsl(var(--hairline-strong))] bg-white px-3.5 py-2 text-sm font-medium text-[hsl(var(--text-secondary))] hover:text-[hsl(var(--text))]"
        >
          Yenile
        </button>
      </div>

      {error && (
        <p role="alert" className="rounded-xl border border-red-100 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-[hsl(var(--danger))]">
          {error}
        </p>
      )}

      {loading && !summary ? (
        <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
      ) : summary ? (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
            <StatCard
              testId="card-todays-orders"
              label="Bugünkü Sipariş"
              value={String(summary.todays_order_count)}
              tone="indigo"
            />
            <StatCard
              testId="card-pending-orders"
              label="Bekleyen Sipariş"
              value={String(summary.pending_order_count)}
              tone="amber"
            />
            <StatCard
              testId="card-todays-delivered"
              label="Bugün Teslim"
              value={String(summary.todays_delivered_count)}
              tone="emerald"
            />
            <StatCard
              testId="card-todays-revenue"
              label="Günlük Ciro"
              value={formatCurrency(summary.todays_revenue)}
              tone="violet"
              accent
            />
            <StatCard
              testId="card-active-deliveries"
              label="Aktif Teslimat"
              value={String(summary.active_deliveries_count)}
              tone="cyan"
              href="/orders?status=out_for_delivery"
            />
          </div>

          <section
            data-testid="card-low-stock"
            className="overflow-hidden rounded-2xl border border-[hsl(var(--hairline))] bg-white shadow-sm"
          >
            <div className="flex items-center justify-between border-b border-[hsl(var(--hairline))] px-4 py-3">
              <div className="flex items-center gap-2.5">
                <span className="h-2.5 w-2.5 rounded-full" style={{ background: "var(--grad-warm)" }} />
                <h2 className="t-heading text-sm text-[hsl(var(--text))]">Düşük Stoklu Ürünler</h2>
              </div>
              <span className="rounded-full bg-[hsl(var(--amber)/0.14)] px-2.5 py-0.5 text-xs font-semibold text-[hsl(38_92%_38%)]">
                {summary.low_stock_products.length}
              </span>
            </div>
            {summary.low_stock_products.length === 0 ? (
              <p className="p-4 text-sm text-[hsl(var(--text-tertiary))]">Düşük stoklu ürün yok.</p>
            ) : (
              <ul className="divide-y divide-[hsl(var(--hairline))]">
                {summary.low_stock_products.map((p) => (
                  <li key={p.id} className="flex items-center justify-between px-4 py-2.5">
                    {/* Not: henüz Ürünler panel sayfası olmadığı için tıklanabilir link değil (bkz. docs/dashboard.md). */}
                    <span className="text-sm text-[hsl(var(--text))]">{p.name}</span>
                    <span className="text-sm text-[hsl(var(--text-secondary))]">
                      <span className="font-semibold text-[hsl(var(--danger))]">{p.stock_quantity}</span>
                      {" / "}
                      {p.min_stock_level}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
