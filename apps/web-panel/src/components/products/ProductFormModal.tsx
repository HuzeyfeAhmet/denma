"use client";

import { useEffect, useState } from "react";

import type { Category, Product } from "@su-tup-bayii/shared-types";

import { apiPatch, apiPost, ApiRequestError } from "@/lib/api";
import { Button, ErrorText, Modal, SelectField, TextField } from "@/components/ui";

// Ürün oluşturma/düzenleme modalı (Faz 12).
// KRİTİK: stock_quantity SALT-OKUNURDUR — bu formda alanı YOKTUR, stok yalnız
// stok hareketiyle değişir. Mevcut ürün düzenlenirken stok sadece bilgi amaçlı
// gösterilir (input değil).

type Props = {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  categories: Category[];
  // null ise "yeni ürün", dolu ise "düzenle" modu.
  product: Product | null;
};

type FormState = {
  name: string;
  category_id: string;
  sales_price: string;
  purchase_price: string;
  min_stock_level: string;
};

const EMPTY: FormState = {
  name: "",
  category_id: "",
  sales_price: "",
  purchase_price: "",
  min_stock_level: "0",
};

export function ProductFormModal({ open, onClose, onSaved, categories, product }: Props) {
  const [form, setForm] = useState<FormState>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isEdit = product !== null;

  // Modal açıldığında formu ilgili ürüne (veya boş duruma) göre doldur.
  useEffect(() => {
    if (!open) return;
    setError(null);
    if (product) {
      setForm({
        name: product.name,
        category_id: product.category_id ?? "",
        sales_price: product.sales_price,
        purchase_price: product.purchase_price ?? "",
        min_stock_level: String(product.min_stock_level),
      });
    } else {
      setForm(EMPTY);
    }
  }, [open, product]);

  const update = (key: keyof FormState) => (e: { target: { value: string } }) =>
    setForm((prev) => ({ ...prev, [key]: e.target.value }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    const name = form.name.trim();
    if (!name) {
      setError("Ürün adı zorunludur.");
      return;
    }
    if (!form.sales_price.trim()) {
      setError("Satış fiyatı zorunludur.");
      return;
    }

    const minStock = Number(form.min_stock_level || "0");
    if (!Number.isInteger(minStock) || minStock < 0) {
      setError("Minimum stok, 0 veya daha büyük bir tam sayı olmalıdır.");
      return;
    }

    setSaving(true);
    try {
      if (isEdit && product) {
        // Düzenleme: yalnızca değiştirilebilir alanlar (stock_quantity YOK).
        await apiPatch<Product>(`/products/${product.id}`, {
          name,
          category_id: form.category_id || null,
          sales_price: form.sales_price.trim(),
          purchase_price: form.purchase_price.trim() || null,
          min_stock_level: minStock,
        });
      } else {
        const body: Record<string, unknown> = {
          name,
          sales_price: form.sales_price.trim(),
          min_stock_level: minStock,
        };
        if (form.category_id) body.category_id = form.category_id;
        if (form.purchase_price.trim()) body.purchase_price = form.purchase_price.trim();
        await apiPost<Product>("/products", body);
      }
      onSaved();
      onClose();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Ürün kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={isEdit ? "Ürünü Düzenle" : "Yeni Ürün"}>
      <form onSubmit={handleSubmit} className="space-y-4">
        <TextField
          label="Ürün adı"
          value={form.name}
          onChange={update("name")}
          placeholder="Örn. 19L Damacana Su"
          autoFocus
        />

        <SelectField label="Kategori" value={form.category_id} onChange={update("category_id")}>
          <option value="">Kategorisiz</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </SelectField>

        <div className="grid grid-cols-2 gap-3">
          <TextField
            label="Satış fiyatı (₺)"
            value={form.sales_price}
            onChange={update("sales_price")}
            inputMode="decimal"
            placeholder="0,00"
          />
          <TextField
            label="Alış fiyatı (₺) — opsiyonel"
            value={form.purchase_price}
            onChange={update("purchase_price")}
            inputMode="decimal"
            placeholder="0,00"
          />
        </div>

        <TextField
          label="Minimum stok seviyesi"
          value={form.min_stock_level}
          onChange={update("min_stock_level")}
          type="number"
          min={0}
          step={1}
        />

        {/* Stok miktarı salt-okunur: yalnız düzenleme modunda bilgi olarak gösterilir. */}
        {isEdit && product && (
          <div className="rounded-lg bg-[hsl(var(--surface-2))] px-3 py-2 text-xs text-[hsl(var(--text-secondary))]">
            Mevcut stok:{" "}
            <span className="font-semibold text-[hsl(var(--text))]">{product.stock_quantity}</span> adet.
            Stok yalnızca stok hareketiyle değişir.
          </div>
        )}

        <ErrorText>{error}</ErrorText>

        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="secondary" onClick={onClose} disabled={saving}>
            Vazgeç
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Kaydediliyor…" : "Kaydet"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
