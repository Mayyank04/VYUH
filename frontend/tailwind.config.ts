import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        vyuh: {
          canvas: "var(--vyuh-canvas)",
          base: "var(--vyuh-base)",
          elevated: "var(--vyuh-elevated)",
          surface: "var(--vyuh-surface)",
          "surface-hover": "var(--vyuh-surface-hover)",
          "surface-active": "var(--vyuh-surface-active)",
          "border-subtle": "var(--vyuh-border-subtle)",
          "border-hairline": "var(--vyuh-border-hairline)",
          "border-strong": "var(--vyuh-border-strong)",
          "border-focus": "var(--vyuh-border-focus)",
          "text-primary": "var(--vyuh-text-primary)",
          "text-secondary": "var(--vyuh-text-secondary)",
          "text-muted": "var(--vyuh-text-muted)",
          "text-code": "var(--vyuh-text-code)",
          accent: {
            DEFAULT: "var(--vyuh-accent)",
            hover: "var(--vyuh-accent-hover)",
            active: "var(--vyuh-accent-active)",
            subtle: "var(--vyuh-accent-subtle)",
          },
          severity: {
            critical: "var(--vyuh-sev-critical)",
            "critical-bg": "var(--vyuh-sev-critical-bg)",
            "critical-border": "var(--vyuh-sev-critical-border)",
            high: "var(--vyuh-sev-high)",
            "high-bg": "var(--vyuh-sev-high-bg)",
            "high-border": "var(--vyuh-sev-high-border)",
            medium: "var(--vyuh-sev-medium)",
            "medium-bg": "var(--vyuh-sev-medium-bg)",
            "medium-border": "var(--vyuh-sev-medium-border)",
            low: "var(--vyuh-sev-low)",
            "low-bg": "var(--vyuh-sev-low-bg)",
            "low-border": "var(--vyuh-sev-low-border)",
            info: "var(--vyuh-sev-info)",
            "info-bg": "var(--vyuh-sev-info-bg)",
            "info-border": "var(--vyuh-sev-info-border)",
          },
          verdict: {
            critical: "var(--vyuh-sev-critical)",
            high: "var(--vyuh-sev-high)",
            suspicious: "var(--vyuh-sev-medium)",
            clean: "var(--vyuh-ev-verified)",
          },
          evidence: {
            verified: "var(--vyuh-ev-verified)",
            "verified-bg": "var(--vyuh-ev-verified-bg)",
            "verified-border": "var(--vyuh-ev-verified-border)",
            unverified: "var(--vyuh-ev-unverified)",
            "unverified-bg": "var(--vyuh-ev-unverified-bg)",
            "unverified-border": "var(--vyuh-ev-unverified-border)",
          },
        },
      },
      fontFamily: {
        serif: ["var(--font-serif)", "Georgia", "Cambria", "serif"],
        sans: ["var(--font-sans)", "system-ui", "-apple-system", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      boxShadow: {
        tactile: "var(--vyuh-shadow-tactile)",
        card: "var(--vyuh-shadow-card)",
        elevated: "var(--vyuh-shadow-elevated)",
        focus: "0 0 0 2px var(--vyuh-border-focus)",
      },
    },
  },
  plugins: [],
};

export default config;
