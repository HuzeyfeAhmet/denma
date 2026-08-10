"use client";

import { useCallback, useEffect, useState } from "react";

import type { Product, StockMovement } from "@su-tup-bayii/shared-types";

import { apiGet, apiPost, ApiRequestError } from "@/lib/api";
import { Button, EmptyState, ErrorText, Modal, SelectField, TextareaField, TextField } from "@/components/ui";

// Stok hareketi modalı (Faz 13). İki bölüm:
//  (a) yeni stok hareketi ekleme (giriş/çıkış) — POST /products/{id}/stock-movements
//      Yetersiz stokta backend 409 döner; mesajı olduğu gibi gösteririz.
//  (b) hareket geçmişi tablosu — GET /products/{id}/stock-movements

type Props = {
  open: boolean;
  onClose: () => void;
  // Hareket kaydedilince ürün listesindeki stok değerini tazelemek için.
  onMoved: () => void;
  product: Product | null;
};

const MOVEMENT_LABEL: Record<StockMovement["movement_type"], string> = {
  in: "Giriş",
  out: "Çıkış",
};

function formatDateTime(iso: string): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("tr-TR", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function StockMovementModal({ open, onClose, onMoved, product }: Props) {
  const [movementType, setMovementType] = useState<StockMovement["movement_type"]>("in");
  const [quantity, setQuantity] = useState("");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState<string | null>(null);

  const [history, setHistory] = useState<StockMovement[]>([]);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [historyError, setHistoryError] = useState<string | null>(null);

  const loadHistory = useCallback(async () => {
    if (!product) return;
    setLoadingHistory(true);
    setHistoryError(null);
    try {
      const list = await apiGet<StockMovement[]>(
        `/products/${product.id}/stock-movements?limit=100`,
      );
      setHistory(list);
    } catch (err) {
      setHistoryError(err instanceof ApiRequestError ? err.message : "Hareket geçmişi yüklenemedi.");
    } finally {
      setLoadingHistory(false);
    }
  }, [product]);

  // Modal açıldığında formu sıfırla ve geçmişi yükle.
  useEffect(() => {
    if (!open) return;
    setMovementType("in");
    setQuantity("");
    setNote("");
    setFormError(null);
    loadHistory();
  }, [open, loadHistory]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!product) return;
    setFormError(null);

    const qty = Number(quantity);
    if (!Number.isInteger(qty) || qty <= 0) {
      setFormError("Adet, 0'dan büyük bir tam sayı olmalıdır.");
      return;
    }

    setSaving(true);
    try {
      const body: Record<string, unknown> = { movement_type: movementType, quantity: qty };
      if (note.trim()) body.note = note.trim();
      await apiPost<StockMovement>(`/products/${product.id}/stock-movements`, body);
      setQuantity("");
      setNote("");
      await loadHistory();
      onMoved();
    } catch (err) {
      // 409: yetersiz stok — backend hangi üründen ne kadar eksik olduğunu söyler.
      setFormError(err instanceof ApiRequestError ? err.message : "Stok hareketi kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  };

  const title = product ? `Stok — ${product.name}` : "Stok";

  return (
    <Modal open={open} onClose={onClose} title={title}>
      {product && (
        <div className="space-y-5">
          <div className="rounded-lg bg-[hsl(var(--surface-2))] px-3 py-2 text-xs text-[hsl(var(--text-secondary))]">
            Mevcut stok:{" "}
            <span className="font-semibold text-[hsl(var(--text))]">{product.stock_quantity}</span> adet ·
            Min: {product.min_stock_level}
          </div>

          {/* (a) Yeni hareket formu */}
          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <SelectField
                label="Hareket türü"
                value={movementType}
                onChange={(e) =>
                  setMovementType(e.target.value as StockMovement["movement_type"])
                }
              >
                <option value="in">Giriş (+)</option>
                <option value="out">Çıkış (−)</option>
              </SelectField>
              <TextField
                label="Adet"
                value={quantity}
                onChange={(e) => setQuantity(e.target.value)}
                type="number"
                min={1}
                step={1}
                placeholder="0"
              />
            </div>

            <TextareaField
              label="Not (opsiyonel)"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              rows={2}
              placeholder="Örn. tedarikçiden gelen sevkiyat"
            />

            <ErrorText>{formError}</ErrorText>

            <div className="flex justify-end">
              <Button type="submit" disabled={saving}>
                {saving ? "Kaydediliyor…" : "Hareket Ekle"}
              </Button>
            </div>
          </form>

          {/* (b) Hareket geçmişi */}
          <div>
            <h3 className="mb-2 text-sm font-semibold text-[hsl(var(--text))]">Hareket Geçmişi</h3>
            {historyError && <ErrorText>{historyError}</ErrorText>}
            {loadingHistory ? (
              <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
            ) : history.length === 0 ? (
              <EmptyState text="Henüz stok hareketi yok." />
            ) : (
              <div className="max-h-64 overflow-y-auto rounded-lg border border-[hsl(var(--hairline))]">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-xs text-[hsl(var(--text-tertiary))]">
                      <th className="px-3 py-2 font-medium">Tür</th>
                      <th className="px-3 py-2 font-medium">Adet</th>
                      <th className="px-3 py-2 font-medium">Stok</th>
                      <th className="px-3 py-2 font-medium">Açıklama</th>
                      <th className="px-3 py-2 font-medium">Tarih</th>
                    </tr>
                  </thead>
                  <tbody>
                    {history.map((m) => (
                      <tr key={m.id} className="border-t border-[hsl(var(--hairline))]">
                        <td className="px-3 py-2">
                          <span
                            className={
                              m.movement_type === "in"
                                ? "font-medium text-emerald-600"
                                : "font-medium text-amber-600"
                            }
                          >
                            {MOVEMENT_LABEL[m.movement_type]}
                          </span>
                        </td>
                        <td className="px-3 py-2 text-[hsl(var(--text))]">
                          {m.movement_type === "in" ? "+" : "−"}
                          {m.quantity}
                        </td>
                        <td className="px-3 py-2 text-[hsl(var(--text-secondary))]">
                          {m.previous_quantity} → {m.new_quantity}
                        </td>
                        <td className="max-w-[12rem] truncate px-3 py-2 text-[hsl(var(--text-secondary))]" title={m.note ?? undefined}>
                          {m.note?.trim() ? m.note : "—"}
                        </td>
                        <td className="px-3 py-2 text-[hsl(var(--text-secondary))]">{formatDateTime(m.created_at)}</td>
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
