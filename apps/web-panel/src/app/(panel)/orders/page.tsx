"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import type { Customer, Order, OrderStatus } from "@su-tup-bayii/shared-types";

import { NewOrderModal } from "@/components/NewOrderModal";
import { useNotificationsContext } from "@/components/NotificationsProvider";
import { OrderCard } from "@/components/OrderCard";
import {
  ACTIVE_STATUSES,
  CLOSED_STATUSES,
  STATUS_LABELS,
} from "@/lib/format";

type CustomerInfo = { name: string; phone: string };

export default function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [customers, setCustomers] = useState<Record<string, CustomerInfo>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Backend'e giden filtreler (degisince yeniden cekilir).
  const [priority, setPriority] = useState<"" | "normal" | "urgent">("");
  const [createdFrom, setCreatedFrom] = useState("");
  const [createdTo, setCreatedTo] = useState("");

  // Istemci tarafi filtreler (yeniden cekmez).
  const [customerQuery, setCustomerQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<"" | OrderStatus>("");
  const [showClosed, setShowClosed] = useState(false);

  // Yeni sipariş modalı (Faz 19.5).
  const [newOrderOpen, setNewOrderOpen] = useState(false);

  const fetchOrders = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "200" });
      if (priority) params.set("priority", priority);
      if (createdFrom) params.set("created_from", `${createdFrom}T00:00:00`);
      if (createdTo) params.set("created_to", `${createdTo}T23:59:59`);

      const res = await fetch(`/api/backend/orders?${params.toString()}`);
      if (!res.ok) {
        setError("Siparişler yüklenemedi.");
        return;
      }
      setOrders(await res.json());
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setLoading(false);
    }
  }, [priority, createdFrom, createdTo]);

  useEffect(() => {
    fetchOrders();
  }, [fetchOrders]);

  // Faz 22: yeni acil sipariş bildirimi gelince panoyu otomatik tazele (canlı).
  const { onOrderUrgent } = useNotificationsContext();
  useEffect(() => onOrderUrgent(() => void fetchOrders()), [onOrderUrgent, fetchOrders]);

  useEffect(() => {
    (async () => {
      const res = await fetch("/api/backend/customers?limit=200");
      if (!res.ok) return;
      const list = (await res.json()) as Customer[];
      const map: Record<string, CustomerInfo> = {};
      for (const c of list) map[c.id] = { name: c.full_name, phone: c.phone };
      setCustomers(map);
    })();
  }, []);

  const customerLabel = useCallback(
    (order: Order) => customers[order.customer_id]?.name ?? "Müşteri",
    [customers],
  );

  // Istemci tarafi filtre: musteri adi/telefon aramasi.
  const visibleOrders = useMemo(() => {
    const q = customerQuery.trim().toLocaleLowerCase("tr");
    if (!q) return orders;
    return orders.filter((order) => {
      const info = customers[order.customer_id];
      if (!info) return false;
      return (
        info.name.toLocaleLowerCase("tr").includes(q) ||
        info.phone.replace(/\s/g, "").includes(q.replace(/\s/g, ""))
      );
    });
  }, [orders, customers, customerQuery]);

  const columns: OrderStatus[] = useMemo(() => {
    let cols = showClosed ? [...ACTIVE_STATUSES, ...CLOSED_STATUSES] : [...ACTIVE_STATUSES];
    if (statusFilter) cols = cols.filter((s) => s === statusFilter);
    return cols;
  }, [showClosed, statusFilter]);

  const grouped = useMemo(() => {
    const map: Record<string, Order[]> = {};
    for (const status of columns) map[status] = [];
    for (const order of visibleOrders) {
      if (map[order.status]) map[order.status].push(order);
    }
    return map;
  }, [visibleOrders, columns]);

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-lg font-semibold text-slate-900">Siparişler</h1>
        <div className="flex items-center gap-2">
          <button
            onClick={fetchOrders}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm font-medium text-slate-700 transition hover:bg-slate-50"
          >
            Yenile
          </button>
          <button
            onClick={() => setNewOrderOpen(true)}
            className="rounded-lg bg-brand-600 px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-brand-700"
          >
            + Yeni Sipariş
          </button>
        </div>
      </div>

      <NewOrderModal
        open={newOrderOpen}
        onClose={() => setNewOrderOpen(false)}
        onCreated={fetchOrders}
      />

      {/* Filtreler */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-card sm:grid-cols-2 lg:grid-cols-5">
        <label className="flex flex-col gap-1 text-xs font-medium text-slate-600">
          Müşteri (ad/telefon)
          <input
            type="text"
            value={customerQuery}
            onChange={(e) => setCustomerQuery(e.target.value)}
            placeholder="Ara…"
            data-testid="filter-customer"
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>

        <label className="flex flex-col gap-1 text-xs font-medium text-slate-600">
          Durum
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value as "" | OrderStatus)}
            data-testid="filter-status"
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          >
            <option value="">Tüm durumlar</option>
            {[...ACTIVE_STATUSES, ...CLOSED_STATUSES].map((s) => (
              <option key={s} value={s}>
                {STATUS_LABELS[s]}
              </option>
            ))}
          </select>
        </label>

        <label className="flex flex-col gap-1 text-xs font-medium text-slate-600">
          Öncelik
          <select
            value={priority}
            onChange={(e) => setPriority(e.target.value as "" | "normal" | "urgent")}
            data-testid="filter-priority"
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          >
            <option value="">Tümü</option>
            <option value="urgent">Acil</option>
            <option value="normal">Normal</option>
          </select>
        </label>

        <label className="flex flex-col gap-1 text-xs font-medium text-slate-600">
          Başlangıç
          <input
            type="date"
            value={createdFrom}
            onChange={(e) => setCreatedFrom(e.target.value)}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>

        <label className="flex flex-col gap-1 text-xs font-medium text-slate-600">
          Bitiş
          <input
            type="date"
            value={createdTo}
            onChange={(e) => setCreatedTo(e.target.value)}
            className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-800 outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>

        <label className="col-span-full flex items-center gap-2 text-sm text-slate-600">
          <input
            type="checkbox"
            checked={showClosed}
            onChange={(e) => setShowClosed(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          Teslim edilen / iptal olanları da göster
        </label>
      </div>

      {error && (
        <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
          {error}
        </p>
      )}

      {loading ? (
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-6">
          {columns.map((status) => (
            <section key={status} data-testid={`column-${status}`} className="flex flex-col gap-2">
              <div className="flex items-center justify-between px-1">
                <h2 className="text-sm font-semibold text-slate-700">{STATUS_LABELS[status]}</h2>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-500">
                  {grouped[status]?.length ?? 0}
                </span>
              </div>
              <div className="flex flex-col gap-2">
                {(grouped[status] ?? []).map((order) => (
                  <OrderCard key={order.id} order={order} customerLabel={customerLabel(order)} />
                ))}
                {(grouped[status]?.length ?? 0) === 0 && (
                  <p className="rounded-lg border border-dashed border-slate-200 p-3 text-center text-xs text-slate-400">
                    Kayıt yok
                  </p>
                )}
              </div>
            </section>
          ))}
        </div>
      )}
    </div>
  );
}
