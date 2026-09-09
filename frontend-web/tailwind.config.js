/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        bg: '#0f1117',
        surface: '#1a1d27',
        card: '#212435',
        primary: '#4f8ef7',
        accent: '#a855f7',
      },
    },
  },
  plugins: [],
}
