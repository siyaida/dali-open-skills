import { defineConfig } from 'vite'

export default defineConfig({
  build: {
    // three/webgpu is about 820 kB minified (about 220 kB gzip) in r187. It is loaded
    // with a dynamic import after first paint, so it does not block the page; raise
    // the warning limit instead of hiding a real problem elsewhere.
    chunkSizeWarningLimit: 900,
  },
})
