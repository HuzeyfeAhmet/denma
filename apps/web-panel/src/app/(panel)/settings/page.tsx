"use client";

import { useCallback, useEffect, useState } from "react";

import type { Company } from "@su-tup-bayii/shared-types";

import {
  WorkingHoursEditor,
  type WorkingHours,
} from "@/components/settings/WorkingHoursEditor";
import { apiGet, apiPatch, ApiRequestError } from "@/lib/api";
import {
  Button,
  Card,
  ErrorText,
  PageHeader,
  TextareaField,
  TextField,
} from "@/components/ui";

type AISettings = { enabled?: boolean; greeting_message?: string };
type CompanySettings = {
  working_hours?: WorkingHours;
  ai_settings?: AISettings;
  contact_info?: Record<string, unknown>;
  [key: string]: unknown;
};

export default function SettingsPage() {
  const [company, setCompany] = useState<Company | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  // Düzenlenebilir form durumu.
  const [name, setName] = useState("");
  const [workingHours, setWorkingHours] = useState<WorkingHours>({});
  const [aiEnabled, setAiEnabled] = useState(false);
  const [greeting, setGreeting] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiGet<Company>("/companies/me");
      setCompany(data);
      setName(data.name);
      const settings = (data.settings ?? {}) as CompanySettings;
      setWorkingHours(settings.working_hours ?? {});
      setAiEnabled(settings.ai_settings?.enabled ?? false);
      setGreeting(settings.ai_settings?.greeting_message ?? "");
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Ayarlar yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!company) return;
    setSaving(true);
    setError(null);
    setNotice(null);

    // Mevcut settings'i KORU: üstüne sadece değiştirdiğimiz anahtarları yazarak
    // gönder (shallow merge — slug gönderilmez).
    const existing = (company.settings ?? {}) as CompanySettings;
    const mergedSettings: CompanySettings = {
      ...existing,
      working_hours: workingHours,
      ai_settings: {
        ...existing.ai_settings,
        enabled: aiEnabled,
        greeting_message: greeting.trim() || undefined,
      },
    };

    try {
      const updated = await apiPatch<Company>("/companies/me", {
        name: name.trim(),
        settings: mergedSettings,
      });
      setCompany(updated);
      setNotice("Ayarlar kaydedildi.");
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Ayarlar kaydedilemedi.");
    } finally {
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className="space-y-5">
        <PageHeader title="Ayarlar" />
        <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
      </div>
    );
  }

  return (
    <form onSubmit={handleSave} className="space-y-5">
      <PageHeader
        title="Ayarlar"
        action={
          <Button type="submit" disabled={saving}>
            {saving ? "Kaydediliyor…" : "Kaydet"}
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

      {/* Firma bilgileri */}
      <Card>
        <h2 className="mb-3 text-sm font-semibold text-[hsl(var(--text))]">Firma Bilgileri</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <TextField
            label="Firma Adı"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
          />
          <label className="flex flex-col gap-1 text-xs font-medium text-[hsl(var(--text-secondary))]">
            Slug (değiştirilemez)
            <input
              value={company?.slug ?? ""}
              disabled
              className="w-full cursor-not-allowed rounded-lg border border-[hsl(var(--hairline))] bg-[hsl(var(--surface-2))] px-3 py-2 text-sm text-[hsl(var(--text-tertiary))] outline-none"
            />
          </label>
        </div>
      </Card>

      {/* Çalışma saatleri */}
      <Card>
        <h2 className="mb-3 text-sm font-semibold text-[hsl(var(--text))]">Çalışma Saatleri</h2>
        <WorkingHoursEditor value={workingHours} onChange={setWorkingHours} />
      </Card>

      {/* AI ayarları (placeholder) */}
      <Card>
        <h2 className="mb-2 text-sm font-semibold text-[hsl(var(--text))]">AI Asistanı Ayarları</h2>
        <p className="mb-3 rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
          Bu ayarlar henüz işlevsel değildir — Faz 26&apos;da aktifleşecektir.
        </p>
        <div className="flex flex-col gap-3">
          <label className="flex items-center gap-2 text-sm text-[hsl(var(--text))]">
            <input
              type="checkbox"
              checked={aiEnabled}
              onChange={(e) => setAiEnabled(e.target.checked)}
              className="h-4 w-4 rounded border-[hsl(var(--hairline-strong))]"
            />
            AI asistanı etkin
          </label>
          <TextareaField
            label="Karşılama Mesajı"
            rows={3}
            value={greeting}
            onChange={(e) => setGreeting(e.target.value)}
            placeholder="Merhaba, ... bayisine hoş geldiniz."
          />
        </div>
      </Card>
    </form>
  );
}
