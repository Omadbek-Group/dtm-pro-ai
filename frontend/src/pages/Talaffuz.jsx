import React, { useEffect, useRef, useState } from 'react';
import { ArrowRight, Mic, Snail, Square, Volume2 } from 'lucide-react';
import { canListen, compare, listen, parts, speak } from '../ovoz';
import { TALAFFUZ } from '../talaffuz';

const ERRORS = {
  'not-allowed': 'Mikrofonga ruxsat berilmagan. Brauzer sozlamasidan ruxsat bering.', 'audio-capture': 'Mikrofon topilmadi.',
  'no-speech': 'Ovozingiz eshitilmadi. Yaqinroqdan, balandroq ayting.', network: 'Internet uzildi. Qayta urinib ko‘ring.',
  'language-not-supported': 'Bu brauzer shu tilni eshitib tekshira olmaydi. Chrome’da ochib ko‘ring.',
  'service-not-allowed': 'Bu brauzerda ovozni tekshirish o‘chirilgan. Chrome yoki Safari’da ochib ko‘ring.',
};

/* Talaffuz mashqi: tinglash, takrorlash, tushunarsiz chiqqan so‘zni ko‘rish. Hammasi brauzerda, AI limitidan yemaydi.
   shortcut: tanish xizmati so‘z tushunarli chiqqanini aytadi, urg‘u va ohangni baholamaydi; Gapir talaffuz bahosi bersa, shunga o‘tiladi */
export function Talaffuz({ code, onTalk }) {
  const [lang, setLang] = useState(code);
  const [at, setAt] = useState([0, 0]);      // tovush, gap
  const [res, setRes] = useState(null);
  const [rec, setRec] = useState(null);
  const [err, setErr] = useState('');
  const recRef = useRef(null);
  const { sounds } = TALAFFUZ[lang];
  const sound = sounds[at[0]];
  const [text, uz, read] = sound.items[at[1]];
  const last = at[1] === sound.items.length - 1;

  const quiet = () => { recRef.current?.cancel(); recRef.current = null; window.speechSynthesis?.cancel(); setRec(null); };
  useEffect(() => { window.speechSynthesis?.getVoices(); return () => { recRef.current?.cancel(); window.speechSynthesis?.cancel(); }; }, []);
  const go = (l, s, i) => { quiet(); setLang(l); setAt([s, i]); setRes(null); setErr(''); };
  const hear = async (rate) => {
    quiet(); setErr('');
    if (!(await speak(text, lang, rate))) setErr(`Bu qurilmada ${TALAFFUZ[lang].name.toLowerCase()} ovozi yo‘q. Saytni Chrome’da oching yoki telefon sozlamasidan shu til ovozini yuklab oling.`);
  };
  const say = async () => {
    quiet(); setErr(''); setRes(null);
    let r;
    try {
      r = listen(lang);
      recRef.current = r;
      setRec(r);
      const guesses = await r.heard;
      if (recRef.current === r) setRes(compare(text, guesses, lang));
    } catch (e) {
      if (recRef.current === r) setErr(ERRORS[e.message] || 'Ovozni tekshirib bo‘lmadi. Qayta urinib ko‘ring.');
    }
    if (recRef.current === r) { recRef.current = null; setRec(null); }
  };

  const clear = res?.marks.every(Boolean);
  const words = parts(text, lang);
  const gap = lang === 'zh' || lang === 'ko' ? '' : ' ';
  return (
    <div className="mashq">
      <div className="filters">
        <select value={lang} onChange={(e) => go(e.target.value, 0, 0)} aria-label="Til">
          {Object.entries(TALAFFUZ).map(([id, l]) => <option key={id} value={id}>{l.name}</option>)}
        </select>
      </div>
      <div className="seg wrap" role="group" aria-label="Tovush">
        {sounds.map((s, k) => <button key={s.name} className={k === at[0] ? 'on' : ''} aria-pressed={k === at[0]} onClick={() => go(lang, k, 0)}>{s.name}</button>)}
      </div>
      <article className="sheet talaffuz">
        <p className="muted">{sound.tip}</p>
        <small>{at[1] + 1} / {sound.items.length}</small>
        <h3 translate="no" lang={lang}>{words.map((w, k) => <React.Fragment key={k}><span className={!res ? '' : res.marks[k] ? 'ok' : 'bad'}>{w}</span>{gap}</React.Fragment>)}</h3>
        {read && <p translate="no">{read}</p>}
        <p className="muted">{uz}</p>
        <div className="mlinks">
          <button className="ghost" onClick={() => hear(0.92)}><Volume2 size={17} /> Tinglash</button>
          <button className="ghost" onClick={() => hear(0.6)}><Snail size={17} /> Sekin</button>
          {canListen() && (rec
            ? <button className="primary" onClick={() => rec.stop()}><Square size={16} /> Gapirib bo‘ldim</button>
            : <button className={res && clear ? 'ghost' : 'primary'} onClick={say}><Mic size={17} /> {res ? 'Yana aytish' : 'Endi men aytaman'}</button>)}
          {res && clear && !last && <button className="primary" onClick={() => go(lang, at[0], at[1] + 1)}>Keyingisi <ArrowRight size={17} /></button>}
        </div>
        <div role="status">
          {rec && <p className="msay">Eshityapman, gapiring…</p>}
          {res && clear && <p className="msay ok"><b>Zo‘r!</b> Hamma so‘z tushunarli chiqdi.{last && ' Bu tovush tugadi, tepadan keyingisini tanlang.'}</p>}
          {res && !clear && <p className="msay bad"><b>Qizil so‘zlar tushunarsiz chiqdi.</b> Eshitilgani: <span translate="no">«{res.heard}»</span>. Sekin tinglab, qayta ayting.</p>}
          {err && <p className="error">{err}</p>}
          {!canListen() && <p className="muted">Bu oynada ovozingizni tekshirib bo‘lmaydi (masalan, Telegram ichida). Tinglab takrorlang yoki saytni Chrome yoki Safari’da oching.</p>}
        </div>
        <div className="mlinks">
          {!(res && clear) && !last && <button className="link" onClick={() => go(lang, at[0], at[1] + 1)}>O‘tkazib yuborish</button>}
          {lang === code && <button className="link" onClick={onTalk}><Mic size={16} /> Jonli ustoz bilan mashq qilish</button>}
        </div>
      </article>
      <p className="muted small">Tekshiruv so‘z tushunarli chiqqanini ko‘rsatadi, urg‘u va ohangni baholamaydi. Ovozingizni brauzer xizmati (Google yoki Apple) matnga aylantiradi, bizning saytda saqlanmaydi.</p>
    </div>
  );
}
