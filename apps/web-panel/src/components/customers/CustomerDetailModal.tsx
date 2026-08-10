"use client";

import { useCallback, useEffect, useState } from "react";

import type {
  Customer,
  CustomerSummary,
  SubscriberHistoryEntry,
} from "@su-tup-bayii/shared-types";

import { ApiRequestError, apiGet, apiPatch } from "@/lib/api";
import { formatDateTime } from "@/lib/format";
import { Button, EmptyState, ErrorText, Modal } from "@/components/ui";

const ACTION_LABELS: Record<SubscriberHistoryEntry["action"], string> = {
  assigned: "Atandı",
  reassigned: "Yeniden atandı",
  removed: "Kaldırıldı",
};

// Müşteri detayı: özet (sipariş sayısı / son sipariş / favori ürün), abone
// numarası atama/değiştirme (409'da force_reassign onayı) ve abone geçmişi.
// Düzenle/Pasifleştir aksiyonlarını da barındırır (Faz 19.5).
export function CustomerDetailModal({
  customer,
  onClose,
  onUpdated,
  onEditRequest,
}: {
  customer: Customer | null;
  onClose: () => void;
  onUpdated: (customer: Customer) => void;
  onEditRequest: (customer: Customer) => void;
}) {
  const open = customer !== null;

  const [summary, setSummary] = useState<CustomerSummary | null>(null);
  const [history, setHistory] = useState<SubscriberHistoryEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Abone numarası kontrolü.
  const [subscriberInput, setSubscriberInput] = useState("");
  const [savingSub, setSavingSub] = useState(false);
  const [subError, setSubError] = useState<string | null>(null);
  // 409 çakışmasında force_reassign ile tekrar deneme teklifi.
  const [conflict, setConflict] = useState(false);

  // Pasifleştirme.
  const [deactivating, setDeactivating] = useState(false);

  const loadDetail = useCallback(async (id: string) => {
    setLoading(true);
    setError(null);
    try {
      const [sum, hist] = await Promise.all([
        apiGet<CustomerSummary>(`/customers/${id}/summary`),
        apiGet<SubscriberHistoryEntry[]>(`/customers/${id}/subscriber-history`),
      ]);
      setSummary(sum);
      setHistory(hist);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Detay yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!customer) return;
    setSummary(null);
    setHistory([]);
    setSubscriberInput(customer.subscriber_number ?? "");
    setSubError(null);
    setConflict(false);
    loadDetail(customer.id);
  }, [customer, loadDetail]);

  const assignSubscriber = useCallback(
    async (force: boolean) => {
      if (!customer) return;
      setSavingSub(true);
      setSubError(null);
      try {
        const trimmed = subscriberInput.trim();
        const updated = await apiPatch<Customer>(
          `/customers/${customer.id}/subscriber-number`,
          { subscriber_number: trimmed === "" ? null : trimmed, force_reassign: force },
        );
        setConflict(false);
        onUpdated(updated);
        await loadDetail(customer.id);
      } catch (err) {
        if (err instanceof ApiRequestError) {
          setSubError(err.message);
          // 409 = numara başka müşteride; force_reassign ile tekrar denenebilir.
          setConflict(err.status === 409);
        } else {
          setSubError("İşlem başarısız.");
          setConflict(false);
        }
      } finally {
        setSavingSub(false);
      }
    },
    [customer, subscriberInput, onUpdated, loadDetail],
  );

  async function onDeactivate() {
    if (!customer) return;
    setError(null);
    setDeactivating(true);
    try {
      const updated = await apiPatch<Customer>(`/customers/${customer.id}/deactivate`);
      onUpdated(updated);
      onClose();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "İşlem başarısız.");
    } finally {
      setDeactivating(false);
    }
  }

  if (!customer) return null;

  return (
    <Modal open={open} onClose={onClose} title={customer.full_name}>
      <div className="space-y-5">
        {/* Müşteri bilgileri */}
        <section className="space-y-1 text-sm text-[hsl(var(--text))]">
          <div className="flex justify-between">
            <span className="text-[hsl(var(--text-secondary))]">Telefon</span>
            <span>{customer.phone}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[hsl(var(--text-secondary))]">Mahalle</span>
            <span>{customer.neighborhood ?? "—"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[hsl(var(--text-secondary))]">Adres</span>
            <span className="max-w-[60%] text-right">{customer.address ?? "—"}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-[hsl(var(--text-secondary))]">Durum</span>
            <span>{customer.is_active ? "Aktif" : "Pasif"}</span>
          </div>
          {customer.notes && (
            <div className="flex justify-between">
              <span className="text-[hsl(var(--text-secondary))]">Not</span>
              <span className="max-w-[60%] text-right">{customer.notes}</span>
            </div>
          )}
        </section>

        {/* Özet */}
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
            Özet
          </h3>
          {loading && !summary ? (
            <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
          ) : summary ? (
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="rounded-lg bg-[hsl(var(--surface-2))] p-3">
                <div className="text-lg font-semibold text-[hsl(var(--text))]">
                  {summary.total_order_count}
                </div>
                <div className="text-xs text-[hsl(var(--text-secondary))]">Toplam Sipariş</div>
              </div>
              <div className="rounded-lg bg-[hsl(var(--surface-2))] p-3">
                <div className="text-sm font-semibold text-[hsl(var(--text))]">
                  {summary.last_order_date
                    ? formatDateTime(summary.last_order_date)
                    : "—"}
                </div>
                <div className="text-xs text-[hsl(var(--text-secondary))]">Son Sipariş</div>
              </div>
              <div className="rounded-lg bg-[hsl(var(--surface-2))] p-3">
                <div className="text-sm font-semibold text-[hsl(var(--text))]">
                  {summary.favorite_product_name ?? "—"}
                </div>
                <div className="text-xs text-[hsl(var(--text-secondary))]">Favori Ürün</div>
              </div>
            </div>
          ) : (
            <EmptyState text="Özet bulunamadı." />
          )}
        </section>

        {/* Abone numarası */}
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
            Abone Numarası
          </h3>
          <div className="flex items-end gap-2">
            <label className="flex flex-1 flex-col gap-1 text-xs font-medium text-[hsl(var(--text-secondary))]">
              Numara
              <input
                value={subscriberInput}
                onChange={(e) => {
                  setSubscriberInput(e.target.value);
                  setConflict(false);
                  setSubError(null);
                }}
                placeholder="Boş bırakılırsa numara kaldırılır"
                className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm text-[hsl(var(--text))] outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
              />
            </label>
            <Button
              type="button"
              onClick={() => assignSubscriber(false)}
              disabled={savingSub}
            >
              {savingSub ? "…" : "Kaydet"}
            </Button>
          </div>
          <div className="mt-2 space-y-2">
            <ErrorText>{subError}</ErrorText>
            {conflict && (
              <Button
                type="button"
                variant="danger"
                onClick={() => assignSubscriber(true)}
                disabled={savingSub}
              >
                Yine de bu müşteriye ata (yeniden atama)
              </Button>
            )}
          </div>
        </section>

        {/* Abone geçmişi */}
        <section>
          <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
            Abone Geçmişi
          </h3>
          {history.length === 0 ? (
            <EmptyState text="Kayıt yok." />
          ) : (
            <ul className="space-y-2">
              {history.map((h) => (
                <li
                  key={h.id}
                  className="flex items-center justify-between rounded-lg border border-[hsl(var(--hairline))] px-3 py-2 text-sm"
                >
                  <span className="font-medium text-[hsl(var(--text))]">
                    {h.subscriber_number}{" "}
                    <span className="font-normal text-[hsl(var(--text-secondary))]">
                      · {ACTION_LABELS[h.action]}
                    </span>
                  </span>
                  <span className="text-xs text-[hsl(var(--text-tertiary))]">
                    {formatDateTime(h.created_at)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </section>

        <ErrorText>{error}</ErrorText>

        {/* Aksiyonlar */}
        <div className="flex justify-between border-t border-[hsl(var(--hairline))] pt-4">
          {customer.is_active ? (
            <Button
              type="button"
              variant="danger"
              onClick={onDeactivate}
              disabled={deactivating}
            >
              {deactivating ? "…" : "Pasifleştir"}
            </Button>
          ) : (
            <span />
          )}
          <Button type="button" variant="secondary" onClick={() => onEditRequest(customer)}>
            Düzenle
          </Button>
        </div>
      </div>
    </Modal>
  );
}
