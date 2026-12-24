import React, { useEffect, useRef, useState } from 'react';
import { Play, RotateCcw, Pause, Volume2, VolumeX } from 'lucide-react';
import film from './assets/yangi-yil.mp4';
import last from './assets/yangi-yil.webp';
import { calm } from './motion';

/* Bosh sahifa tepasidagi yangi yil videosi. Brauzer ovozli videoni o‘zi boshlatmaydi, shuning uchun ovoz tugmada. */
export default function Intro() {
  const ref = useRef(null);
  const [state, setState] = useState('paused');
  const [muted, setMuted] = useState(true);
  const play = () => ref.current.play().catch(() => {}); // quvvat tejash rejimida rad etiladi: «Ko‘rish» tugmasi qoladi
  useEffect(() => { ref.current.muted = true; if (!calm()) play(); }, []);
  const sound = () => {
    ref.current.muted = !muted;
    setMuted(!muted);
    if (muted && state !== 'playing') play();
  };
  const [Icon, label] = { playing: [Pause, 'To‘xtatish'], paused: [Play, 'Ko‘rish'], ended: [RotateCcw, 'Qayta ko‘rish'] }[state];
  return (
    <section className="intro" aria-label="Yangi yil videosi">
      <video ref={ref} src={film} poster={calm() ? last : undefined} muted playsInline preload={calm() ? 'none' : 'auto'}
        onPlay={() => setState('playing')} onPause={() => setState('paused')} onEnded={() => setState('ended')}
        aria-label="Ramziy hamkor: Omadbek Group. Hamkor: Saminov school o‘quv markazi. G‘oya muallifi: Abduvohid Maxmudjonov. Dasturchilar: Valiyev Omadbek, Musayibxonov Oyatilloxon, Mirzamitov Ahadjon." />
      <div>
        <button onClick={() => (state === 'playing' ? ref.current.pause() : play())}><Icon size={18} />{label}</button>
        <button onClick={sound}>{muted ? <VolumeX size={18} /> : <Volume2 size={18} />}{muted ? 'Ovozni yoqish' : 'Ovozni o‘chirish'}</button>
      </div>
    </section>
  );
}
