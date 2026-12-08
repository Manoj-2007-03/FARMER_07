/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      colors: {
        agri: {
          50: "#f0f7f2",
          100: "#d9ece0",
          600: "#15803d",
          700: "#14532d",
          800: "#0f3d21",
          900: "#0a2a16",
        },
      },
    },
  },
  plugins: [],
};
