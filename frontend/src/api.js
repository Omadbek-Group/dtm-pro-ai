const DEFAULT_API = import.meta.env.DEV ? 'http://127.0.0.1:8000/api' : '/api';
export const API = import.meta.env.VITE_API_URL || DEFAULT_API;

// Havoladagi belgilar: ?duel=… do‘st bellashuvi, ?src=yt odam qayerdan kelgani (faqat yangi akkauntga yoziladi)
const query = new URLSearchParams(window.location.search);
export const duelToken = query.get('duel');
export const source = query.get('src') || (duelToken ? 'duel' : '');

// Play Market ilovasi ichida ochilganmi. Ilovada pul to‘lash ko‘rsatilmaydi (Google Play to‘lov qoidasi).
// sessionStorage: localStorage Chrome bilan umumiy, belgi oddiy saytga o‘tib ketmasin
if (query.get('ilova') === 'play' || document.referrer.startsWith('android-app://')) sessionStorage.setItem('dtm_ilova', '1');
export const inApp = sessionStorage.getItem('dtm_ilova') === '1';

const TOKEN_KEY = 'dtm_token';
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

/* Yomon internetda ulanish ba’zan birinchi urinishda uziladi. Takrorlansa zarari yo‘q so‘rovlar yana ikki marta yuboriladi */
const RETRY_MS = [400, 1200];
const SAFE = new Set(['/auth/telegram']);      // POST, lekin ikki marta borsa ham bitta akkauntni ochadi
async function send(path, opts) {
  const again = ['GET', 'PUT'].includes(opts.method || 'GET') || SAFE.has(path);
  for (const ms of again ? RETRY_MS : []) {
    try { return await fetch(API + path, opts); } catch { await new Promise((r) => setTimeout(r, ms)); }
  }
  return fetch(API + path, opts);
}

export async function call(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  const tok = getToken();
  if (tok) headers.Authorization = 'Bearer ' + tok;
  let res;
  try {
    res = await send(path, { ...opts, headers });
  } catch {
    throw new Error('Server bilan aloqa yo‘q. Internetni tekshirib, sahifani yangilang.');
  }
  let data = {};
  try {
    data = await res.json();
  } catch {
    /* JSON bo‘lmagan javob */
  }
  if (!res.ok) {
    const d = data.detail;
    const msg = typeof d === 'string' ? d : Array.isArray(d) ? d.map((x) => x.msg).join('; ') : 'Xatolik yuz berdi';
    const err = new Error(msg);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const post = (path, body) => call(path, { method: 'POST', body: JSON.stringify(body ?? {}) });
export const put = (path, body) => call(path, { method: 'PUT', body: JSON.stringify(body ?? {}) });
export const del = (path) => call(path, { method: 'DELETE' });

export async function download(path, filename) {
  const res = await fetch(API + path, { headers: { Authorization: 'Bearer ' + getToken() } });
  if (!res.ok) throw new Error('Yuklab bo‘lmadi');
  const blob = await res.blob();
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
