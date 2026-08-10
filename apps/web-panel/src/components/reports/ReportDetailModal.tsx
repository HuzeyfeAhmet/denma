"use client";

import type { DailyReport } from "@su-tup-bayii/shared-types";

import { EmptyState, formatTRY, Modal } from "@/components/ui";

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-[hsl(var(--surface-2))] px-3 py-2">
      <p className="text-xs text-[hsl(var(--text-tertiary))]">{label}</p>
      <p className="mt-0.5 text-sm font-semibold text-[hsl(var(--text))]">{value}</p>
    </div>
  );
}

export function ReportDetailModal({
  report,
  onClose,
}: {
  report: DailyReport | null;
  onClose: () => void;
}) {
  return (
    <Modal
      open={report !== null}
      onClose={onClose}
      title={report ? `Gün Sonu Raporu — ${report.report_date}` : "Gün Sonu Raporu"}
    >
      {report && (
        <div className="flex flex-col gap-5">
          {/* Sayımlar */}
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
              Sipariş Sayımları
            </h3>
            <div className="grid grid-cols-3 gap-2">
              <Stat label="Toplam" value={String(report.total_order_count)} />
              <Stat label="Teslim" value={String(report.delivered_order_count)} />
              <Stat label="İptal" value={String(report.cancelled_order_count)} />
            </div>
          </div>

          {/* Finans */}
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
              Finans
            </h3>
            <div className="grid grid-cols-2 gap-2">
              <Stat label="Ciro (Satış)" value={formatTRY(report.total_sales)} />
              <Stat label="Gelir" value={formatTRY(report.total_income)} />
              <Stat label="Gider" value={formatTRY(report.total_expense)} />
              <Stat label="Net" value={formatTRY(report.net)} />
            </div>
          </div>

          {/* Kalan stok */}
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
              Kalan Stok
            </h3>
            {report.remaining_stock_snapshot.length === 0 ? (
              <EmptyState text="Stok anlık görüntüsü yok." />
            ) : (
              <div className="overflow-x-auto rounded-lg border border-[hsl(var(--hairline))]">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-[hsl(var(--hairline))] text-left text-xs text-[hsl(var(--text-tertiary))]">
                      <th className="px-3 py-2 font-medium">Ürün</th>
                      <th className="px-3 py-2 text-right font-medium">Adet</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[hsl(var(--hairline))]">
                    {report.remaining_stock_snapshot.map((item) => (
                      <tr key={item.product_id}>
                        <td className="px-3 py-2 text-[hsl(var(--text))]">{item.product_name}</td>
                        <td className="px-3 py-2 text-right text-[hsl(var(--text))]">
                          {item.stock_quantity}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}
    </Modal>
  );
}
