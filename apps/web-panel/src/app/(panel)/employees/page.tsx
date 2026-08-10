"use client";

// Kullanıcılar (Çalışanlar) yönetim sayfası (Faz 9). Firma admini operatör ve
// teslimatçı hesaplarını buradan listeler, oluşturur ve düzenler. Rol seçimi
// yalnızca "operator" / "teslimatci" ile sınırlıdır (KRİTİK KURAL).
//
// Aktif teslimat sayısı: /orders?status=out_for_delivery üzerinden çekilen
// siparişler, her teslimatçı için deliverer_id === employee.id eşleşmesiyle
// İSTEMCİDE sayılır.

import { useCallback, useEffect, useMemo, useState } from "react";

import type { Employee, Order } from "@su-tup-bayii/shared-types";

import { apiGet, apiPatch, ApiRequestError } from "@/lib/api";
import { EmployeeFormModal } from "@/components/employees/EmployeeFormModal";
import { Button, Card, EmptyState, ErrorText, PageHeader } from "@/components/ui";

// Rol -> Türkçe etiket. super_admin veri olarak gelse bile gösterilebilir;
// atama (select) tarafında yer almaz.
const ROLE_LABELS: Record<string, string> = {
  super_admin: "Süper Admin",
  firma_admini: "Firma Admini",
  operator: "Operatör",
  teslimatci: "Teslimatçı",
};

function roleLabel(role: string | null): string {
  if (!role) return "—";
  return ROLE_LABELS[role] ?? role;
}

export default function EmployeesPage() {
  const [employees, setEmployees] = useState<Employee[]>([]);
  const [activeDeliveries, setActiveDeliveries] = useState<Record<string, number>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<Employee | null>(null);

  // Aktif/pasif toggle sırasında ilgili satırı kilitlemek için.
  const [togglingId, setTogglingId] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [list, orders] = await Promise.all([
        apiGet<Employee[]>("/employees"),
        apiGet<Order[]>("/orders?status=out_for_delivery&limit=200"),
      ]);

      // Teslimatçı bazında aktif teslimat sayımı (istemci tarafı).
      const counts: Record<string, number> = {};
      for (const order of orders) {
        if (order.deliverer_id) {
          counts[order.deliverer_id] = (counts[order.deliverer_id] ?? 0) + 1;
        }
      }

      setEmployees(list);
      setActiveDeliveries(counts);
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Çalışanlar yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const hasDeliverer = useMemo(
    () => employees.some((e) => e.role_name === "teslimatci"),
    [employees],
  );

  const toggleActive = async (employee: Employee) => {
    setTogglingId(employee.id);
    setError(null);
    try {
      await apiPatch<Employee>(`/employees/${employee.id}`, {
        is_active: !employee.is_active,
      });
      await load();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Durum güncellenemedi.");
    } finally {
      setTogglingId(null);
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Kullanıcılar"
        action={
          <Button variant="primary" onClick={() => setCreateOpen(true)}>
            + Yeni Çalışan
          </Button>
        }
      />

      <EmployeeFormModal open={createOpen} onClose={() => setCreateOpen(false)} onSaved={load} />
      <EmployeeFormModal
        open={editing !== null}
        employee={editing}
        onClose={() => setEditing(null)}
        onSaved={load}
      />

      {error && <ErrorText>{error}</ErrorText>}

      {loading ? (
        <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
      ) : employees.length === 0 ? (
        <EmptyState text="Henüz çalışan yok." />
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-[hsl(var(--surface-2))] uppercase tracking-wide border-b border-[hsl(var(--hairline))] text-left text-xs uppercase tracking-wide text-[hsl(var(--text-tertiary))]">
                <th className="px-4 py-3 font-medium">Ad Soyad</th>
                <th className="px-4 py-3 font-medium">E-posta</th>
                <th className="px-4 py-3 font-medium">Rol</th>
                <th className="px-4 py-3 font-medium">Telefon</th>
                {hasDeliverer && <th className="px-4 py-3 font-medium">Aktif Teslimat</th>}
                <th className="px-4 py-3 font-medium">Durum</th>
                <th className="px-4 py-3 text-right font-medium">İşlem</th>
              </tr>
            </thead>
            <tbody>
              {employees.map((employee) => (
                <tr key={employee.id} className="border-b border-[hsl(var(--hairline))] last:border-0">
                  <td className="px-4 py-3 font-medium text-[hsl(var(--text))]">{employee.full_name}</td>
                  <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{employee.email}</td>
                  <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{roleLabel(employee.role_name)}</td>
                  <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{employee.phone ?? "—"}</td>
                  {hasDeliverer && (
                    <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">
                      {employee.role_name === "teslimatci"
                        ? (activeDeliveries[employee.id] ?? 0)
                        : "—"}
                    </td>
                  )}
                  <td className="px-4 py-3">
                    {employee.is_active ? (
                      <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-xs font-medium text-emerald-700">
                        Aktif
                      </span>
                    ) : (
                      <span className="rounded-full bg-[hsl(var(--surface-2))] px-2 py-0.5 text-xs font-medium text-[hsl(var(--text-secondary))]">
                        Pasif
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex items-center justify-end gap-2">
                      <Button variant="secondary" onClick={() => setEditing(employee)}>
                        Düzenle
                      </Button>
                      <Button
                        variant={employee.is_active ? "danger" : "secondary"}
                        onClick={() => toggleActive(employee)}
                        disabled={togglingId === employee.id}
                      >
                        {employee.is_active ? "Pasifleştir" : "Aktifleştir"}
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
    </div>
  );
}
