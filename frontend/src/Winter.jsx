import React, { useState } from 'react';
import { X } from 'lucide-react';

/* Yangi yil bezagi: javob doirachalaridan yasalgan chiroqlar va qor. 15-dekabrdan 14-yanvargacha, imtihonda ko‘rinmaydi. */
const now = new Date();
const year = now.getFullYear() + (now.getMonth() === 11 ? 1 : 0);
export const season = (now.getMonth() === 11 && now.getDate() >= 15) || (now.getMonth() === 0 && now.getDate() <= 14);
const left = Math.ceil((new Date(year, 0, 1) - now) / 864e5);
const KEY = 'dtm_bezak_' + year;

export default function Winter({ snow, teacher }) {
  const [on, setOn] = useState(season && !localStorage.getItem(KEY));
  if (!on) return null;
  return (
    <div className="winter">
      <div className="lights" aria-hidden="true">
        {Array.from({ length: 28 }, (_, i) => <i key={i} data-l={'ABCD'[(i * 3) % 4]} style={{ '--i': i }} />)}
      </div>
      <p>
        <b>{left > 0 ? `${year}-yilga ${left} kun qoldi` : `${year}-yilingiz muborak!`}</b>
        <span>{teacher ? 'O‘quvchilaringizga yangi yilda yuqori ballar tilaymiz.' : 'Yangi yilda o‘zingiz tanlagan universitetga kiring.'}</span>
        <button onClick={() => { localStorage.setItem(KEY, '1'); setOn(false); }} aria-label="Yangi yil bezagini yashirish"><X size={17} /></button>
      </p>
      {snow && (
        <div className="snow" aria-hidden="true">
          {Array.from({ length: 16 }, (_, i) => <i key={i} style={{ '--x': `${(i * 41 + 3) % 100}%`, '--s': `${7 + (i * 5) % 12}px`, '--t': `${11 + (i * 7) % 9}s`, '--d': `${-((i * 13) % 20)}s` }} />)}
        </div>
      )}
    </div>
  );
}
