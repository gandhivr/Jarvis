/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        jarvis: {
          bg: "#030712",
          panel: "#0a1628",
          border: "#1e3a5f",
          cyan: "#22d3ee",
          glow: "#06b6d4",
          accent: "#38bdf8",
          muted: "#64748b",
        },
        primary: {
          DEFAULT: "oklch(0.75 0.18 195)",
          foreground: "oklch(0.08 0.02 260)",
        },
        accent: {
          DEFAULT: "oklch(0.65 0.2 280)",
          foreground: "oklch(0.95 0.01 220)",
        },
        secondary: {
          DEFAULT: "oklch(0.15 0.03 260 / 0.7)",
          foreground: "oklch(0.85 0.01 220)",
        },
        muted: {
          DEFAULT: "oklch(0.18 0.02 260)",
          foreground: "oklch(0.65 0.02 220)",
        },
        foreground: "oklch(0.92 0.01 220)",
        background: "oklch(0.08 0.02 260)",
        border: "oklch(0.25 0.04 260 / 0.3)",
        "neon-cyan": "oklch(0.75 0.18 195)",
        "neon-blue": "oklch(0.65 0.2 240)",
        "neon-purple": "oklch(0.6 0.22 290)",
        "neon-pink": "oklch(0.65 0.2 330)",
        card: "oklch(0.12 0.025 260)",
      },
      fontFamily: {
        hud: ["Orbitron", "Segoe UI", "sans-serif"],
        body: ["Rajdhani", "Segoe UI", "sans-serif"],
      },
      boxShadow: {
        glow: "0 0 20px rgba(34, 211, 238, 0.35)",
        "glow-lg": "0 0 40px rgba(34, 211, 238, 0.25)",
      },
      animation: {
        "pulse-slow": "pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite",
        scan: "jarvis-scan 4s linear infinite",
        "neon-pulse": "neon-pulse 2s ease-in-out infinite",
        float: "float 3s ease-in-out infinite",
      },
      keyframes: {
        "jarvis-scan": {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
      },
    },
  },
  plugins: [],
};
