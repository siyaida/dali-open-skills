import { defineConfig } from 'astro/config'
import sitemap from '@astrojs/sitemap'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  // The production origin. Canonical URLs, Open Graph URLs and the sitemap use it.
  site: 'https://orme-construction.example',
  // Netlify serves /services/index.html at /services/ ("pretty URLs"). Matching that here keeps
  // canonicals, internal links and the sitemap identical to what is served.
  trailingSlash: 'always',
  // Keep noindex pages (thank-you, 404) out of the sitemap.
  integrations: [sitemap({ filter: (page) => !page.includes('/contact/thanks/') })],
  vite: { plugins: [tailwindcss()] },
})
