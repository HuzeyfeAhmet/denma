"use client";

import { useState } from "react";

import type { FinanceEntry } from "@su-tup-bayii/shared-types";

import { apiPost, ApiRequestError } from "@/lib/api";
import { Button, ErrorText, Modal, TextareaField, TextField } from "@/components/ui";

// Kategori önerileri (serbest metin de girilebilir — datalist ile öneri).
const CATEGORY_SUGGESTIONS = ["fuel", "salary", "rent", "manual_income", "other_expense"];

// Bugünün tarihi YYYY-MM-DD (yerel).
function todayISO(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60_000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

export function FinanceEntryModal({
  open,
  onClose,
  onCreated,
}: {
  open: boolean;
  onClose: () => void;
  onCreated: () => void;
}) {
  const [entryType, setEntryType] = useState<"income" | "expense">("expense");
  const [category, setCategory] = useState("");
  const [amount, setAmount] = useState("");
  const [entryDate, setEntryDate] = useState(todayISO());
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  function reset() {
    setEntryType("expense");
    setCategory("");
    setAmount("");
    setEntryDate(todayISO());
    setDescription("");
    setError(null);
  }

  function handleClose() {
    if (submitting) return;
    reset();
    onClose();
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);

    if (!category.trim()) {
      setError("Kategori zorunludur.");
      return;
    }
    const numericAmount = Number(amount.replace(",", "."));
    if (!amount.trim() || Number.isNaN(numericAmount) || numericAmount <= 0) {
      setError("Tutar sıfırdan büyük geçerli bir sayı olmalıdır.");
      return;
    }

    setSubmitting(true);
    try {
      await apiPost<FinanceEntry>("/finance/entries", {
        entry_type: entryType,
        category: category.trim(),
        amount: numericAmount.toFixed(2),
        entry_date: entryDate || undefined,
        description: description.trim() || undefined,
      });
      reset();
      onClose();
      onCreated();
    } catch (err) {
      setError(
        err instanceof ApiRequestError ? err.message : "Kayıt oluşturulamadı.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Modal open={open} onClose={handleClose} title="Gelir / Gider Ekle">
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-xs font-medium text-[hsl(var(--text-secondary))]">
          Tür
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setEntryType("income")}
              className={`flex-1 rounded-lg border px-3 py-2 text-sm font-semibold transition ${
                entryType === "income"
                  ? "border-emerald-500 bg-emerald-50 text-emerald-700"
                  : "border-[hsl(var(--hairline-strong))] text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-2))]"
              }`}
            >
              Gelir
            </button>
            <button
              type="button"
              onClick={() => setEntryType("expense")}
              className={`flex-1 rounded-lg border px-3 py-2 text-sm font-semibold transition ${
                entryType === "expense"
                  ? "border-red-500 bg-red-50 text-red-700"
                  : "border-[hsl(var(--hairline-strong))] text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-2))]"
              }`}
            >
              Gider
            </button>
          </div>
        </label>

        <TextField
          label="Kategori"
          list="finance-category-suggestions"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          placeholder="ör. fuel, salary, rent…"
          required
        />
        <datalist id="finance-category-suggestions">
          {CATEGORY_SUGGESTIONS.map((c) => (
            <option key={c} value={c} />
          ))}
        </datalist>

        <TextField
          label="Tutar (₺)"
          type="number"
          step="0.01"
          min="0"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          placeholder="0,00"
          required
        />

        <TextField
          label="Tarih"
          type="date"
          value={entryDate}
          onChange={(e) => setEntryDate(e.target.value)}
        />

        <TextareaField
          label="Açıklama (opsiyonel)"
          rows={2}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />

        {error && <ErrorText>{error}</ErrorText>}

        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={handleClose} disabled={submitting}>
            Vazgeç
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Kaydediliyor…" : "Kaydet"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
