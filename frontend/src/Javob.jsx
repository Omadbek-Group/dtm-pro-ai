import React, { useEffect, useState } from 'react';
import { ArrowRight, Flame, Volume2, VolumeX } from 'lucide-react';
import Boyqush from './Boyqush';
import { calm } from './motion';
import { chal, ovozAlmash, ovozBor } from './tovush';

const ZOR = 3;      // ketma-ket shuncha to‘g‘ri javobdan keyin boyo‘g‘li ko‘zoynak taqib raqsga tushadi
const MAQTOV = ['To‘g‘ri!', 'Barakalla!', 'Topdingiz!', 'Ajoyib!', 'Qoyil!'];
const UCHQUN = 12;
const CHIQISH = 190;      // ms, harakat.css dagi .javob o‘tishi bilan teng

/* Mashq va yangi natijadagi javob oynasi: telefonda pastdan chiqadi, ustiga boyo‘g‘li sakrab chiqadi. qator — ketma-ket to‘g‘ri javoblar soni.
   title — javob noto‘g‘ri bo‘lgandagi sarlavha; korildi — yechim so‘ralgan yoki natija past: na quvonch, na xafalik, ovozsiz */
export default function Javob({ ok, korildi, title, qator = 0, next, onNext, more, children }) {
  const [ketdi, setKetdi] = useState(false);
  const [ovoz, setOvoz] = useState(ovozBor);
  const [maqtov] = useState(() => MAQTOV[Math.floor(Math.random() * MAQTOV.length)]);
  useEffect(() => { if (ok || !korildi) chal(ok ? 'ha' : 'yoq', qator); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => {      // oyna tushib bo‘lgach keyingi savol keladi
    if (!ketdi) return undefined;
    const t = setTimeout(onNext, calm() ? 0 : CHIQISH);
    return () => clearTimeout(t);
  }, [ketdi]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <div className={'javob ' + (ok ? 'ok' : korildi ? 'korildi' : 'bad') + (ketdi ? ' ketdi' : '')}>
      <div className="javobqush">
        {ok && <span className="uchqun">{Array.from({ length: UCHQUN }, (_, i) => <i key={i} style={{ '--b': `${(360 / UCHQUN) * i}deg`, '--c': RANG[i % RANG.length], '--u': i % 2 ? 1 : 0.72 }} />)}</span>}
        <Boyqush holat={ok ? (qator >= ZOR ? 'zor' : 'quvon') : korildi ? 'kut' : 'xafa'} size={128} />
      </div>
      <div className="javobich">
        {ok && qator > 1 && <span className="qator"><Flame size={17} /> Ketma-ket {qator} ta</span>}
        <button type="button" className="ovozbtn" aria-label={ovoz ? 'Ovozni o‘chirish' : 'Ovozni yoqish'} onClick={() => { ovozAlmash(); setOvoz(ovozBor()); chal('bos'); }}>{ovoz ? <Volume2 size={20} /> : <VolumeX size={20} />}</button>
        <b>{ok ? maqtov : title}</b>{children}
        <div className="mlinks"><button type="button" className="primary" disabled={ketdi} onClick={() => { setKetdi(true); chal('bos'); }}>{next} <ArrowRight size={17} /></button>{more}</div>
      </div>
    </div>
  );
}

const RANG = ['#2f4be0', '#d9405a', '#269568', '#f0a63a', '#8ea0ff'];
