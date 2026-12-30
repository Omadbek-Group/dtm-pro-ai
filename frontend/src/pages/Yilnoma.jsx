import React, { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Download, GraduationCap, Play, Share2, X } from 'lucide-react';
import '../yilnoma.css';
import BubbleField from '../BubbleField';
import { call } from '../api';
import { calm } from '../motion';
import { KIND, fmtDate } from '../ui';
import { fon } from '../yilfon';
import { rasm } from '../yilkarta';
import kitob from '../assets/yil/kitob.webp';
import choqqi from '../assets/yil/choqqi.webp';
import savol from '../assets/yil/savol.webp';
import varaq from '../assets/yil/varaq.webp';

/* «Yilnoma»: o‘quvchining yil yakuni, 6 bosqich. 15-dekabrdan 31-yanvargacha bosh sahifa chetida turadi (yilni server tanlaydi: backend/yil.py). */
const bugun = new Date();
const mavsum = (bugun.getMonth() === 11 && bugun.getDate() >= 15) || bugun.getMonth() === 0;
const SONI = 6;
const KETISH = 300;        // eski matn yo‘qolib, to‘lqin yetib keladigan vaqt, ms

const XARAKTER = {
  marafon: [kitob, 'Marafonchi', '#ff9d3c', (n) => `${n} kun ketma-ket mashq qildingiz. Tez boshlagan emas, to‘xtamagan yutadi.`],
  raketa: [choqqi, 'Raketa', '#ff7a8f', (n) => `Eng yaxshi natijangiz birinchisidan ${n} foiz yuqori.`],
  mergan: [varaq, 'Mergan', '#7ce0a4', (n) => `Javoblaringizning ${n} foizi to‘g‘ri. Siz taxmin qilmaysiz, bilasiz.`],
  tun: [kitob, 'Tungi boyqush', '#9db0ff', (n) => `Ishingizning ${n} foizi soat 21 dan keyin. Hamma uxlaganda siz yechasiz.`],
  tong: [choqqi, 'Tong qushi', '#ffd166', (n) => `Ishingizning ${n} foizi soat 10 gacha. Kuningiz g‘alabadan boshlanadi.`],
  boron: [varaq, 'Bo‘ron', '#6fd8ee', (n) => `Kuniga o‘rtacha ${n} ta savol. Boshlasangiz, to‘xtatib bo‘lmaydi.`],
  qirrali: [savol, 'Ko‘p qirrali', '#c8a8ff', (n) => `${n} ta fandan savol yechdingiz. Bitta fan sizga kam.`],
  kashfiyot: [savol, 'Kashfiyotchi', '#ffc38a', (n) => `Birinchi ${n} ta savol ortda. Eng qiyini boshlash edi.`],
};
const xarakter = ({ tur, son }) => { const [surat, nom, rang, gap] = XARAKTER[tur]; return { nom, rang, gap: gap(son), rasm: surat }; };
const sonlar = (n) => n.toLocaleString('ru-RU');

/* 0 dan songacha sanaydi. Ekran o‘quvchi dasturga tayyor sonning o‘zi aytiladi */
function Sanoq({ son, ms = 1700, belgi = '' }) {
  const [n, setN] = useState(calm() ? son : 0);
  useEffect(() => {
    if (calm()) return undefined;
    let raf; const bosh = performance.now() + 350;
    const qadam = (t) => {
      const p = Math.max(0, Math.min(1, (t - bosh) / ms));
      setN(Math.round(son * (p < 0.5 ? 4 * p ** 3 : 1 - ((-2 * p + 2) ** 3) / 2)));
      if (p < 1) raf = requestAnimationFrame(qadam);
    };
    raf = requestAnimationFrame(qadam);
    return () => cancelAnimationFrame(raf);
  }, [son, ms]);
  return <><span aria-hidden="true">{sonlar(n)}{belgi}</span><span className="sr">{son}{belgi}</span></>;
}

const kech = (d) => ({ style: { '--d': `${d}ms` } });
const uzun = (matn) => Math.max(...matn.split(' ').map((s) => s.length));

function Tanishuv({ d, ism }) {
  const kun = fmtDate(d.birinchi_kun, false).split(',')[0];
  return (
    <>
      <div className="yyil"><BubbleField text={String(d.yil)} line="#5b6bb0" fill="#a9b8ff" /></div>
      <h2 className="k" {...kech(500)}>{ism}, bu sizning yilingiz</h2>
      <p className="s" {...kech(1200)}>{kun}da tanishdik. O‘shandan beri qilgan ishlaringiz olti bosqichda.</p>
    </>
  );
}

function Mehnat({ d }) {
  return (
    <>
      <h2 className="yengil k">Siz javob bergan savollar</h2>
      <p className="katta k"><Sanoq son={d.savollar} /></p>
      <div className="yvaraq" aria-hidden="true" style={{ '--n': Math.min(d.varaq.length, Math.max(10, Math.ceil(Math.sqrt(d.varaq.length * 2.2)))), '--q': `${Math.min(4, 1500 / d.varaq.length)}ms` }}>
        {[...d.varaq].map((v, i) => <i key={i} className={v === '1' ? 'ha' : ''} style={{ '--i': i }} />)}
      </div>
      <p className="s" {...kech(1900)}>Bo‘yalgani to‘g‘ri javob: <b>{sonlar(d.togri)} ta</b></p>
      <p className="s" {...kech(2200)}><b>{d.testlar} ta test, {d.kunlar} kun.</b>{d.ortda >= 50 && (d.ortda === 100 ? ' Hamma o‘quvchidan ko‘p test yechdingiz.' : ` O‘quvchilarning ${d.ortda} foizidan ko‘p test yechdingiz.`)}</p>
    </>
  );
}

function Fan({ d }) {
  const [asosiy] = d.fanlar;
  const mavzu = d.mavzular.length > 0;
  const qator = mavzu ? d.mavzular : d.fanlar.length > 1 ? d.fanlar : [];
  return (
    <>
      <p className="yengil k">Eng ko‘p ishlagan faningiz</p>
      <h2 className="nom k" style={{ '--d': '120ms', '--u': uzun(asosiy?.nom || '') }}>{asosiy?.nom}</h2>
      <p className="s" {...kech(700)}>{mavzu ? 'Eng kuchli mavzularingiz' : qator.length ? 'Fanlar bo‘yicha to‘g‘ri javoblar' : 'Kuchli mavzularingiz ro‘yxati bir nechta testdan keyin shu yerda chiqadi.'}</p>
      <ol className="yroyxat">
        {qator.map((m, i) => (
          <li key={(m.fan || '') + m.nom} className="k" {...kech(700 + i * 130)}>
            <span>{i + 1}</span><b>{m.nom}{mavzu && m.fan !== asosiy.nom && <small>{m.fan}</small>}</b>
            <i aria-hidden="true">{Array.from({ length: 10 }, (_, j) => <u key={j} className={j < Math.round(m.foiz / 10) ? 'ha' : ''} style={{ '--i': i * 3 + j }} />)}</i>
            <em>{m.foiz}%</em>
          </li>
        ))}
      </ol>
    </>
  );
}

/* Natijalar chizig‘i; bitta natija bo‘lsa — boshlanish nuqtasi */
function Chiziq({ nuqtalar }) {
  const n = nuqtalar.length;
  const joy = nuqtalar.map((v, i) => [n > 1 ? 16 + (i * 288) / (n - 1) : 160, 124 - v * 1.08]);
  const eng = nuqtalar.indexOf(Math.max(...nuqtalar));
  return (
    <svg className="ychiziq" viewBox="0 0 320 140" role="img" aria-label={`Natijalar: ${nuqtalar.join(', ')} foiz`}>
      <path className="osti" d="M4 124H316M4 70H316M4 16H316" />
      {n > 1 && <path className="yol" pathLength="1" d={'M' + joy.map((p) => p.join(' ')).join('L')} />}
      {joy.map(([x, y], i) => <circle key={i} className={i === eng ? 'eng' : ''} style={{ '--d': `${500 + (i * 1300) / n}ms` }} cx={x} cy={y} r={i === eng ? 8 : 4.5} />)}
    </svg>
  );
}

function Osish({ d }) {
  const o = d.osish;
  if (!o) return <><h2 className="k">Natijangiz hali oldinda</h2><p className="s" {...kech(700)}>Birinchi to‘liq testdan keyin o‘sish chizig‘i shu yerda boshlanadi.</p></>;
  const farq = o.eng - o.birinchi;
  return (
    <>
      <p className="yengil k">{o.fan ? `${o.fan}, ` : ''}{KIND[o.tur]?.label || 'test'}</p>
      <p className="katta k">{farq > 0 ? <>+<Sanoq son={farq} belgi="%" /></> : <Sanoq son={o.eng} belgi="%" />}</p>
      <Chiziq nuqtalar={o.nuqtalar} />
      <h2 className="k" {...kech(1500)}>{farq > 0 ? `${o.birinchi}%\u00a0dan ${o.eng}%\u00a0gacha ko‘tarildingiz` : o.soni > 1 ? 'Birinchi natijangiz hali ham rekord' : 'Bu sizning boshlanish nuqtangiz'}</h2>
      <p className="s" {...kech(2100)}>{farq > 0 ? `${o.soni} ta urinish ichida.` : o.soni > 1 ? 'Uni keyingi testda yangilaysiz.' : 'Keyingi test bilan chiziq yuqoriga boshlanadi.'} Natijalar taxminiy.</p>
    </>
  );
}

function Karta({ x, yil, ochiq, och }) {
  return (
    <>
      <h2 className="k">{ochiq ? 'Sizning xarakteringiz' : 'Siz qanday o‘quvchisiz?'}</h2>
      <button className={'ykarta k' + (ochiq ? ' ochiq' : '')} style={{ '--x': x.rang, '--d': '180ms' }} onClick={och} aria-label={ochiq ? `${x.nom}. ${x.gap}` : 'Kartani ochish'}>
        <span className="orqa" aria-hidden="true"><b>?</b><small>Bosib oching</small></span>
        <span className="old" aria-hidden="true">
          <img src={x.rasm} alt="" /><b>{x.nom}</b><small>{x.gap}</small><em>Yilnoma {yil}</em>
        </span>
      </button>
    </>
  );
}

function Tabrik({ d, ism, x, amal }) {
  const [surat, setSurat] = useState(null);        // { url, fayl }
  const [xato, setXato] = useState('');
  useEffect(() => {
    let url;
    rasm(d, ism, x).then((b) => { url = URL.createObjectURL(b); setSurat({ url, fayl: new File([b], `yilnoma-${d.yil}.png`, { type: 'image/png' }) }); })
      .catch(() => setXato('Rasm tayyorlanmadi. Yilnomani yopib, qayta oching.'));
    return () => URL.revokeObjectURL(url);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps
  const ulasha = surat && navigator.canShare?.({ files: [surat.fayl] });
  const ulash = () => navigator.share({ files: [surat.fayl] }).catch((e) => { if (e.name !== 'AbortError') setXato('Ulashib bo‘lmadi. Rasmni bosib turib saqlang.'); });
  return (
    <>
      <h2 className="nom k" style={{ '--u': uzun(`Tabriklaymiz, ${ism}!`) }}>Tabriklaymiz, {ism}!</h2>
      <p className="s" {...kech(500)}>{sonlar(d.savollar)} ta savol ortda. {`${d.yil + 1}\u2060-\u2060yilni`} shu tezlikda boshlang.</p>
      <div className="ysurat k" {...kech(300)}>{surat ? <img src={surat.url} alt={`Yilnoma ${d.yil}: ${x.nom}`} /> : <span>{!xato && 'Rasmingiz tayyorlanmoqda…'}</span>}</div>
      <div className="yamal k" {...kech(700)}>
        {ulasha ? <button className="oq" onClick={ulash}><Share2 size={18} />Do‘stlarga ulashish</button>
          : window.TelegramWebviewProxy ? <p>Saqlash uchun rasmni bosib turing</p>
            : surat && <a className="oq" href={surat.url} download={surat.fayl.name}><Download size={18} />Rasmni saqlash</a>}
        {d.zaif && <button onClick={() => amal({ subject: d.zaif.fan, topic: d.zaif.nom })}><GraduationCap size={18} /><span>AI ustoz bilan: {d.zaif.nom}</span></button>}
        <button onClick={() => amal(null)}><Play size={18} />Yangi test yechish</button>
      </div>
      {xato && <p className="s" role="alert">{xato}</p>}
    </>
  );
}

function Yilnoma({ d, user, onClose, amal }) {
  const oyna = useRef(null); const tuval = useRef(null); const f = useRef(null); const tegdi = useRef(null);
  const [n, setN] = useState(0);
  const [ketyapti, setKetyapti] = useState(false);
  const [ochiq, setOchiq] = useState(false);
  const ism = user.name.split(' ')[0];
  const x = xarakter(d.xarakter);

  useLayoutEffect(() => {
    oyna.current.showModal();
    f.current = fon(tuval.current);
    return () => f.current.tugat();
  }, []);

  const ot = (yangi, px = window.innerWidth / 2, py = window.innerHeight) => {
    if (ketyapti || yangi === n || yangi < 0 || yangi >= SONI) return;
    f.current.ot(yangi, px, py);
    setKetyapti(true);
    setTimeout(() => { setN(yangi); setKetyapti(false); oyna.current?.querySelector('.ysahna')?.scrollTo(0, 0); }, calm() ? 0 : KETISH);
  };
  const keyingi = (px, py) => (n === 4 && !ochiq ? setOchiq(true) : ot(n + 1, px, py));      // yopiq karta tashlab ketilmaydi
  const tugma = (e) => {
    if (e.target.closest('button, a') && ['Enter', ' '].includes(e.key)) return;
    if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(e.key)) { e.preventDefault(); keyingi(); }
    if (['ArrowLeft', 'ArrowUp', 'PageUp'].includes(e.key)) { e.preventDefault(); ot(n - 1); }
  };
  /* Bo‘sh joyni bosish yoki surish: storydagidek chap chet — orqaga, qolgani — oldinga */
  const qoyib = (e) => {
    const b = tegdi.current;
    tegdi.current = null;
    if (!b || e.target.closest('button, a, .ysurat')) return;
    const dx = e.clientX - b[0]; const dy = e.clientY - b[1];
    if (Math.abs(dy) > 40 && Math.abs(dy) > Math.abs(dx)) return;                              // sahifani aylantirish
    if (dx > 40 || (Math.abs(dx) < 10 && e.clientX < window.innerWidth * 0.28)) ot(n - 1, e.clientX, e.clientY);
    else keyingi(e.clientX, e.clientY);
  };

  const sahna = [<Tanishuv d={d} ism={ism} />, <Mehnat d={d} />, <Fan d={d} />, <Osish d={d} />,
    <Karta x={x} yil={d.yil} ochiq={ochiq} och={() => setOchiq(true)} />, <Tabrik d={d} ism={ism} x={x} amal={amal} />][n];
  return (
    <dialog ref={oyna} className={`yilnoma b${n + 1}`} aria-label={`Yilnoma ${d.yil}`} onCancel={(e) => { e.preventDefault(); onClose(); }} onKeyDown={tugma}
      onPointerDown={(e) => { tegdi.current = [e.clientX, e.clientY]; }} onPointerUp={qoyib}>
      <canvas ref={tuval} aria-hidden="true" />
      <nav aria-label="Bosqichlar">
        {Array.from({ length: SONI }, (_, i) => (
          <button key={i} className={i < n ? 'ha' : i === n ? 'shu' : ''} aria-label={`${i + 1}-bosqich`} aria-current={i === n ? 'step' : undefined} onClick={(e) => ot(i, e.clientX, e.clientY)}>{i + 1}</button>
        ))}
        <button className="yop" onClick={onClose} aria-label="Yopish"><X size={20} /></button>
      </nav>
      <div className={'ysahna' + (ketyapti ? ' ket' : '')} key={n} aria-live="polite">{sahna}</div>
      <footer>
        <button className="orqaga" onClick={() => ot(n - 1)} disabled={!n} aria-label="Oldingi bosqich"><ArrowLeft size={20} /></button>
        {n < SONI - 1
          ? <button className="oldinga" autoFocus onClick={(e) => keyingi(e.clientX, e.clientY)}>{n === 4 && !ochiq ? 'Kartani ochish' : n ? 'Keyingisi' : 'Boshlash'}<ArrowRight size={20} /></button>
          : <button className="oldinga" onClick={onClose}>Yakunlash</button>}
      </footer>
    </dialog>
  );
}

/* Bosh sahifa chetidagi doiracha. Hali savol yechmagan o‘quvchiga chiqmaydi */
export function YilTugma({ user, nav, onLearn }) {
  const [d, setD] = useState(null);
  const [ochiq, setOchiq] = useState(false);
  const kalit = `dtm_yilnoma_${d?.yil}`;
  useEffect(() => { if (mavsum) call('/me/yil').then(setD).catch(() => {}); }, []);           // chiqmay qolsa bosh sahifaga zarari yo‘q
  if (!d?.tayyor) return null;
  const amal = (mavzu) => { setOchiq(false); if (mavzu) onLearn(mavzu); else nav('exams'); };
  return (
    <>
      <button className={'yiltugma' + (localStorage.getItem(kalit) ? ' korgan' : '')} onClick={() => { localStorage.setItem(kalit, '1'); setOchiq(true); }} aria-label={`Yilnoma ${d.yil}: yilingiz yakuni`}>
        <span>Yilnomangiz tayyor</span><i>{d.yil}</i>
      </button>
      {ochiq && <Yilnoma d={d} user={user} onClose={() => setOchiq(false)} amal={amal} />}
    </>
  );
}
