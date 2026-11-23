// 実行: npm i d3-geo@3.1.1 topojson-client@3.1.0 world-atlas@2.0.2 のあと node scripts/build_map.mjs assets/world.json
// （node_modules の場所に合わせて下の import.meta.url の相対パスを直す）
// Pre-renders the world map used by the "資金の流れ" section into plain SVG path data,
// so the page needs no map library at runtime.
import fs from 'node:fs';
import { geoEqualEarth, geoPath, geoCentroid } from 'd3-geo';
import { feature, merge, mesh } from 'topojson-client';

const topo = JSON.parse(fs.readFileSync(new URL('./node_modules/world-atlas/countries-110m.json', import.meta.url)));
const W = 1000, H = 500;
const projection = geoEqualEarth().rotate([-150, 0]).fitExtent([[8, 8], [W - 8, H - 8]], { type: 'Sphere' });
const round = (d) => d.replace(/-?\d+\.\d+/g, (n) => String(Math.round(+n)));
const path = (g) => round(geoPath(projection)(g) || '');

const geoms = topo.objects.countries.geometries;
const byId = (ids) => geoms.filter((g) => ids.includes(String(g.id).padStart(3, '0')));
const REGIONS = {
  USD: { name: '米国', ids: ['840'] },
  JPY: { name: '日本', ids: ['392'] },
  EUR: { name: 'ユーロ圏', ids: ['040','056','100','191','196','233','246','250','276','300','372','380','428','440','442','470','528','620','703','705','724'] },
  GBP: { name: '英国', ids: ['826'] },
  CHF: { name: 'スイス', ids: ['756'] },
  CNY: { name: '中国', ids: ['156'] },
  AUD: { name: '豪州', ids: ['036'] },
  CAD: { name: 'カナダ', ids: ['124'] },
};
// Label anchors in lon/lat where the geometric centroid is a poor place for a marker.
const ANCHOR = { USD: [-98, 39], EUR: [10, 49], CAD: [-105, 58], CNY: [104, 34], AUD: [134, -25], GBP: [-2, 53.5], CHF: [8.2, 46.8], JPY: [138.5, 36.5] };
const out = { w: W, h: H, sphere: path({ type: 'Sphere' }), borders: path(mesh(topo, topo.objects.countries, (a, b) => a !== b)),
  fill: path(merge(topo, geoms)), regions: {} };
for (const [code, r] of Object.entries(REGIONS)) {
  const g = byId(r.ids);
  const m = merge(topo, g);
  const [x, y] = projection(ANCHOR[code] || geoCentroid(m));
  out.regions[code] = { name: r.name, d: path(m), x: +x.toFixed(1), y: +y.toFixed(1), n: g.length };
}
// Points used by the commodity marker (Gulf) and the crypto marker (no territory: drawn mid-Pacific).
const pt = (lonlat) => projection(lonlat).map((v) => +v.toFixed(1));
out.points = { OIL: pt([50, 25]), BTC: pt([-160, 12]) };
out.note = 'Natural Earth 1:110m (world-atlas@2.0.2), Equal Earth projection centered on 150°E';
fs.writeFileSync(process.argv[2], JSON.stringify(out));
console.log(Object.fromEntries(Object.entries(out.regions).map(([k, v]) => [k, [v.n, v.x, v.y, v.d.length]])), 'bytes', JSON.stringify(out).length);
