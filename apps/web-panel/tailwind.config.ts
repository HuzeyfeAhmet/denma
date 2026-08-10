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
        // Apple-design katmanli golgeler (globals.css token'lari). Buyuk yuzey =
        // daha derin golge. `card` geriye donuk uyumluluk icin korunur.
        card: "var(--shadow-sm)",
        sm: "var(--shadow-sm)",
        md: "var(--shadow-md)",
        lg: "var(--shadow-lg)",
        xl: "var(--shadow-xl)",
      },
      borderRadius: {
        xl: "var(--r-xl)",
        "2xl": "var(--r-2xl)",
      },
      transitionTimingFunction: {
        "apple": "cubic-bezier(0.32, 0.72, 0, 1)",
        "apple-spring": "cubic-bezier(0.34, 1.28, 0.4, 1)",
      },
    },
  },
  plugins: [],
};

export default config;
