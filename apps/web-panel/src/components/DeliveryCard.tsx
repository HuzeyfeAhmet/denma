"use client";

import { useState } from "react";

import type { DeliveryOrder } from "@su-tup-bayii/shared-types";

// Teslimatçı kartı (Faz 20). Dış mekân/güneş ışığı okunabilirliği için BÜYÜK
// font + YÜKSEK KONTRAST; büyük dokunma alanları. `done` (bugün teslim edilmiş)
// kartlar soluk/gri ve işlem yapılamaz gösterilir.
export function DeliveryCard({
  order,
  onDelivered,
  done = false,
}: {
  order: DeliveryOrder;
  onDelivered?: (id: string) => Promise<void>;
  done?: boolean;
}) {
  const isUrgent = order.priority === "urgent";
  const phoneDigits = order.customer_phone.replace(/[^\d+]/g, "");

  return (
    <article
      data-testid="delivery-card"
      data-order-id={order.id}
      className={
        "rounded-2xl border p-4 shadow-sm " +
        (done
          ? "border-[hsl(var(--hairline))] bg-[hsl(var(--surface-2))] opacity-60"
          : isUrgent
            ? "border-red-400 bg-white ring-2 ring-red-100"
            : "border-[hsl(var(--hairline-strong))] bg-white")
      }
    >
      <div className="flex items-start justify-between gap-2">
        <h2 className="text-xl font-bold text-[hsl(var(--text))]">{order.customer_name}</h2>
        {isUrgent && !done && (
          // Faz 21: nabız animasyonlu görsel "alarm" (ses/push bildirim Faz 22).
          <span className="shrink-0 animate-pulse rounded-lg bg-red-600 px-2.5 py-1 text-sm font-bold text-white">
            ACİL
          </span>
        )}
        {done && (
          <span className="shrink-0 rounded-lg bg-green-600 px-2.5 py-1 text-sm font-bold text-white">
            ✓ Teslim
          </span>
        )}
      </div>

      {/* Adres — en büyük, en yüksek kontrast (sahada asıl okunan bilgi) */}
      <p className="mt-2 text-lg font-semibold leading-snug text-[hsl(var(--text))]">
        {order.delivery_address}
      </p>

      {/* Telefon — tek dokunuşla arama */}
      {order.customer_phone && (
        <a
          href={`tel:${phoneDigits}`}
          className="mt-3 inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-base font-semibold text-white active:bg-slate-700"
        >
          📞 {order.customer_phone}
        </a>
      )}

      {/* Kalem özeti */}
      <ul className="mt-3 space-y-1">
        {order.items.map((item, i) => (
          <li key={i} className="flex justify-between text-base text-[hsl(var(--text))]">
            <span>{item.product_name}</span>
            <span className="font-semibold">× {item.quantity}</span>
          </li>
        ))}
      </ul>

      {order.note && (
        <p className="mt-2 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
          Not: {order.note}
        </p>
      )}

      {!done && onDelivered && (
        <DeliveredButton orderId={order.id} onDelivered={onDelivered} />
      )}
    </article>
  );
}

function DeliveredButton({
  orderId,
  onDelivered,
}: {
  orderId: string;
  onDelivered: (id: string) => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);

  async function click() {
    if (busy) return; // cift-tiklama korumasi
    setBusy(true);
    try {
      await onDelivered(orderId);
    } finally {
      setBusy(false);
    }
  }

  return (
    <button
      onClick={click}
      disabled={busy}
      data-testid="deliver-button"
      className="mt-4 w-full rounded-2xl bg-green-600 py-4 text-lg font-bold text-white transition active:bg-green-700 disabled:opacity-60"
    >
      {busy ? "Gönderiliyor…" : "✓ Teslim Edildi"}
    </button>
  );
}
