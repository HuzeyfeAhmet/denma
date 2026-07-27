"use client";

import { useState } from "react";

import { ApiRequestError, apiPost } from "@/lib/api";
import { Button, Card, ErrorText, PageHeader, TextField } from "@/components/ui";

export default function ChangePasswordPage() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const [loading, setLoading] = useState(false);

  async function onSubmit(event: React.FormEvent) {
    event.preventDefault();
    setError(null);
    setSuccess(false);
    if (next !== confirm) {
      setError("Yeni şifreler eşleşmiyor.");
      return;
    }
    setLoading(true);
    try {
      await apiPost("/auth/change-password", { current_password: current, new_password: next });
      setSuccess(true);
      setCurrent("");
      setNext("");
      setConfirm("");
    } catch (err) {
      if (err instanceof ApiRequestError && err.status === 400) {
        setError("Mevcut şifre yanlış.");
      } else if (err instanceof ApiRequestError && err.status === 422) {
        setError("Yeni şifre en az 8 karakter ve en az 1 rakam içermeli.");
      } else {
        setError("Şifre değiştirilemedi.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <PageHeader title="Şifre Değiştir" />
      <Card>
        <form onSubmit={onSubmit} className="space-y-4">
          <TextField
            label="Mevcut Şifre"
            type="password"
            required
            value={current}
            onChange={(e) => setCurrent(e.target.value)}
            autoComplete="current-password"
          />
          <TextField
            label="Yeni Şifre (en az 8 karakter, 1 rakam)"
            type="password"
            required
            minLength={8}
            value={next}
            onChange={(e) => setNext(e.target.value)}
            autoComplete="new-password"
          />
          <TextField
            label="Yeni Şifre (tekrar)"
            type="password"
            required
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            autoComplete="new-password"
          />

          <ErrorText>{error}</ErrorText>
          {success && (
            <p className="rounded-lg bg-green-50 px-3 py-2 text-sm text-green-700">
              Şifreniz güncellendi.
            </p>
          )}

          <Button type="submit" disabled={loading} className="w-full">
            {loading ? "Kaydediliyor…" : "Şifreyi Değiştir"}
          </Button>
        </form>
      </Card>
    </div>
  );
}
