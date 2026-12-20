import React, { useCallback, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import {
  BarChart3, ClipboardList, CalendarClock, Trophy, PenLine, Wallet, LogOut, GraduationCap, Brain,
  Users, Database, LayoutDashboard, Menu, KeyRound, Activity, UserCog, BookOpen, Send, Tag, Banknote,
} from 'lucide-react';
import './style.css';
import { call, post, getToken, setToken } from './api';
import Landing from './pages/Landing';
import ExamRunner, { ExamRules, enterFullscreen } from './pages/ExamRunner';
import ResultView from './pages/ResultView';
import { StudentHome, ExamsPage, StudentMocks, MyResults, StudentWritings, PricingPage, ChoiceModal, SubscribeGate } from './pages/Student';
import { TeacherHome, TeacherResults, TeacherMocks, TeacherWritings, QuestionBank, PlansEditor, StudentsList } from './pages/Teacher';
import { TeacherLive, TeachersAdmin, TelegramSettings } from './pages/TeacherExtra';
import { WalletPage, PaymentsAdmin, BalanceChip } from './pages/Wallet';

const STUDENT_NAV = [
  ['home', 'Bosh sahifa', BarChart3],
  ['exams', 'Imtihon topshirish', ClipboardList],
  ['mocks', 'Mock imtihonlar', CalendarClock],
  ['results', 'Natijalarim', Trophy],
  ['writing', 'Yozma ishlar', PenLine],
  ['wallet', 'Hamyon', Wallet],
  ['pricing', 'Narxlar', Tag],
];
const TEACHER_NAV = [
  ['t_home', 'Boshqaruv paneli', LayoutDashboard],
  ['t_live', 'Jonli kuzatuv', Activity],
  ['t_results', 'Natijalar', Trophy],
  ['t_mocks', 'Mock va to‘lovlar', CalendarClock],
  ['t_payments', 'To‘lovlar', Banknote],
  ['t_writings', 'Yozma ishlar', PenLine],
  ['t_students', 'O‘quvchilar', Users],
  ['t_questions', 'Savollar bazasi', Database],
  ['t_teachers', 'O‘qituvchilar', UserCog],
  ['t_telegram', 'Telegram kanal', Send],
  ['t_plans', 'Narxlar', Wallet],
];
const ADMIN_ONLY = new Set(['t_teachers', 't_plans', 't_payments']);
const teacherNav = (u) => TEACHER_NAV
  .filter(([id]) => (u.is_admin || !ADMIN_ONLY.has(id)) && (id !== 't_plans' || u.is_dev))
  .map(([id, t, I]) => (id === 't_mocks' && !u.is_admin ? [id, 'Fan mocklari', I]
    : id === 't_teachers' && u.is_dev ? [id, 'Markazlar va xodimlar', I] : [id, t, I]));
const TITLES = Object.fromEntries([...STUDENT_NAV, ...TEACHER_NAV].map(([id, t]) => [id, t]));
TITLES.home = 'Umumiy ko‘rinish';

function PasswordModal({ onClose, notify }) {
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
      onClose();
    } catch (e2) {
      setErr(e2.message);
      setBusy(false);
    }
  };
  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <form className="modal form" onSubmit={save}>
        <h2>Parolni o‘zgartirish</h2>
        <label>Joriy parol<input type="password" required autoComplete="current-password" value={f.old_password} onChange={set('old_password')} /></label>
        <label>Yangi parol (kamida 8 belgi)<input type="password" required minLength={8} autoComplete="new-password" value={f.new_password} onChange={set('new_password')} /></label>
        <label>Yangi parolni takrorlang<input type="password" required minLength={8} autoComplete="new-password" value={f.repeat} onChange={set('repeat')} /></label>
        {err && <p className="error">{err}</p>}
        <div className="modalbtns">
          <button type="button" className="ghost" onClick={onClose}>Bekor qilish</button>
          <button className="primary" disabled={busy}>{busy ? 'Saqlanmoqda…' : 'Saqlash'}</button>
        </div>
      </form>
    </div>
  );
}

function App() {
  const [pwOpen, setPwOpen] = useState(false);
  const [choiceOpen, setChoiceOpen] = useState(false);
  const [user, setUser] = useState(null);
  const [booting, setBooting] = useState(!!getToken());
  const [page, setPage] = useState('home');
  const [attempt, setAttempt] = useState(null); // davom etayotgan imtihon
  const [result, setResult] = useState(null); // ko‘rilayotgan natija
  const [notice, setNotice] = useState(null);
  const [menu, setMenu] = useState(false);

  const notify = useCallback((text, error = false) => setNotice({ text, error }), []);

  useEffect(() => {
    if (!getToken()) return;
    call('/auth/me')
      .then((u) => { setUser(u); setPage(u.role === 'teacher' ? 't_home' : 'home'); })
      .catch(() => setToken(null))
      .finally(() => setBooting(false));
  }, []);

  useEffect(() => {
    if (!notice || notice.error) return;
    const t = setTimeout(() => setNotice(null), 4500);
    return () => clearTimeout(t);
  }, [notice]);

  const onAuth = (u) => {
    setUser(u);
    setPage(u.role === 'teacher' ? 't_home' : 'home');
    window.scrollTo(0, 0);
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
    setPage(id);
    setResult(null);
    setNotice(null);
    setMenu(false);
    window.scrollTo(0, 0);
  };

  const [rules, setRules] = useState(null);   // imtihon oldidan qoidalar oynasi
  const startExam = (body) => new Promise((resolve) => setRules({ body, resolve }));
  const refreshUser = () => call('/auth/me').then(setUser).catch(() => {});
  const reallyStart = async (body) => {
    try {
      const a = await post('/attempts/start', body);
      if (a.status === 'in_progress') setAttempt(a);
      else setResult(a);
      if (a.paid || a.free_trial) refreshUser();
    } catch (e) {
      notify(e.message, true);
      if (e.status === 402 && !body.mock_id) { setPage('wallet'); setResult(null); }
    }
  };

  const openAttempt = async (id) => {
    try {
      const a = await call('/attempts/' + id);
      if (a.status === 'in_progress' && user.role === 'student') setAttempt(a);
      else { setResult(a); window.scrollTo(0, 0); }
    } catch (e) {
      notify(e.message, true);
    }
  };

  if (booting) return <div className="boot"><GraduationCap size={36} /></div>;
  if (!user) return <Landing onAuth={onAuth} />;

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
        onExit={() => {
          setAttempt(null);
          nav('results');
          notify('Javoblaringiz saqlandi. “Natijalarim” bo‘limidan davom ettirasiz — taymer to‘xtamaydi.');
        }}
        onFinish={(r) => { setAttempt(null); setResult(r); window.scrollTo(0, 0); }}
      />
    );
  }

  const NAV = user.role === 'teacher' ? teacherNav(user) : STUDENT_NAV;

  return (
    <div className="app">
      <aside className={'sidebar ' + (menu ? 'open' : '')}>
        <div className="brand">
          <div className="brandicon"><GraduationCap /></div>
          <div><b>DTM PRO <span>AI</span></b><small>DTM · IELTS · MULTILEVEL</small></div>
        </div>
        <div className="profile">
          <div className="avatar">{user.name[0]}</div>
          <div><b>{user.name}</b><small>{user.role === 'teacher' ? (user.is_dev ? 'Dasturchi · barcha markazlar' : user.is_admin ? `Bosh admin · ${user.center_name || ''}` : `${user.subject} o‘qituvchisi${user.center_name ? ' · ' + user.center_name : ''}`) : `O‘quvchi${user.study_subject ? ' · ' + (user.study_subject === 'Tarix' ? 'O‘zbekiston tarixi' : user.study_subject) : ''}${user.center_name ? ' · ' + user.center_name : ''}`}</small></div>
        </div>
        <div className="navlabel">ASOSIY MENYU</div>
        {NAV.map(([id, label, Icon]) => (
          <button key={id} onClick={() => nav(id)} className={'navitem ' + (page === id && !result ? 'active' : '')}>
            <Icon size={18} />{label}
          </button>
        ))}
        <div className="sidebottom">
          {user.role === 'student' && <button className="navitem" onClick={() => { setChoiceOpen(true); setMenu(false); }}><BookOpen size={18} />Fan va o‘qituvchi</button>}
          <button className="navitem" onClick={() => { setPwOpen(true); setMenu(false); }}><KeyRound size={18} />Parolni o‘zgartirish</button>
          <div className="help"><Brain /><b>Bilim sari yo‘l</b><small>Har kuni oz-ozdan — natija albatta keladi.</small></div>
          <button className="navitem" onClick={logout}><LogOut size={18} />Chiqish</button>
        </div>
      </aside>
      {menu && <div className="scrim" onClick={() => setMenu(false)} />}
      {pwOpen && <PasswordModal onClose={() => setPwOpen(false)} notify={notify} />}
      {user.role === 'student' && (user.needs_setup || choiceOpen) && (
        <ChoiceModal user={user} onClose={() => setChoiceOpen(false)}
          onSaved={(u, msg) => { setUser(u); setChoiceOpen(false); notify(msg); }} />
      )}
      {user.role === 'student' && !user.needs_setup && !choiceOpen && <SubscribeGate user={user} notify={notify} />}

      <main className="main">
        <header>
          <div className="hleft">
            <button className="iconbtn burger" onClick={() => setMenu(!menu)} aria-label="Menyu"><Menu size={20} /></button>
            <div>
              <span className="eyebrow">{user.role === 'teacher' ? 'O‘QITUVCHI PANELI' : 'DTM TAYYORGARLIK PLATFORMASI'}</span>
              <h2>{result ? 'Natija tahlili' : (NAV.find(([id]) => id === page)?.[1] || TITLES[page])}</h2>
            </div>
          </div>
          <div className="headeruser">
            {user.role === 'student' ? <BalanceChip user={user} onClick={() => nav('wallet')} /> : <><span className="live" /> Tizim faol</>}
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

        {result ? (
          <ResultView result={result} onBack={() => { setResult(null); if (user.role === 'student') setPage('results'); }} />
        ) : (
          <>
            {page === 'home' && <StudentHome user={user} nav={nav} onChoose={() => setChoiceOpen(true)} />}
            {page === 'exams' && <ExamsPage startExam={startExam} user={user} nav={nav} />}
            {page === 'mocks' && <StudentMocks startExam={startExam} openAttempt={openAttempt} notify={(m, e) => { notify(m, e); refreshUser(); }} user={user} nav={nav} />}
            {page === 'results' && <MyResults openAttempt={openAttempt} resume={openAttempt} />}
            {page === 'writing' && <StudentWritings notify={notify} user={user} />}
            {page === 'pricing' && <PricingPage />}
            {page === 'wallet' && <WalletPage key={page} notify={notify} />}

            {page === 't_home' && <TeacherHome nav={nav} user={user} />}
            {page === 't_live' && <TeacherLive openAttempt={openAttempt} />}
            {page === 't_results' && <TeacherResults openAttempt={openAttempt} notify={notify} />}
            {page === 't_mocks' && <TeacherMocks notify={notify} openAttempt={openAttempt} user={user} />}
            {page === 't_teachers' && user.is_admin && <TeachersAdmin notify={notify} />}
            {page === 't_writings' && <TeacherWritings notify={notify} />}
            {page === 't_students' && <StudentsList user={user} notify={notify} />}
            {page === 't_questions' && <QuestionBank notify={notify} user={user} />}
            {page === 't_plans' && user.is_admin && <PlansEditor notify={notify} />}
            {page === 't_payments' && user.is_admin && <PaymentsAdmin user={user} notify={notify} />}
            {page === 't_telegram' && <TelegramSettings notify={notify} />}
          </>
        )}
      </main>
    </div>
  );
}

createRoot(document.getElementById('root')).render(<App />);
