// Teslimatçı mobil ekranı için SADE layout — admin sidebar YOK, tam ekran tek
// sütun (Faz 20). Aynı BFF/auth altyapısını (Faz 15) kullanır; ayrı bir mobil
// uygulama değildir (bkz. docs/mobile-delivery-screen.md, ADR-036).
export default function DriverLayout({ children }: { children: React.ReactNode }) {
  return <div className="min-h-screen bg-slate-100">{children}</div>;
}
