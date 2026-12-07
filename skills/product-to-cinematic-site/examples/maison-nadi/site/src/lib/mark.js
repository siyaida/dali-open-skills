// The mark's geometry, read from the inline sprite (the exact paths of 01-brand/mark-paths.json; never redrawn).
// The viewBox and the box of each piece are measured by scripts/sync-assets.mjs into src/data/mark.gen.json, so a
// new mark (three pieces named upper, lower and drop) needs no change here.
import GEO from '../data/mark.gen.json';

export const VB = GEO.viewBox;
// bounding boxes of the three pieces in the 1000-unit space: { x, y, w, h, cx, cy }
export const BOX = GEO.box;
export const pathData = (id) => document.getElementById(`m-${id}`)?.getAttribute('d') || '';
const cache = {};
export const path2d = (id) => (cache[id] ||= new Path2D(pathData(id)));

/** draw the arcs (and optionally the drop) into a canvas as a mask: R = arcs, G = drop, B = soft inner body */
export function markMaskCanvas(size = 1024) {
  const w = Math.round(size * VB.w / VB.h), h = size;
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d');
  const k = h / VB.h;
  g.fillStyle = '#000'; g.fillRect(0, 0, w, h);
  g.globalCompositeOperation = 'lighter';
  // blue: a blurred copy of the arcs, used as "distance from the edge" for the padded-cloth shading
  g.save(); g.filter = `blur(${Math.round(size * 0.022)}px)`; g.setTransform(k, 0, 0, k, -VB.x * k, -VB.y * k);
  g.fillStyle = '#0000ff'; g.fill(path2d('upper')); g.fill(path2d('lower')); g.restore();
  g.save(); g.setTransform(k, 0, 0, k, -VB.x * k, -VB.y * k);
  g.fillStyle = '#ff0000'; g.fill(path2d('upper')); g.fill(path2d('lower'));
  g.fillStyle = '#00ff00'; g.fill(path2d('drop')); g.restore();
  return c;
}
