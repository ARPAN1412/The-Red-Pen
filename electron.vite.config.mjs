import { resolve } from 'node:path'
import { defineConfig, externalizeDepsPlugin } from 'electron-vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  main: {
    plugins: [externalizeDepsPlugin()],
    build: {
      outDir: 'dist-electron/main',
      rollupOptions: {
        input: {
          main: resolve(import.meta.dirname, 'src/main/main.js')
        }
      }
    }
  },
  preload: {
    plugins: [externalizeDepsPlugin()],
    build: {
      outDir: 'dist-electron/preload',
      rollupOptions: {
        input: {
          preload: resolve(import.meta.dirname, 'src/main/preload.js')
        }
      }
    }
  },
  renderer: {
    root: resolve(import.meta.dirname, 'src/renderer'),
    base: './',
    build: {
      outDir: resolve(import.meta.dirname, 'dist')
    },
    plugins: [react()],
    resolve: {
      alias: {
        '@': resolve(import.meta.dirname, 'src/renderer'),
        '@components': resolve(import.meta.dirname, 'src/renderer/components'),
        '@pages': resolve(import.meta.dirname, 'src/renderer/pages'),
        '@ui': resolve(import.meta.dirname, 'src/renderer/components/ui'),
        '@lib': resolve(import.meta.dirname, 'src/renderer/lib')
      }
    }
  }
})
