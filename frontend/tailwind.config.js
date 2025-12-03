/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        techops: {
          navy: "#0A0E27",
          cyan: "#00D9FF",
          purple: "#B84FFF",
        }
      }
    }
  },
  plugins: [],
}
