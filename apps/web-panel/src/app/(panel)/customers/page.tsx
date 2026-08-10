"use client";

import { useCallback, useEffect, useState } from "react";

import type { Customer } from "@su-tup-bayii/shared-types";

import { ApiRequestError, apiGet } from "@/lib/api";
import { Button, Card, EmptyState, ErrorText, PageHeader } from "@/components/ui";
import { CustomerDetailModal } from "@/components/customers/CustomerDetailModal";
import { CustomerFormModal } from "@/components/customers/CustomerFormModal";

export default function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");

  // Form modalı (yeni ekle veya düzenle). editing null => yeni.
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Customer | null>(null);

  // Detay modalı.
  const [detail, setDetail] = useState<Customer | null>(null);

  const fetchCustomers = useCallback(async (name: string) => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ limit: "200" });
      if (name.trim()) params.set("name", name.trim());
      const list = await apiGet<Customer[]>(`/customers?${params.toString()}`);
      setCustomers(list);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Müşteriler yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, []);

  // Arama kutusu değiştikçe (debounce) yeniden çek.
  useEffect(() => {
    const timer = setTimeout(() => {
      fetchCustomers(search);
    }, 300);
    return () => clearTimeout(timer);
  }, [search, fetchCustomers]);

  // Bir müşteri eklendiğinde/güncellendiğinde listeyi ve açık detayı tazele.
  const applyUpdated = useCallback((updated: Customer) => {
    setCustomers((prev) => {
      const exists = prev.some((c) => c.id === updated.id);
      return exists
        ? prev.map((c) => (c.id === updated.id ? updated : c))
        : [updated, ...prev];
    });
    setDetail((prev) => (prev && prev.id === updated.id ? updated : prev));
  }, []);

  function openNew() {
    setEditing(null);
    setFormOpen(true);
  }

  function openEdit(customer: Customer) {
    setEditing(customer);
    setFormOpen(true);
  }

  return (
    <div className="space-y-5">
      <PageHeader
        title="Müşteriler"
        action={<Button onClick={openNew}>+ Yeni Müşteri</Button>}
      />

      <Card>
        <label className="flex flex-col gap-1 text-xs font-medium text-[hsl(var(--text-secondary))]">
          Ara (ad / telefon)
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="İsim ile ara…"
            className="w-full rounded-lg border border-[hsl(var(--hairline-strong))] px-3 py-2 text-sm text-[hsl(var(--text))] outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100"
          />
        </label>
      </Card>

      <ErrorText>{error}</ErrorText>

      <div className="overflow-x-auto rounded-xl border border-[hsl(var(--hairline))] bg-white shadow-sm">
        {loading ? (
          <p className="p-6 text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
        ) : customers.length === 0 ? (
          <div className="p-4">
            <EmptyState text="Müşteri bulunamadı." />
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-[hsl(var(--surface-2))] uppercase tracking-wide text-left text-xs text-[hsl(var(--text-tertiary))]">
                <th className="px-4 py-3 font-medium">Ad Soyad</th>
                <th className="px-4 py-3 font-medium">Telefon</th>
                <th className="px-4 py-3 font-medium">Abone No</th>
                <th className="px-4 py-3 font-medium">Durum</th>
                <th className="px-4 py-3" />
              </tr>
            </thead>
            <tbody>
              {customers.map((c) => (
                <tr
                  key={c.id}
                  className={`border-t border-[hsl(var(--hairline))] ${c.is_active ? "" : "opacity-50"}`}
                >
                  <td className="px-4 py-3 font-medium text-[hsl(var(--text))]">{c.full_name}</td>
                  <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{c.phone}</td>
                  <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{c.subscriber_number ?? "—"}</td>
                  <td className="px-4 py-3">
                    <span
                      className={
                        c.is_active
                          ? "rounded-full bg-green-50 px-2 py-0.5 text-xs text-green-700 ring-1 ring-inset ring-green-200"
                          : "rounded-full bg-[hsl(var(--surface-2))] px-2 py-0.5 text-xs text-[hsl(var(--text-secondary))] ring-1 ring-inset ring-[hsl(var(--hairline))]"
                      }
                    >
                      {c.is_active ? "Aktif" : "Pasif"}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <Button variant="secondary" onClick={() => setDetail(c)}>
                      Detay
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <CustomerFormModal
        open={formOpen}
        editing={editing}
        onClose={() => setFormOpen(false)}
        onSaved={applyUpdated}
      />

      <CustomerDetailModal
        customer={detail}
        onClose={() => setDetail(null)}
        onUpdated={applyUpdated}
        onEditRequest={(customer) => {
          setDetail(null);
          openEdit(customer);
        }}
      />
    </div>
  );
}
