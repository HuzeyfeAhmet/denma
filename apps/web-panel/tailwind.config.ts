import type { Config } from "tailwindcss";

/**
 * Tasarim sistemi (Faz 15). Jenerik "bootstrap gorunumu" degil; kasitli
 * kararlar: notr slate zemin + tek marka aksani (indigo), yumusak golgeler,
 * durum renkleri semantik olarak sabitlenmis. Dis font indirilmez (ag/CSP
 * bagimliligi olmasin diye sistem font yigini kullanilir).
 */
const config: Config = {
  content: [
    "./src/app/**/*.{ts,tsx}",
    "./src/components/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: [
          "system-ui",
          "-apple-system",
          "Segoe UI",
          "Roboto",
          "Helvetica Neue",
          "Arial",
          "sans-serif",
        ],
      },
      colors: {
        brand: {
          50: "#eef2ff",
          100: "#e0e7ff",
          500: "#6366f1",
          600: "#4f46e5",
          700: "#4338ca",
        },
        // Siparis durumlarinin semantik renk anahtarlari (StatusBadge kullanir).
        status: {
          new: "#64748b",
          confirmed: "#2563eb",
          preparing: "#d97706",
          out_for_delivery: "#7c3aed",
          delivered: "#16a34a",
          cancelled: "#dc2626",
        },
      },
      boxShadow: {
        card: "0 1px 2px 0 rgb(0 0 0 / 0.04), 0 1px 3px 0 rgb(0 0 0 / 0.08)",
      },
    },
  },
  plugins: [],
};

export default config;
