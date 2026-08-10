"use client";

import { useEffect, useRef, useState } from "react";

import { useNotificationsContext } from "@/components/NotificationsProvider";
import { formatDateTime } from "@/lib/format";

// Bildirim zili + okunmamış rozeti + açılır liste + canlı toast (Faz 22).
// WebSocket üzerinden gelen yeni bildirimlerde sayaç/liste anlık güncellenir.
export function NotificationBell() {
  const { notifications, unreadCount, toast, markRead } = useNotificationsContext();
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement | null>(null);

  // Dışarı tıklayınca kapan.
  useEffect(() => {
    if (!open) return;
    function onClick(e: MouseEvent) {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((v) => !v)}
        aria-label="Bildirimler"
        data-testid="notification-bell"
        className="relative rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-1.5 text-sm font-medium text-[hsl(var(--text))] transition hover:bg-[hsl(var(--surface-2))]"
      >
        <span aria-hidden>🔔</span>
        {unreadCount > 0 && (
          <span
            data-testid="notification-badge"
            className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-red-600 px-1 text-xs font-bold text-white"
          >
            {unreadCount > 99 ? "99+" : unreadCount}
          </span>
        )}
      </button>

      {open && (
        <div className="absolute right-0 z-20 mt-2 w-80 overflow-hidden rounded-xl border border-[hsl(var(--hairline))] bg-white shadow-lg">
          <div className="border-b border-[hsl(var(--hairline))] px-4 py-2 text-sm font-semibold text-[hsl(var(--text))]">
            Bildirimler
          </div>
          <div className="max-h-96 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="px-4 py-6 text-center text-sm text-[hsl(var(--text-tertiary))]">Bildirim yok</p>
            ) : (
              notifications.map((n) => (
                <button
                  key={n.id}
                  onClick={() => {
                    if (!n.is_read) void markRead(n.id);
                  }}
                  className={
                    "block w-full border-t border-[hsl(var(--hairline))] px-4 py-3 text-left transition hover:bg-[hsl(var(--surface-2))] " +
                    (n.is_read ? "opacity-60" : "")
                  }
                >
                  <div className="flex items-start justify-between gap-2">
                    <span className="text-sm font-semibold text-[hsl(var(--text))]">{n.title}</span>
                    {!n.is_read && (
                      <span className="mt-1 h-2 w-2 shrink-0 rounded-full bg-red-500" />
                    )}
                  </div>
                  <p className="mt-0.5 text-sm text-[hsl(var(--text-secondary))]">{n.message}</p>
                  <p className="mt-1 text-xs text-[hsl(var(--text-tertiary))]">{formatDateTime(n.created_at)}</p>
                </button>
              ))
            )}
          </div>
        </div>
      )}

      {toast && (
        <div className="pointer-events-none fixed right-4 top-20 z-30 max-w-xs rounded-xl bg-slate-900 px-4 py-3 text-sm font-medium text-white shadow-lg">
          🔔 {toast}
        </div>
      )}
    </div>
  );
}
