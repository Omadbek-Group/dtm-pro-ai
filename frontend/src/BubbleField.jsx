import React, { useEffect, useRef } from 'react';
import { useNight } from './tema';

const FONT = '700 100px Unbounded, Onest, sans-serif';

/* Javoblar varaqasi maydoni: A–D doirachalar bo‘yalib, `text`ni hosil qiladi. Kursor yaqinidagi doirachalar ham bo‘yaladi.
   `cover` — maydon pastini yopgan blok: maydon .xtrack ichida qotib turadi va scroll bilan hammasi bo‘yalib ketadi. */
export default function BubbleField({ text, line = '#d9405a', fill: color, cover }) {
  const night = useNight();
  const fill = color || (night ? '#8ea0ff' : '#2f4be0');
  const ref = useRef(null);
  const api = useRef(null);
  const latest = useRef(text);
  latest.current = text;

  useEffect(() => {
    const cv = ref.current;
    const ctx = cv.getContext('2d');
    const base = document.createElement('canvas'); // bo‘yalmagan varaq bir marta chiziladi
    const calm = window.matchMedia('(prefers-reduced-motion: reduce)');
    let W = 0; let H = 0; let S = 0; let cols = 0; let rows = 0; let ox = 0; let oy = 0;
    let ink = new Float32Array(0); let goal = new Uint8Array(0); let wait = new Float32Array(0); let pen = new Float32Array(0);
    let free = 0; let flood = 0; let seen = false;
    const track = cover && cv.closest('.xtrack');
    const area = cover ? cv.parentElement : cv;
    let raf = 0; let last = 0; let alive = true; let ready = false; // shrift yuklanguncha faqat bo‘sh varaq

    const paint = () => {
      ctx.clearRect(0, 0, W, H);
      ctx.drawImage(base, 0, 0, W, H);
      ctx.fillStyle = fill;
      ctx.beginPath();
      for (let i = 0; i < ink.length; i += 1) {
        const wave = flood && Math.min(1, flood * 2 - ((i % cols) / cols + 1 - Math.floor(i / cols) / rows) / 2);
        const v = Math.max(ink[i], Math.min(1, pen[i]), wave * 1.7); // 1.7: doiracha katakni burchagigacha yopadi
        if (v > 0.02) {
          const x = ox + ((i % cols) + 0.5) * S;
          const y = oy + (Math.floor(i / cols) + 0.5) * S;
          ctx.moveTo(x, y);
          ctx.arc(x, y, S * 0.43 * v, 0, 7);
        }
      }
      ctx.fill();
    };

    const tick = (now) => {
      const dt = Math.min(0.05, (now - last) / 1000 || 0.016);
      last = now;
      let busy = false;
      for (let i = 0; i < ink.length; i += 1) {
        if (wait[i] > 0) { wait[i] -= dt; busy = true; }
        else if (ink[i] !== goal[i]) {
          ink[i] = goal[i] ? Math.min(1, ink[i] + dt * 5) : Math.max(0, ink[i] - dt * 5);
          busy = true;
        }
        if (pen[i] > 0) { pen[i] = Math.max(0, pen[i] - dt * 1.3); busy = true; }
      }
      paint();
      raf = busy ? requestAnimationFrame(tick) : 0;
    };
    const run = () => { if (!raf) { last = performance.now(); raf = requestAnimationFrame(tick); } };

    const write = (t) => {
      if (!ready || !seen) { paint(); return; }
      const m = document.createElement('canvas');
      m.width = cols; m.height = rows;
      const c = m.getContext('2d', { willReadFrequently: true });
      c.font = FONT;
      const box = c.measureText(t);
      const w = box.actualBoundingBoxLeft + box.actualBoundingBoxRight;
      const h = box.actualBoundingBoxAscent + box.actualBoundingBoxDescent;
      const k = Math.min((cols * 0.86) / w, (free * 0.78) / h);
      c.translate(cols / 2, free / 2);
      c.scale(k, k);
      c.fillText(t, (box.actualBoundingBoxLeft - box.actualBoundingBoxRight) / 2, (box.actualBoundingBoxAscent - box.actualBoundingBoxDescent) / 2);
      const px = c.getImageData(0, 0, cols, rows).data;
      for (let i = 0; i < goal.length; i += 1) {
        const g = px[i * 4 + 3] > 120 ? 1 : 0;
        if (g !== goal[i]) wait[i] = ((i % cols) / cols) * 0.7 + Math.random() * 0.25; // ruchka chapdan o‘ngga yuradi
        goal[i] = g;
      }
      if (calm.matches) { ink.set(goal); wait.fill(0); paint(); } else run();
    };

    const layout = () => {
      W = cv.clientWidth; H = cv.clientHeight;
      if (!W || !H) return;
      const d = Math.min(2, window.devicePixelRatio || 1);
      S = Math.max(8, Math.min(26, W / 58));
      cols = Math.ceil(W / S); rows = Math.ceil(H / S);
      free = cover ? Math.floor((H - cover.current.offsetHeight) / S) : rows;
      track?.style.setProperty('--h', `${H}px`);
      ox = (W - cols * S) / 2; oy = (H - rows * S) / 2;
      const n = cols * rows;
      ink = new Float32Array(n); goal = new Uint8Array(n); wait = new Float32Array(n); pen = new Float32Array(n);
      for (const c of [cv, base]) { c.width = W * d; c.height = H * d; }
      const b = base.getContext('2d');
      b.scale(d, d);
      b.strokeStyle = line; b.fillStyle = line; b.lineWidth = 1; b.globalAlpha = 0.5;
      b.font = `600 ${S * 0.42}px Onest, sans-serif`; b.textAlign = 'center'; b.textBaseline = 'middle';
      for (let i = 0; i < free * cols; i += 1) {
        const x = ox + ((i % cols) + 0.5) * S; const y = oy + (Math.floor(i / cols) + 0.5) * S;
        b.beginPath(); b.arc(x, y, S * 0.38, 0, 7); b.stroke();
        if (S >= 16) b.fillText('ABCD'[i % cols % 4], x, y + S * 0.03);
      }
      ctx.setTransform(d, 0, 0, d, 0, 0);
      write(latest.current);
    };

    const move = (e) => {
      if (calm.matches || !S) return;
      const r = cv.getBoundingClientRect();
      const cx = (e.clientX - r.left - ox) / S - 0.5; const cy = (e.clientY - r.top - oy) / S - 0.5;
      for (let y = Math.max(0, Math.floor(cy - 2)); y <= Math.min(free - 1, cy + 2); y += 1) {
        for (let x = Math.max(0, Math.floor(cx - 2)); x <= Math.min(cols - 1, cx + 2); x += 1) {
          const near = 1.5 - Math.hypot(x - cx, y - cy) * 0.55;
          if (near > 0) pen[y * cols + x] = Math.max(pen[y * cols + x], near);
        }
      }
      run();
    };

    const scroll = () => {
      const t = track.getBoundingClientRect();
      const stick = parseFloat(getComputedStyle(area).top) || 0;
      const f = Math.max(0, Math.min(1, ((stick - t.top) / (t.height - H) - 0.08) / 0.77));
      if (f === flood) return;
      flood = f;
      cover.current.inert = f > 0.5; // bo‘yalib yopilgan tugmalar bosilmasin
      if (!raf) paint();
    };

    api.current = { write: (t) => cols && write(t) };
    const ro = new ResizeObserver(layout);
    ro.observe(cv);
    if (cover) ro.observe(cover.current);
    if (track && !calm.matches) window.addEventListener('scroll', scroll, { passive: true });
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { seen = true; io.disconnect(); if (cols) write(latest.current); } }, { threshold: 0.25 });
    io.observe(cv);
    document.fonts.load(FONT, '189').catch(() => {}).then(() => { ready = true; if (alive) layout(); });
    area.addEventListener('pointermove', move);
    return () => { alive = false; ro.disconnect(); cancelAnimationFrame(raf); area.removeEventListener('pointermove', move); window.removeEventListener('scroll', scroll); io.disconnect(); };
  }, [line, fill, cover]);

  useEffect(() => { api.current?.write(text); }, [text]);

  return <canvas ref={ref} className="bfield" aria-hidden="true" />;
}
