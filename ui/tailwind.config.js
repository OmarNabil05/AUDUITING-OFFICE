/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './index.html',
    './dashboard.html',
    './app_settings.html',
    './approvals-mobile.html',
    './modules/**/*.html',
  ],
  theme: {
    extend: {
      fontFamily: {
        tajawal: ['Tajawal', 'system-ui', 'sans-serif'],
      },
      colors: {
        office: {
          bg: '#08090c',
          'bg-elevated': '#0e1015',
          surface: '#13161d',
          card: '#1c2128',
          border: '#30363d',
        },
        accent: {
          DEFAULT: '#7c4dff',
          hover: '#9568ff',
          muted: 'rgba(124,77,255,0.15)',
          soft: '#b4a7ff',
        },
        brand: {
          cyan: '#38bdf8',
          'cyan-muted': 'rgba(56,189,248,0.15)',
          purple: '#7c4dff',
        },
        status: {
          success: '#34d399',
          warning: '#fbbf24',
          danger: '#f85149',
        },
        muted: '#8b949e',
        text: '#e6edf3',
      },
      borderRadius: {
        office: '10px',
        'office-lg': '12px',
        'office-xl': '16px',
      },
      boxShadow: {
        glass: '0 18px 60px rgba(0, 0, 0, 0.28)',
        card: '0 4px 24px rgba(0, 0, 0, 0.25)',
      },
      backgroundImage: {
        'office-photo': "url('/static/assets/kamalPhoto.jpeg')",
        'gradient-accent': 'linear-gradient(135deg, #7c4dff 0%, #0d47a1 100%)',
        'gradient-brand': 'linear-gradient(135deg, #38bdf8 0%, #7c4dff 100%)',
      },
    },
  },
  plugins: [],
};
