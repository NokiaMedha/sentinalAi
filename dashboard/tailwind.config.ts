import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx}',
    './components/**/*.{js,ts,jsx,tsx}'
  ],
  theme: {
    extend: {
      colors: {
        command: {
          surface: '#08101A',
          panel: '#0E1A28',
          accent: '#4DB3FF',
          accent2: '#8CDAFF',
          danger: '#FF6B6B',
          warning: '#FFC56B',
          success: '#5DE9A9'
        }
      },
      boxShadow: {
        panel: '0 10px 40px rgba(0, 0, 0, 0.2)'
      }
    }
  },
  plugins: []
};

export default config;
