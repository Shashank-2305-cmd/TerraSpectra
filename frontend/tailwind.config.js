/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        terra: {
          bg: '#060d17',
          surface: '#0b1624',
          card: '#0f1d2f',
          elevated: '#14263c',
          border: '#1d344e',
          green: '#10b981',
          emerald: '#22c55e',
          cyan: '#06b6d4',
          amber: '#f59e0b',
          red: '#ef4444',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'sans-serif'],
        mono: ['JetBrains Mono', 'ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      boxShadow: {
        glow: '0 0 24px -6px rgba(16, 185, 129, 0.28)',
        'glow-cyan': '0 0 24px -6px rgba(6, 182, 212, 0.25)',
      },
    },
  },
  plugins: [],
};
