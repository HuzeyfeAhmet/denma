"use client";

import { useCallback, useEffect, useState } from "react";

import type { DailyReport } from "@su-tup-bayii/shared-types";

import { ReportDetailModal } from "@/components/reports/ReportDetailModal";
import { apiGet, apiPost, ApiRequestError } from "@/lib/api";
import {
  Button,
  Card,
  EmptyState,
  ErrorText,
  formatTRY,
  PageHeader,
  TextField,
} from "@/components/ui";

export default function ReportsPage() {
  const [reports, setReports] = useState<DailyReport[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [closing, setClosing] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [selected, setSelected] = useState<DailyReport | null>(null);

  // Tarih aralığı filtresi.
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (dateFrom) params.set("date_from", dateFrom);
      if (dateTo) params.set("date_to", dateTo);
      const qs = params.toString();
      setReports(await apiGet<DailyReport[]>(`/reports/daily${qs ? `?${qs}` : ""}`));
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Raporlar yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, [dateFrom, dateTo]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCloseDay() {
    setClosing(true);
    setError(null);
    setNotice(null);
    try {
      const report = await apiPost<DailyReport>("/reports/daily");
      setNotice(`${report.report_date} günü kapatıldı.`);
      await load();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Gün kapatılamadı.");
    } finally {
      setClosing(false);
    }
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Raporlar"
        action={
          <Button onClick={handleCloseDay} disabled={closing}>
            {closing ? "Kapatılıyor…" : "Bugünü Kapat"}
          </Button>
        }
      />

      {notice && (
        <p
          role="status"
          className="rounded-lg bg-emerald-50 px-3 py-2 text-sm text-emerald-700"
        >
          {notice}
        </p>
      )}
      {error && <ErrorText>{error}</ErrorText>}

      {/* Filtreler */}
      <Card>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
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
        </div>
      </Card>

      {loading ? (
        <p className="text-sm text-slate-500">Yükleniyor…</p>
      ) : reports.length === 0 ? (
        <EmptyState text="Henüz gün sonu raporu yok. “Bugünü Kapat” ile ilk raporu oluşturun." />
      ) : (
        <section className="rounded-xl border border-slate-200 bg-white shadow-card">
          <div className="border-b border-slate-100 px-4 py-3">
            <h2 className="text-sm font-semibold text-slate-700">Geçmiş Raporlar</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-left text-xs text-slate-400">
                  <th className="px-4 py-2 font-medium">Tarih</th>
                  <th className="px-4 py-2 text-right font-medium">Toplam Sipariş</th>
                  <th className="px-4 py-2 text-right font-medium">Teslim</th>
                  <th className="px-4 py-2 text-right font-medium">İptal</th>
                  <th className="px-4 py-2 text-right font-medium">Ciro</th>
                  <th className="px-4 py-2 text-right font-medium">Net</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reports.map((report) => (
                  <tr
                    key={report.id}
                    onClick={() => setSelected(report)}
                    className="cursor-pointer transition hover:bg-slate-50"
                  >
                    <td className="px-4 py-2.5 font-medium text-slate-800">
                      {report.report_date}
                    </td>
                    <td className="px-4 py-2.5 text-right text-slate-600">
                      {report.total_order_count}
                    </td>
                    <td className="px-4 py-2.5 text-right text-slate-600">
                      {report.delivered_order_count}
                    </td>
                    <td className="px-4 py-2.5 text-right text-slate-600">
                      {report.cancelled_order_count}
                    </td>
                    <td className="px-4 py-2.5 text-right text-slate-700">
                      {formatTRY(report.total_sales)}
                    </td>
                    <td className="px-4 py-2.5 text-right font-medium text-brand-700">
                      {formatTRY(report.net)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}

      <ReportDetailModal report={selected} onClose={() => setSelected(null)} />
    </div>
  );
}
