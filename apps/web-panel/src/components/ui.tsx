"use client";

// Paylaşılan UI bileşenleri (Faz 15 / Apple-design geçişi). Tüm panel modül
// sayfaları bunları KULLANIR — her sayfa kendi buton/modal/input'unu icat etmez.
// Apple-design: pointer-down press feedback (§1), translucent materyaller +
// materialize (§12), spring-benzeri easing, klavye-erisilebilir odak. Dis
// bağımlılık yok; hareket saf CSS (globals.css .press/.animate-* utilities).

import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";

// ---- Button ----
type ButtonVariant = "primary" | "secondary" | "danger" | "ghost";

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  // press: dokunusta aninda kuculur (feedback release'de degil basista).
  const base =
    "press inline-flex select-none items-center justify-center gap-2 rounded-xl px-3.5 py-2 text-sm font-semibold " +
    "disabled:pointer-events-none disabled:opacity-50";
  const variants: Record<ButtonVariant, string> = {
    primary:
      "bg-gradient-to-br from-[hsl(var(--brand))] to-[hsl(var(--violet))] text-white " +
      "shadow-[0_6px_18px_-6px_hsl(255_85%_58%/0.6)] hover:brightness-[1.06]",
    secondary:
      "border border-[hsl(var(--hairline-strong))] bg-white/70 text-[hsl(var(--text))] shadow-sm hover:bg-white",
    danger:
      "border border-red-200 bg-red-50/70 text-[hsl(var(--danger))] hover:bg-red-50",
    ghost: "text-[hsl(var(--text-secondary))] hover:bg-[hsl(var(--surface-2))] hover:text-[hsl(var(--text))]",
  };
  return <button className={`${base} ${variants[variant]} ${className}`} {...props} />;
}

// ---- PageHeader ----
export function PageHeader({ title, action }: { title: string; action?: ReactNode }) {
  return (
    <div className="mb-6 flex items-center justify-between gap-4">
      <h1 className="t-display text-[hsl(var(--text))]">{title}</h1>
      {action}
    </div>
  );
}

// ---- Card ----
export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div
      className={`rounded-2xl border border-[hsl(var(--hairline))] bg-[hsl(var(--surface))] p-4 shadow-sm ${className}`}
    >
      {children}
    </div>
  );
}

// ---- Field wrappers ----
const inputClass =
  "w-full rounded-xl border border-[hsl(var(--hairline-strong))] bg-white px-3.5 py-2.5 text-sm text-[hsl(var(--text))] " +
  "placeholder:text-[hsl(var(--text-tertiary))] outline-none transition-[box-shadow,border-color] duration-200 ease-apple " +
  "focus:border-[hsl(var(--brand))] focus:ring-4 focus:ring-[hsl(var(--brand)/0.14)]";

const labelClass = "flex flex-col gap-1.5 text-xs font-medium text-[hsl(var(--text-secondary))]";

export function TextField({
  label,
  className = "",
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  return (
    <label className={labelClass}>
      {label}
      <input className={`${inputClass} ${className}`} {...props} />
    </label>
  );
}

export function SelectField({
  label,
  children,
  className = "",
  ...props
}: SelectHTMLAttributes<HTMLSelectElement> & { label: string; children: ReactNode }) {
  return (
    <label className={labelClass}>
      {label}
      <select className={`${inputClass} ${className}`} {...props}>
        {children}
      </select>
    </label>
  );
}

export function TextareaField({
  label,
  className = "",
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement> & { label: string }) {
  return (
    <label className={labelClass}>
      {label}
      <textarea className={`${inputClass} ${className}`} {...props} />
    </label>
  );
}

// ---- Modal ----
// Materyal olarak "belirir" (scale+blur+opacity birlikte, §12); scrim dim eder
// ve arkayi geri iter. Scrim'e tiklama kapatir (icerige tiklama degil).
export function Modal({
  open,
  onClose,
  title,
  children,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
}) {
  if (!open) return null;
  return (
    <div
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      className="animate-scrim fixed inset-0 z-30 flex items-start justify-center overflow-y-auto bg-[hsl(240_30%_8%/0.4)] p-4"
    >
      <div className="animate-sheet mt-[8vh] w-full max-w-lg overflow-hidden rounded-2xl border border-[hsl(var(--hairline))] bg-white shadow-xl">
        <div className="h-1.5 w-full" style={{ background: "var(--grad-brand)" }} />
        <div className="flex items-center justify-between border-b border-[hsl(var(--hairline))] px-5 py-3.5">
          <h2 className="t-heading text-[hsl(var(--text))]">{title}</h2>
          <button
            onClick={onClose}
            className="press flex h-8 w-8 items-center justify-center rounded-lg text-[hsl(var(--text-tertiary))] hover:bg-[hsl(var(--surface-2))] hover:text-[hsl(var(--text))]"
            aria-label="Kapat"
          >
            ✕
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

// ---- Error / empty helpers ----
export function ErrorText({ children }: { children: ReactNode }) {
  if (!children) return null;
  return (
    <p
      role="alert"
      className="animate-rise rounded-xl border border-red-100 bg-red-50 px-3.5 py-2.5 text-sm font-medium text-[hsl(var(--danger))]"
    >
      {children}
    </p>
  );
}

export function EmptyState({ text }: { text: string }) {
  return (
    <p className="rounded-2xl border border-dashed border-[hsl(var(--hairline-strong))] p-8 text-center text-sm text-[hsl(var(--text-tertiary))]">
      {text}
    </p>
  );
}

// ---- Currency helper (Decimal string -> "45,50 ₺") ----
export function formatTRY(value: string): string {
  const num = Number(value);
  if (Number.isNaN(num)) return value;
  return num.toLocaleString("tr-TR", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + " ₺";
}
