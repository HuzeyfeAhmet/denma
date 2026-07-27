"use client";

import { useEffect, useState } from "react";

import type { Customer } from "@su-tup-bayii/shared-types";

import { ApiRequestError, apiPatch, apiPost } from "@/lib/api";
import { Button, ErrorText, Modal, TextField, TextareaField } from "@/components/ui";

// Yeni müşteri ekleme ve mevcut müşteriyi düzenleme formu (Faz 19.5). `editing`
// null ise POST /customers, doluysa PATCH /customers/{id} ile çalışır.
export function CustomerFormModal({
  open,
  editing,
  onClose,
  onSaved,
}: {
  open: boolean;
  editing: Customer | null;
  onClose: () => void;
  onSaved: (customer: Customer) => void;
}) {
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [neighborhood, setNeighborhood] = useState("");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  // Modal her açıldığında formu düzenlenen müşteriye (veya boşa) senkronla.
  useEffect(() => {
    if (!open) return;
    setError(null);
    setFullName(editing?.full_name ?? "");
    setPhone(editing?.phone ?? "");
    setAddress(editing?.address ?? "");
    setNeighborhood(editing?.neighborhood ?? "");
    setNotes(editing?.notes ?? "");
  }, [open, editing]);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    if (!fullName.trim()) return setError("Ad soyad zorunludur.");
    if (!phone.trim()) return setError("Telefon zorunludur.");

    const payload = {
      full_name: fullName.trim(),
      phone: phone.trim(),
      address: address.trim() || null,
      neighborhood: neighborhood.trim() || null,
      notes: notes.trim() || null,
    };

    setSaving(true);
    try {
      const saved = editing
        ? await apiPatch<Customer>(`/customers/${editing.id}`, payload)
        : await apiPost<Customer>("/customers", payload);
      onSaved(saved);
      onClose();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "İşlem başarısız.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <Modal open={open} onClose={onClose} title={editing ? "Müşteriyi Düzenle" : "Yeni Müşteri"}>
      <form onSubmit={onSubmit} className="space-y-4">
        <TextField
          label="Ad Soyad"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          required
        />
        <TextField
          label="Telefon"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
          required
        />
        <TextField
          label="Adres"
          value={address}
          onChange={(e) => setAddress(e.target.value)}
        />
        <TextField
          label="Mahalle"
          value={neighborhood}
          onChange={(e) => setNeighborhood(e.target.value)}
        />
        <TextareaField
          label="Notlar"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          rows={2}
        />

        <ErrorText>{error}</ErrorText>

        <div className="flex justify-end gap-2">
          <Button type="button" variant="secondary" onClick={onClose}>
            İptal
          </Button>
          <Button type="submit" disabled={saving}>
            {saving ? "Kaydediliyor…" : editing ? "Kaydet" : "Oluştur"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
