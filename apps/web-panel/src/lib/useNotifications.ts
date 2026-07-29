"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import type { Notification, NotificationWsPayload } from "@su-tup-bayii/shared-types";

import { apiGet, apiPatch, apiPost } from "@/lib/api";

// Tarayıcının bağlanacağı backend WebSocket kök adresi. BACKEND_URL sunucu-özel
// olduğundan (tarayıcıya sızmaz), WS için ayrı bir PUBLIC değişken gerekir.
// e2e Windows'ta çalışmadığından bu fazda yalnız derleme/tip doğrulanır; gerçek
// ortamda NEXT_PUBLIC_WS_URL ile ayarlanır (bkz. docs/notification-system.md).
const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws/notifications";

export interface UseNotifications {
  notifications: Notification[];
  unreadCount: number;
  toast: string | null;
  refresh: () => Promise<void>;
  markRead: (id: string) => Promise<void>;
  /** Yeni bir acil sipariş bildirimi geldiğinde tetiklenir — açık sayfa ilgili
   * veriyi yeniden çekmek için buna abone olabilir (Faz 21 pulse'ı canlı). */
  onOrderUrgent: (cb: () => void) => () => void;
}

export function useNotifications(): UseNotifications {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [toast, setToast] = useState<string | null>(null);

  const socketRef = useRef<WebSocket | null>(null);
  const reconnectRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const closedRef = useRef(false);
  const urgentSubsRef = useRef<Set<() => void>>(new Set());
  // connect ile scheduleReconnect birbirini çağırır; karşılıklı useCallback
  // bağımlılığından kaçınmak için connect bir ref üzerinden çağrılır.
  const connectRef = useRef<() => void>(() => {});

  const refresh = useCallback(async () => {
    try {
      const [list, count] = await Promise.all([
        apiGet<Notification[]>("/notifications?limit=50"),
        apiGet<{ count: number }>("/notifications/unread-count"),
      ]);
      setNotifications(list);
      setUnreadCount(count.count);
    } catch {
      // Sessiz geç — bildirimler ikincil bir özelliktir, ana akışı bozmamalı.
    }
  }, []);

  const markRead = useCallback(async (id: string) => {
    try {
      await apiPatch(`/notifications/${id}/read`, {});
      setNotifications((prev) =>
        prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)),
      );
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // yok say
    }
  }, []);

  const onOrderUrgent = useCallback((cb: () => void) => {
    urgentSubsRef.current.add(cb);
    return () => {
      urgentSubsRef.current.delete(cb);
    };
  }, []);

  const scheduleReconnect = useCallback(() => {
    if (closedRef.current || reconnectRef.current) return;
    reconnectRef.current = setTimeout(() => {
      reconnectRef.current = null;
      connectRef.current();
    }, 5000);
  }, []);

  // WebSocket bağlantısı: ticket al → bağlan → mesajda listeyi/sayacı güncelle +
  // toast göster. Ticket tek kullanımlık olduğundan her (yeniden) bağlanışta yeni
  // ticket alınır (bkz. ADR-038).
  const connect = useCallback(async () => {
    if (closedRef.current) return;
    let ticket: string;
    try {
      const res = await apiPost<{ ticket: string; expires_in: number }>("/ws-ticket");
      ticket = res.ticket;
    } catch {
      scheduleReconnect();
      return;
    }

    const socket = new WebSocket(`${WS_URL}?ticket=${encodeURIComponent(ticket)}`);
    socketRef.current = socket;

    socket.onmessage = (event) => {
      let payload: NotificationWsPayload;
      try {
        payload = JSON.parse(event.data as string);
      } catch {
        return;
      }
      // Canlı geldi: sayacı artır, toast göster, listeyi tazele.
      setUnreadCount((c) => c + 1);
      setToast(payload.title);
      window.setTimeout(() => setToast(null), 4000);
      void refresh();
      if (payload.notification_type === "order_urgent") {
        urgentSubsRef.current.forEach((cb) => cb());
      }
    };

    socket.onclose = () => {
      socketRef.current = null;
      scheduleReconnect();
    };
    socket.onerror = () => {
      socket.close();
    };
  }, [refresh, scheduleReconnect]);

  useEffect(() => {
    connectRef.current = () => void connect();
  }, [connect]);

  useEffect(() => {
    closedRef.current = false;
    void refresh();
    void connect();
    return () => {
      closedRef.current = true;
      if (reconnectRef.current) clearTimeout(reconnectRef.current);
      socketRef.current?.close();
    };
  }, [refresh, connect]);

  return { notifications, unreadCount, toast, refresh, markRead, onOrderUrgent };
}
