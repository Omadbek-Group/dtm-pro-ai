import { useSyncExternalStore } from 'react';

/* Tungi rejim: `html.tungi` sinfi ranglarni almashtiradi (tungi.js). Tanlov shu qurilmada saqlanadi. */
const KEY = 'dtm_tungi';
const root = document.documentElement;
let night = localStorage.getItem(KEY) === '1';
const listeners = new Set();
const paint = (on) => root.classList.toggle('tungi', on);
paint(night);

// qog‘ozga doim kunduzgi ranglar chiqadi
window.addEventListener('beforeprint', () => paint(false));
window.addEventListener('afterprint', () => paint(night));

export const switchNight = () => {
  night = !night;
  localStorage.setItem(KEY, night ? '1' : '0');
  paint(night);
  listeners.forEach((f) => f());
};
export const useNight = () => useSyncExternalStore((f) => { listeners.add(f); return () => listeners.delete(f); }, () => night);
