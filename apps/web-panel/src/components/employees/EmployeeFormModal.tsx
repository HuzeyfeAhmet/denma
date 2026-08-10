"use client";

// Çalışan oluşturma / düzenleme modalı (Faz 9). Rol seçimi KRİTİK KURAL gereği
// yalnızca "operator" ve "teslimatci" içerir — "firma_admini" / "super_admin"
// UI'da HİÇ gösterilmez (backend zaten reddeder). Ham fetch yerine @/lib/api
// helper'ları kullanılır.

import { useEffect, useState } from "react";

import type { Employee } from "@su-tup-bayii/shared-types";

import { apiPatch, apiPost, ApiRequestError } from "@/lib/api";
import { Button, ErrorText, Modal, SelectField, TextField } from "@/components/ui";

// UI'da seçilebilir roller — SADECE bunlar.
export type AssignableRole = "operator" | "teslimatci";

type Props = {
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
  /** Verildiğinde düzenleme modu; verilmediğinde yeni çalışan modu. */
  employee?: Employee | null;
};

export function EmployeeFormModal({ open, onClose, onSaved, employee }: Props) {
  const isEdit = Boolean(employee);

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [role, setRole] = useState<AssignableRole>("operator");
  const [isActive, setIsActive] = useState(true);

  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Modal her açıldığında formu ilgili moda göre doldur/sıfırla.
  useEffect(() => {
    if (!open) return;
    setError(null);
    if (employee) {
      setEmail(employee.email);
      setPassword("");
      setFullName(employee.full_name);
      setPhone(employee.phone ?? "");
      // Sadece atanabilir roller; başka bir değer gelirse operatöre düş.
      setRole(employee.role_name === "teslimatci" ? "teslimatci" : "operator");
      setIsActive(employee.is_active);
    } else {
      setEmail("");
      setPassword("");
      setFullName("");
      setPhone("");
      setRole("operator");
      setIsActive(true);
    }
  }, [open, employee]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    try {
      if (isEdit && employee) {
        await apiPatch<Employee>(`/employees/${employee.id}`, {
          full_name: fullName.trim(),
          phone: phone.trim() ? phone.trim() : null,
          role_name: role,
          is_active: isActive,
        });
      } else {
        await apiPost<Employee>("/employees", {
          email: email.trim(),
          password,
          full_name: fullName.trim(),
          phone: phone.trim() ? phone.trim() : undefined,
          role_name: role,
        });
      }
      onSaved();
      onClose();
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setError(err.status === 409 ? "Bu e-posta zaten kayıtlı." : err.message);
      } else {
        setError("Bağlantı hatası.");
      }
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={isEdit ? "Çalışanı Düzenle" : "Yeni Çalışan"}>
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        {!isEdit && (
          <>
            <TextField
              label="E-posta"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoComplete="off"
            />
            <TextField
              label="Parola"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={8}
              autoComplete="new-password"
            />
          </>
        )}

        {isEdit && (
          <p className="text-xs text-[hsl(var(--text-tertiary))]">
            E-posta: <span className="text-[hsl(var(--text-secondary))]">{employee?.email}</span>
          </p>
        )}

        <TextField
          label="Ad Soyad"
          type="text"
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
          required
        />

        <TextField
          label="Telefon (opsiyonel)"
          type="tel"
          value={phone}
          onChange={(e) => setPhone(e.target.value)}
        />

        <SelectField
          label="Rol"
          value={role}
          onChange={(e) => setRole(e.target.value as AssignableRole)}
        >
          <option value="operator">Operatör</option>
          <option value="teslimatci">Teslimatçı</option>
        </SelectField>

        {isEdit && (
          <label className="flex items-center gap-2 text-sm text-[hsl(var(--text-secondary))]">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
              className="h-4 w-4 rounded border-[hsl(var(--hairline-strong))]"
            />
            Aktif
          </label>
        )}

        <ErrorText>{error}</ErrorText>

        <div className="flex justify-end gap-2 pt-1">
          <Button type="button" variant="secondary" onClick={onClose} disabled={saving}>
            İptal
          </Button>
          <Button type="submit" variant="primary" disabled={saving}>
            {saving ? "Kaydediliyor…" : isEdit ? "Kaydet" : "Oluştur"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
