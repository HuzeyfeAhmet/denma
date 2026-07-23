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
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-slate-900">Dashboard</h1>
          {updatedAt && (
            <p className="text-xs text-slate-400">
              Son güncelleme: {updatedAt.toLocaleTimeString("tr-TR")}
            </p>
          )}
        </div>
        <button
          onClick={load}
          className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
        >
          Yenile
        </button>
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {loading && !summary ? (
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : summary ? (
        <>
          <div className="grid grid-cols-2 gap-4 md:grid-cols-3 xl:grid-cols-5">
            <StatCard
              testId="card-todays-orders"
              label="Bugünkü Sipariş"
              value={String(summary.todays_order_count)}
            />
            <StatCard
              testId="card-pending-orders"
              label="Bekleyen Sipariş"
              value={String(summary.pending_order_count)}
            />
            <StatCard
              testId="card-todays-delivered"
              label="Bugün Teslim"
              value={String(summary.todays_delivered_count)}
            />
            <StatCard
              testId="card-todays-revenue"
              label="Günlük Ciro"
              value={formatCurrency(summary.todays_revenue)}
              accent
            />
            <StatCard
              testId="card-active-deliveries"
              label="Aktif Teslimat"
              value={String(summary.active_deliveries_count)}
              href="/orders?status=out_for_delivery"
            />
          </div>

          <section
            data-testid="card-low-stock"
            className="rounded-xl border border-slate-200 bg-white shadow-card"
          >
            <div className="flex items-center justify-between border-b border-slate-100 px-4 py-3">
              <h2 className="text-sm font-semibold text-slate-700">Düşük Stoklu Ürünler</h2>
              <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-500">
                {summary.low_stock_products.length}
              </span>
            </div>
            {summary.low_stock_products.length === 0 ? (
              <p className="p-4 text-sm text-slate-400">Düşük stoklu ürün yok.</p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {summary.low_stock_products.map((p) => (
                  <li key={p.id} className="flex items-center justify-between px-4 py-2.5">
                    {/* Not: henüz Ürünler panel sayfası olmadığı için tıklanabilir link değil (bkz. docs/dashboard.md). */}
                    <span className="text-sm text-slate-800">{p.name}</span>
                    <span className="text-sm text-slate-500">
                      <span className="font-semibold text-red-600">{p.stock_quantity}</span>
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
