import React, { useEffect, useRef, useState } from 'react';
import { Check, X, ArrowUpRight, Pause, Play } from 'lucide-react';
import { call, post, setToken, source } from '../api';
import { fmtDate, fmtMoney, STATE, Credit, Logo } from '../ui';
import Intro, { introDue } from '../Intro';
import BubbleField from '../BubbleField';
import { calm, useScrollScenes } from '../motion';
import '../landing.css';

const STEPS = [
  ['Ro‘yxatdan o‘ting', 'Google akkaunt bilan bir bosishda yoki login (email, telefon) va parol bilan 1 daqiqada.'],
  ['Imtihonni tanlang', 'DTM (yo‘nalish bo‘yicha), IELTS, SAT, Multilevel, Goethe yoki istalgan fan sertifikati. Amaliy testlar bepul, rejalashtirilgan mock narxi jadvalda yozilgan.'],
  ['Vaqt bilan topshiring', 'Taymer ishlaydi, javoblar avtomatik saqlanadi. Vaqt tugasa ish o‘zi topshiriladi.'],
  ['Natija va reyting', 'Natija belgilangan kuni e’lon qilinadi: blok bo‘yicha ball, xatolar tahlili va umumiy reyting.'],
];

const FOR_STUDENTS = [
  ['IELTS', 'Listening, Reading, Writing Task 1 va 2 — Academic yoki General Training. Band 0–9 rasmiy jadval bo‘yicha hisoblanadi.'],
  ['Listening audio bilan', 'Audio yozuvni faqat belgilangan marta tinglash mumkin — xuddi haqiqiy imtihondagidek. Bo‘sh joyni yozib to‘ldirish savollari ham bor.'],
  ['Writing — darhol taxminiy baho', 'Insho yozing yoki Word / PDF / rasm yuklang: tizim hajm, izchillik, so‘z boyligi va grammatika bo‘yicha darhol taxmin beradi, so‘ng o‘qituvchi tekshiradi.'],
  ['Har kimga alohida variant', 'Savollar va javob variantlari har bir o‘quvchiga boshqacha aralashtiriladi — ko‘chirish imkonsiz.'],
  ['Rasch modeli', 'Milliy sertifikat uslubidagi 75 ballik ball: natija e’lon qilinguncha taxminiy ball ko‘rinib turadi, mock yakunida barcha ishtirokchilar bilan qayta hisoblanadi.'],
  ['Qiyin savol — ko‘proq ball', 'Kam o‘quvchi topgan savol taxminan ikki barobar, hamma topgan savol bir barobar hisoblanadi.'],
  ['Haqiqiy imtihon muhiti', 'To‘liq ekran, server taymeri, imtihon oynasidan chiqishlar qayd etiladi, matn ko‘chirib qo‘yilmaydi, vaqt tugasa ish o‘zi topshiriladi.'],
  ['Telefon va kompyuterda', 'Brauzerda ishlaydi, o‘rnatish shart emas. Javoblar avtomatik saqlanadi — internet uzilsa ham yo‘qolmaydi.'],
];

const FOR_TEACHERS = [
  ['PDF / Word testlar', 'O‘qituvchi tayyor testini yuklaydi — savollar, rasmlar va formulalar avtomatik ajratiladi.'],
  ['Jonli kuzatuv', 'O‘qituvchi imtihon paytida kim nechta savol yechganini, qolgan vaqtni va oynadan chiqishlarni ko‘rib turadi.'],
  ['Fan o‘qituvchilari', 'Kimyo o‘qituvchisi — kimyo, biologiya o‘qituvchisi — biologiya natijalari va o‘quvchilarini ko‘radi. Bosh admin hammasini boshqaradi.'],
];

const FAQ = [
  ['AI ustoz nima qiladi?', 'Tanlagan faningizni o‘rgatadi: Biologiya, Kimyo, Fizika, Matematika, Tarix, Ona tili yoki til. Mavzuni aytasiz, ustoz doskaga yozib, ovoz bilan tushuntiradi va savolingizga javob beradi. DTM testda xato qilgan mavzularingizni ham o‘zi taklif qiladi. Ingliz, nemis, xitoy, koreys va rus tilida jonli suhbat, ingliz, nemis va xitoy tilida sertifikat imtihonidagidek og‘zaki qism ham bor.'],
  ['Natijalar qachon chiqadi?', 'Amaliy (bepul) testlarda natija darhol ko‘rinadi. Rejalashtirilgan mocklarda natija jadvalda ko‘rsatilgan “Natija e’lon qilinadi” sanasida ochiladi — shu vaqtgacha hamma bir xil sharoitda topshiradi.'],
  ['DTM mock ball qanday hisoblanadi?', 'Majburiy fanlar (Ona tili, Matematika, O‘zbekiston tarixi) — 10 tadan savol, har biri 1,1 ball. 1-mutaxassislik fani — 30 savol × 3,1 ball, 2-mutaxassislik fani — 30 savol × 2,1 ball. Jami 90 savol, maksimal 189 ball, vaqt 3 soat.'],
  ['Multilevel darajasi qanday aniqlanadi?', 'Tinglash, o‘qish, yozish va gapirish har biri 75 ballda baholanadi, yakuniy ball ularning o‘rtachasi: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65. Yozma ish darhol avtomatik taxminiy baholanadi, so‘ng o‘qituvchi tekshiradi. Gapirishni AI baholaydi. Multilevel ingliz tili uchun; nemis tilida Goethe, xitoy tilida HSK darajasini o‘zingiz tanlaysiz.'],
  ['IELTS band qanday hisoblanadi?', 'Listening va Reading — to‘g‘ri javoblar soni rasmiy 40 savollik jadval bo‘yicha bandga o‘tkaziladi. Writing — Task 1 va Task 2 (Task 2 ikki barobar). Overall — uchala bo‘lim o‘rtachasi, 0,5 gacha yaxlitlangan. Speaking onlayn baholanmaydi.'],
  ['SAT qanday o‘tadi?', 'Raqamli SAT tuzilishida: Reading and Writing 54 savol, 64 daqiqa, Math 44 savol, 70 daqiqa. Har bo‘lim 200–800 ball, jami 1600. Bo‘limlarni alohida ham topshirsa bo‘ladi. Savollarni o‘zimiz tuzganmiz, ball taxminiy.'],
  ['Writing’ni kim tekshiradi?', 'Avval tizim matnni avtomatik tahlil qilib taxminiy baho va maslahatlar beradi (hajm, paragraflar, bog‘lovchi so‘zlar, so‘z boyligi, gap tuzilishi). Yakuniy bahoni o‘qituvchi qo‘yadi. Qo‘lda yozilgan ish suratini ham yuklash mumkin.'],
  ['Google orqali kirsam bo‘ladimi?', 'Ha. «Google bilan kirish» tugmasini bosing — akkaunt avtomatik ochiladi, parol eslab qolish shart emas. Login sifatida email yoki telefon raqamingizni ham yozishingiz mumkin.'],
  ['Qaysi fanlar bor?', 'Ona tili, Matematika, Tarix, Kimyo, Biologiya, Fizika, Geografiya, Huquqshunoslik, Rus, Ingliz, Nemis, Xitoy va Koreys tili hamda o‘qituvchilar qo‘shgan boshqa fanlar. Har bir fan bo‘yicha alohida mock yoki DTM uchun juftlik tanlanadi.'],
  ['Fan sertifikati imtihoni qanday?', 'Har fan o‘zining rasmiy tuzilishida: test, moslashtirish va ochiq savollar. Ona tilida esse, kimyo va biologiyada yozma masalalar ham bor. Vaqti fanga qarab 90 dan 180 daqiqagacha. Natija 75 ballik shkalaga o‘tkaziladi va A+, A, B+, B, C+, C darajalari taxminiy beriladi.'],
  ['Bu rasmiy natijami?', 'Yo‘q. Platforma imtihonga tayyorlanish uchun. Ball va darajalar rasmiy DTM, Multilevel yoki Milliy sertifikat natijasi o‘rnini bosmaydi.'],
];

/* Google bilan kirish: server GOOGLE_CLIENT_ID sozlangan bo‘lsa ko‘rinadi. */
function GoogleButton({ onAuth, onError }) {
  const box = React.useRef(null);
  const [cid, setCid] = useState('');
  useEffect(() => { call('/auth/config').then((c) => setCid(c.google_client_id || '')).catch(() => {}); }, []);
  useEffect(() => {
    if (!cid) return undefined;
    let alive = true;
    const init = () => {
      if (!alive || !window.google?.accounts?.id || !box.current) return;
      window.google.accounts.id.initialize({
        client_id: cid,
        callback: async (resp) => {
          try {
            const r = await post('/auth/google', { credential: resp.credential, source });
            setToken(r.token);
            onAuth(r.user);
          } catch (e) { onError(e.message); }
        },
      });
      window.google.accounts.id.renderButton(box.current, { theme: 'outline', size: 'large', text: 'continue_with', shape: 'pill', width: 320 });
    };
    if (window.google?.accounts?.id) init();
    else {
      let sc = document.getElementById('gsi-script');
      if (!sc) {
        sc = document.createElement('script');
        sc.id = 'gsi-script';
        sc.src = 'https://accounts.google.com/gsi/client';
        sc.async = true;
        document.head.appendChild(sc);
      }
      sc.addEventListener('load', init);
    }
    return () => { alive = false; };
  }, [cid]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!cid) return null;
  return <><div className="gbtn" ref={box} /><div className="ordiv">yoki</div></>;
}

export function AuthModal({ mode: initial = 'login', onClose, onAuth, demo = false }) {
  const [mode, setMode] = useState(initial);
  const [f, setF] = useState({ username: '', password: '', name: '', phone: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [closing, setClosing] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const close = () => (calm() ? onClose() : setClosing(true)); // yopilish animatsiyasi tugagach onClose
  useEffect(() => {
    const esc = (e) => e.key === 'Escape' && close();
    window.addEventListener('keydown', esc);
    return () => window.removeEventListener('keydown', esc);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = async (e) => {
    e.preventDefault();
    setErr('');
    setBusy(true);
    try {
      const r = mode === 'login'
        ? await post('/auth/login', { username: f.username, password: f.password })
        : await post('/auth/register', { ...f, source });
      setToken(r.token);
      onAuth(r.user);
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className={'modalbg authbg' + (closing ? ' closing' : '')} data-lenis-prevent onMouseDown={(e) => e.target === e.currentTarget && close()}
      onAnimationEnd={(e) => closing && e.target === e.currentTarget && onClose()}>
      <div className="modal authbox" role="dialog" aria-modal="true" aria-label={mode === 'login' ? 'Tizimga kirish' : 'Ro‘yxatdan o‘tish'}>
        <div className="authart">
          <BubbleField text={mode === 'login' ? 'DTM' : 'A+'} line="#ffffff" fill="#ffffff" />
          <p>{mode === 'login' ? 'Javoblaringiz va natijalaringiz joyida turibdi.' : 'Ro‘yxatdan o‘ting va birinchi testni bepul yeching.'}</p>
        </div>
        <div className="authmain">
        <button className="iconbtn close" onClick={close} aria-label="Yopish"><X size={18} /></button>
        <div className="logo"><svg viewBox="0 0 36 36" width="28" height="28" aria-hidden="true"><circle cx="18" cy="18" r="15" fill="none" stroke="currentColor" strokeWidth="2.5" /><circle cx="18" cy="18" r="9" fill="currentColor" /></svg></div>
        <h2 key={'h-' + mode}>{mode === 'login' ? 'Tizimga kirish' : 'Ro‘yxatdan o‘tish'}</h2>
        <div className="tabs">
          <button className={mode === 'login' ? 'on' : ''} onClick={() => setMode('login')}>Kirish</button>
          <button className={mode === 'register' ? 'on' : ''} onClick={() => setMode('register')}>Ro‘yxatdan o‘tish</button>
        </div>
        <GoogleButton onAuth={onAuth} onError={setErr} />
        <form onSubmit={submit} className="form" key={mode}>
          {mode === 'register' && (
            <label>Ism-familiya<input required minLength={2} value={f.name} onChange={set('name')} placeholder="Masalan: Aziza Karimova" /></label>
          )}
          <label>Login {mode === 'register' && <span className="hint2">— lotin harflari, email yoki telefon raqam (bo‘sh joysiz)</span>}
            <input required minLength={3} value={f.username} onChange={set('username')} autoComplete="username" placeholder={mode === 'register' ? 'masalan: ali_valiyev' : 'login, email yoki telefon'} /></label>
          <label>Parol {mode === 'register' && <span className="hint2">— kamida 8 belgi, harf va raqam</span>}<input required type="password" minLength={mode === 'register' ? 8 : 1} value={f.password} onChange={set('password')} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} /></label>
          {mode === 'register' && (
            <label>Telefon<input value={f.phone} onChange={set('phone')} placeholder="+998 90 123 45 67" /></label>
          )}
          {err && <p className="error">{err}</p>}
          <button className="primary wide" disabled={busy}>{busy ? 'Kuting…' : mode === 'login' ? 'Kirish' : 'Akkaunt ochish'}</button>
        </form>
        {mode === 'login' && demo && (
          <div className="demo">
            Demo o‘quvchi: <b>student</b> / <b>student123</b><br />Demo o‘qituvchi: <b>teacher</b> / <b>teacher123</b>
          </div>
        )}
        </div>
      </div>
    </div>
  );
}

/* Bosh ekrandagi maydon navbat bilan yozadigan eng yuqori natijalar */
const SCORES = [
  ['DTM', '189', 'DTM mockdagi eng yuqori ball'],
  ['IELTS', '9.0', 'IELTS’dagi eng yuqori band'],
  ['Multilevel', 'C1', 'Multilevel’dagi eng yuqori daraja'],
  ['Fan sertifikati', 'A+', 'Fan sertifikatidagi eng yuqori daraja'],
];

const DTM_BLOCKS = [
  { name: 'Ona tili', count: 10, weight: 1.1 },
  { name: 'Matematika', count: 10, weight: 1.1 },
  { name: 'O‘zbekiston tarixi', count: 10, weight: 1.1 },
  { name: '1-mutaxassislik fani', count: 30, weight: 3.1 },
  { name: '2-mutaxassislik fani', count: 30, weight: 2.1 },
];
const comma = (n) => String(Math.round(n * 10) / 10).replace('.', ',');

/* Bir xil ballik fanlar (majburiy uchtasi) bitta bo‘lakka yig‘iladi */
const dtmParts = (blocks) => [...new Set(blocks.map((b) => b.weight))].map((w) => {
  const same = blocks.filter((b) => b.weight === w);
  const count = same.reduce((n, b) => n + b.count, 0);
  return [`${same.map((b) => b.name).join(', ')}: ${count}\u00a0×\u00a0${comma(w)}`, count * w, comma(count * w)];
});

/* AI doska: «Hujayra tuzilishi» darsidan (backend/lessons/bio-01.json) */
const BOARD = [
  ['Yadro', 'DNK saqlanadi, hujayrani boshqaradi'],
  ['Mitoxondriya', 'ATF sintezi, nafas olish'],
  ['Ribosoma', 'oqsil sintezi, membranasi yo‘q'],
];

/* Bo‘laklari qiymatiga mutanosib chiziq: [nomi, qiymati, izohi]. Telefonda alohida chiziqlar: `scale` bo‘lsa, uzunligi izohdagi ballga mos */
function Split({ parts, scale }) {
  const max = Math.max(...parts.map((p) => p[1]));
  return (
    <ul className="xsplit">
      {parts.map(([name, size, note]) => (
        <li key={name} style={{ '--n': size, '--w': `${(scale ? note / scale : size / max) * 100}%` }}><b>{note}</b><span>{name}</span></li>
      ))}
    </ul>
  );
}

function Hero({ data, directions, onStart, onSchedule }) {
  const [at, setAt] = useState(0);
  const [auto, setAuto] = useState(() => !calm());
  useEffect(() => {
    if (!auto) return undefined;
    const t = setInterval(() => setAt((i) => (i + 1) % SCORES.length), 4500);
    return () => clearInterval(t);
  }, [auto]);
  const cover = useRef(null);
  return (
    <div className="xtrack"><section className="xhero">
      <BubbleField text={SCORES[at][1]} cover={cover} />
      <div className="xcover" ref={cover}>
      <div className="xscores">
        {SCORES.map(([name], i) => (
          <button key={name} aria-pressed={i === at} onClick={() => { setAt(i); setAuto(false); }}><i />{name}</button>
        ))}
        <button className="xpause" onClick={() => setAuto(!auto)} aria-label={auto ? 'Almashishni to‘xtatish' : 'Almashishni davom ettirish'}>
          {auto ? <Pause size={16} /> : <Play size={16} />}
        </button>
        <p>{SCORES[at][2]}: <b>{SCORES[at][1]}</b></p>
      </div>
      <div className="xintro">
        <h1>Haqiqiy imtihonni oldindan sinab ko‘ring</h1>
        <div>
          <p>
            DTM, IELTS, SAT, Multilevel va Goethe bo‘yicha mock imtihonlar: taymer, haqiqiy imtihondagi tartib,
            ball va har bir xato tahlili. {data ? `Bazada ${data.stats.questions} ta savol va ${directions} ta yo‘nalish bor.` : ''}
          </p>
          <div className="xbtns">
            <button className="xbtn" onClick={onStart}>Bepul boshlash <ArrowUpRight size={20} /></button>
            <button className="xbtn line" onClick={onSchedule}>Mock jadvali</button>
          </div>
        </div>
      </div>
      </div>
    </section></div>
  );
}

const CREED = 'Imtihon kuni hech narsa birinchi marta bo‘lmasin. Taymerni shu yerda sezing, xatoni shu yerda qiling, sababini shu yerda bilib oling.'.split(' ');

/* So‘zlar scroll bilan birma-bir bo‘yaladi */
function Creed() {
  return (
    <p className="xcreed" data-scrub="view" style={{ '--n': CREED.length }}>
      {CREED.map((w, i) => <React.Fragment key={i}><span style={{ '--i': i }}>{w}</span> </React.Fragment>)}
    </p>
  );
}

/* Scroll bilan ikki tomonga yuradigan qatorlar */
function Drift({ rows }) {
  return (
    <div className="xdrift" data-scrub="view" aria-hidden="true">
      {rows.map((r) => <p key={r[0]}>{[...r, ...r, ...r].map((w, i) => <span key={i}>{w}<i /></span>)}</p>)}
    </div>
  );
}

function Directions({ pairs, onStart }) {
  const list = [...new Set(pairs.flatMap((p) => p.directions))].map((name) => ({ name, pairs: pairs.filter((p) => p.directions.includes(name)) }));
  const [at, setAt] = useState(0);
  const [pair, setPair] = useState(0);
  if (!list.length) return null;
  const options = list[at].pairs;
  const cur = options[pair];
  const pick = (i) => { if (i !== at) { setAt(i); setPair(0); } };
  const [first, second] = cur.label.split(' + ');
  return (
    <section className="xband xdirs">
      <h2>Qaysi yo‘nalishga topshirasiz?</h2>
      <div className="xdirgrid">
        <div className="xdirlist">
          {list.map((d, i) => (
            <button key={d.name} aria-pressed={i === at} className={d.pairs.some((p) => p.available) ? '' : 'off'}
              onClick={() => pick(i)} onPointerEnter={(e) => e.pointerType === 'mouse' && pick(i)}><i />{d.name}</button>
          ))}
        </div>
        <div className="xpair" aria-live="polite">
          {options.length > 1 && (
            <div className="xvars" role="group" aria-label="Fanlar juftligi">
              {options.map((p, i) => <button key={p.value} aria-pressed={i === pair} onClick={() => setPair(i)}>{p.label}</button>)}
            </div>
          )}
          <p><span>1-fan, har savol 3,1 ball</span><b>{first}</b></p>
          <p><span>2-fan, har savol 2,1 ball</span><b>{second}</b></p>
          {cur.available
            ? <button className="xbtn" onClick={onStart}>Shu yo‘nalishda sinash <ArrowUpRight size={20} /></button>
            : <small>Bu juftlik uchun savollar hali yetarli emas.</small>}
        </div>
      </div>
    </section>
  );
}

export default function Landing({ onAuth }) {
  const [data, setData] = useState(null);
  const [auth, setAuth] = useState(null);
  const [err, setErr] = useState('');

  useEffect(() => {
    call('/public/overview').then(setData).catch((e) => setErr(e.message));
  }, []);

  const formats = data?.formats;
  const root = useRef(null);
  const [intro, setIntro] = useState(introDue);
  const go = useScrollScenes(root, !!auth || intro);
  const start = () => setAuth('register');
  const pairs = (formats?.dtm.pairs || []).filter((p) => p.group === 'direction');
  const subjects = (formats?.subject.subjects || []).map((x) => x.label).join(', ') || 'Kimyo, Biologiya';

  return (
    <div className="landing" ref={root}>
      <nav className="xnav">
        <Logo />
        <div className="xlinks">
          <button onClick={() => go('formats')}>Imtihonlar</button>
          <button onClick={() => go('ustoz')}>AI ustoz</button>
          <button onClick={() => go('how')}>Qanday ishlaydi</button>
          <button onClick={() => go('schedule')}>Mock jadvali</button>
          <button onClick={() => go('pricing')}>Narxlar</button>
          <button onClick={() => go('faq')}>Savollar</button>
        </div>
        <div className="xcta">
          <button className="xbtn line" onClick={() => setAuth('login')}>Kirish</button>
          <button className="xbtn" onClick={start}>Ro‘yxatdan o‘tish</button>
        </div>
      </nav>
      {intro && <Intro onDone={() => setIntro(false)} />}

      <Hero data={data} directions={pairs.length || 10} onStart={start} onSchedule={() => go('schedule')} />
      {err && <p className="error center">{err}</p>}

      <div id="formats" className="xstack">
        <section className="xpanel blue" data-scrub="panel">
          <div><h2>DTM mock</h2><p>90 savol, 3 soat. Majburiy fanlar va yo‘nalishingizning ikki mutaxassislik fani. Ballning deyarli yarmini birinchi mutaxassislik fani beradi.</p></div>
          <strong>189 <small>ball</small></strong>
          <Split parts={dtmParts(formats?.dtm.blocks || DTM_BLOCKS)} />
        </section>
        <section className="xpanel red" data-scrub="panel">
          <div><h2>IELTS</h2><p>Academic yoki General Training. Band rasmiy jadval bo‘yicha hisoblanadi. Savol kamroq bo‘lsa, vaqt ham mutanosib qisqaradi.</p></div>
          <strong>9.0 <small>band</small></strong>
          <Split parts={[['Listening', 30, '30 daqiqa'], ['Reading', 60, '60 daqiqa'], ['Writing Task 1 va 2', 60, '60 daqiqa']]} />
        </section>
        <section className="xpanel ink" data-scrub="panel">
          <div><h2>Til sertifikati</h2><p>Ingliz tilida Multilevel, nemis tilida Goethe, xitoy tilida HSK. Tinglash, o‘qish, yozish va gapirish, xuddi sertifikat imtihonidagidek.</p></div>
          <strong>C1 <small>75 ballik shkala</small></strong>
          <Split scale={75} parts={[['B1 dan past', 38, '0'], ['B1', 13, '38'], ['B2', 14, '51'], ['C1', 10, '65']]} />
        </section>
        <section className="xpanel pink" data-scrub="panel">
          <div><h2>Fan sertifikati</h2><p>Test, moslashtirish, ochiq savollar va yozma qism: har fan o‘z rasmiy tuzilishida. {subjects}.</p></div>
          <strong>A+ <small>75 ballik shkala</small></strong>
          <Split scale={75} parts={[['C', 4, '46'], ['C+', 5, '50'], ['B', 5, '55'], ['B+', 5, '60'], ['A', 5, '65'], ['A+', 5, '70']]} />
        </section>
      </div>

      <Creed />

      <Directions pairs={pairs} onStart={start} />

      <Drift rows={[['DTM', 'IELTS', 'Multilevel', 'Goethe', 'Milliy sertifikat'], ['Biologiya', 'Kimyo', 'Matematika', 'Fizika', 'Ona tili']]} />

      <section id="ustoz" className="xband xtutor">
        <div>
          <h2>Tushunmagan mavzuni AI ustoz doskada yozib beradi</h2>
          <p>
            Mavzuni aytasiz, ustoz ovoz bilan tushuntiradi va savolingizga javob beradi. Testda xato qilgan
            mavzularingizni o‘zi taklif qiladi. Ingliz, nemis, xitoy, koreys va rus tilida jonli suhbat ham bor.
          </p>
          <button className="xbtn" onClick={start}>Darsni boshlash <ArrowUpRight size={20} /></button>
        </div>
        <div className="xboard">
          <h3>Hujayra — tirik shahar</h3>
          {BOARD.map(([a, b]) => <p key={a}><b>{a}</b> {b}</p>)}
          <p className="xtip">Ribosoma bakteriyada ham bor!</p>
        </div>
      </section>

      <section id="how" className="xpin" data-scrub="pin">
        <div className="xstage">
          <h2>Ro‘yxatdan reytinggacha to‘rt qadam</h2>
          <ol className="xsteps">
            {STEPS.map(([t, d], i) => (
              <li key={t} style={{ '--i': i }}>
                <i aria-hidden="true">{'ABCD'[i]}</i>
                <div><h3>{t}</h3><p>{d}</p></div>
              </li>
            ))}
          </ol>
        </div>
      </section>
      <section className="xband xafter">
        <details className="xrules">
          <summary>Imtihon qoidalari</summary>
          <ul>
            <li>Har bir savolda faqat bitta to‘g‘ri javob bor (IELTS’da bo‘sh joyga so‘z yoziladigan savollar ham bor). Noto‘g‘ri javob uchun ball ayirilmaydi.</li>
            <li>Imtihon to‘liq ekranda o‘tadi. Boshqa oyna yoki dasturga o‘tish qayd etiladi va o‘qituvchiga ko‘rinadi; Writing’ga tashqaridan matn qo‘yib bo‘lmaydi.</li>
            <li>IELTS Listening audiosini faqat bir marta tinglash mumkin.</li>
            <li>Savollar orasida erkin o‘tish mumkin, javobni o‘zgartirish mumkin, savolni “belgilab” keyin qaytish mumkin.</li>
            <li>Vaqt server bo‘yicha hisoblanadi. Sahifa yopilsa ham javoblar saqlanib qoladi, qaytib kirib davom ettirasiz.</li>
            <li>Vaqt tugaganda ish avtomatik topshiriladi — shu paytgacha saqlangan javoblar baholanadi.</li>
            <li>Rejalashtirilgan mock faqat bir marta topshiriladi, natija belgilangan kunda ochiladi.</li>
          </ul>
        </details>
      </section>

      <section id="features" className="xband xfeatures">
        <h2>Haqiqiy imtihon sharoitida</h2>
        <dl>{FOR_STUDENTS.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
        <h2>O‘qituvchi va o‘quv markaziga</h2>
        <dl>{FOR_TEACHERS.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
      </section>

      <section id="schedule" className="xband xschedule">
        <h2>Mock imtihonlar jadvali</h2>
        {(data?.mocks || []).map((m) => (
          <article key={m.id}>
            <time dateTime={m.starts_at}><b>{new Date(m.starts_at).getDate()}</b>{fmtDate(m.starts_at, false).split(',')[0].replace(/^\d+\W+/, '')}</time>
            <div>
              <h3>{m.title}</h3>
              <p>{fmtDate(m.starts_at)} — {fmtDate(m.ends_at)}, {m.duration} daqiqa, {m.location}</p>
              <p>Natija e’lon qilinadi: <b>{fmtDate(m.results_at)}</b></p>
            </div>
            <p className="xstate">{STATE[m.state][0]}<b>{fmtMoney(m.price)}</b></p>
            <button className="xbtn line" onClick={start}>Yozilish <ArrowUpRight size={18} /></button>
          </article>
        ))}
        {data && !data.mocks.length && <p>Hozircha hamma uchun ochiq mock yo‘q. O‘quv markazingiz mocklari ro‘yxatdan o‘tganingizdan keyin ko‘rinadi.</p>}
      </section>

      <section id="pricing" className="xband">
        <h2>Amaliy testlar bepul</h2>
        <p className="xlead">Mocklar va Pro imkoniyatlar quyidagi tariflarda. Mock narxini hamyondan to‘laysiz: karta orqali (Click, Payme, Uzum) yoki o‘quv markazida naqd to‘ldirasiz.</p>
        <div className="xplans">
          {(data?.plans || []).map((p) => (
            <div className={p.highlight ? 'hot' : ''} key={p.id}>
              <h3>{p.name}{p.highlight ? <em>Eng ommabop</em> : null}</h3>
              <strong>{Number(p.price || 0).toLocaleString('ru-RU')} <small>so‘m{p.period && ' / ' + p.period}</small></strong>
              <ul>{p.features.map((f) => <li key={f}><Check size={18} /> {f}</li>)}</ul>
              <button className="xbtn" onClick={start}>Tanlash</button>
            </div>
          ))}
        </div>
      </section>

      <section id="faq" className="xband xfaq">
        <h2>Ko‘p so‘raladigan savollar</h2>
        <div>
          {FAQ.map(([q, a]) => (
            <details key={q} name="faq">
              <summary>{q}</summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>

      <footer className="xfoot">
        <div>
          <h2>Birinchi testni bugun yeching</h2>
          <button className="xbtn" onClick={start}>Bepul boshlash <ArrowUpRight size={20} /></button>
        </div>
        <BubbleField text="DTM" line="#8ea0ff" fill="#ffffff" />
        <p><b>DTM PRO AI</b> Imtihonga tayyorgarlik platformasi. Natijalar taxminiy, rasmiy sertifikat emas.</p>
        <Credit />
      </footer>

      {auth && <AuthModal mode={auth} demo={!!data?.demo} onClose={() => setAuth(null)} onAuth={onAuth} />}
    </div>
  );
}
