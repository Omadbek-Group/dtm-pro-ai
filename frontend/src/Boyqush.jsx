import React, { useEffect, useId, useRef } from 'react';

const BURILISH = 5;      // qorachiq ko‘pi bilan shuncha suriladi

/* Jonli boyo‘g‘li. holat: kut — qarab turadi (ko‘zi barmoqqa ergashadi), quvon — sakraydi, zor — ko‘zoynakda raqs, xafa — xo‘mrayadi.
   Har holatning turishi va harakati boyqush.css da, rang va shakli shu yerda */
export default function Boyqush({ holat = 'kut', size = 110 }) {
  const ref = useRef(null);
  const id = useId();
  useEffect(() => {
    if (holat !== 'kut') return undefined;
    const qara = (e) => {
      const r = ref.current.getBoundingClientRect();
      const dx = e.clientX - (r.left + r.width / 2); const dy = e.clientY - (r.top + r.height * 0.4);
      const uzoq = Math.max(Math.hypot(dx, dy), 60);
      ref.current.style.setProperty('--qx', `${(dx / uzoq) * BURILISH}px`);
      ref.current.style.setProperty('--qy', `${(dy / uzoq) * BURILISH}px`);
    };
    window.addEventListener('pointermove', qara);
    window.addEventListener('pointerdown', qara);
    return () => { window.removeEventListener('pointermove', qara); window.removeEventListener('pointerdown', qara); };
  }, [holat]);
  return (
    <svg ref={ref} className={'bq ' + holat} width={size} height={size * 1.08} viewBox="0 0 120 130" aria-hidden="true">
      <defs><clipPath id={id}><circle cx="44" cy="50" r="18" /><circle cx="76" cy="50" r="18" /></clipPath></defs>
      <ellipse className="bq-soya" cx="60" cy="125" rx="32" ry="4" fill="#131d4b" opacity=".16" />
      <g className="bq-tana">
        <path d="M37 119q0-6 9-6t9 6q-4 6-9 6t-9-6zM65 119q0-6 9-6t9 6q-4 6-9 6t-9-6z" fill="#f0a63a" />
        <path d="M27 13Q38 27 50 27H70Q82 27 93 13Q98 33 95 52C104 66 105 83 98 96Q88 119 60 119T22 96C15 83 16 66 25 52Q22 33 27 13Z" fill="#2f4be0" />
        <path d="M98 96Q88 119 60 119T22 96Q34 109 60 109T98 96Z" fill="#2339c2" />
        <ellipse cx="60" cy="93" rx="26" ry="22" fill="#dfe5ff" />
        <path d="M48 88q4 5 8 0M64 88q4 5 8 0M56 98q4 5 8 0" fill="none" stroke="#a9b8f5" strokeWidth="2.6" strokeLinecap="round" />
        <g className="bq-yonoq" fill="#ff8fa3"><ellipse cx="27" cy="69" rx="6.5" ry="4.5" /><ellipse cx="93" cy="69" rx="6.5" ry="4.5" /></g>
        <circle cx="44" cy="50" r="18" fill="#fff" /><circle cx="76" cy="50" r="18" fill="#fff" />
        <g className="bq-qaroq">
          <circle cx="47" cy="51" r="8.5" fill="#131d4b" /><circle cx="73" cy="51" r="8.5" fill="#131d4b" />
          <circle cx="50" cy="47.500" r="2.800" fill="#fff" /><circle cx="76" cy="47.500" r="2.800" fill="#fff" />
        </g>
        <g clipPath={`url(#${id})`}><g className="bq-qovoq" fill="#2339c2"><path className="bq-chap" d="M20 -8H64V32H20Z" /><path className="bq-ong" d="M56 -8H100V32H56Z" /></g></g>
        <path className="bq-kulgi" d="M34 54q10-14 20 0M66 54q10-14 20 0" fill="none" stroke="#131d4b" strokeWidth="5" strokeLinecap="round" />
        <g className="bq-ogiz"><path d="M52 64Q60 86 68 64Z" fill="#8f1f37" /><path d="M56 72q4 6 8 0-4-3-8 0z" fill="#ff8fa3" /></g>
        <path d="M60 54L69 63Q60 71 51 63Z" fill="#f0a63a" />
        <path className="bq-yosh" d="M33 66q5 7 0 10-6-2-1-9z" fill="#7cc4ff" />
        <g className="bq-chapqanot"><path d="M27 60C12 68 9 92 19 106C30 99 35 80 33 65Z" fill="#2339c2" /></g>
        <g className="bq-ongqanot">
          <path d="M99 110L113 83l7 4-14 26-6 4z" fill="#d9405a" /><path d="M113 83l2.500-5q5-1 6 4l-1.500 5z" fill="#ffd1da" />
          <path d="M93 60C108 68 111 92 101 106C90 99 85 80 87 65Z" fill="#2339c2" />
        </g>
        <g className="bq-koz"><path d="M22 40H98V46H95Q94 66 78 66T62 48H58Q58 66 42 66T25 46H22Z" fill="#131d4b" /><path d="M33 47l8 0-6 11zM69 47l8 0-6 11z" fill="#fff" opacity=".35" /></g>
      </g>
    </svg>
  );
}
