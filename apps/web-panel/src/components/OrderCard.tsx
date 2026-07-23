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
        "block rounded-xl border bg-white p-3 shadow-card transition hover:shadow-md " +
        (isUrgent ? "border-red-300 ring-1 ring-red-100" : "border-slate-200")
      }
    >
      <div className="flex items-start justify-between gap-2">
        <p className="truncate text-sm font-semibold text-slate-800">{customerLabel}</p>
        <PriorityBadge priority={order.priority} />
      </div>
      <p className="mt-1 truncate text-xs text-slate-500">{order.delivery_address}</p>
      <div className="mt-3 flex items-center justify-between">
        <span className="text-xs text-slate-400">
          {order.items.length} kalem · {formatDateTime(order.created_at)}
        </span>
        <span className="text-sm font-semibold text-slate-900">
          {formatCurrency(orderTotal(order))}
        </span>
      </div>
    </Link>
  );
}
