"use client";

import { useCallback, useEffect, useState } from "react";

import type { CashBalance, FinanceEntry, FinanceSummary } from "@su-tup-bayii/shared-types";

import { FinanceEntryModal } from "@/components/finance/FinanceEntryModal";
import { apiGet, ApiRequestError } from "@/lib/api";
import {
  Button,
  Card,
  EmptyState,
  ErrorText,
  formatTRY,
  PageHeader,
  SelectField,
  TextField,
} from "@/components/ui";

function SummaryCard({
  label,
  value,
  accent,
}: {
  label: string;
  value: string;
  accent?: "income" | "expense" | "net";
}) {
  const valueColor =
    accent === "income"
      ? "text-emerald-600"
      : accent === "expense"
        ? "text-red-600"
        : accent === "net"
          ? "text-brand-700"
          : "text-slate-900";
  return (
    <Card>
      <p className="text-xs font-medium text-slate-400">{label}</p>
      <p className={`mt-1 text-xl font-semibold ${valueColor}`}>{value}</p>
    </Card>
  );
}

export default function FinancePage() {
  const [summary, setSummary] = useState<FinanceSummary | null>(null);
  const [cashBalance, setCashBalance] = useState<CashBalance | null>(null);
  const [entries, setEntries] = useState<FinanceEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [modalOpen, setModalOpen] = useState(false);

  // Tarih aralığı + tür filtresi (değişince yeniden çekilir).
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [entryTypeFilter, setEntryTypeFilter] = useState<"" | "income" | "expense">("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const summaryParams = new URLSearchParams();
      if (dateFrom) summaryParams.set("date_from", dateFrom);
      if (dateTo) summaryParams.set("date_to", dateTo);

      const entryParams = new URLSearchParams({ limit: "100" });
      if (dateFrom) entryParams.set("date_from", dateFrom);
      if (dateTo) entryParams.set("date_to", dateTo);
      if (entryTypeFilter) entryParams.set("entry_type", entryTypeFilter);

      const summaryQs = summaryParams.toString();
      const [summaryRes, cashRes, entriesRes] = await Promise.all([
        apiGet<FinanceSummary>(`/finance/summary${summaryQs ? `?${summaryQs}` : ""}`),
        apiGet<CashBalance>("/finance/cash-balance"),
        apiGet<FinanceEntry[]>(`/finance/entries?${entryParams.toString()}`),
      ]);
      setSummary(summaryRes);
      setCashBalance(cashRes);
      setEntries(entriesRes);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Finans verileri yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, [dateFrom, dateTo, entryTypeFilter]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Finans"
        action={<Button onClick={() => setModalOpen(true)}>+ Gelir / Gider Ekle</Button>}
      />

      <FinanceEntryModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreated={load}
      />

      {error && <ErrorText>{error}</ErrorText>}

      {/* Filtreler */}
      <Card>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <TextField
            label="Başlangıç"
            type="date"
            value={dateFrom}
            onChange={(e) => setDateFrom(e.target.value)}
          />
          <TextField
            label="Bitiş"
            type="date"
            value={dateTo}
            onChange={(e) => setDateTo(e.target.value)}
          />
          <SelectField
            label="Tür"
            value={entryTypeFilter}
            onChange={(e) => setEntryTypeFilter(e.target.value as "" | "income" | "expense")}
          >
            <option value="">Tümü</option>
            <option value="income">Gelir</option>
            <option value="expense">Gider</option>
          </SelectField>
        </div>
      </Card>

      {loading && !summary ? (
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : (
        <>
          {/* Özet kartları */}
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <SummaryCard
              label="Gelir"
              value={summary ? formatTRY(summary.total_income) : "-"}
              accent="income"
            />
            <SummaryCard
              label="Gider"
              value={summary ? formatTRY(summary.total_expense) : "-"}
              accent="expense"
            />
            <SummaryCard
              label="Satış"
              value={summary ? formatTRY(summary.total_sales) : "-"}
            />
            <SummaryCard
              label="Net"
              value={summary ? formatTRY(summary.net) : "-"}
              accent="net"
            />
          </div>

          {/* Kasa bakiyesi */}
          <Card>
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-medium text-slate-400">Kasa Bakiyesi</p>
                <p className="mt-1 text-2xl font-semibold text-slate-900">
                  {cashBalance ? formatTRY(cashBalance.balance) : "-"}
                </p>
              </div>
              {cashBalance?.as_of_date && (
                <span className="text-xs text-slate-400">
                  {cashBalance.as_of_date} itibarıyla
                </span>
              )}
            </div>
          </Card>

          {/* Hareket listesi */}
          <section className="rounded-xl border border-slate-200 bg-white shadow-card">
            <div className="border-b border-slate-100 px-4 py-3">
              <h2 className="text-sm font-semibold text-slate-700">Hareketler</h2>
            </div>
            {entries.length === 0 ? (
              <div className="p-4">
                <EmptyState text="Bu aralıkta finans hareketi yok." />
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-100 text-left text-xs text-slate-400">
                      <th className="px-4 py-2 font-medium">Tarih</th>
                      <th className="px-4 py-2 font-medium">Tür</th>
                      <th className="px-4 py-2 font-medium">Kategori</th>
                      <th className="px-4 py-2 text-right font-medium">Tutar</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {entries.map((entry) => (
                      <tr key={entry.id}>
                        <td className="px-4 py-2.5 text-slate-600">{entry.entry_date}</td>
                        <td className="px-4 py-2.5">
                          <span
                            className={`rounded-full px-2 py-0.5 text-xs font-medium ${
                              entry.entry_type === "income"
                                ? "bg-emerald-50 text-emerald-700"
                                : "bg-red-50 text-red-700"
                            }`}
                          >
                            {entry.entry_type === "income" ? "Gelir" : "Gider"}
                          </span>
                        </td>
                        <td className="px-4 py-2.5 text-slate-700">
                          {entry.category}
                          {entry.description && (
                            <span className="ml-2 text-xs text-slate-400">{entry.description}</span>
                          )}
                        </td>
                        <td
                          className={`px-4 py-2.5 text-right font-medium ${
                            entry.entry_type === "income" ? "text-emerald-600" : "text-red-600"
                          }`}
                        >
                          {entry.entry_type === "income" ? "+" : "−"}
                          {formatTRY(entry.amount)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
