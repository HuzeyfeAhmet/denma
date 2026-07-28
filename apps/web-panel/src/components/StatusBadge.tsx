import type { OrderStatus } from "@su-tup-bayii/shared-types";

import { STATUS_LABELS, STATUS_STYLES } from "@/lib/format";

export function StatusBadge({ status }: { status: OrderStatus }) {
  return (
    <span
      className={
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium " +
        STATUS_STYLES[status]
      }
    >
      {STATUS_LABELS[status]}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: "normal" | "urgent" }) {
  if (priority !== "urgent") return null;
  // Faz 21: hafif görsel "alarm" — nabız animasyonu. Gerçek zamanlı bildirim
  // (ses/push) Faz 22'ye bırakıldı (bkz. docs/urgent-order-system.md).
  return (
    <span className="inline-flex animate-pulse items-center gap-1 rounded-full bg-red-600 px-2 py-0.5 text-xs font-semibold text-white">
      ● Acil
    </span>
  );
}
