"use client";

import { useEffect, useState } from "react";

import type { Customer, Product } from "@su-tup-bayii/shared-types";

import { ApiRequestError, apiGet, apiPost } from "@/lib/api";
import { Button, ErrorText, Modal, SelectField, TextField, TextareaField } from "@/components/ui";

type ItemRow = { productId: string; quantity: number };

export function NewOrderModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [customerId, setCustomerId] = useState("");
  const [priority, setPriority] = useState<"normal" | "urgent">("normal");
  const [address, setAddress] = useState("");
  const [note, setNote] = useState("");
  const [rows, setRows] = useState<ItemRow[]>([{ productId: "", quantity: 1 }]);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!open) return;
    (async () => {
      try {
        const [cs, ps] = await Promise.all([
          apiGet<Customer[]>("/customers?limit=200"),
          apiGet<Product[]>("/products?is_active=true&limit=200"),
        ]);
        setCustomers(cs);
        setProducts(ps);
      } catch {
        setError("Müşteri/ürün listesi yüklenemedi.");
      }
    })();
  }, [open]);

  // Müşteri seçilince adresi otomatik doldur (düzenlenebilir kalır).
  useEffect(() => {
    const c = customers.find((x) => x.id === customerId);
    if (c && c.address) setAddress(c.address);
  }, [customerId, customers]);

  function updateRow(i: number, patch: Partial<ItemRow>) {
    setRows((prev) => prev.map((r, idx) => (idx === i ? { ...r, ...patch } : r)));
  }

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    const items = rows
      .filter((r) => r.productId && r.quantity > 0)
      .map((r) => ({ product_id: r.productId, quantity: r.quantity }));
    if (!customerId) return setError("Müşteri seçin.");
    if (items.length === 0) return setError("En az bir ürün ekleyin.");

    setSaving(true);
    try {
      await apiPost("/orders", {
        customer_id: customerId,
        items,
        priority,
        note: note || null,
        delivery_address: address || null,
      });
      onCreated();
      onClose();
      // Formu sıfırla.
      setCustomerId("");
      setPriority("normal");
      setAddress("");
      setNote("");
      setRows([{ productId: "", quantity: 1 }]);
    } catch (err) {
      // 409 = yetersiz stok; backend mesajı hangi üründen ne kadar eksik söyler.
      setError(err instanceof ApiRequestError ? err.message : "Sipariş oluşturulamadı.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal open={open} onClose={onClose} title="Yeni Sipariş">
      <form onSubmit={onSubmit} className="space-y-4">
        <SelectField
          label="Müşteri"
          value={customerId}
          onChange={(e) => setCustomerId(e.target.value)}
          required
        >
          <option value="">Seçin…</option>
          {customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.full_name} — {c.phone}
            </option>
          ))}
        </SelectField>

        <div className="space-y-2">
          <span className="text-xs font-medium text-[hsl(var(--text-secondary))]">Ürünler</span>
          {rows.map((row, i) => (
            <div key={i} className="flex items-end gap-2">
              <div className="flex-1">
                <SelectField
                  label=""
                  value={row.productId}
                  onChange={(e) => updateRow(i, { productId: e.target.value })}
                >
                  <option value="">Ürün seçin…</option>
                  {products.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.sales_price} ₺, stok {p.stock_quantity})
                    </option>
                  ))}
                </SelectField>
              </div>
              <input
                type="number"
                min={1}
                value={row.quantity}
                onChange={(e) => updateRow(i, { quantity: Number(e.target.value) })}
                className="w-20 rounded-lg border border-[hsl(var(--hairline-strong))] px-2 py-2 text-sm"
                aria-label="Adet"
              />
              {rows.length > 1 && (
                <button
                  type="button"
                  onClick={() => setRows((prev) => prev.filter((_, idx) => idx !== i))}
                  className="rounded-lg px-2 py-2 text-red-600 hover:bg-red-50"
                  aria-label="Kaldır"
                >
                  ✕
                </button>
              )}
            </div>
          ))}
          <button
            type="button"
            onClick={() => setRows((prev) => [...prev, { productId: "", quantity: 1 }])}
            className="text-sm font-medium text-brand-700 hover:underline"
          >
            + Ürün Ekle
          </button>
        </div>

        <SelectField
          label="Öncelik"
          value={priority}
          onChange={(e) => setPriority(e.target.value as "normal" | "urgent")}
        >
          <option value="normal">Normal</option>
          <option value="urgent">Acil</option>
        </SelectField>

        <TextField
          label="Teslimat Adresi"
          value={address}
          onChange={(e) => setAddress(e.target.value)}
          placeholder="Boş bırakılırsa müşterinin kayıtlı adresi kullanılır"
        />

        <TextareaField label="Not" value={note} onChange={(e) => setNote(e.target.value)} rows={2} />

        <ErrorText>{error}</ErrorText>

        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            İptal
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Oluşturuluyor…" : "Sipariş Oluştur"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
