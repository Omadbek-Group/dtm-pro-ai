import React, { useEffect, useState } from 'react';
import {
  GraduationCap, ClipboardList, Languages, FlaskConical, Dna, UserPlus, CalendarClock,
  Timer, Trophy, Check, X, ShieldCheck, BarChart3, Globe2, Headphones, PenLine, Shuffle, Brain, Scale,
  FileUp, Activity, Maximize, Users, Smartphone, Compass,
} from 'lucide-react';
import { call, post, setToken } from '../api';
import { Badge, fmtDate, fmtMoney, STATE } from '../ui';

const STEPS = [
  [UserPlus, 'Ro‘yxatdan o‘ting', 'Google akkaunt bilan bir bosishda yoki login (email, telefon) va parol bilan 1 daqiqada.'],
  [CalendarClock, 'Imtihonni tanlang', 'DTM (yo‘nalish bo‘yicha), IELTS, Multilevel yoki istalgan fan mocki. Narx hamyondan avtomatik yechiladi, birinchi sinov — bepul.'],
  [Timer, 'Vaqt bilan topshiring', 'Taymer ishlaydi, javoblar avtomatik saqlanadi. Vaqt tugasa ish o‘zi topshiriladi.'],
  [Trophy, 'Natija va reyting', 'Natija belgilangan kuni e’lon qilinadi: blok bo‘yicha ball, xatolar tahlili va umumiy reyting.'],
];

const FEATURES = [
  [Compass, 'Yo‘nalish bo‘yicha DTM', 'Tibbiyot, IT, iqtisodiyot, huquq va boshqa yo‘nalishlar — imtihon shu yo‘nalishning ikki mutaxassislik fanidan tuziladi. Istalgan fan juftligini ham tanlash mumkin.'],
  [Globe2, 'IELTS', 'Listening, Reading, Writing Task 1 va 2 — Academic yoki General Training. Band 0–9 rasmiy jadval bo‘yicha hisoblanadi.'],
  [Headphones, 'Listening audio bilan', 'Audio yozuvni faqat belgilangan marta tinglash mumkin — xuddi haqiqiy imtihondagidek. Bo‘sh joyni yozib to‘ldirish savollari ham bor.'],
  [PenLine, 'Writing — darhol taxminiy baho', 'Insho yozing yoki Word / PDF / rasm yuklang: tizim hajm, izchillik, so‘z boyligi va grammatika bo‘yicha darhol taxmin beradi, so‘ng o‘qituvchi tekshiradi.'],
  [Shuffle, 'Har kimga alohida variant', 'Savollar va javob variantlari har bir o‘quvchiga boshqacha aralashtiriladi — ko‘chirish imkonsiz.'],
  [Brain, 'Rasch modeli', 'Milliy sertifikat uslubidagi 75 ballik ball: natija e’lon qilinguncha taxminiy ball ko‘rinib turadi, mock yakunida barcha ishtirokchilar bilan qayta hisoblanadi.'],
  [Scale, 'Qiyin savol — ko‘proq ball', 'Kam o‘quvchi topgan savol taxminan ikki barobar, hamma topgan savol bir barobar hisoblanadi.'],
  [Maximize, 'Haqiqiy imtihon muhiti', 'To‘liq ekran, server taymeri, imtihon oynasidan chiqishlar qayd etiladi, matn ko‘chirib qo‘yilmaydi, vaqt tugasa ish o‘zi topshiriladi.'],
  [FileUp, 'PDF / Word testlar', 'O‘qituvchi tayyor testini yuklaydi — savollar, rasmlar va formulalar avtomatik ajratiladi.'],
  [Activity, 'Jonli kuzatuv', 'O‘qituvchi imtihon paytida kim nechta savol yechganini, qolgan vaqtni va oynadan chiqishlarni ko‘rib turadi.'],
  [Users, 'Fan o‘qituvchilari', 'Kimyo o‘qituvchisi — kimyo, biologiya o‘qituvchisi — biologiya natijalari va o‘quvchilarini ko‘radi. Bosh admin hammasini boshqaradi.'],
  [Smartphone, 'Telefon va kompyuterda', 'Brauzerda ishlaydi, o‘rnatish shart emas. Javoblar avtomatik saqlanadi — internet uzilsa ham yo‘qolmaydi.'],
];

const FAQ = [
  ['Natijalar qachon chiqadi?', 'Amaliy (bepul) testlarda natija darhol ko‘rinadi. Rejalashtirilgan mocklarda natija jadvalda ko‘rsatilgan “Natija e’lon qilinadi” sanasida ochiladi — shu vaqtgacha hamma bir xil sharoitda topshiradi.'],
  ['DTM mock ball qanday hisoblanadi?', 'Majburiy fanlar (Ona tili, Matematika, O‘zbekiston tarixi) — 10 tadan savol, har biri 1,1 ball. 1-mutaxassislik fani — 30 savol × 3,1 ball, 2-mutaxassislik fani — 30 savol × 2,1 ball. Jami 90 savol, maksimal 189 ball, vaqt 3 soat.'],
  ['Multilevel darajasi qanday aniqlanadi?', 'Listening, Reading va Writing (Task 1.1, 1.2, 2) teng ulushda, 75 ballik shkalada: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65. Writing darhol avtomatik taxminiy baholanadi, so‘ng o‘qituvchi 0–100 ballda tekshiradi; u yakuniy natijaning 25 % ini tashkil qiladi. Daraja A1 dan C1 gacha taxminiy ko‘rsatiladi.'],
  ['IELTS band qanday hisoblanadi?', 'Listening va Reading — to‘g‘ri javoblar soni rasmiy 40 savollik jadval bo‘yicha bandga o‘tkaziladi. Writing — Task 1 va Task 2 (Task 2 ikki barobar). Overall — uchala bo‘lim o‘rtachasi, 0,5 gacha yaxlitlangan. Speaking onlayn baholanmaydi.'],
  ['Writing’ni kim tekshiradi?', 'Avval tizim matnni avtomatik tahlil qilib taxminiy baho va maslahatlar beradi (hajm, paragraflar, bog‘lovchi so‘zlar, so‘z boyligi, gap tuzilishi). Yakuniy bahoni o‘qituvchi qo‘yadi. Qo‘lda yozilgan ish suratini ham yuklash mumkin.'],
  ['Google orqali kirsam bo‘ladimi?', 'Ha. «Google bilan kirish» tugmasini bosing — akkaunt avtomatik ochiladi, parol eslab qolish shart emas. Login sifatida email yoki telefon raqamingizni ham yozishingiz mumkin.'],
  ['Qaysi fanlar bor?', 'Ona tili, Matematika, O‘zbekiston tarixi, Kimyo, Biologiya, Fizika, Ingliz tili va o‘qituvchilar qo‘shgan boshqa fanlar. Har bir fan bo‘yicha alohida mock yoki DTM uchun juftlik tanlanadi.'],
  ['Kimyo va biologiya fan mocki nima?', 'Milliy sertifikat uslubidagi 35 savollik, 90 daqiqalik test. Natija 75 ballik shkalaga o‘tkaziladi va A+, A, B+, B, C+, C darajalari taxminiy beriladi.'],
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
            const r = await post('/auth/google', { credential: resp.credential });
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
  const [f, setF] = useState({ username: '', password: '', name: '', phone: '', group_name: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setErr('');
    setBusy(true);
    try {
      const r = mode === 'login'
        ? await post('/auth/login', { username: f.username, password: f.password })
        : await post('/auth/register', f);
      setToken(r.token);
      onAuth(r.user);
    } catch (e2) {
      setErr(e2.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal authbox">
        <button className="iconbtn close" onClick={onClose} aria-label="Yopish"><X size={18} /></button>
        <div className="logo"><GraduationCap size={28} /></div>
        <h2>{mode === 'login' ? 'Tizimga kirish' : 'Ro‘yxatdan o‘tish'}</h2>
        <div className="tabs">
          <button className={mode === 'login' ? 'on' : ''} onClick={() => setMode('login')}>Kirish</button>
          <button className={mode === 'register' ? 'on' : ''} onClick={() => setMode('register')}>Ro‘yxatdan o‘tish</button>
        </div>
        <GoogleButton onAuth={onAuth} onError={setErr} />
        <form onSubmit={submit} className="form">
          {mode === 'register' && (
            <label>Ism-familiya<input required minLength={2} value={f.name} onChange={set('name')} placeholder="Masalan: Aziza Karimova" /></label>
          )}
          <label>Login {mode === 'register' && <span className="hint2">— lotin harflari, email yoki telefon raqam (bo‘sh joysiz)</span>}
            <input required minLength={3} value={f.username} onChange={set('username')} autoComplete="username" placeholder={mode === 'register' ? 'masalan: ali_valiyev yoki ali@gmail.com' : 'login, email yoki telefon'} /></label>
          <label>Parol {mode === 'register' && <span className="hint2">— kamida 6 belgi</span>}<input required type="password" minLength={mode === 'register' ? 6 : 1} value={f.password} onChange={set('password')} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} /></label>
          {mode === 'register' && (
            <div className="row2">
              <label>Telefon<input value={f.phone} onChange={set('phone')} placeholder="+998 90 123 45 67" /></label>
              <label>Sinf / guruh<input value={f.group_name} onChange={set('group_name')} placeholder="11-A" /></label>
            </div>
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
  const go = (id) => document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });

  return (
    <div className="landing">
      <nav className="topnav">
        <div className="brand dark">
          <div className="brandicon"><GraduationCap /></div>
          <b>DTM PRO <span>AI</span></b>
        </div>
        <div className="links">
          <button onClick={() => go('formats')}>Imtihonlar</button>
          <button onClick={() => go('features')}>Imkoniyatlar</button>
          <button onClick={() => go('how')}>Qanday ishlaydi</button>
          <button onClick={() => go('schedule')}>Mock jadvali</button>
          <button onClick={() => go('pricing')}>Narxlar</button>
          <button onClick={() => go('faq')}>Savollar</button>
        </div>
        <div className="navcta">
          <button className="ghost" onClick={() => setAuth('login')}>Kirish</button>
          <button className="primary" onClick={() => setAuth('register')}>Ro‘yxatdan o‘tish</button>
        </div>
      </nav>

      <header className="lhero">
        <div className="lhero-text">
          <span className="pill">2026 / 2027 · ABITURIYENTLAR UCHUN</span>
          <h1>Haqiqiy imtihonni <em>oldindan</em> sinab ko‘ring.</h1>
          <p>
            Yo‘nalish bo‘yicha DTM mock, IELTS va Multilevel (Listening, Reading, Writing), barcha fanlar bo‘yicha mocklar —
            haqiqiy imtihon muhiti, Rasch modeli bo‘yicha ball, Writing’ga darhol taxminiy baho va o‘qituvchi tekshiruvi.
          </p>
          <div className="herobtns">
            <button className="lightbtn" onClick={() => setAuth('register')}>Bepul boshlash →</button>
            <button className="outline" onClick={() => go('schedule')}>Mock jadvalini ko‘rish</button>
          </div>
          {data && (
            <div className="herostats">
              <div><b>{data.stats.questions}+</b><span>savollar bazasi</span></div>
              <div><b>189</b><span>DTM maksimal ball</span></div>
              <div><b>Band 9</b><span>IELTS</span></div>
              <div><b>{(formats?.dtm.pairs || []).filter((p) => p.group === 'direction').length || 10}+</b><span>DTM yo‘nalishlari</span></div>
            </div>
          )}
        </div>
        <div className="lhero-card">
          <div className="mockcard">
            <div className="mc-top"><span>DTM MOCK · Kimyo + Biologiya</span><b>02:47:12</b></div>
            <div className="mc-q">
              <small>SAVOL 34 / 90 · KIMYO (3,1 ball)</small>
              <p>Normal sharoitda 1 mol gazning hajmi necha litr?</p>
              <div className="mc-opts">
                <span>A) 11,2</span><span className="on">B) 22,4</span><span>C) 44,8</span><span>D) 1</span>
              </div>
            </div>
            <div className="mc-grid">
              {Array.from({ length: 30 }).map((_, i) => <i key={i} className={i < 21 ? 'done' : i === 21 ? 'cur' : ''} />)}
            </div>
          </div>
          <div className="float f1"><ShieldCheck size={14} /> Javoblar avtomatik saqlanadi</div>
          <div className="float f2"><BarChart3 size={14} /> 156,4 / 189 ball</div>
        </div>
      </header>

      {err && <p className="error center">{err}</p>}

      <section id="formats" className="lsection">
        <h2>Imtihon turlari</h2>
        <p className="sub">Har bir format haqiqiy imtihonga imkon qadar yaqin qilib tuzilgan.</p>
        <div className="formatgrid">
          <div className="fcard">
            <div className="featureicon purple"><ClipboardList /></div>
            <h3>DTM mock</h3>
            <p>90 savol · 3 soat · 189 ball. Majburiy fanlar + yo‘nalishingizning ikki mutaxassislik fani.</p>
            <table className="mini">
              <tbody>
                {(formats?.dtm.blocks || []).map((b) => (
                  <tr key={b.name}><td>{b.name}</td><td>{b.count} ta</td><td>×{String(b.weight).replace('.', ',')}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="fcard">
            <div className="featureicon indigo"><Globe2 /></div>
            <h3>IELTS</h3>
            <p>Listening (audio) · Reading (matn) · Writing Task 1 va 2. Academic yoki General Training. Band 0–9 rasmiy jadval bo‘yicha.</p>
            <div className="levels">{['Listening', 'Reading', 'Writing', 'Band 0–9'].map((l) => <span key={l}>{l}</span>)}</div>
          </div>
          <div className="fcard">
            <div className="featureicon teal"><Languages /></div>
            <h3>Multilevel (Ingliz tili)</h3>
            <p>{(formats?.cefr.sections || ['Listening', 'Reading', 'Writing']).join(', ')}. Writing’ga darhol taxminiy baho, so‘ng o‘qituvchi tekshiradi.</p>
            <div className="levels">{['A1', 'A2', 'B1', 'B2', 'C1'].map((l) => <span key={l}>{l}</span>)}</div>
          </div>
          <div className="fcard">
            <div className="featureicon orange"><FlaskConical /></div>
            <h3>Fan mocklari</h3>
            <p>35 savol · 90 daqiqa · Milliy sertifikat uslubi va Rasch modeli: {(formats?.subject.subjects || []).map((x) => x.label).join(', ') || 'Kimyo, Biologiya'}.</p>
            <div className="levels">{['A+', 'A', 'B+', 'B', 'C+', 'C'].map((l) => <span key={l}>{l}</span>)}</div>
          </div>
        </div>
      </section>

      <section id="features" className="lsection">
        <h2>Platforma imkoniyatlari</h2>
        <p className="sub">O‘quvchi, o‘qituvchi va o‘quv markazi uchun — tayyorgarlikdan natijagacha.</p>
        <div className="featuregrid">
          {FEATURES.map(([Icon, t, d]) => (
            <div className="feat" key={t}>
              <span className="featic"><Icon size={20} /></span>
              <h3>{t}</h3>
              <p>{d}</p>
            </div>
          ))}
        </div>
        {(formats?.dtm.pairs || []).some((p) => p.group === 'direction') && (
          <div className="dirbox">
            <h3><Compass size={18} /> DTM yo‘nalishlari</h3>
            <div className="dirlist">
              {formats.dtm.pairs.filter((p) => p.group === 'direction').flatMap((p) => p.directions.map((d) => (
                <span key={d} className={p.available ? '' : 'off'}><b>{d}</b><small>{p.label}</small></span>
              )))}
            </div>
          </div>
        )}
      </section>

      <section id="how" className="lsection">
        <h2>Test qanday ishlaydi?</h2>
        <p className="sub">To‘rt qadam — ro‘yxatdan o‘tishdan reytinggacha.</p>
        <div className="steps">
          {STEPS.map(([Icon, t, d], i) => (
            <div className="step" key={t}>
              <span className="stepno">{i + 1}</span>
              <Icon size={22} />
              <h3>{t}</h3>
              <p>{d}</p>
            </div>
          ))}
        </div>
        <div className="rules">
          <h3>Imtihon qoidalari</h3>
          <ul>
            <li><Check size={15} /> Har bir savolda faqat bitta to‘g‘ri javob bor (IELTS’da bo‘sh joyga so‘z yoziladigan savollar ham bor). Noto‘g‘ri javob uchun ball ayirilmaydi.</li>
            <li><Check size={15} /> Imtihon to‘liq ekranda o‘tadi. Boshqa oyna yoki dasturga o‘tish qayd etiladi va o‘qituvchiga ko‘rinadi; Writing’ga tashqaridan matn qo‘yib bo‘lmaydi.</li>
            <li><Check size={15} /> IELTS Listening audiosini faqat bir marta tinglash mumkin.</li>
            <li><Check size={15} /> Savollar orasida erkin o‘tish mumkin, javobni o‘zgartirish mumkin, savolni “belgilab” keyin qaytish mumkin.</li>
            <li><Check size={15} /> Vaqt server bo‘yicha hisoblanadi. Sahifa yopilsa ham javoblar saqlanib qoladi, qaytib kirib davom ettirasiz.</li>
            <li><Check size={15} /> Vaqt tugaganda ish avtomatik topshiriladi — shu paytgacha saqlangan javoblar baholanadi.</li>
            <li><Check size={15} /> Rejalashtirilgan mock faqat bir marta topshiriladi, natija belgilangan kunda ochiladi.</li>
          </ul>
        </div>
      </section>

      <section id="schedule" className="lsection">
        <h2>Mock imtihonlar jadvali</h2>
        <p className="sub">Natijalar har bir mock uchun ko‘rsatilgan sanada e’lon qilinadi.</p>
        <div className="schedule">
          {(data?.mocks || []).map((m) => (
            <div className="srow" key={m.id}>
              <div className="sdate">
                <b>{new Date(m.starts_at).getDate()}</b>
                <span>{fmtDate(m.starts_at, false).split(',')[0].replace(/^\d+-/, '')}</span>
              </div>
              <div className="sinfo">
                <b>{m.title}</b>
                <p>Topshirish: {fmtDate(m.starts_at)} — {fmtDate(m.ends_at)} · {m.duration} daqiqa · {m.location}</p>
                <p className="resdate"><Trophy size={13} /> Natija e’lon qilinadi: <b>{fmtDate(m.results_at)}</b></p>
              </div>
              <div className="sright">
                <Badge color={STATE[m.state][1]}>{STATE[m.state][0]}</Badge>
                <b>{fmtMoney(m.price)}</b>
                <button className="primary sm" onClick={() => setAuth('register')}>Yozilish</button>
              </div>
            </div>
          ))}
          {data && !data.mocks.length && <p className="muted">Hozircha rejalashtirilgan mock yo‘q.</p>}
        </div>
      </section>

      <section id="pricing" className="lsection">
        <h2>Narxlar</h2>
        <p className="sub">Amaliy testlar har doim bepul. Mocklar va Pro imkoniyatlar — quyidagi tariflarda.</p>
        <div className="plans">
          {(data?.plans || []).map((p) => (
            <div className={'plan ' + (p.highlight ? 'hot' : '')} key={p.id}>
              {p.highlight ? <span className="hotlabel">Eng ommabop</span> : null}
              <h3>{p.name}</h3>
              <div className="price">{p.price ? Number(p.price).toLocaleString('ru-RU') : '0'}<small> so‘m {p.period && '/ ' + p.period}</small></div>
              <ul>{p.features.map((f) => <li key={f}><Check size={14} /> {f}</li>)}</ul>
              <button className={p.highlight ? 'lightbtn wide' : 'primary wide'} onClick={() => setAuth('register')}>Tanlash</button>
            </div>
          ))}
        </div>
        <p className="muted center">Hamyonni karta orqali (Click, Payme, Uzum) yoki naqd to‘ldirasiz — imtihon narxi boshlanganda avtomatik yechiladi.</p>
      </section>

      <section id="faq" className="lsection">
        <h2>Ko‘p so‘raladigan savollar</h2>
        <div className="faq">
          {FAQ.map(([q, a]) => (
            <details key={q}>
              <summary>{q}</summary>
              <p>{a}</p>
            </details>
          ))}
        </div>
      </section>

      <footer className="lfooter">
        <b>DTM PRO AI</b>
        <span>Imtihonga tayyorgarlik platformasi · Natijalar taxminiy, rasmiy sertifikat emas.</span>
      </footer>

      {auth && <AuthModal mode={auth} demo={!!data?.demo} onClose={() => setAuth(null)} onAuth={onAuth} />}
    </div>
  );
}
