import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class", '[data-theme="dark"]'],
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: {
          950: "#0d1113",
          900: "#141a1c",
          850: "#1a2224",
          800: "#202a2c",
          700: "#314042",
          500: "#718083",
          300: "#b8c1c0",
          100: "#e8ece9",
        },
        jade: { 500: "#76aa98", 700: "#3d7668" },
        cinnabar: { 500: "#cf6a5d", 700: "#91453f" },
        gold: { 500: "#d2aa62", 700: "#92733b" },
        mist: { 500: "#91a9bb" },
      },
      fontFamily: {
        sans: ["var(--font-interface)"],
        serif: ["var(--font-narrative)"],
        mono: ["var(--font-mono)"],
      },
      borderRadius: { panel: "8px" },
    },
  },
  plugins: [],
};

export default config;
