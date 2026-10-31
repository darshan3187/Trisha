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
        background: "var(--background)",
        surface: {
          DEFAULT: "var(--surface)",
          subtle: "var(--surface-subtle)",
          muted: "var(--surface-muted)",
        },
        text: {
          DEFAULT: "var(--text-main)",
          muted: "var(--text-muted)",
          subtle: "var(--text-subtle)",
        },
        border: {
          DEFAULT: "var(--border-main)",
          subtle: "var(--border-subtle)",
        },
        primary: {
          DEFAULT: "var(--primary)",
          hover: "var(--primary-hover)",
          foreground: "var(--primary-foreground)",
        },
        concern: {
          low: {
            DEFAULT: "var(--concern-low)",
            surface: "var(--concern-low-surface)",
            border: "var(--concern-low-border)",
            text: "var(--concern-low-text)",
          },
          mod: {
            DEFAULT: "var(--concern-mod)",
            surface: "var(--concern-mod-surface)",
            border: "var(--concern-mod-border)",
            text: "var(--concern-mod-text)",
          },
          high: {
            DEFAULT: "var(--concern-high)",
            surface: "var(--concern-high-surface)",
            border: "var(--concern-high-border)",
            text: "var(--concern-high-text)",
          },
          neutral: {
            DEFAULT: "var(--concern-neutral)",
            surface: "var(--concern-neutral-surface)",
            border: "var(--concern-neutral-border)",
            text: "var(--concern-neutral-text)",
          },
        },
      },
      borderRadius: {
        sm: "var(--radius-sm)",
        md: "var(--radius-md)",
        lg: "var(--radius-lg)",
        xl: "var(--radius-xl)",
      },
      boxShadow: {
        subtle: "0 1px 2px 0 rgba(0, 0, 0, 0.04)",
        card: "0 2px 8px -2px rgba(15, 23, 42, 0.05), 0 1px 3px 0 rgba(15, 23, 42, 0.03)",
        elevated: "0 12px 24px -6px rgba(15, 23, 42, 0.08), 0 4px 8px -4px rgba(15, 23, 42, 0.03)",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        mono: ["var(--font-mono)", "monospace"],
      },
    },
  },
  plugins: [],
};

export default config;
