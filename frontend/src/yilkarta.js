/* «Yilnoma» rasmi: 1080×1920, Telegram va Instagram story o‘lchamida. */
import { newLetters, toNew } from './alifbo';

const W = 1080; const H = 1920;
const oz = (t) => (newLetters ? toNew(t) : t);
const son = (n) => n.toLocaleString('ru-RU');
const yukla = (src) => new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = src; });

function sigdir(c, matn, eni, shrift, px) {
  let s = px;
  do { c.font = `${shrift.replace('PX', `${s}px`)}`; s -= 2; } while (c.measureText(matn).width > eni && s > 20);
}

/* Chetlardagi doirachalar: tepada va pastda quyuq, o‘rtaga qarab yo‘qoladi */
function doirachalar(c, ranglar) {
  const S = 45;
  for (let y = S / 2; y < H; y += S) for (let x = S / 2; x < W; x += S) {
    const d = Math.min(Math.hypot((x - W / 2) / 1.35, y + 130), Math.hypot((x - W / 2) / 1.35, H + 130 - y));
    const v = (0.5 + 0.5 * Math.cos(d / 42)) * Math.max(0, 1 - d / 560);
    if (v < 0.04) continue;
    c.fillStyle = ranglar[Math.min(4, Math.floor(v * 7))];
    c.beginPath(); c.arc(x, y, S * 0.45 * Math.sqrt(v), 0, 7); c.fill();
  }
}

export async function rasm(d, ism, x) {
  const [boyqush] = await Promise.all([yukla(x.rasm), document.fonts.load('700 100px Unbounded'), document.fonts.load('600 40px Onest')]);
  const cv = document.createElement('canvas');
  cv.width = W; cv.height = H;
  const c = cv.getContext('2d');
  c.fillStyle = '#0d1226'; c.fillRect(0, 0, W, H);
  doirachalar(c, ['#1c2a6b', '#2f4be0', '#5b7bff', x.rang, '#ffffff']);
  c.textAlign = 'center';
  const yoz = (matn, y, px, rang, shrift = '700 PX Unbounded') => { sigdir(c, oz(matn), 900, shrift, px); c.fillStyle = rang; c.fillText(oz(matn), W / 2, y); };

  c.save(); c.beginPath(); c.arc(W / 2, 590, 250, 0, 7); c.clip(); c.drawImage(boyqush, W / 2 - 250, 340, 500, 500); c.restore();
  c.lineWidth = 14; c.strokeStyle = x.rang; c.beginPath(); c.arc(W / 2, 590, 268, 0, 7); c.stroke();
  yoz(`${ism}, ${d.yil}`, 945, 46, '#ffffff', '600 PX Onest');
  yoz(x.nom, 1058, 84, x.rang);

  const qatorlar = [[son(d.savollar), 'savol'], [d.testlar, 'test'], [d.kunlar, 'kun'], [`${d.osish ? d.osish.eng : d.aniqlik}%`, d.osish ? 'eng yaxshi natija' : 'to‘g‘ri javob']];
  qatorlar.forEach(([a, b], i) => {
    const cx = i % 2 ? 770 : 310; const y = 1210 + Math.floor(i / 2) * 175;
    c.fillStyle = '#ffffff'; c.font = '700 76px Unbounded'; c.fillText(a, cx, y);
    c.fillStyle = '#b9c3ea'; c.font = '600 36px Onest'; c.fillText(oz(b), cx, y + 54);
  });
  yoz(`Fanim: ${d.fanlar[0]?.nom || ''}`, 1555, 40, '#ffffff', '600 PX Onest');
  c.fillStyle = '#0d1226'; c.fillRect(W / 2 - 300, 1690, 600, 104);
  yoz('DTM PRO AI  @dtm_pro_ai_bot', 1754, 34, '#ffffff', '700 PX Onest');
  return new Promise((ok, no) => { cv.toBlob((b) => (b ? ok(b) : no(new Error('Rasm tayyorlanmadi'))), 'image/png'); });
}
