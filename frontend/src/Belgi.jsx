import React from 'react';

/* Yo‘l belgilari: har biri shu yerda chiziladi (100×100), rasm fayli kerak emas. Nomlari backend/bank_prava.py dagi [[belgi:nom]] bilan bir xil */
const RED = '#d6202f', BLUE = '#1560bd', INK = '#111', YEL = '#ffc72c';
const P = { fill: 'none', stroke: INK, strokeWidth: 7, strokeLinecap: 'round', strokeLinejoin: 'round' };
const W = { ...P, stroke: '#fff', strokeWidth: 9 };

const Warn = ({ children }) => <><path d="M50 7 96 89H4Z" fill="#fff" stroke={RED} strokeWidth="8" strokeLinejoin="round" />{children}</>;
const Ban = ({ children, slash }) => <><circle cx="50" cy="50" r="43" fill="#fff" stroke={RED} strokeWidth="9" />{children}{slash && <path d="M20 20 80 80" stroke={RED} strokeWidth="8" />}</>;
const Must = ({ children }) => <><circle cx="50" cy="50" r="46" fill={BLUE} />{children}</>;
const Info = ({ children }) => <><rect x="6" y="6" width="88" height="88" rx="9" fill={BLUE} />{children}</>;
const Text = ({ children, y = 63, size = 36, fill = INK }) => <text x="50" y={y} textAnchor="middle" fontSize={size} fontWeight="700" fontFamily="Arial, sans-serif" fill={fill}>{children}</text>;
/* piyoda: bosh, gavda, qo‘l va oyoqlar */
const Man = ({ x = 50, y = 50, s = 1, c = INK }) => (
  <g transform={`translate(${x} ${y}) scale(${s})`} fill="none" stroke={c} strokeWidth="6" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="2" cy="-23" r="5" fill={c} stroke="none" /><path d="M1 -14 -1 4 -11 22M-1 4 8 12 10 23M1 -12 -10 -4M1 -12 10 -3" />
  </g>
);
const Car = ({ x, c }) => <g transform={`translate(${x} 50)`} fill={c}><path d="M-13 12V0l4-11h18l4 11v12z" /><rect x="-12" y="10" width="6" height="8" /><rect x="6" y="10" width="6" height="8" /><path d="M-7 -1l2-6H5l2 6z" fill="#fff" /></g>;
const Stripes = () => <path d="M14 74 86 26M14 56 76 14M24 86 86 44" stroke={INK} strokeWidth="5" />;

const SIGNS = {
  'yol-bering': <path d="M50 93 4 11H96Z" fill="#fff" stroke={RED} strokeWidth="9" strokeLinejoin="round" />,
  stop: <><path d="M31 4H69L96 31V69L69 96H31L4 69V31Z" fill={RED} stroke="#fff" strokeWidth="3" /><Text size={29} y={60} fill="#fff">STOP</Text></>,
  asosiy: <><path d="M50 4 96 50 50 96 4 50Z" fill="#fff" stroke={INK} strokeWidth="2" /><path d="M50 18 82 50 50 82 18 50Z" fill={YEL} /></>,
  'asosiy-oxiri': <><path d="M50 4 96 50 50 96 4 50Z" fill="#fff" stroke={INK} strokeWidth="2" /><path d="M50 18 82 50 50 82 18 50Z" fill={YEL} /><path d="M72 22 22 72M78 28 28 78" stroke={INK} strokeWidth="4" /></>,
  'kirish-yoq': <><circle cx="50" cy="50" r="46" fill={RED} /><rect x="18" y="41" width="64" height="18" fill="#fff" /></>,
  'harakat-yoq': <Ban />,
  'quvib-yoq': <Ban><Car x={33} c={RED} /><Car x={66} c={INK} /></Ban>,
  'tezlik-50': <Ban><Text>50</Text></Ban>,
  'kam-40': <Must><Text fill="#fff">40</Text></Must>,
  'toxtash-yoq': <><circle cx="50" cy="50" r="43" fill={BLUE} stroke={RED} strokeWidth="9" /><path d="M20 20 80 80M80 20 20 80" stroke={RED} strokeWidth="8" /></>,
  'turish-yoq': <><circle cx="50" cy="50" r="43" fill={BLUE} stroke={RED} strokeWidth="9" /><path d="M20 20 80 80" stroke={RED} strokeWidth="8" /></>,
  'ongga-yoq': <Ban slash><path {...P} d="M38 74V48H66M57 37 68 48 57 59" /></Ban>,
  'chapga-yoq': <Ban slash><path {...P} d="M62 74V48H34M43 37 32 48 43 59" /></Ban>,
  'qayrilish-yoq': <Ban slash><path {...P} d="M64 74V42a14 14 0 0 0-28 0V66M26 57 36 68 46 57" /></Ban>,
  'piyoda-yoq': <Ban slash><Man y={52} /></Ban>,
  'vazn-5': <Ban><Text>5t</Text></Ban>,
  balandlik: <Ban><path d="M42 16H58L50 27ZM42 84H58L50 73Z" fill={INK} /><Text size={25} y={59}>3,5 m</Text></Ban>,
  'cheklov-oxiri': <><circle cx="50" cy="50" r="45" fill="#fff" stroke={INK} strokeWidth="2" /><Stripes /></>,
  togriga: <Must><path {...W} d="M50 78V26M35 41 50 25 65 41" /></Must>,
  ongga: <Must><path {...W} d="M22 50H74M59 35 75 50 59 65" /></Must>,
  aylanma: <Must>{[0, 120, 240].map((d) => <path key={d} {...W} strokeWidth="7" transform={`rotate(${d} 50 50)`} d="M35 27A27 27 0 0 1 72 34M61 36 73 35 73 23" />)}</Must>,
  temiryol: <Warn><path d="M29 74V48M43 74V48M57 74V48M71 74V48M23 55H77M23 67H77" stroke={INK} strokeWidth="5" /></Warn>,
  teng: <Warn><path d="M35 45 65 77M65 45 35 77" stroke={INK} strokeWidth="9" /></Warn>,
  svetofor: <Warn><circle cx="50" cy="39" r="7" fill={RED} /><circle cx="50" cy="56" r="7" fill={YEL} /><circle cx="50" cy="73" r="7" fill="#1f9d55" /></Warn>,
  burilish: <Warn><path {...P} d="M40 77V62C40 50 60 54 60 40M51 48 60 38 69 48" /></Warn>,
  notekis: <Warn><path d="M20 77q10-24 20 0q10-24 20 0q10-24 20 0z" fill={INK} /></Warn>,
  nishab: <Warn><path d="M24 52V78H76Z" fill={INK} /><text x="58" y="55" fontSize="17" fontWeight="700" fontFamily="Arial, sans-serif" textAnchor="middle">12%</text></Warn>,
  bolalar: <Warn><Man x={40} y={62} s={0.68} /><Man x={61} y={64} s={0.6} /></Warn>,
  'ikkinchi-darajali': <Warn><path d="M50 78V38" stroke={INK} strokeWidth="11" /><path d="M50 32 41 45H59Z" fill={INK} /><path d="M31 63H69" stroke={INK} strokeWidth="5" /></Warn>,
  'otish-joyi': <Info><path d="M50 15 88 83H12Z" fill="#fff" /><Man y={57} s={0.8} /><path d="M24 78H76" stroke={INK} strokeWidth="4" strokeDasharray="8 5" /></Info>,
  'bir-tomonlama': <Info><path d="M50 16 76 45H60V84H40V45H24Z" fill="#fff" /></Info>,
  'boshi-berk': <Info><path d="M50 86V34" stroke="#fff" strokeWidth="13" /><path d="M27 30H73" stroke={RED} strokeWidth="13" /></Info>,
  park: <Info><Text size={66} y={74} fill="#fff">P</Text></Info>,
};
export const BELGILAR = Object.keys(SIGNS);

export default function Belgi({ nom }) {
  return SIGNS[nom] ? <svg className="belgi" viewBox="0 0 100 100" role="img" aria-label="Yo‘l belgisi">{SIGNS[nom]}</svg> : null;
}
