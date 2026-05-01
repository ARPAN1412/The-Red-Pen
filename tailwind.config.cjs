/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './src/renderer/index.html',
    './src/renderer/**/*.{js,jsx}'
  ],
  theme: {
    extend: {
      colors: {
        ink: '#172033',
        slateblue: '#405a8d',
        mist: '#eef3fb',
        paper: '#f8f4eb',
        ember: '#c96c42',
        pine: '#2f6654',
        gold: '#d2a94d'
      },
      boxShadow: {
        panel: '0 18px 50px rgba(23, 32, 51, 0.12)'
      },
      fontFamily: {
        display: ['"Book Antiqua"', '"Palatino Linotype"', 'Palatino', 'serif'],
        body: ['Aptos', '"Segoe UI Variable"', '"Segoe UI"', 'sans-serif']
      },
      backgroundImage: {
        grain:
          'radial-gradient(circle at 1px 1px, rgba(23, 32, 51, 0.08) 1px, transparent 0)'
      }
    }
  },
  plugins: [require('@tailwindcss/typography')]
}
