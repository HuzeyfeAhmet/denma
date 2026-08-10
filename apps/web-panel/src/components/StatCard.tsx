import Link from "next/link";

// Dashboard sayısal özet kartı (Faz 16) — "vibrant light" bento tile.
// Renk-kodlu (tone) gradyan chip + büyük değer; tıklanabilirse press + hover-lift.
// Hiz: blur yok, yalniz transform/opacity + statik gradyan.
type Tone = "indigo" | "violet" | "cyan" | "amber" | "emerald" | "pink";

const TONE: Record<Tone, { a: string; b: string }> = {
  indigo: { a: "243 84% 62%", b: "262 83% 63%" },
  violet: { a: "262 83% 63%", b: "330 81% 60%" },
  cyan: { a: "189 94% 43%", b: "199 92% 56%" },
  amber: { a: "38 92% 50%", b: "24 95% 58%" },
  emerald: { a: "160 84% 39%", b: "168 76% 42%" },
  pink: { a: "330 81% 60%", b: "350 89% 60%" },
};

export function StatCard({
  label,
  value,
  tone = "indigo",
  accent = false,
  href,
  testId,
}: {
  label: string;
  value: string;
  tone?: Tone;
  accent?: boolean;
  href?: string;
  testId?: string;
}) {
  const c = TONE[tone];
  const grad = `linear-gradient(135deg, hsl(${c.a}), hsl(${c.b}))`;
  const body = (
    <div
      data-testid={testId}
      className={
        "relative overflow-hidden rounded-2xl border bg-white p-4 shadow-sm " +
        (href ? "press hover:-translate-y-0.5 hover:shadow-md " : "") +
        (accent ? "border-transparent ring-1 ring-[hsl(var(--brand)/0.25)]" : "border-[hsl(var(--hairline))]")
      }
    >
      {/* Kösede yumuşak renk yansıması (statik gradyan, blur yok). */}
      <div
        aria-hidden
        className="pointer-events-none absolute -right-8 -top-8 h-24 w-24 rounded-full opacity-[0.14]"
        style={{ background: grad }}
      />
      <div className="mb-3 h-9 w-9 rounded-xl shadow-sm" style={{ background: grad }} />
      <p className="text-2xl font-extrabold tracking-[-0.02em] text-[hsl(var(--text))]">{value}</p>
      <p className="t-caption mt-1 text-xs font-medium text-[hsl(var(--text-secondary))]">{label}</p>
    </div>
  );

  return href ? (
    <Link href={href} className="block">
      {body}
    </Link>
  ) : (
    body
  );
}
