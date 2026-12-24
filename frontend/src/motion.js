import { useEffect, useRef } from 'react';
import { flushSync } from 'react-dom';
import Lenis from 'lenis';
import 'lenis/dist/lenis.css';

export const calm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const unit = (v) => Math.max(0, Math.min(1, v));

/* [data-scrub] elementlariga scroll holatini (0–1) `--p` qilib yozadi, harakatning o‘zi CSS’da.
   pin — qotib turgan sahna; panel — keyingi varaq qanchalik yopgani (`--e` — o‘zi qanchalik chiqqani); view — ekrandan o‘tishi. */
export function useScrollScenes(root, paused) {
  const lenis = useRef(null);
  useEffect(() => {
    if (calm()) return undefined;
    lenis.current = new Lenis({ autoRaf: true });
    let raf = 0;
    const run = () => {
      raf = 0;
      const vh = window.innerHeight;
      const top = root.current.querySelector('.xnav').offsetHeight;
      const all = [...root.current.querySelectorAll('[data-scrub]')].map((el) => {
        const r = el.getBoundingClientRect();
        if (el.dataset.scrub === 'pin') return [el, (top - r.top) / (r.height - vh + top)];
        if (el.dataset.scrub === 'panel') {
          const next = el.nextElementSibling;
          return [el, next ? 1 - (next.getBoundingClientRect().top - top) / el.offsetHeight : 0, 1 - (r.top - top) / (vh - top)];
        }
        return [el, (vh * 0.85 - r.top) / (r.height + vh * 0.3)];
      });
      for (const [el, p, e] of all) {
        el.style.setProperty('--p', unit(p).toFixed(4));
        if (e !== undefined) el.style.setProperty('--e', unit(e).toFixed(4));
      }
    };
    const ask = () => { raf ||= requestAnimationFrame(run); };
    const ro = new ResizeObserver(ask);
    ro.observe(root.current);
    window.addEventListener('scroll', ask, { passive: true });
    return () => { lenis.current.destroy(); lenis.current = null; ro.disconnect(); window.removeEventListener('scroll', ask); cancelAnimationFrame(raf); };
  }, [root]);
  useEffect(() => { lenis.current?.[paused ? 'stop' : 'start'](); }, [paused]);
  return (id) => {
    const el = document.getElementById(id);
    lenis.current?.resize(); // ma’lumot yuklangach sahifa uzayadi, eski balandlikda to‘xtab qolmasin
    if (lenis.current) lenis.current.scrollTo(el); // scroll-margin-top’ni o‘zi hisobga oladi
    else el?.scrollIntoView();
  };
}

/* Oxirgi bosilgan joy: sahifa va oynalar shu nuqtadan ochiladi (CSS: --wx, --wy) */
let at = [0, 0];
document.addEventListener('click', (e) => {
  const r = e.target.getBoundingClientRect(); // klaviaturadan bosilsa clientX/Y = 0
  at = e.clientX || e.clientY ? [e.clientX, e.clientY] : [r.left + r.width / 2, r.top + r.height / 2];
  document.documentElement.style.setProperty('--wx', `${at[0]}px`);
  document.documentElement.style.setProperty('--wy', `${at[1]}px`);
}, true);

/* Yangi sahifa bosilgan joydan doirachalar to‘lqini bo‘lib ochiladi (niqob: app.css, --wr) */
export function wipe(change) {
  if (!document.startViewTransition || calm()) { change(); return; }
  const far = Math.hypot(Math.max(at[0], window.innerWidth - at[0]), Math.max(at[1], window.innerHeight - at[1])) + 260;
  const t = document.startViewTransition(() => flushSync(change));
  t.ready.then(() => {
    const wave = document.documentElement.animate(
      { '--wr': ['0px', `${far}px`] },
      { duration: 750, easing: 'cubic-bezier(.5,0,.3,1)', fill: 'forwards', pseudoElement: '::view-transition-new(root)' },
    );
    t.finished.finally(() => wave.cancel()); // qolib ketsa, keyingi o‘tishga aralashadi
  }).catch(() => {}); // tez-tez bosilganda brauzer oldingi o‘tishni bekor qiladi
}
