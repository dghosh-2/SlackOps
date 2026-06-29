/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    // Hard rule for this project: NO rounded corners anywhere.
    borderRadius: {
      none: "0",
      sm: "0",
      DEFAULT: "0",
      md: "0",
      lg: "0",
      xl: "0",
      "2xl": "0",
      "3xl": "0",
      full: "0",
    },
    extend: {
      colors: {
        bg: "#05070d",
        panel: "#080d18",
        panel2: "#0b1322",
        edge: "#172339",
        edgeBright: "#27395a",
        ink: "#cdd9ec",
        muted: "#647691",
        accent: "#2f6bff",
        accent2: "#43d2ff",
        good: "#39d98a",
        warn: "#ffb454",
        bad: "#ff5d5d",
      },
      fontFamily: {
        sans: ["'Space Grotesk'", "system-ui", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
};
