"use client";

import { createContext, useContext } from "react";

import { useNotifications, type UseNotifications } from "@/lib/useNotifications";

// Tek bir WebSocket bağlantısını (ve bildirim durumunu) tüm panel/driver alt
// ağacıyla paylaşır — böylece hem header'daki zil hem de açık sayfalar (örn.
// sipariş panosu, onOrderUrgent ile) aynı canlı akışı kullanır, birden çok
// soket açılmaz.
const NotificationsContext = createContext<UseNotifications | null>(null);

export function NotificationsProvider({ children }: { children: React.ReactNode }) {
  const value = useNotifications();
  return (
    <NotificationsContext.Provider value={value}>{children}</NotificationsContext.Provider>
  );
}

export function useNotificationsContext(): UseNotifications {
  const value = useContext(NotificationsContext);
  if (value === null) {
    throw new Error("useNotificationsContext, NotificationsProvider içinde kullanılmalı.");
  }
  return value;
}
