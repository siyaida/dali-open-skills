// Vite: four generated HTML entries (/, /ar/, /en/, /fr/) share one JS + CSS bundle; 404.html has its own small CSS.
// Hashed build output goes to dist/_v/ so it never collides with the un-hashed media in public/assets/.
import { defineConfig } from 'vite';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.dirname(fileURLToPath(import.meta.url));

export default defineConfig({
  root,
  publicDir: 'public',
  appType: 'mpa',
  build: {
    outDir: 'dist',
    assetsDir: '_v',
    emptyOutDir: true,
    assetsInlineLimit: 2048,
    target: 'es2020',
    cssMinify: true,
    chunkSizeWarningLimit: 900,
    rollupOptions: {
      input: {
        index: path.join(root, 'index.html'),
        ar: path.join(root, 'ar/index.html'),
        en: path.join(root, 'en/index.html'),
        fr: path.join(root, 'fr/index.html'),
        notfound: path.join(root, '404.html'),
      },
    },
  },
  server: { port: 5173, strictPort: false },
  preview: { port: 4173, strictPort: true },
});
