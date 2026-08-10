"use client";

export type DayHours = { open?: string; close?: string; is_closed?: boolean };
export type DayKey =
  | "monday"
  | "tuesday"
  | "wednesday"
  | "thursday"
  | "friday"
  | "saturday"
  | "sunday";
export type WorkingHours = Partial<Record<DayKey, DayHours>>;

export const DAYS: { key: DayKey; label: string }[] = [
  { key: "monday", label: "Pazartesi" },
  { key: "tuesday", label: "Salı" },
  { key: "wednesday", label: "Çarşamba" },
  { key: "thursday", label: "Perşembe" },
  { key: "friday", label: "Cuma" },
  { key: "saturday", label: "Cumartesi" },
  { key: "sunday", label: "Pazar" },
];

const timeInputClass =
  "rounded-lg border border-[hsl(var(--hairline-strong))] px-2.5 py-1.5 text-sm text-[hsl(var(--text))] outline-none focus:border-brand-500 focus:ring-2 focus:ring-brand-100 disabled:bg-[hsl(var(--surface-2))] disabled:text-[hsl(var(--text-tertiary))]";

export function WorkingHoursEditor({
  value,
  onChange,
}: {
  value: WorkingHours;
  onChange: (next: WorkingHours) => void;
}) {
  function updateDay(day: DayKey, patch: Partial<DayHours>) {
    onChange({ ...value, [day]: { ...value[day], ...patch } });
  }

  return (
    <div className="flex flex-col gap-2">
      {DAYS.map(({ key, label }) => {
        const day = value[key] ?? {};
        const closed = day.is_closed ?? false;
        return (
          <div
            key={key}
            className="flex flex-col gap-2 rounded-lg border border-[hsl(var(--hairline))] px-3 py-2 sm:flex-row sm:items-center sm:justify-between"
          >
            <span className="w-24 text-sm font-medium text-[hsl(var(--text))]">{label}</span>
            <div className="flex flex-wrap items-center gap-3">
              <label className="flex items-center gap-1.5 text-xs text-[hsl(var(--text-secondary))]">
                Açılış
                <input
                  type="time"
                  value={day.open ?? ""}
                  disabled={closed}
                  onChange={(e) => updateDay(key, { open: e.target.value })}
                  className={timeInputClass}
                />
              </label>
              <label className="flex items-center gap-1.5 text-xs text-[hsl(var(--text-secondary))]">
                Kapanış
                <input
                  type="time"
                  value={day.close ?? ""}
                  disabled={closed}
                  onChange={(e) => updateDay(key, { close: e.target.value })}
                  className={timeInputClass}
                />
              </label>
              <label className="flex items-center gap-1.5 text-sm text-[hsl(var(--text-secondary))]">
                <input
                  type="checkbox"
                  checked={closed}
                  onChange={(e) => updateDay(key, { is_closed: e.target.checked })}
                  className="h-4 w-4 rounded border-[hsl(var(--hairline-strong))]"
                />
                Kapalı
              </label>
            </div>
          </div>
        );
      })}
    </div>
  );
}
