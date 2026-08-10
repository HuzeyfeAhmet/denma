"use client";

import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import type { DeliveryOrder } from "@su-tup-bayii/shared-types";

import { DeliveryCard } from "@/components/DeliveryCard";
import { NotificationBell } from "@/components/NotificationBell";
import { useNotificationsContext } from "@/components/NotificationsProvider";

export default function MyDeliveriesPage() {
  const router = useRouter();
  const [active, setActive] = useState<DeliveryOrder[]>([]);
  const [doneToday, setDoneToday] = useState<DeliveryOrder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [showDone, setShowDone] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch("/api/backend/orders/my-deliveries?include_delivered_today=true");
      if (!res.ok) {
        setError("Teslimatlar yüklenemedi.");
        return;
      }
      const all = (await res.json()) as DeliveryOrder[];
      setActive(all.filter((o) => o.status === "out_for_delivery"));
      setDoneToday(all.filter((o) => o.status === "delivered"));
    } catch {
      setError("Bağlantı hatası.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Faz 22: yeni bir acil sipariş bildirimi gelince teslimat listesini otomatik
  // tazele (tam sayfa yenileme yerine sadece ilgili veriyi yeniden çek).
  const { onOrderUrgent } = useNotificationsContext();
  useEffect(() => onOrderUrgent(() => void load()), [onOrderUrgent, load]);

  const markDelivered = useCallback(
    async (orderId: string) => {
      const res = await fetch(`/api/backend/orders/${orderId}/status`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: "delivered" }),
      });
      if (!res.ok) {
        // Teorik olarak olmamalı (buton yalnız kendi OUT_FOR_DELIVERY siparişinde
        // görünür); savunma amaçlı — kart listede kalır.
        setError("Teslim işlemi başarısız oldu. Lütfen tekrar deneyin.");
        return;
      }
      const delivered = (await res.json()) as { id: string };
      // Kartı aktiften kaldır, "bugün teslim" bölümüne taşı.
      setActive((prev) => prev.filter((o) => o.id !== orderId));
      setToast("Teslim edildi ✓");
      setTimeout(() => setToast(null), 2500);
      // Guncel donmus bilgiyi tazelemek icin arka planda yeniden yukle.
      void delivered;
      load();
    },
    [load],
  );

  async function onLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
    router.refresh();
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col">
      <header className="sticky top-0 z-10 flex items-center justify-between border-b border-[hsl(var(--hairline))] bg-white px-4 py-3">
        <h1 className="text-lg font-bold text-[hsl(var(--text))]">Bugünkü İşlerim</h1>
        <div className="flex items-center gap-2">
          <NotificationBell />
          <button
            onClick={onLogout}
            className="rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-1.5 text-sm font-medium text-[hsl(var(--text))] active:bg-[hsl(var(--surface-2))]"
          >
            Çıkış
          </button>
        </div>
      </header>

      <main className="flex-1 space-y-3 p-4">
        {error && (
          <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-base text-red-700">
            {error}
          </p>
        )}

        {loading ? (
          <p className="text-base text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
        ) : (
          <>
            {active.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-[hsl(var(--hairline-strong))] p-8 text-center">
                <p className="text-lg font-medium text-[hsl(var(--text-secondary))]">Bekleyen teslimat yok 🎉</p>
              </div>
            ) : (
              active.map((order) => (
                <DeliveryCard key={order.id} order={order} onDelivered={markDelivered} />
              ))
            )}

            {doneToday.length > 0 && (
              <div className="pt-2">
                <button
                  onClick={() => setShowDone((v) => !v)}
                  className="w-full rounded-xl bg-slate-200 py-3 text-base font-semibold text-[hsl(var(--text))] active:bg-slate-300"
                >
                  {showDone ? "Gizle" : `Bugün Teslim Ettiklerim (${doneToday.length})`}
                </button>
                {showDone && (
                  <div className="mt-3 space-y-3">
                    {doneToday.map((order) => (
                      <DeliveryCard key={order.id} order={order} done />
                    ))}
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </main>

      {toast && (
        <div className="pointer-events-none fixed inset-x-0 bottom-6 z-20 flex justify-center">
          <div className="rounded-full bg-green-600 px-5 py-3 text-base font-semibold text-white shadow-lg">
            {toast}
          </div>
        </div>
      )}
    </div>
  );
}
