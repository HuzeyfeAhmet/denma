import type { Metadata } from "next";

import "./globals.css";

export const metadata: Metadata = {
  title: "Su & Tüp Bayii — Yönetim Paneli",
  description: "Sipariş yönetim paneli",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="tr">
      <body className="min-h-screen font-sans">{children}</body>
    </html>
  );
}
