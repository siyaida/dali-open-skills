// The scent wardrobe: one restrained, fabric-like tint and one cloth per published scent.
// These colours are OUR reading of the names (art direction), not a claim about any product.
// `cloth` is one of the four neutral textures (linen, satin, velvet, cotton) that the site tints.
// The ids must match copy.<lang>.json → wardrobe.scents[].id. Used by the template and src/beats/wardrobe.js.
// Maison Nadi and these scent names are fictional (example data).
export const SCENTS = {
  'musc-clair':     { tint: '#EDE4D3', cloth: 'satin',  ink: 'dark' },
  'coton-lave':     { tint: '#F4EFE6', cloth: 'cotton', ink: 'dark' },
  'the-blanc':      { tint: '#E9E6CF', cloth: 'satin',  ink: 'dark' },
  'fleur-doranger': { tint: '#E3A46B', cloth: 'linen',  ink: 'dark' },
  'rose-poudree':   { tint: '#E3CFCB', cloth: 'velvet', ink: 'dark' },
  'figue-verte':    { tint: '#A7B795', cloth: 'linen',  ink: 'dark' },
  'neroli':         { tint: '#E9D9A6', cloth: 'satin',  ink: 'dark' },
  'santal-doux':    { tint: '#B58553', cloth: 'velvet', ink: 'dark' },
  'ambre-doux':     { tint: '#D8B77A', cloth: 'velvet', ink: 'dark' },
  'jasmin-de-nuit': { tint: '#B9A9C9', cloth: 'satin',  ink: 'dark' },
  'cedre':          { tint: '#48664C', cloth: 'linen',  ink: 'light' },
  'oud-fume':       { tint: '#4A3426', cloth: 'velvet', ink: 'light' },
};
export const SCENT_ORDER = Object.keys(SCENTS);
