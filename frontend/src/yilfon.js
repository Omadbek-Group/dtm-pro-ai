/* «Yilnoma» foni: javoblar varaqasi doirachalari chetlarda to‘lqinlanadi, o‘rtasi matn uchun bo‘sh turadi.
   Har bosqichning o‘z naqshi va ranglari bor, keyingi bosqich to‘lqin bo‘lib ustidan o‘tadi. */
import { calm } from './motion';

const TAU = Math.PI * 2;
const RANG = [      // past → baland
  ['#1c2a6b', '#2f4be0', '#5b7bff', '#7fd6ff', '#ffe08a'],
  ['#0f3f3d', '#138a8a', '#2fcf8f', '#c8f7a0', '#fff2a8'],
  ['#4a1736', '#d9405a', '#ff7a59', '#ffc65c', '#fff0c9'],
  ['#43290f', '#b65a1c', '#ff9d3c', '#ffd166', '#9fe8ff'],
  ['#2b1a5c', '#6b3fe0', '#b17bff', '#ff9ad5', '#ffe3a6'],
  ['#2f4be0', '#d9405a', '#ffb443', '#3fd79a', '#ffffff'],
];
const ulush = (v) => Math.max(0, Math.min(1, v));
const tolqin = (v) => 0.5 + 0.5 * Math.cos(v);
/* Naqshlar: x, y — 0…1, e — bo‘sh o‘rtadan uzoqligi (1 — chegarasi), r — doirachaning tasodifiy soni, t — soniya */
const NAQSH = [
  ({ x, y }, t, k) => Math.max(...[-0.12, 1.12].map((cy) => { const d = Math.hypot((x - 0.5) * k, y - cy); return tolqin(d * 15 - t * 1.6) * ulush(1.75 - d * 1.9); })),
  ({ r, e }, t) => Math.max(0, Math.sin(t * 0.9 + r * TAU * 3)) ** 2 * ulush(0.35 + e * 0.35),
  ({ x, y }, t, k) => ulush([[0.1, 0.06, 0.6], [0.92, 0.2, 0.9], [0.08, 0.9, 0.8], [0.85, 0.97, 0.5]].reduce((s, [cx, cy, w], i) => {
    const d = Math.hypot((x - cx - 0.07 * Math.sin(t * w + i)) * k, y - cy - 0.06 * Math.cos(t * w * 0.8 + i * 2)); return s + 0.022 / (d * d + 0.012); }, 0) - 0.45),
  ({ x, y }, t) => { const h = 0.94 - 0.2 * x - 0.55 * x ** 3 + 0.03 * Math.sin(x * 9 - t * 1.8); return y > h ? ulush(0.25 + (y - h) * 2.2 + 0.25 * tolqin(y * 26 + t * 2)) : 0; },
  ({ e }, t) => tolqin(e * 8 - t * 1.8) * ulush(1.7 - e * 0.55),
  ({ x, y, r }, t, k) => Math.max(...[[0.16, 0.16], [0.86, 0.12], [0.5, 0.05], [0.1, 0.84], [0.9, 0.86]].map(([cx, cy], i) => {
    const p = (t * 0.42 + i * 0.37) % 1; const d = Math.hypot((x - cx) * k, y - cy); const a = Math.atan2(y - cy, (x - cx) * k);
    return Math.exp(-(((d - p * 0.36) / 0.05) ** 2)) * (1 - p) * (0.55 + 0.45 * Math.cos(a * 9)) * 1.5 * (0.6 + 0.4 * r); })),
];
/* Keyingi bosqich qayerdan bostirib keladi: bosilgan joydan, ustunlab, burchakdan, pastdan, markazdan (0 — birinchi yetadi, 1 — oxirgi) */
const YOL = [
  ({ x, y }, a) => Math.hypot(x - a[0], y - a[1]) / 1.42,
  ({ x, y }, a) => Math.hypot(x - a[0], y - a[1]) / 1.42,
  ({ x, r }) => x * 0.8 + r * 0.2,
  ({ x, y }) => (x + 1 - y) / 2,
  ({ x, y }) => ulush(1 - y + 0.12 * Math.sin(x * 14)),
  ({ x, y }) => Math.hypot(x - 0.5, y - 0.5) / 0.71,
];
const OTISH = 1.05;      // soniya
const BAND = 0.62;       // to‘lqin qalinligi: ekranning katta qismini birdan yopadi

export function fon(cv) {
  const ctx = cv.getContext('2d');
  const sokin = calm();
  const boshi = performance.now();
  let W = 0; let H = 0; let S = 0; let raf = 0; let nuqta = [];
  let bosqich = 0; let eski = 0; let ketdi = -1e9; let joy = [0.5, 0.5];

  const chiz = (hozir) => {
    const t = sokin ? 2 : (hozir - boshi) / 1000 + 1;
    const o = sokin ? 1 : Math.min(1, (hozir - ketdi) / 1000 / OTISH);
    const k = W / H;
    ctx.clearRect(0, 0, W, H);
    const yol = [0, 1, 2, 3, 4].map(() => [new Path2D(), new Path2D()]);     // rang bo‘yicha to‘plab bo‘yash tezroq
    for (const n of nuqta) {
      const p = o < 1 ? ulush((o * (1 + BAND) - YOL[bosqich](n, joy)) / BAND) : 1;
      const yangi = p > 0.5;
      const b = yangi ? bosqich : eski;
      const v = ulush(NAQSH[b](n, t, k)) * n.m;
      const bosim = Math.sin(Math.PI * p);
      const kuch = Math.max(v, bosim);
      if (kuch < 0.05) continue;
      const i = b === 5 && bosim < v ? Math.floor(n.r * 5) : Math.min(4, Math.floor((bosim > v ? 0.2 + 0.5 * n.r : kuch) * 5));
      const q = yol[i][yangi ? 1 : 0];
      const rad = S * (bosim > v ? 0.62 * bosim : 0.44 * Math.sqrt(v));
      q.moveTo(n.px + rad, n.py);
      q.arc(n.px, n.py, rad, 0, TAU);
    }
    yol.forEach((juft, i) => juft.forEach((q, y) => { ctx.fillStyle = RANG[y ? bosqich : eski][i]; ctx.fill(q); }));
    raf = sokin ? 0 : requestAnimationFrame(chiz);
  };

  const olchov = () => {
    W = cv.clientWidth; H = cv.clientHeight;
    if (!W || !H) return;
    const d = Math.min(2, window.devicePixelRatio || 1);
    cv.width = W * d; cv.height = H * d;
    ctx.setTransform(d, 0, 0, d, 0, 0);
    S = Math.max(15, Math.min(25, W / 26));
    const boshX = Math.min(W, 600) / 2; const boshY = H * 0.36;       // matn turadigan joy
    nuqta = [];
    const ust = Math.ceil(W / S); const qat = Math.ceil(H / S);
    for (let i = 0; i < ust * qat; i += 1) {
      const px = ((i % ust) + 0.5) * (W / ust); const py = (Math.floor(i / ust) + 0.5) * (H / qat);
      const e = Math.max(Math.abs(px - W / 2) / boshX, Math.abs(py - H / 2) / boshY);
      nuqta.push({ px, py, x: px / W, y: py / H, e, m: ulush((e - 0.98) / 0.3), r: Math.abs(Math.sin(i * 12.9898) * 43758.5453) % 1 });
    }
    if (sokin) chiz(0);
  };
  const ro = new ResizeObserver(olchov);
  ro.observe(cv);
  olchov();
  if (!sokin) raf = requestAnimationFrame(chiz);
  return {
    ot(n, x, y) { eski = bosqich; bosqich = n; joy = [x / W, y / H]; ketdi = performance.now(); if (sokin) chiz(0); },
    tugat() { ro.disconnect(); cancelAnimationFrame(raf); },
  };
}
