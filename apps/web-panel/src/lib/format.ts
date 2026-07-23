import type { OrderPriority, OrderStatus } from "@su-tup-bayii/shared-types";

export const STATUS_LABELS: Record<OrderStatus, string> = {
  new: "Yeni",
  confirmed: "Onaylandı",
  preparing: "Hazırlanıyor",
  out_for_delivery: "Yolda",
  delivered: "Teslim Edildi",
  cancelled: "İptal",
};

export const PRIORITY_LABELS: Record<OrderPriority, string> = {
  normal: "Normal",
  urgent: "Acil",
};

// Todo gorunumunde varsayilan gorunen ("aktif") kolonlar. DELIVERED/CANCELLED
// varsayilan gizli, bir filtreyle acilir (Faz 15 Bolum 7).
export const ACTIVE_STATUSES: OrderStatus[] = [
  "new",
  "confirmed",
  "preparing",
  "out_for_delivery",
];
export const CLOSED_STATUSES: OrderStatus[] = ["delivered", "cancelled"];
export const ALL_STATUSES: OrderStatus[] = [...ACTIVE_STATUSES, ...CLOSED_STATUSES];

// Durum -> statik Tailwind sinif dizeleri (JIT'in toplayabilmesi icin sabit).
export const STATUS_STYLES: Record<OrderStatus, string> = {
  new: "bg-slate-100 text-slate-700 ring-1 ring-inset ring-slate-200",
  confirmed: "bg-blue-50 text-blue-700 ring-1 ring-inset ring-blue-200",
  preparing: "bg-amber-50 text-amber-700 ring-1 ring-inset ring-amber-200",
  out_for_delivery: "bg-violet-50 text-violet-700 ring-1 ring-inset ring-violet-200",
  delivered: "bg-green-50 text-green-700 ring-1 ring-inset ring-green-200",
  cancelled: "bg-red-50 text-red-700 ring-1 ring-inset ring-red-200",
};

export function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  const parsed = new Date(iso);
  if (Number.isNaN(parsed.getTime())) return "—";
  return parsed.toLocaleString("tr-TR", { dateStyle: "medium", timeStyle: "short" });
}

export function formatCurrency(value: string): string {
  const num = Number(value);
  if (Number.isNaN(num)) return value;
  return (
    num.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₺"
  );
}
