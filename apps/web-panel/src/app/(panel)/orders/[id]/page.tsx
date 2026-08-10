"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import type { Customer, Employee, Order, OrderStatus, Product } from "@su-tup-bayii/shared-types";

import { StatusBadge, PriorityBadge } from "@/components/StatusBadge";
import { STATUS_LABELS, formatCurrency, formatDateTime } from "@/lib/format";

export default function OrderDetailPage({ params }: { params: { id: string } }) {
  const orderId = params.id;
  const [order, setOrder] = useState<Order | null>(null);
  const [customer, setCustomer] = useState<Customer | null>(null);
  const [products, setProducts] = useState<Record<string, string>>({});
  // Teslimatçı ata (Faz 19.5): aktif teslimatçı listesi + seçim.
  const [deliverers, setDeliverers] = useState<Employee[]>([]);
  const [selectedDeliverer, setSelectedDeliverer] = useState("");
  const [assigning, setAssigning] = useState(false);
  const [changingPriority, setChangingPriority] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [updating, setUpdating] = useState(false);

  const loadOrder = useCallback(async () => {
    const res = await fetch(`/api/backend/orders/${orderId}`);
    if (!res.ok) {
      setError(res.status === 404 ? "Sipariş bulunamadı." : "Sipariş yüklenemedi.");
      setOrder(null);
      return null;
    }
    const data = (await res.json()) as Order;
    setOrder(data);
    return data;
  }, [orderId]);

  useEffect(() => {
    (async () => {
      setLoading(true);
      const data = await loadOrder();
      if (data) {
        const [custRes, prodRes, empRes] = await Promise.all([
          fetch(`/api/backend/customers/${data.customer_id}`),
          fetch("/api/backend/products?limit=200"),
          fetch("/api/backend/employees?limit=200"),
        ]);
        if (custRes.ok) setCustomer(await custRes.json());
        if (prodRes.ok) {
          const list = (await prodRes.json()) as Product[];
          const map: Record<string, string> = {};
          for (const p of list) map[p.id] = p.name;
          setProducts(map);
        }
        if (empRes.ok) {
          const list = (await empRes.json()) as Employee[];
          setDeliverers(list.filter((e) => e.role_name === "teslimatci" && e.is_active));
        }
      }
      setLoading(false);
    })();
  }, [loadOrder]);

  async function changeStatus(status: OrderStatus) {
    setUpdating(true);
    setError(null);
    try {
      const res = await fetch(`/api/backend/orders/${orderId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status }),
      });
      if (!res.ok) {
        // Butonlar zaten yalniz izinli gecisleri gosteriyor; buraya dusmek
        // savunma amacli (orn. baska biri arada durumu degistirdiyse — 409).
        setError("Durum güncellenemedi (geçersiz geçiş olabilir).");
        return;
      }
      setOrder((await res.json()) as Order);
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setUpdating(false);
    }
  }

  async function togglePriority() {
    if (!order) return;
    const next = order.priority === "urgent" ? "normal" : "urgent";
    setChangingPriority(true);
    setError(null);
    try {
      const res = await fetch(`/api/backend/orders/${orderId}/priority`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ priority: next }),
      });
      if (!res.ok) {
        setError("Öncelik değiştirilemedi.");
        return;
      }
      setOrder((await res.json()) as Order);
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setChangingPriority(false);
    }
  }

  async function assignDeliverer() {
    if (!selectedDeliverer) return;
    setAssigning(true);
    setError(null);
    try {
      const res = await fetch(`/api/backend/orders/${orderId}/assign-deliverer`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ deliverer_id: selectedDeliverer }),
      });
      if (!res.ok) {
        setError("Teslimatçı atanamadı.");
        return;
      }
      setOrder((await res.json()) as Order);
      setSelectedDeliverer("");
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setAssigning(false);
    }
  }

  if (loading) return <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>;
  if (!order)
    return (
      <div className="space-y-3">
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error ?? "Sipariş bulunamadı."}
        </p>
        <Link href="/orders" className="text-sm text-brand-700 hover:underline">
          ← Siparişlere dön
        </Link>
      </div>
    );

  const total = order.items.reduce((acc, item) => acc + Number(item.line_total), 0).toFixed(2);

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <div className="flex items-center justify-between">
        <Link href="/orders" className="text-sm text-brand-700 hover:underline">
          ← Siparişler
        </Link>
        <div className="flex items-center gap-2">
          <PriorityBadge priority={order.priority} />
          <StatusBadge status={order.status} />
        </div>
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {/* Durum guncelleme — butonlar backend'in allowed_next_statuses'undan gelir */}
      <section className="rounded-xl border border-[hsl(var(--hairline))] bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-sm font-semibold text-[hsl(var(--text))]">Durum Güncelle</h2>
        {order.allowed_next_statuses.length === 0 ? (
          <p className="text-sm text-[hsl(var(--text-secondary))]">
            Bu sipariş {STATUS_LABELS[order.status].toLocaleLowerCase("tr")} durumunda ve
            sonlanmıştır — başka bir duruma geçilemez.
          </p>
        ) : (
          <div className="flex flex-wrap gap-2" data-testid="status-actions">
            {order.allowed_next_statuses.map((next) => (
              <button
                key={next}
                disabled={updating}
                onClick={() => changeStatus(next)}
                data-testid={`status-btn-${next}`}
                className={
                  "rounded-lg px-3 py-1.5 text-sm font-medium transition disabled:opacity-50 " +
                  (next === "cancelled"
                    ? "border border-red-300 text-red-700 hover:bg-red-50"
                    : "bg-brand-600 text-white hover:bg-brand-700")
                }
              >
                {STATUS_LABELS[next]}
              </button>
            ))}
          </div>
        )}
      </section>

      {/* Oncelik (Faz 21) — sipariş sonrası acil/normal degistirme. Terminal
          durumlarda (delivered/cancelled) kilitli; kontrol gizlenir. */}
      <section className="rounded-xl border border-[hsl(var(--hairline))] bg-white p-4 shadow-sm">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-[hsl(var(--text))]">Öncelik</h2>
            <p className="mt-0.5 text-sm text-[hsl(var(--text-secondary))]">
              {order.priority === "urgent"
                ? "Bu sipariş ACİL olarak işaretli."
                : "Normal öncelikli."}
            </p>
          </div>
          {order.status !== "delivered" && order.status !== "cancelled" && (
            <button
              onClick={togglePriority}
              disabled={changingPriority}
              data-testid="priority-toggle"
              className={
                "shrink-0 rounded-lg px-3 py-1.5 text-sm font-medium transition disabled:opacity-50 " +
                (order.priority === "urgent"
                  ? "border border-[hsl(var(--hairline-strong))] text-[hsl(var(--text))] hover:bg-[hsl(var(--surface-2))]"
                  : "bg-red-600 text-white hover:bg-red-700")
              }
            >
              {order.priority === "urgent" ? "Normal Yap" : "Acil Yap"}
            </button>
          )}
        </div>
      </section>

      {/* Musteri + teslimat */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-[hsl(var(--hairline))] bg-white p-4 shadow-sm">
          <h2 className="mb-2 text-sm font-semibold text-[hsl(var(--text))]">Müşteri</h2>
          <p className="text-sm font-medium text-[hsl(var(--text))]">{customer?.full_name ?? "—"}</p>
          <p className="text-sm text-[hsl(var(--text-secondary))]">{customer?.phone ?? ""}</p>
        </div>
        <div className="rounded-xl border border-[hsl(var(--hairline))] bg-white p-4 shadow-sm">
          <h2 className="mb-2 text-sm font-semibold text-[hsl(var(--text))]">Teslimat</h2>
          <p className="text-sm text-[hsl(var(--text))]">{order.delivery_address}</p>
          {order.note && <p className="mt-2 text-sm text-[hsl(var(--text-secondary))]">Not: {order.note}</p>}

          {/* Teslimatçı ata (Faz 19.5) — yalnız order.manage izni olan roller görür;
              izin yoksa teslimatçı listesi boş kalır ve bölüm gizlenir. */}
          <div className="mt-3 border-t border-[hsl(var(--hairline))] pt-3">
            <p className="text-xs text-[hsl(var(--text-tertiary))]">Teslimatçı</p>
            <p className="text-sm font-medium text-[hsl(var(--text))]">
              {order.deliverer_id
                ? deliverers.find((d) => d.id === order.deliverer_id)?.full_name ??
                  "Atanmış"
                : "Atanmadı"}
            </p>
            {deliverers.length > 0 && order.status !== "delivered" && order.status !== "cancelled" && (
              <div className="mt-2 flex items-center gap-2">
                <select
                  value={selectedDeliverer}
                  onChange={(e) => setSelectedDeliverer(e.target.value)}
                  data-testid="deliverer-select"
                  className="flex-1 rounded-lg border border-[hsl(var(--hairline-strong))] px-2.5 py-1.5 text-sm text-[hsl(var(--text))] outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
                >
                  <option value="">Teslimatçı seç…</option>
                  {deliverers.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.full_name}
                    </option>
                  ))}
                </select>
                <button
                  onClick={assignDeliverer}
                  disabled={!selectedDeliverer || assigning}
                  className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-medium text-white transition hover:bg-brand-700 disabled:opacity-50"
                >
                  Ata
                </button>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Kalemler */}
      <section className="rounded-xl border border-[hsl(var(--hairline))] bg-white shadow-sm">
        <h2 className="border-b border-[hsl(var(--hairline))] px-4 py-3 text-sm font-semibold text-[hsl(var(--text))]">
          Kalemler
        </h2>
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-[hsl(var(--surface-2))] uppercase tracking-wide text-left text-xs text-[hsl(var(--text-tertiary))]">
              <th className="px-4 py-2 font-medium">Ürün</th>
              <th className="px-4 py-2 text-right font-medium">Adet</th>
              <th className="px-4 py-2 text-right font-medium">Birim Fiyat</th>
              <th className="px-4 py-2 text-right font-medium">Tutar</th>
            </tr>
          </thead>
          <tbody>
            {order.items.map((item) => (
              <tr key={item.id} className="border-t border-[hsl(var(--hairline))]">
                <td className="px-4 py-2 text-[hsl(var(--text))]">
                  {products[item.product_id] ?? item.product_id}
                </td>
                <td className="px-4 py-2 text-right text-[hsl(var(--text))]">{item.quantity}</td>
                <td className="px-4 py-2 text-right text-[hsl(var(--text))]">
                  {formatCurrency(item.unit_price_snapshot)}
                </td>
                <td className="px-4 py-2 text-right font-medium text-[hsl(var(--text))]">
                  {formatCurrency(item.line_total)}
                </td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr className="border-t border-[hsl(var(--hairline))]">
              <td colSpan={3} className="px-4 py-2 text-right text-sm font-semibold text-[hsl(var(--text-secondary))]">
                Toplam
              </td>
              <td className="px-4 py-2 text-right text-sm font-bold text-[hsl(var(--text))]">
                {formatCurrency(total)}
              </td>
            </tr>
          </tfoot>
        </table>
      </section>

      <p className="text-xs text-[hsl(var(--text-tertiary))]">
        Oluşturulma: {formatDateTime(order.created_at)}
        {order.delivered_at && ` · Teslim: ${formatDateTime(order.delivered_at)}`}
        {order.cancelled_at && ` · İptal: ${formatDateTime(order.cancelled_at)}`}
      </p>
    </div>
  );
}
