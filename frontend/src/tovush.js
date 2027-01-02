/* Mashq tovushlari: fayl yo‘q, brauzerning o‘zi chaladi. O‘quvchi o‘chirib qo‘ysa, shu qurilmada o‘chiq qoladi */
const KEY = 'dtm_ovoz';
export const ovozBor = () => localStorage.getItem(KEY) !== 'yoq';
export const ovozAlmash = () => localStorage.setItem(KEY, ovozBor() ? 'yoq' : 'bor');

let ctx;
function nota(hz, kech, uzun, kuch) {
  const t = ctx.currentTime + kech;
  for (const [karra, ulush] of [[1, 1], [2, 0.28], [4, 0.08]]) {      // ustki ohanglar: quruq signal emas, qo‘ng‘iroqcha
    const o = ctx.createOscillator(); const g = ctx.createGain();
    o.frequency.value = hz * karra;
    g.gain.setValueAtTime(0, t); g.gain.linearRampToValueAtTime(kuch * ulush, t + 0.008); g.gain.exponentialRampToValueAtTime(0.0001, t + uzun / karra ** 0.5);
    o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + uzun);
  }
}

const KUY = {
  bos: () => nota(620, 0, 0.07, 0.07),
  ha: (qator) => {      // ketma-ket to‘g‘ri bo‘lgani sari ohang ko‘tariladi
    const x = 2 ** (Math.min(Math.max(qator, 1) - 1, 5) * 2 / 12);
    [[523.25, 0], [659.25, 0.09], [783.99, 0.18]].forEach(([hz, k]) => nota(hz * x, k, 0.4, 0.15));
    if (qator >= 3) nota(1046.5 * x, 0.29, 0.6, 0.15);
  },
  yoq: () => { nota(311.13, 0, 0.28, 0.13); nota(233.08, 0.15, 0.45, 0.13); },
};

/* Birinchi chalish bosish paytida bo‘lishi kerak, aks holda telefon ovozni ochmaydi */
export function chal(nom, qator = 0) {
  if (!ovozBor() || !window.AudioContext) return;
  ctx ??= new AudioContext();
  ctx.resume().then(() => KUY[nom](qator)).catch(() => {});      // brauzer ruxsat bermasa, jim davom etadi
}
