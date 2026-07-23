import Link from "next/link";

// Dashboard sayısal özet kartı (Faz 16). `href` verilirse tıklanabilir olur.
export function StatCard({
  label,
  value,
  accent = false,
  href,
  testId,
}: {
  label: string;
  value: string;
  accent?: boolean;
  href?: string;
  testId?: string;
}) {
  const body = (
    <div
      data-testid={testId}
      className={
        "rounded-xl border bg-white p-4 shadow-card transition " +
        (href ? "hover:border-brand-300 hover:shadow-md " : "") +
        (accent ? "border-brand-200" : "border-slate-200")
      }
    >
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p
        className={
          "mt-2 text-2xl font-bold " + (accent ? "text-brand-700" : "text-slate-900")
        }
      >
        {value}
      </p>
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
