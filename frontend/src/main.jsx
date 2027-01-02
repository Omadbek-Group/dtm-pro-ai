import React, { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  Home, ClipboardList, CalendarClock, Trophy, PenLine, Wallet, LogOut, GraduationCap,
  Users, Database, LayoutDashboard, Menu, Moon, Newspaper, Sun, KeyRound, Activity, UserCog, UserCheck, Send, Banknote, ShieldCheck, BarChart3, ListChecks, MessageSquareText,
} from 'lucide-react';
import { switchNight, useNight } from './tema';
import './style.css';
import './app.css';
import './phone.css';
import './maqsad.css';
import './harakat.css';
import './boyqush.css';
import './tungi.css';
import { call, post, getToken, setToken, duelToken, source, inApp } from './api';
import { Credit, Grip, Logo, Yuk } from './ui';
import { startLetters } from './alifbo';
import { tebran } from './motion';
import Landing, { GoogleButton } from './pages/Landing';
import ExamRunner, { ExamRules, enterFullscreen } from './pages/ExamRunner';
import ResultView from './pages/ResultView';
import { StudentHome, ExamsPage, MyResults, StudentWritings, PricingPage, ChoiceModal, SubscribeGate, SubjectSwitch } from './pages/Student';
import { GroupsPage } from './pages/Groups';
import { KeyTestsAdmin } from './pages/KeyTests';
import { TeacherHome, TeacherResults, TeacherMocks, TeacherWritings, QuestionBank, PlansEditor, StudentsList } from './pages/Teacher';
import { TeacherLive, TeachersAdmin, TelegramSettings } from './pages/TeacherExtra';
import { TutorPage } from './pages/Tutor';
import { NewsPage } from './pages/Yangilik';
import { DaromadPage } from './pages/Daromad';
import { MashqPage } from './pages/Mashq';
import { SystemPage } from './pages/System';
import { TaklifPage } from './pages/Taklif';
import { DuelInvite } from './pages/Duel';
import { MistakesPage } from './pages/Xato';
import { WalletPage, PaymentsAdmin, BalanceChip } from './pages/Wallet';

const STUDENT_NAV = [
  ['home', 'Bosh sahifa', Home],
  ['exams', 'Imtihonlar', ClipboardList],
  ['speaking', 'AI ustoz', GraduationCap],
  ['results', 'Natijalarim', Trophy],
  ...(inApp ? [] : [['wallet', 'Hamyon', Wallet]]),
  ['news', 'Yangiliklar', Newspaper],
  ['fikr', 'Taklif va xatolar', MessageSquareText],
];
const TEACHER_NAV = [
  ['t_home', 'Boshqaruv paneli', LayoutDashboard],
  ['t_live', 'Jonli kuzatuv', Activity],
  ['t_results', 'Natijalar', Trophy],
  ['t_groups', 'Guruhlar', BarChart3],
  ['t_mocks', 'Mock va to‘lovlar', CalendarClock],
  ['t_payments', 'To‘lovlar', Banknote],
  ['t_writings', 'Yozma ishlar', PenLine],
  ['t_students', 'O‘quvchilar', Users],
  ['t_questions', 'Savollar bazasi', Database],
  ['t_keys', 'Test yaratish', ListChecks],
  ['t_money', 'Daromadim', Wallet],
  ['t_teachers', 'O‘qituvchilar', UserCog],
  ['news', 'Yangiliklar', Newspaper],
  ['fikr', 'Taklif va xatolar', MessageSquareText],
  ['t_telegram', 'Telegram kanal', Send],
  ['t_plans', 'Narxlar', Wallet],
  ['t_system', 'Tizim va audit', ShieldCheck],
];
// telefonda pastdagi menyu: qisqa nomlar, qolgan bo‘limlar yon menyuda
const TEACHER_TABS = { t_home: 'Bosh', t_live: 'Jonli', t_results: 'Natijalar', t_mocks: 'Mocklar', t_students: 'O‘quvchilar' };
const PARENT_TAB = { mashq: 'speaking', mistakes: 'results', writing: 'exams', pricing: 'wallet', news: 'home', fikr: 'home' };
const ADMIN_ONLY = new Set(['t_teachers', 't_plans', 't_payments', 't_system']);
const teacherNav = (u) => TEACHER_NAV
  .filter(([id]) => (u.is_admin || !ADMIN_ONLY.has(id)) && (id !== 't_plans' || u.is_dev))
  .map(([id, t, I]) => (id === 't_mocks' && !u.is_admin ? [id, 'Fan mocklari', I]
    : id === 't_system' && !u.is_dev ? [id, 'Harakatlar tarixi', I]
    : id === 't_teachers' && u.is_dev ? [id, 'Markazlar va xodimlar', I] : [id, t, I]));
// menyuda yo‘q, boshqa sahifadan ochiladigan bo‘limlar
const TITLES = { mashq: 'Yozma mashq', mistakes: 'Xatolarim', writing: 'Yozma ishlar', pricing: 'Narxlar' };

// Bot ichida ochilganda Telegram imzolangan ma’lumotni manzilga (#tgWebAppData) qo‘yadi
const tgInitData = new URLSearchParams(window.location.hash.slice(1)).get('tgWebAppData');
// bot tugmasi kerakli bo‘limni ochadi: /?page=speaking
const query = new URLSearchParams(window.location.search);
const askedPage = query.get('page');
// Telegram ilovasi to‘liq balandlikda ochiladi; sahifani pastga sudrash uni yopib qo‘ymaydi
const tgEvent = (name, data = {}) => window.TelegramWebviewProxy?.postEvent(name, JSON.stringify(data));
if (tgInitData) { tgEvent('web_app_ready'); tgEvent('web_app_expand'); tgEvent('web_app_setup_swipe_behavior', { allow_vertical_swipe: false }); }
const startPage = (u) => (u.role === 'teacher' ? (['t_keys', 't_money'].includes(askedPage) ? askedPage : 't_home') : ['writing', 'mistakes'].includes(askedPage) || STUDENT_NAV.some(([id]) => id === askedPage) ? askedPage : 'home');
// botdagi «O‘qituvchi bo‘lib kirish» tugmasi: o‘quvchi akkaunti o‘zi ochilib ketmasin, login oynasi chiqsin
const asTeacher = query.get('kirish') === 'ustoz';
const attachTelegram = () => post('/me/telegram/app', { init_data: tgInitData });
const telegramAuth = () => post('/auth/telegram', { init_data: tgInitData, source }).then((r) => { setToken(r.token); return r.user; });

/* Shu akkauntga kirish yo‘llari: login-parol, Google va Telegram */
function Logins({ notify }) {
  const [d, setD] = useState(null);
  const load = () => call('/me/logins').then(setD).catch(() => {});
  useEffect(() => { load(); window.addEventListener('focus', load); return () => window.removeEventListener('focus', load); }, []);
  if (!d) return <Yuk />;
  const google = async (credential) => { try { notify((await post('/me/google', { credential })).message); load(); } catch (e) { notify(e.message, true); } };
  const telegram = async () => { try { window.open((await post('/me/telegram/link', {})).url, '_blank', 'noopener'); } catch (e) { notify(e.message, true); } };
  return (
    <ul className="logins">
      <li><span><b>Login va parol</b><small translate="no">{d.username}</small></span></li>
      {d.google_client_id && <li><span><b>Google</b><small translate="no">{d.google || 'ulanmagan'}</small></span>{!d.google && !tgInitData && <GoogleButton cid={d.google_client_id} onCredential={google} onError={(m) => notify(m, true)} />}</li>}
      {d.bot && <li><span><b>Telegram</b><small translate="no">{d.telegram || 'ulanmagan'}</small></span>{!d.telegram && !tgInitData && <button type="button" className="tgbtn" onClick={telegram}>Botni ochib ulash</button>}</li>}
    </ul>
  );
}

/* O‘quvchi akkauntini o‘zi butunlay o‘chiradi */
function DeleteAccount({ user, notify, onDeleted }) {
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const remove = async () => {
    setBusy(true);
    try { notify((await post('/me/delete', { username: name })).message); onDeleted(); } catch (e) { notify(e.message, true); setBusy(false); }
  };
  return (
    <details className="ochirish">
      <summary>Akkauntni o‘chirish</summary>
      <p>Natijalaringiz, yozma ishlaringiz, yuklagan rasmlaringiz{!inApp && user.balance > 0 ? ' va hamyondagi pulingiz' : ''} butunlay o‘chadi. Qaytarib bo‘lmaydi.</p>
      <label>Tasdiqlash uchun loginingizni yozing: <b translate="no">{user.username}</b>
        <input value={name} autoCapitalize="none" autoComplete="off" onChange={(e) => setName(e.target.value)} /></label>
      <button type="button" className="danger" disabled={busy || name.trim().toLowerCase() !== user.username.toLowerCase()} onClick={remove}>{busy ? 'O‘chirilmoqda…' : 'Butunlay o‘chirish'}</button>
    </details>
  );
}

function PasswordModal({ onClose, notify, onChanged, user, onDeleted }) {
  const [f, setF] = useState({ old_password: '', new_password: '', repeat: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const save = async (e) => {
    e.preventDefault();
    if (f.new_password !== f.repeat) { setErr('Yangi parollar bir xil emas'); return; }
    setBusy(true);
    try {
      const r = await post('/auth/password', { old_password: f.old_password, new_password: f.new_password });
      notify(r.message + '. Boshqa qurilmalardagi sessiyalar yopildi.');
      onChanged?.();
      onClose();
    } catch (e2) {
      setErr(e2.message);
      setBusy(false);
    }
  };
  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal form" onSubmit={save}>
        <Grip onClose={onClose} />
        <h2>Kirish usullari</h2>
        <Logins notify={notify} />
        <h3>Parolni o‘zgartirish</h3>
        <label>Joriy parol<input type="password" required autoComplete="current-password" value={f.old_password} onChange={set('old_password')} /></label>
        <label>Yangi parol (kamida 8 belgi, harf va raqam)<input type="password" required minLength={8} autoComplete="new-password" value={f.new_password} onChange={set('new_password')} /></label>
        <label>Yangi parolni takrorlang<input type="password" required minLength={8} autoComplete="new-password" value={f.repeat} onChange={set('repeat')} /></label>
        {err && <p className="error">{err}</p>}
        <div className="modalbtns">
          <button type="button" className="ghost" onClick={onClose}>Bekor qilish</button>
          <button className="primary" disabled={busy}>{busy ? 'Saqlanmoqda…' : 'Saqlash'}</button>
        </div>
        {user.role === 'student' && <DeleteAccount user={user} notify={notify} onDeleted={onDeleted} />}
        <a className="small" href="/maxfiylik.html" target="_blank" rel="noreferrer">Maxfiylik siyosati</a>
      </form>
    </div>
  );
}

function App() {
  const [pwOpen, setPwOpen] = useState(false);
  const [choiceOpen, setChoiceOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(!!(getToken() || (tgInitData && !asTeacher)));
  const [page, setPage] = useState('home');
  const [attempt, setAttempt] = useState(null); // davom etayotgan imtihon
  const [result, setResult] = useState(null); // ko‘rilayotgan natija
  const [notice, setNotice] = useState(null);
  const [menu, setMenu] = useState(false);
  const [learn, setLearn] = useState(query.has('talk') ? { talk: true } : null); // AI ustoz darhol ochadigan mavzu: { subject, topic } yoki ovozli ustozlar: { talk }

  const notify = useCallback((text, error = false) => setNotice({ text, error }), []);

  // tugallanmagan imtihon bo‘lsa — darhol o‘sha imtihonga qaytariladi (faqat «Yakunlash» orqali chiqiladi)
  const resumeOpen = (u) => {
    if (u?.role !== 'student') return;
    call('/me/attempts')
      .then((list) => { const a = list.find((x) => x.status === 'in_progress'); return a && call('/attempts/' + a.id); })
      .then((a) => { if (a && a.status === 'in_progress') setAttempt(a); })
      .catch(() => {});
  };

  useEffect(() => {
    if (!getToken() && (!tgInitData || asTeacher)) return;
    (getToken() ? call('/auth/me') : telegramAuth())
      .catch((e) => {
        if (!e.status) throw e;       // internet uzildi: akkauntdan chiqarilmaydi
        setToken(null);
        if (!tgInitData || asTeacher) throw e;
        return telegramAuth(); // eski sessiya tugagan bo‘lsa
      })
      .then((u) => {
        if (asTeacher && u.role !== 'teacher') return;      // login oynasi ochiladi
        if (asTeacher && tgInitData) attachTelegram().catch(() => {});
        setUser(u); setPage(startPage(u)); resumeOpen(u);
      })
      .then(() => setBooting(false), (e) => setBooting(e.status ? false : 'uzildi'));
  }, []);

  useEffect(() => {
    const fail = (e) => notify(e.detail, true);
    window.addEventListener('load-error', fail);
    return () => window.removeEventListener('load-error', fail);
  }, [notify]);

  useEffect(() => {
    if (!notice || notice.error) return;
    const t = setTimeout(() => setNotice(null), Math.max(5000, notice.text.length * 90)); // uzun xabarni o‘qib ulgursin
    return () => clearTimeout(t);
  }, [notice]);

  const onAuth = (u) => {
    // bot ichida parol bilan kirildi: bot endi shu akkauntni taniydi
    if (tgInitData) attachTelegram().then((r) => r.message && notify(r.message)).catch((e) => u.role === 'teacher' && notify(e.message, true));
    resumeOpen(u);
    setUser(u); setPage(startPage(u)); window.scrollTo(0, 0);
  };

  const logout = async () => {
    try { await post('/auth/logout'); } catch { /* token allaqachon yaroqsiz */ }
    setToken(null);
    setUser(null);
    setAttempt(null);
    setResult(null);
    setPage('home');
  };

  const nav = (id) => {
    if (id === 'wallet' || id === 'exams') call('/auth/me').then(setUser).catch(() => {});
    const order = (user.role === 'teacher' ? TEACHER_NAV : STUDENT_NAV).map(([x]) => x);
    const at = (x) => order.indexOf(PARENT_TAB[x] || x) + (PARENT_TAB[x] ? 0.5 : 0);      // ichki sahifa bo‘limidan keyin turadi
    setYon(at(id) < at(page) ? -1 : 1);
    setPage(id);
    setResult(null);
    setNotice(null);
    setMenu(false);
    window.scrollTo(0, 0);
  };

  const learnTopic = (t) => { setLearn(t); nav('speaking'); };
  const night = useNight();
  const [retryKind, setRetryKind] = useState('');            // «Xatolarim» qaysi imtihon bilan ochiladi
  const [duel, setDuel] = useState(duelToken ? {} : null);   // do‘st chorlovi: {} — yuklanmoqda
  useEffect(() => {
    if (!duel || !user) return;
    call('/duels/' + encodeURIComponent(duelToken))
      .then((d) => (d.done ? openAttempt(d.done).then(() => setDuel(null)) : setDuel(d)))
      .catch((e) => { setDuel(null); notify(e.message, true); });
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  const [yon, setYon] = useState(1);           // sahifa qaysi tomondan kiradi (harakat.css)
  const [rules, setRules] = useState(null);   // imtihon oldidan qoidalar oynasi
  // shortcut: ilovada pullik imtihon yopiq, Google Play Billing ulansa ochiladi
  const startExam = (body) => (inApp && body.cost?.price ? Promise.resolve(notify('Bu imtihon ilovada hozircha yo‘q.', true))
    : new Promise((resolve) => setRules({ body, resolve })));
  const refreshUser = () => call('/auth/me').then(setUser).catch(() => {});
  const reallyStart = async (body) => {
    try {
      const a = await post('/attempts/start', body);
      if (a.status === 'in_progress') setAttempt(a);
      else setResult(a);
      if (a.paid || a.free_trial) refreshUser();
    } catch (e) {
      notify(e.message, true);
      if (e.status === 402 && !body.mock_id && !inApp) { setPage('wallet'); setResult(null); }
    }
    setDuel(null);
  };

  const openAttempt = async (id) => {
    try {
      const a = await call('/attempts/' + id);
      if (a.status === 'in_progress' && user.role === 'student') setAttempt(a);
      else { setYon(1); setResult(a); window.scrollTo(0, 0); }
    } catch (e) {
      notify(e.message, true);
    }
  };

  if (booting === 'uzildi') return <div className="boot"><div className="nonet"><p>Internet uzilib qoldi, server bilan ulanib bo‘lmadi.</p><button className="primary" onClick={() => window.location.reload()}>Qayta urinish</button></div></div>;
  if (booting) return <div className="boot"><svg viewBox="0 0 36 36" width="36" height="36" aria-label="Yuklanmoqda"><circle cx="18" cy="18" r="15" fill="none" stroke="currentColor" strokeWidth="2.5" /><circle cx="18" cy="18" r="9" fill="currentColor" /></svg></div>;
  if (!user) return <Landing onAuth={onAuth} onTelegram={tgInitData && telegramAuth} teacher={asTeacher} />;

  const rulesModal = rules && (
    <ExamRules
      body={rules.body}
      onCancel={() => { rules.resolve(); setRules(null); }}
      onStart={() => { enterFullscreen(); const r = rules; setRules(null); reallyStart(r.body).then(r.resolve); }}
    />
  );

  if (attempt) {
    return (
      <ExamRunner
        key={attempt.id}
        attempt={attempt}
        onFinish={(r) => { setAttempt(null); setYon(1); setResult({ ...r, yangi: true }); window.scrollTo(0, 0); tebran(true); }}
      />
    );
  }

  const subjKey = user.study_subject + '|' + user.study_subject2;
  const NAV = user.role === 'teacher' ? teacherNav(user) : STUDENT_NAV;
  const tabs = user.role === 'teacher' ? NAV.filter(([id]) => TEACHER_TABS[id]).map(([id, , I]) => [id, TEACHER_TABS[id], I]) : STUDENT_NAV.filter(([id]) => !PARENT_TAB[id]);
  const tab = result ? (user.role === 'teacher' ? 't_results' : 'results') : PARENT_TAB[page] || page;

  return (
    <div className="app">
      <aside className={'sidebar ' + (menu ? 'open' : '')}>
        <Logo sub="DTM, IELTS, HSK, TOPIK" />
        <div className="profile">
          <div className="avatar">{user.name[0]}</div>
          <div><b>{user.name}</b><small>{user.role === 'teacher' ? (user.is_dev ? 'Dasturchi · barcha markazlar' : user.is_admin ? `Bosh admin · ${user.center_name || ''}` : `${user.subject} o‘qituvchisi${user.center_name ? ' · ' + user.center_name : ''}`) : `O‘quvchi${user.study_subject ? ' · ' + user.study_subject : ''}${user.center_name ? ' · ' + user.center_name : ''}${user.group_name ? ' · ' + user.group_name : ''}`}</small></div>
        </div>
        {NAV.map(([id, label, Icon]) => (
          <button key={id} onClick={() => nav(id)} className={'navitem ' + (page === id && !result ? 'active' : '')}>
            <Icon size={18} />{label}
          </button>
        ))}
        <div className="sidebottom">
          {user.role === 'student' && <button className="navitem" onClick={() => { setChoiceOpen(true); setMenu(false); }}><UserCheck size={18} />Universitet va fanlar</button>}
          <button className="navitem" onClick={() => { setPwOpen(true); setMenu(false); }}><KeyRound size={18} />Kirish usullari</button>
          <button className="navitem" onClick={logout}><LogOut size={18} />Chiqish</button>
        </div>
      </aside>
      {menu && <div className="scrim" onClick={() => setMenu(false)} />}
      {pwOpen && <PasswordModal onClose={() => setPwOpen(false)} notify={notify} onChanged={refreshUser} user={user} onDeleted={() => { setPwOpen(false); logout(); }} />}
      {duel?.title && !rules && <DuelInvite duel={duel} onClose={() => setDuel(null)}
        onStart={() => startExam({ duel: duelToken, kind: duel.kind, part: duel.part, cost: duel.cost })} />}
      {/* chorlangan do‘st avval testni ishlab natijasini ko‘radi, fan va markazni keyin tanlaydi */}
      {user.role === 'student' && ((user.needs_setup && !duel && !result) || choiceOpen) && (
        <ChoiceModal user={user} onClose={() => setChoiceOpen(false)}
          onSaved={(u, msg) => { setUser(u); setChoiceOpen(false); notify(msg); }} />
      )}
      {user.role === 'student' && (!user.needs_setup || duel) && !choiceOpen && <SubscribeGate user={user} notify={notify} onLogout={logout} />}

      <main className="main">
        <header>
          <div className="hleft">
            <button className="iconbtn burger" onClick={() => setMenu(!menu)} aria-label="Menyu"><Menu size={20} /></button>
            <div>
              <span className="eyebrow">{user.role === 'teacher' ? (user.is_dev ? 'Barcha markazlar' : user.is_admin ? (user.center_name || 'Bosh admin') : `${user.subject} o‘qituvchisi`) : `Salom, ${user.name.split(' ')[0]}`}</span>
              <h2 key={result ? 'result' : page}>{result ? 'Natija tahlili' : (NAV.find(([id]) => id === page)?.[1] || TITLES[page])}</h2>
            </div>
          </div>
          {user.role === 'student' && user.study_subject && <SubjectSwitch user={user} notify={notify} onSaved={setUser} />}
          <div className="headeruser">
            {user.role === 'student' ? !inApp && <BalanceChip user={user} onClick={() => nav('wallet')} /> : <><span className="live" /> Tizim faol</>}
            <button className="iconbtn" onClick={switchNight} aria-label={night ? 'Kunduzgi rejim' : 'Tungi rejim'} title={night ? 'Kunduzgi rejim' : 'Tungi rejim'}>{night ? <Sun size={20} /> : <Moon size={20} />}</button>
            <div className="avatar small">{user.name[0]}</div>
          </div>
        </header>

        {rulesModal}
        {notice && (
          <div className={'notice ' + (notice.error ? 'err' : '')}>
            {notice.text}
            <button onClick={() => setNotice(null)}>×</button>
          </div>
        )}

        {user.must_change_password && (
          <div className="notice"><span>Siz admin bergan vaqtinchalik parol bilan kirdingiz. Uni o‘zingiz biladigan parolga almashtiring.</span>
            <span><button className="primary sm" onClick={() => setPwOpen(true)}>Parolni o‘zgartirish</button></span></div>
        )}
        <div className="sahifa" style={{ '--yon': yon }}>
        {result ? (
          <ResultView key={result.id} notify={notify} result={result} onLearn={user.role === 'student' ? learnTopic : null} onRetry={() => { setRetryKind(result.kind); nav('mistakes'); }} onBack={() => { setYon(-1); setResult(null); if (user.role === 'student') setPage('results'); }} />
        ) : (
          <>
            {/* key: fan almashsa sahifa yangi fan bilan qaytadan ochiladi */}
            {page === 'home' && <StudentHome key={subjKey} user={user} nav={nav} onChoose={() => setChoiceOpen(true)} onLearn={learnTopic} />}
            {page === 'exams' && <ExamsPage key={subjKey} startExam={startExam} openAttempt={openAttempt} notify={(m, e) => { notify(m, e); refreshUser(); }} user={user} nav={nav} onLearn={learnTopic} />}
            {page === 'results' && <MyResults key={subjKey} openAttempt={openAttempt} resume={openAttempt} user={user} notify={notify} nav={nav} />}
            {page === 'writing' && <StudentWritings key={subjKey} notify={notify} user={user} />}
            {page === 'mistakes' && <MistakesPage key={subjKey} kind={retryKind} notify={notify} onLearn={learnTopic} />}
            {page === 'mashq' && <MashqPage user={user} notify={notify} />}
            {page === 'speaking' && <TutorPage key={user.study_subject} subject={user.study_subject} user={user} setUser={setUser} notify={notify} nav={nav} start={user.needs_setup ? null : learn} onStarted={() => setLearn(null)} />}
            {page === 'pricing' && <PricingPage />}
            {page === 'wallet' && <><WalletPage notify={notify} /><button className="ghost" onClick={() => nav('pricing')}>Hamma narx va tariflar</button></>}

            {page === 'news' && <NewsPage />}
            {page === 'fikr' && <TaklifPage user={user} notify={notify} />}
            {page === 't_home' && <TeacherHome nav={nav} user={user} notify={notify} />}
            {page === 't_live' && <TeacherLive openAttempt={openAttempt} />}
            {page === 't_results' && <TeacherResults openAttempt={openAttempt} notify={notify} />}
            {page === 't_groups' && <GroupsPage nav={nav} notify={notify} />}
            {page === 't_mocks' && <TeacherMocks notify={notify} openAttempt={openAttempt} user={user} />}
            {page === 't_teachers' && user.is_admin && <TeachersAdmin notify={notify} />}
            {page === 't_writings' && <TeacherWritings notify={notify} />}
            {page === 't_students' && <StudentsList user={user} notify={notify} />}
            {page === 't_questions' && <QuestionBank notify={notify} user={user} />}
            {page === 't_keys' && <KeyTestsAdmin notify={notify} />}
            {page === 't_money' && <DaromadPage nav={nav} notify={notify} />}
            {page === 't_plans' && user.is_admin && <PlansEditor notify={notify} />}
            {page === 't_payments' && user.is_admin && <PaymentsAdmin user={user} notify={notify} />}
            {page === 't_system' && user.is_admin && <SystemPage user={user} notify={notify} />}
            {page === 't_telegram' && <TelegramSettings notify={notify} />}
          </>
        )}
        </div>
        <Credit />
      </main>
      <TabBar tabs={tabs} tab={tab} nav={nav} />
    </div>
  );
}

/* Telefondagi pastki menyu: ko‘k belgi bosilgan bo‘limga suriladi */
function TabBar({ tabs, tab, nav }) {
  const ref = useRef(null);
  useLayoutEffect(() => {
    const bar = ref.current;
    const joyla = () => {
      const on = bar.querySelector('.on');
      bar.classList.toggle('belgili', !!on?.offsetWidth);
      if (on) { bar.style.setProperty('--x', `${on.offsetLeft}px`); bar.style.setProperty('--w', `${on.offsetWidth}px`); }
    };
    joyla();
    const raf = requestAnimationFrame(() => bar.classList.add('suriladi'));      // birinchi ochilishda o‘z joyida turadi
    const ro = new ResizeObserver(joyla);      // shrift yuklanishi yoki ekran burilishi
    for (const b of bar.children) ro.observe(b);
    return () => { cancelAnimationFrame(raf); ro.disconnect(); };
  }, [tab, tabs.length]);
  return (
    <nav className="tabbar" aria-label="Asosiy bo‘limlar" ref={ref}>
      {tabs.map(([id, label, Icon]) => (
        <button key={id} className={tab === id ? 'on' : ''} aria-label={label} aria-current={tab === id ? 'page' : undefined} onClick={() => nav(id)}>
          <Icon size={21} /><span>{label}</span>
        </button>
      ))}
    </nav>
  );
}

const root = document.getElementById('root');
startLetters(root);
createRoot(root).render(<App />);
