/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        heading: ['"Be Vietnam Pro"', 'system-ui', '-apple-system', 'sans-serif'],
        sans: ['"Be Vietnam Pro"', 'system-ui', '-apple-system', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        bg: '#0B0F19',
        surface: '#111827',
        card: '#1E293B',
        primary: '#1D4ED8',
        accent: '#EA580C',
        stem: {
          blue: {
            600: '#2563EB',
            700: '#1D4ED8',
            800: '#1E40AF',
          },
          cyan: {
            400: '#22D3EE',
            500: '#06B6D4',
          },
          accent: {
            500: '#F59E0B',
            600: '#EA580C',
            700: '#C2410C',
          },
          dark: {
            canvas: '#0B0F19',
            surface: '#111827',
            elevated: '#1E293B',
          },
        },
      },
      borderRadius: {
        'bento': '24px',
        'bento-sm': '16px',
        'hud': '8px',
      },
      keyframes: {
        wiggle: {
          '0%, 100%': { transform: 'rotate(0deg)' },
          '15%':      { transform: 'rotate(12deg)' },
          '45%':      { transform: 'rotate(-10deg)' },
          '65%':      { transform: 'rotate(8deg)' },
          '80%':      { transform: 'rotate(-5deg)' },
        },
        fadeIn: {
          '0%': { opacity: '0', transform: 'translateY(6px) scale(0.99)' },
          '100%': { opacity: '1', transform: 'translateY(0) scale(1)' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(14px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
      animation: {
        wiggle: 'wiggle 0.6s ease-in-out',
        fadeIn: 'fadeIn 0.22s cubic-bezier(0.16, 1, 0.3, 1) forwards',
        slideUp: 'slideUp 0.35s cubic-bezier(0.16, 1, 0.3, 1) forwards',
      },
    },
  },
  plugins: [],
};
