import { useEffect, useRef } from 'react';
import Lenis from 'lenis';
import 'lenis/dist/lenis.css';

export const calm = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const unit = (v) => Math.max(0, Math.min(1, v));

/* [data-scrub] elementi ekranga qanchalik chiqqanini (0–1) `--e` qilib yozadi, harakatning o‘zi CSS’da. */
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
      const all = [...root.current.querySelectorAll('[data-scrub]')].map((el) => [el, 1 - (el.getBoundingClientRect().top - top) / (vh - top)]);
      for (const [el, e] of all) el.style.setProperty('--e', unit(e).toFixed(4));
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

/* Oxirgi bosilgan joy: Yilnoma shu nuqtadan ochiladi (yilnoma.css: --wx, --wy) */
document.addEventListener('click', (e) => {
  const r = e.target.getBoundingClientRect(); // klaviaturadan bosilsa clientX/Y = 0
  const [x, y] = e.clientX || e.clientY ? [e.clientX, e.clientY] : [r.left + r.width / 2, r.top + r.height / 2];
  document.documentElement.style.setProperty('--wx', `${x}px`);
  document.documentElement.style.setProperty('--wy', `${y}px`);
}, true);

/* Bosilgani qo‘lda ham sezilsin: Telegram ilovasida uning o‘z titrashi, boshqa telefonda brauzerniki (iPhone brauzerida yo‘q) */
export function tebran(ok) {
  if (window.TelegramWebviewProxy) window.TelegramWebviewProxy.postEvent('web_app_trigger_haptic_feedback', JSON.stringify({ type: 'notification', notification_type: ok ? 'success' : 'error' }));
  else navigator.vibrate?.(ok ? 15 : [25, 60, 25]);
}

/* Telefonda oyna pastga tushib yopiladi. from — barmoq bilan tortilgan masofa */
export function slideDown(sheet, done, from = 0) {
  if (!sheet?.animate || calm() || !window.matchMedia('(max-width: 600px)').matches) { done(); return; }
  const timing = { duration: 280, easing: 'cubic-bezier(.4,0,.8,.6)', fill: 'forwards' };
  sheet.parentElement.animate({ backgroundColor: 'transparent' }, timing);
  sheet.animate([{ translate: `0 ${from}px` }, { translate: '0 100%' }], timing).onfinish = done;
}
