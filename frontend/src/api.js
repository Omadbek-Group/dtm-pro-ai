const DEFAULT_API = import.meta.env.DEV ? 'http://127.0.0.1:8000/api' : '/api';
export const API = import.meta.env.VITE_API_URL || DEFAULT_API;

// Havoladagi belgilar: ?duel=… do‘st bellashuvi, ?src=yt odam qayerdan kelgani (faqat yangi akkauntga yoziladi)
const query = new URLSearchParams(window.location.search);
export const duelToken = query.get('duel');
export const source = query.get('src') || (duelToken ? 'duel' : '');

const TOKEN_KEY = 'dtm_token';
export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (t) => (t ? localStorage.setItem(TOKEN_KEY, t) : localStorage.removeItem(TOKEN_KEY));

export async function call(path, opts = {}) {
  const headers = { 'Content-Type': 'application/json', ...(opts.headers || {}) };
  const tok = getToken();
  if (tok) headers.Authorization = 'Bearer ' + tok;
  let res;
  try {
    res = await fetch(API + path, { ...opts, headers });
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
