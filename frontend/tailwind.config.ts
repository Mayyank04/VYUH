import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        vyuh: {
          canvas: "#080c14",
          elevated: "#0d131f",
          surface: "#121a29",
          "surface-hover": "#182338",
          "surface-active": "#1e2c45",
          "border-subtle": "#192333",
          "border-hairline": "#1f2d42",
          "border-strong": "#2b3e5b",
          "border-focus": "#0ea5e9",
          "text-primary": "#f1f5f9",
          "text-secondary": "#94a3b8",
          "text-muted": "#64748b",
          "text-code": "#38bdf8",
          accent: {
            DEFAULT: "#0ea5e9",
            hover: "#38bdf8",
            active: "#0284c7",
          },
          severity: {
            critical: "#ef4444",
            "critical-bg": "#450a0a",
            "critical-border": "#7f1d1d",
            high: "#f97316",
            "high-bg": "#431407",
            "high-border": "#7c2d12",
            medium: "#eab308",
            "medium-bg": "#422006",
            "medium-border": "#713f12",
            low: "#06b6d4",
            "low-bg": "#083344",
            "low-border": "#164e63",
            info: "#64748b",
            "info-bg": "#0f172a",
            "info-border": "#1e293b",
          },
          evidence: {
            verified: "#10b981",
            "verified-bg": "#022c22",
            "verified-border": "#064e3b",
            unverified: "#f59e0b",
            "unverified-bg": "#451a03",
            "unverified-border": "#78350f",
          },
        },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "-apple-system", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        tactile: "0 1px 2px 0 rgba(0, 0, 0, 0.4)",
        focus: "0 0 0 2px #0ea5e9",
      },
    },
  },
  plugins: [],
};

export default config;
