import Link from "next/link";

import type { Order } from "@su-tup-bayii/shared-types";

import { PriorityBadge } from "@/components/StatusBadge";
import { formatCurrency, formatDateTime } from "@/lib/format";

function orderTotal(order: Order): string {
  const sum = order.items.reduce((acc, item) => acc + Number(item.line_total), 0);
  return sum.toFixed(2);
}

export function OrderCard({
  order,
  customerLabel,
}: {
  order: Order;
  customerLabel: string;
}) {
  const isUrgent = order.priority === "urgent";
  return (
    <Link
      href={`/orders/${order.id}`}
      data-testid="order-card"
      data-priority={order.priority}
      className={
        "press block rounded-2xl border bg-[hsl(var(--surface))] p-3.5 shadow-sm hover:-translate-y-0.5 hover:shadow-md " +
        (isUrgent ? "border-red-200 ring-1 ring-red-100" : "border-[hsl(var(--hairline))]")
      }
    >
      <div className="flex items-start justify-between gap-2">
        <p className="truncate text-sm font-semibold text-[hsl(var(--text))]">{customerLabel}</p>
        <PriorityBadge priority={order.priority} />
      </div>
      <p className="mt-1 truncate text-xs text-[hsl(var(--text-secondary))]">{order.delivery_address}</p>
      <div className="mt-3 flex items-center justify-between">
        <span className="t-caption text-xs text-[hsl(var(--text-tertiary))]">
          {order.items.length} kalem · {formatDateTime(order.created_at)}
        </span>
        <span className="text-sm font-semibold tracking-[-0.01em] text-[hsl(var(--text))]">
          {formatCurrency(orderTotal(order))}
        </span>
      </div>
    </Link>
  );
}
