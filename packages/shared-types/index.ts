/**
 * Backend (FastAPI/Pydantic) API sozlesmelerine karsilik gelen paylasilan
 * TypeScript tipleri.
 *
 * AÇIK KARAR (Faz 15, bkz. docs/architecture-decisions.md ADR-031): Bu tipler
 * bu fazda ELLE tutulur, OpenAPI'den otomatik uretilmez — proje kucuk ve
 * codegen araci simdilik gereksiz karmasiklik. API buyudukce ileride
 * openapi-typescript degerlendirilebilir.
 *
 * JSON serilestirme notlari (Pydantic v2 -> JSON):
 * - UUID    -> string
 * - datetime -> ISO 8601 string
 * - Decimal  -> string (orn. "45.50") — kayan nokta hatasi tasarim geregi
 *   API sozlesmesine sizmaz (bkz. ADR-025).
 */

export type UUID = string;
/** ISO 8601 tarih-saat string'i (orn. "2026-07-22T19:57:49.550230Z"). */
export type ISODateTime = string;
/** Numeric(10,2) — string olarak tasinir (orn. "45.50"), asla number degil. */
export type Decimal = string;

// ADR-042: "confirmed" (Onaylandı) kaldırıldı — esnek/opsiyonel hazırlık akışı.
export type OrderStatus =
  | "new"
  | "preparing"
  | "out_for_delivery"
  | "delivered"
  | "cancelled";

export type OrderPriority = "normal" | "urgent";

export type OrderCreatedVia = "panel" | "phone_ai";

export interface OrderItem {
  id: UUID;
  product_id: UUID;
  quantity: number;
  unit_price_snapshot: Decimal;
  line_total: Decimal;
  created_at: ISODateTime;
}

export interface Order {
  id: UUID;
  company_id: UUID;
  customer_id: UUID;
  status: OrderStatus;
  priority: OrderPriority;
  delivery_address: string;
  note: string | null;
  deliverer_id: UUID | null;
  created_via: OrderCreatedVia;
  delivered_at: ISODateTime | null;
  cancelled_at: ISODateTime | null;
  items: OrderItem[];
  created_at: ISODateTime;
  updated_at: ISODateTime;
  /**
   * Siparisin mevcut durumundan gecebilecegi durumlar — backend'in durum
   * makinesinden (core/order_state_machine.py) turetilir. Frontend durum
   * makinesini KENDI tanimlamaz, sadece bunu okur (DRY, Faz 15 Bolum 8.1).
   */
  allowed_next_statuses: OrderStatus[];
}

export interface Customer {
  id: UUID;
  company_id: UUID;
  full_name: string;
  phone: string;
  subscriber_number: string | null;
  address: string | null;
  neighborhood: string | null;
  notes: string | null;
  is_active: boolean;
  created_at: ISODateTime;
  updated_at: ISODateTime;
}

export interface Product {
  id: UUID;
  company_id: UUID;
  name: string;
  category_id: UUID | null;
  is_active: boolean;
  sales_price: Decimal;
  purchase_price: Decimal | null;
  stock_quantity: number;
  min_stock_level: number;
  created_at: ISODateTime;
  updated_at: ISODateTime;
}

/** Sistem rol adları (Faz 6 seed). */
export type RoleName =
  | "super_admin"
  | "firma_admini"
  | "operator"
  | "teslimatci";

export interface User {
  id: UUID;
  company_id: UUID | null;
  email: string;
  full_name: string;
  phone: string | null;
  is_active: boolean;
  last_login_at: ISODateTime | null;
  /** Rol adı — Faz 20 rol-bazlı yönlendirme için (UX, güvenlik değil). */
  role: RoleName | null;
}

/** GET /orders/my-deliveries kalem özeti (Faz 20, zenginleştirilmiş). */
export interface DeliveryItem {
  product_name: string;
  quantity: number;
}

/** GET /orders/my-deliveries — teslimatçının mobil ekranı için sipariş (Faz 20). */
export interface DeliveryOrder {
  id: UUID;
  status: OrderStatus;
  priority: OrderPriority;
  delivery_address: string;
  note: string | null;
  customer_name: string;
  customer_phone: string;
  items: DeliveryItem[];
  created_at: ISODateTime;
  delivered_at: ISODateTime | null;
}

export interface Company {
  id: UUID;
  name: string;
  slug: string;
  settings: Record<string, unknown>;
  is_active: boolean;
}

/** GET /dashboard/summary — dusuk stok kart ogesi (ozet, Faz 16). */
export interface DashboardLowStockProduct {
  id: UUID;
  name: string;
  stock_quantity: number;
  min_stock_level: number;
}

/** GET /dashboard/summary yaniti (Faz 16). */
export interface DashboardSummary {
  todays_order_count: number;
  pending_order_count: number;
  todays_delivered_count: number;
  todays_revenue: Decimal;
  low_stock_products: DashboardLowStockProduct[];
  active_deliveries_count: number;
}

/** POST /auth/login istek govdesi (company_slug bos ise Super Admin kapsami). */
export interface LoginRequest {
  company_slug?: string | null;
  email: string;
  password: string;
}

/** Standart backend hata zarfi (bkz. core/exceptions.py). */
export interface ApiError {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown> | null;
  };
}

// ---- Faz 19.5: panel sayfalarinin ihtiyac duydugu ek tipler ----

/** Urun kategorisi (Faz 12). */
export interface Category {
  id: UUID;
  company_id: UUID;
  name: string;
  is_active: boolean;
  created_at: ISODateTime;
  updated_at: ISODateTime;
}

/** GET /products/{id}/stock-movements ogesi (Faz 13). */
export interface StockMovement {
  id: UUID;
  company_id: UUID;
  product_id: UUID;
  movement_type: "in" | "out";
  quantity: number;
  previous_quantity: number;
  new_quantity: number;
  reference_type: string | null;
  reference_id: UUID | null;
  note: string | null;
  created_at: ISODateTime;
}

/** GET/POST /employees ögesi (Faz 9). role_name alanına dikkat (role değil). */
export interface Employee {
  id: UUID;
  company_id: UUID | null;
  email: string;
  full_name: string;
  phone: string | null;
  role_name: RoleName | null;
  is_active: boolean;
  last_login_at: ISODateTime | null;
}

/** GET /customers/{id}/summary (Faz 19.5, ADR-023). */
export interface CustomerSummary {
  customer_id: UUID;
  total_order_count: number;
  last_order_date: ISODateTime | null;
  favorite_product_name: string | null;
}

/** SubscriberNumberHistory ogesi (Faz 11). */
export interface SubscriberHistoryEntry {
  id: UUID;
  subscriber_number: string;
  customer_id: UUID | null;
  action: "assigned" | "reassigned" | "removed";
  previous_customer_id: UUID | null;
  changed_by_user_id: UUID;
  note: string | null;
  created_at: ISODateTime;
}

/** GET /finance/entries ogesi (Faz 17). */
export interface FinanceEntry {
  id: UUID;
  company_id: UUID;
  entry_type: "income" | "expense";
  category: string;
  amount: Decimal;
  entry_date: string; // YYYY-MM-DD
  description: string | null;
  reference_type: string | null;
  reference_id: UUID | null;
  created_by_user_id: UUID;
  created_at: ISODateTime;
}

/** GET /finance/summary (Faz 17). */
export interface FinanceSummary {
  total_income: Decimal;
  total_expense: Decimal;
  total_sales: Decimal;
  net: Decimal;
}

/** GET /finance/cash-balance (Faz 17). */
export interface CashBalance {
  balance: Decimal;
  as_of_date: string | null;
}

/** GET /notifications ogesi (Faz 22). */
export interface Notification {
  id: UUID;
  notification_type: string; // "order_urgent" | "low_stock" | ...
  title: string;
  message: string;
  reference_type: string | null;
  reference_id: UUID | null;
  is_read: boolean;
  created_at: ISODateTime;
}

/** WS bildirim canli mesaji (WebSocket payload'i, Faz 22). Notification'in
 * hafif bir alt kumesi + hedef alanlari (sunucu tarafinda filtre icin). */
export interface NotificationWsPayload {
  id: UUID;
  recipient_user_id: UUID | null;
  recipient_role: RoleName | null;
  notification_type: string;
  title: string;
  message: string;
  reference_type: string | null;
  reference_id: UUID | null;
}

/** GET /reports/daily ogesi (Faz 18). */
export interface DailyReportStockItem {
  product_id: UUID;
  product_name: string;
  stock_quantity: number;
}

export interface DailyReport {
  id: UUID;
  company_id: UUID;
  report_date: string; // YYYY-MM-DD
  total_order_count: number;
  delivered_order_count: number;
  cancelled_order_count: number;
  total_sales: Decimal;
  total_income: Decimal;
  total_expense: Decimal;
  net: Decimal;
  remaining_stock_snapshot: DailyReportStockItem[];
  generated_at: ISODateTime;
  generated_by_user_id: UUID;
  created_at: ISODateTime;
}
