"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import type { Category, Product } from "@su-tup-bayii/shared-types";

import { apiGet, apiPatch, ApiRequestError } from "@/lib/api";
import {
  Button,
  Card,
  EmptyState,
  ErrorText,
  PageHeader,
  SelectField,
  formatTRY,
} from "@/components/ui";
import { CategoriesModal } from "@/components/products/CategoriesModal";
import { ProductFormModal } from "@/components/products/ProductFormModal";
import { StockMovementModal } from "@/components/products/StockMovementModal";

// Ürünler & Stok panel sayfası (Faz 12/13).
// KRİTİK KURAL: stock_quantity SALT-OKUNURDUR. Ürün formunda stok alanı yoktur;
// stok yalnız "stok hareketi" ile değişir. Burada yalnız gösterilir.

function isLowStock(p: Product): boolean {
  return p.stock_quantity <= p.min_stock_level;
}

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Backend'e giden kategori filtresi ("" = tüm kategoriler).
  const [categoryFilter, setCategoryFilter] = useState("");

  // Modallar.
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Product | null>(null);
  const [stockFor, setStockFor] = useState<Product | null>(null);
  const [categoriesOpen, setCategoriesOpen] = useState(false);

  const loadCategories = useCallback(async () => {
    try {
      setCategories(await apiGet<Category[]>("/categories"));
    } catch {
      // Kategori yüklenemezse filtre boş kalır; ürün listesi yine de çalışır.
    }
  }, []);

  const loadProducts = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams({ is_active: "true", limit: "200" });
      if (categoryFilter) params.set("category_id", categoryFilter);
      setProducts(await apiGet<Product[]>(`/products?${params.toString()}`));
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Ürünler yüklenemedi.");
    } finally {
      setLoading(false);
    }
  }, [categoryFilter]);

  useEffect(() => {
    loadCategories();
  }, [loadCategories]);

  useEffect(() => {
    loadProducts();
  }, [loadProducts]);

  const categoryName = useMemo(() => {
    const map: Record<string, string> = {};
    for (const c of categories) map[c.id] = c.name;
    return map;
  }, [categories]);

  const openNew = () => {
    setEditing(null);
    setFormOpen(true);
  };

  const openEdit = (product: Product) => {
    setEditing(product);
    setFormOpen(true);
  };

  const deactivate = async (product: Product) => {
    setError(null);
    try {
      await apiPatch<Product>(`/products/${product.id}/deactivate`);
      await loadProducts();
    } catch (err) {
      setError(err instanceof ApiRequestError ? err.message : "Ürün pasifleştirilemedi.");
    }
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="Ürünler & Stok"
        action={
          <div className="flex items-center gap-2">
            <Button variant="secondary" onClick={() => setCategoriesOpen(true)}>
              Kategoriler
            </Button>
            <Button onClick={openNew}>+ Yeni Ürün</Button>
          </div>
        }
      />

      {/* Kategori filtresi */}
      <Card className="max-w-xs">
        <SelectField
          label="Kategori filtresi"
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
        >
          <option value="">Tüm kategoriler</option>
          {categories.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </SelectField>
      </Card>

      {error && <ErrorText>{error}</ErrorText>}

      {loading ? (
        <p className="text-sm text-[hsl(var(--text-secondary))]">Yükleniyor…</p>
      ) : products.length === 0 ? (
        <EmptyState text="Bu filtreye uyan ürün yok." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[hsl(var(--hairline))] bg-white shadow-sm">
          <table className="w-full text-sm">
            <thead>
              <tr className="bg-[hsl(var(--surface-2))] uppercase tracking-wide text-left text-xs text-[hsl(var(--text-tertiary))]">
                <th className="px-4 py-3 font-medium">Ürün</th>
                <th className="px-4 py-3 font-medium">Kategori</th>
                <th className="px-4 py-3 font-medium">Satış Fiyatı</th>
                <th className="px-4 py-3 font-medium">Stok</th>
                <th className="px-4 py-3 font-medium">Min. Stok</th>
                <th className="px-4 py-3 text-right font-medium">İşlemler</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => {
                const low = isLowStock(p);
                return (
                  <tr
                    key={p.id}
                    className={`border-t border-[hsl(var(--hairline))] ${low ? "bg-red-50" : ""}`}
                  >
                    <td className="px-4 py-3 font-medium text-[hsl(var(--text))]">{p.name}</td>
                    <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">
                      {p.category_id ? categoryName[p.category_id] ?? "—" : "—"}
                    </td>
                    <td className="px-4 py-3 text-[hsl(var(--text))]">{formatTRY(p.sales_price)}</td>
                    <td className="px-4 py-3">
                      <span className={low ? "font-semibold text-red-600" : "text-[hsl(var(--text))]"}>
                        {p.stock_quantity}
                      </span>
                      {low && (
                        <span className="ml-2 rounded-full bg-red-100 px-2 py-0.5 text-xs font-medium text-red-600">
                          düşük stok
                        </span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-[hsl(var(--text-secondary))]">{p.min_stock_level}</td>
                    <td className="px-4 py-3">
                      <div className="flex justify-end gap-2">
                        <Button variant="secondary" onClick={() => setStockFor(p)}>
                          Stok
                        </Button>
                        <Button variant="secondary" onClick={() => openEdit(p)}>
                          Düzenle
                        </Button>
                        <Button variant="danger" onClick={() => deactivate(p)}>
                          Pasifleştir
                        </Button>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}

      <ProductFormModal
        open={formOpen}
        onClose={() => setFormOpen(false)}
        onSaved={loadProducts}
        categories={categories}
        product={editing}
      />

      <StockMovementModal
        open={stockFor !== null}
        onClose={() => setStockFor(null)}
        onMoved={loadProducts}
        product={stockFor}
      />

      <CategoriesModal
        open={categoriesOpen}
        onClose={() => setCategoriesOpen(false)}
        onChanged={loadCategories}
        categories={categories}
      />
    </div>
  );
}
