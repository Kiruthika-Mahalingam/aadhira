/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ledger: {
          paper: "#F1EDE2",
          paperDark: "#E5DFCC",
          ink: "#1B2A3C",
          inkLight: "#33465F",
          brass: "#9C7A3C",
          seal: "#7A2A2A",
          sealBright: "#A5342E",
          line: "#C9C0A6",
        },
      },
      fontFamily: {
        display: ["'Source Serif 4'", "'Georgia'", "serif"],
        body: ["'Inter'", "system-ui", "sans-serif"],
        mono: ["'IBM Plex Mono'", "monospace"],
      },
    },
  },
  plugins: [],
};
