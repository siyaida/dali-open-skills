// Single place for every path the build reads from or writes to.
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));

export const SITE = path.resolve(here, '..');
export const ROOT = path.resolve(SITE, '..');

export const SRC = {
  brand: path.join(ROOT, '01-brand'),
  copy: path.join(ROOT, '02-copy'),
  stills: path.join(ROOT, '03-assets', 'stills'),
  video: path.join(ROOT, '03-assets', 'video'),
  products: path.join(ROOT, '03-assets', 'products-source'),
  manifest: path.join(ROOT, '03-assets', 'manifest.json'),
};

export const OUT = {
  pub: path.join(SITE, 'public'),
  assets: path.join(SITE, 'public', 'assets'),
  data: path.join(SITE, 'src', 'data'),
  dist: path.join(SITE, 'dist'),
};

export const LANGS = ['ar', 'en', 'fr'];
export const DEFAULT_LANG = 'ar';
