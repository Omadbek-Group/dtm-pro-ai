import React, { useLayoutEffect, useRef, useState } from 'react';
import { SkipForward, Play, Volume2, VolumeX } from 'lucide-react';
import film from './assets/yangi-yil.mp4';
import first from './assets/yangi-yil-boshi.webp';
import { calm } from './motion';

/* Yangi yil videosi (15-dekabr – 14-yanvar): bitta qurilmada bir marta o‘ynaydi, keyingi kirishlarni kutdirmaydi. */
const now = new Date();
const season = (now.getMonth() === 11 && now.getDate() >= 15) || (now.getMonth() === 0 && now.getDate() <= 14);
const KEY = 'dtm_film';
let seen = !!localStorage.getItem(KEY);
export const introDue = () => season && !seen && !calm();

/* Yozuvlar videoda 1–2 soniya turadi: ular chiqqanda sekinlashadi (soniya, tezlik), oxirgi kadr esa biroz ushlab turiladi */
const PACE = [[8.1, 0.45], [7, 0.3], [3.5, 0.4], [0, 1]];
const HOLD = 2500;

export default function Intro({ onDone }) {
  const box = useRef(null);
  const video = useRef(null);
  const [muted, setMuted] = useState(true); // brauzer ovozli videoni o‘zi boshlatmaydi
  const [blocked, setBlocked] = useState(false);
  const [titles, setTitles] = useState(false);
  const [bye, setBye] = useState(false);

  const finish = () => {
    if (seen) return;
    seen = true;
    localStorage.setItem(KEY, '1');
    video.current?.pause();
    setBye(true);
    setTimeout(onDone, 600);
  };
  const play = () => video.current.play().then(() => setBlocked(false), (e) => { if (e.name === 'NotAllowedError') setBlocked(true); });

  useLayoutEffect(() => {
    const v = video.current;
    box.current.showModal();
    box.current.focus();
    v.muted = true;
    play();
    const slow = setTimeout(() => { if (v.currentTime === 0 && !v.paused) finish(); }, 8000); // internet sekin: saytni to‘smaydi
    return () => clearTimeout(slow);
  }, []);

  const sound = () => { video.current.muted = !muted; setMuted(!muted); };
  return (
    <dialog ref={box} className={`film${titles ? ' titles' : ''}${bye ? ' bye' : ''}`} tabIndex={-1} style={{ backgroundImage: `url(${first})` }} aria-label="Yangi yil videosi"
      onCancel={(e) => { e.preventDefault(); finish(); }}>
      <video ref={video} src={film} poster={first} muted playsInline preload="auto" onEnded={() => setTimeout(finish, HOLD)} onError={finish}
        onTimeUpdate={(e) => {
          const v = e.target;
          v.playbackRate = PACE.find(([from]) => v.currentTime >= from)[1];
          if (v.currentTime > 2.6) setTitles(true);
        }}
        aria-label="Ramziy hamkor: Omadbek Group. Hamkor: Saminov school o‘quv markazi. G‘oya muallifi: Abduvohid Maxmudjonov. Dasturchilar: Valiyev Omadbek, Musayibxonov Oyatilloxon, Mirzamitov Ahadjon." />
      <div>
        {blocked
          ? <button onClick={play}><Play size={18} />Ko‘rish</button>
          : <button onClick={sound}>{muted ? <VolumeX size={18} /> : <Volume2 size={18} />}{muted ? 'Ovozni yoqish' : 'Ovozni o‘chirish'}</button>}
        <button onClick={finish}>O‘tkazib yuborish<SkipForward size={18} /></button>
      </div>
    </dialog>
  );
}
