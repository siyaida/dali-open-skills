import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  build: {
    // three + R3F + drei + postprocessing land in one lazy chunk loaded after
    // first paint. Watch its size, but do not let the default 500 kB warning nag.
    chunkSizeWarningLimit: 1300,
  },
})
