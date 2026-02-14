import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        display: ['Outfit', 'Inter', 'system-ui', 'sans-serif'],
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      colors: {
        'bg-dark': '#070b14',
        'background-dark': '#070b14',
        primary: {
          DEFAULT: '#3b82f6',
          bright: '#60a5fa',
          dim: 'rgba(59, 130, 246, 0.1)',
        },
        indigo: {
          DEFAULT: '#6366f1',
          dim: 'rgba(99, 102, 241, 0.15)',
        },
        accent: '#ca8a04',
      },
      borderRadius: {
        'glass': '20px',
      },
    },
  },
  plugins: [],
};
export default config;
