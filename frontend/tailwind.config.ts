import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class", '[data-theme="dark"]'],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "var(--background)",
        surface: {
          DEFAULT: "var(--surface)",
          raised: "var(--surface-raised)",
          selected: "var(--surface-selected)",
        },
        primary: "var(--text-primary)",
        secondary: "var(--text-secondary)",
        muted: "var(--text-muted)",
        subtle: "var(--border-subtle)",
        strong: "var(--border-strong)",
        ink: {
          950: "var(--background)",
          900: "var(--surface)",
          850: "var(--surface-raised)",
          800: "var(--surface-selected)",
          700: "var(--border-strong)",
          500: "var(--text-muted)",
          300: "var(--text-secondary)",
          100: "var(--text-primary)",
        },
        jade: { 500: "var(--jade)", 700: "var(--jade-deep)" },
        cinnabar: { 500: "var(--cinnabar)", 700: "var(--cinnabar)" },
        gold: { 500: "var(--gold)", 700: "var(--gold)" },
        mist: { 500: "var(--mist)" },
        "ink-panel": {
          DEFAULT: "var(--ink-panel-background)",
          surface: "var(--ink-panel-surface)",
          raised: "var(--ink-panel-surface-raised)",
          selected: "var(--ink-panel-surface-selected)",
        },
      },
      spacing: {
        "1": "var(--space-1)",
        "2": "var(--space-2)",
        "3": "var(--space-3)",
        "4": "var(--space-4)",
        "5": "var(--space-5)",
        "6": "var(--space-6)",
        "8": "var(--space-8)",
        "10": "var(--space-10)",
        "12": "var(--space-12)",
        "16": "var(--space-16)",
      },
      fontFamily: {
        sans: ["var(--font-interface)"],
        serif: ["var(--font-narrative)"],
        mono: ["var(--font-mono)"],
      },
      fontSize: {
        display: ["var(--font-size-display)", { lineHeight: "var(--line-height-display)" }],
        heading: ["var(--font-size-heading)", { lineHeight: "var(--line-height-heading)" }],
        body: ["var(--font-size-body)", { lineHeight: "var(--line-height-body)" }],
        narrative: ["var(--font-size-narrative)", { lineHeight: "var(--line-height-narrative)" }],
        label: ["var(--font-size-label)", { lineHeight: "var(--line-height-label)" }],
        caption: ["var(--font-size-caption)", { lineHeight: "var(--line-height-caption)" }],
      },
      borderRadius: {
        control: "var(--radius-control)",
        card: "var(--radius-card)",
        panel: "var(--radius-card)",
        sheet: "var(--radius-sheet)",
        pill: "var(--radius-pill)",
      },
      boxShadow: {
        raised: "var(--shadow-raised)",
        dialog: "var(--shadow-dialog)",
      },
      transitionDuration: {
        fast: "var(--motion-duration-fast)",
        standard: "var(--motion-duration-standard)",
      },
      transitionTimingFunction: {
        standard: "var(--motion-easing-standard)",
      },
    },
  },
  plugins: [],
};

export default config;
