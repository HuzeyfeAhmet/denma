"use client";

import { useEffect, useState } from "react";

import type { Category } from "@su-tup-bayii/shared-types";

import { apiPatch, apiPost, ApiRequestError } from "@/lib/api";
import { Button, EmptyState, ErrorText, Modal, TextField } from "@/components/ui";

// Kategori yönetimi modalı (Faz 12). Liste + yeni kategori ekleme + isim/aktiflik
// düzenleme. Değişiklik sonrası üst sayfaya haber verilir (filtre dropdown'ı vs.).

type Props = {
  open: boolean;
  onClose: () => void;
  onChanged: () => void;
  categories: Category[];
};

export function CategoriesModal({ open, onClose, onChanged, categories }: Props) {
  const [newName, setNewName] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setNewName("");
    setError(null);
  }, [open]);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    const name = newName.trim();
    if (!name) {
      setError("Kategori adı zorunludur.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await apiPost<Category>("/categories", { name });
      setNewName("");
      onChanged();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Kategori eklenemedi.");
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (category: Category) => {
    setBusyId(category.id);
    setError(null);
    try {
      await apiPatch<Category>(`/categories/${category.id}`, { is_active: !category.is_active });
      onChanged();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Kategori güncellenemedi.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title="Kategoriler">
      <div className="space-y-5">
        <form onSubmit={handleAdd} className="flex items-end gap-2">
          <div className="flex-1">
            <TextField
              label="Yeni kategori"
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Örn. Tüp"
            />
          </div>
          <Button type="submit" disabled={saving}>
            {saving ? "Ekleniyor…" : "Ekle"}
          </Button>
        </form>

        <ErrorText>{error}</ErrorText>

        {categories.length === 0 ? (
          <EmptyState text="Henüz kategori yok." />
        ) : (
          <ul className="divide-y divide-[hsl(var(--hairline))] rounded-lg border border-[hsl(var(--hairline))]">
            {categories.map((c) => (
              <li key={c.id} className="flex items-center justify-between px-3 py-2.5">
                <span className="text-sm text-[hsl(var(--text))]">
                  {c.name}
                  {!c.is_active && (
                    <span className="ml-2 rounded-full bg-[hsl(var(--surface-2))] px-2 py-0.5 text-xs text-[hsl(var(--text-secondary))]">
                      pasif
                    </span>
                  )}
                </span>
                <Button
                  type="button"
                  variant={c.is_active ? "danger" : "secondary"}
                  onClick={() => toggleActive(c)}
                  disabled={busyId === c.id}
                >
                  {c.is_active ? "Pasifleştir" : "Aktifleştir"}
                </Button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Modal>
  );
}
