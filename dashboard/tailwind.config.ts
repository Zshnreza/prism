import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
    "./lib/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Prism brand spectrum.
        prism: {
          violet: "#7c3aed",
          indigo: "#4f46e5",
          cyan: "#06b6d4",
          emerald: "#10b981",
          amber: "#f59e0b",
          rose: "#f43f5e",
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
      backgroundImage: {
        "prism-gradient":
          "linear-gradient(135deg, #7c3aed 0%, #4f46e5 30%, #06b6d4 65%, #10b981 100%)",
      },
    },
  },
  plugins: [],
};

export default config;
