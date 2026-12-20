import React, { useEffect, useState } from 'react';
import {
  ClipboardList, Languages, FlaskConical, Dna, Trophy, Target, Hourglass, PenLine, Brain, Play, Check, Globe2, Paperclip, X,
  Building2, BookOpen, UserCheck, SlidersHorizontal, Send, ExternalLink, RefreshCw, Wallet, Gift, Sigma, Atom, Landmark,
} from 'lucide-react';

const SUBJECT_ICON = {
  Kimyo: [FlaskConical, 'orange'], Biologiya: [Dna, 'green'], Matematika: [Sigma, 'indigo'], Fizika: [Atom, 'purple'],
  Tarix: [Landmark, 'orange'], 'Ona tili': [BookOpen, 'green'],
};
import { AutoEstimate, WritingFiles, readFile } from './English';
import { call, post, put } from '../api';
import { Badge, Bar, Empty, Stat, fmtDate, fmtMoney, levelTone, KIND, STATE, PartPick, PART_LABEL, ml75, AnswerSheet } from '../ui';

export function PairSelect({ pairs, value, onChange }) {
  const dirs = pairs.filter((p) => p.group === 'direction');
  const other = pairs.filter((p) => p.group !== 'direction');
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)}>
      <optgroup label="Oliy ta’lim yo‘nalishlari">
        {dirs.map((p) => <option key={p.value} value={p.value} disabled={!p.available}>{p.directions.join(' / ')} — {p.label}{p.available ? '' : ' (savollar yetarli emas)'}</option>)}
      </optgroup>
      {other.length > 0 && <optgroup label="Boshqa fan juftliklari">{other.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}</optgroup>}
    </select>
  );
}

const MANDATORY = ['Ona tili', 'Matematika', 'Tarix'];
const subjLabel = (s) => (s === 'Tarix' ? 'O‘zbekiston tarixi' : s);

/* O‘quvchi: o‘quv markazi → fan → o‘qituvchi tanlovi */
export function ChoiceModal({ user, onSaved, onClose }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [f, setF] = useState({ center_id: user.center_id || '', subject: user.study_subject || '', teacher_id: user.teacher_id || '' });
  useEffect(() => {
    call('/choices').then((x) => {
      setD(x);
      setF((cur) => (cur.center_id || !x.centers.length ? cur : { ...cur, center_id: String(x.centers[0].id) }));
    }).catch((e) => setErr(e.message));
  }, []);
  const teachers = (d?.teachers || []).filter((t) => t.subject === f.subject && t.center_id === Number(f.center_id));
  // tanlov o‘zgarsa eski «tanlang» xatosi yo‘qoladi
  useEffect(() => { if (d) setErr(''); }, [f.center_id, f.subject, f.teacher_id]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (f.teacher_id && d && !teachers.some((t) => t.id === Number(f.teacher_id))) setF((x) => ({ ...x, teacher_id: '' })); }, [f.subject, f.center_id, d]); // eslint-disable-line react-hooks/exhaustive-deps
  const save = async (e) => {
    e.preventDefault();
    if (!f.center_id) { setErr('O‘quv markazini tanlang'); return; }
    if (!f.subject) { setErr('Fanni tanlang'); return; }
    setBusy(true); setErr('');
    try {
      const r = await put('/me/choice', { subject: f.subject, center_id: Number(f.center_id), teacher_id: f.teacher_id ? Number(f.teacher_id) : null });
      onSaved(r.user, r.message);
    } catch (er) { setErr(er.message); }
    setBusy(false);
  };
  return (
    <div className="modalbg">
      <form className="modal choicemodal" onSubmit={save}>
        <h2>{user.needs_setup ? 'Xush kelibsiz! Keling, sozlab olamiz' : 'Fan, markaz va o‘qituvchi'}</h2>
        <p className="muted">Tanlovingizga qarab imtihonlar, mocklar va yozma ishlar sizning faningiz bo‘yicha ko‘rsatiladi. Tanlagan o‘qituvchingiz natijalaringizni ko‘radi va yozma ishlaringizni tekshiradi.</p>
        {!d && !err && <p className="muted">Yuklanmoqda…</p>}
        {d && (
          <div className="form">
            <label><span className="lbl"><Building2 size={15} /> 1. O‘qiyotgan o‘quv markazim</span></label>
            <div className="subjpick">
              {d.centers.map((c) => (
                <button type="button" key={c.id} className={String(f.center_id) === String(c.id) ? 'on' : ''} onClick={() => setF({ ...f, center_id: String(c.id) })}>{c.name}{c.city ? ' · ' + c.city : ''}</button>
              ))}
            </div>
            <label><span className="lbl"><BookOpen size={15} /> 2. Asosiy fanim</span></label>
            <div className="subjpick">
              {d.subjects.map((s) => (
                <button type="button" key={s.value} className={f.subject === s.value ? 'on' : ''} onClick={() => setF({ ...f, subject: s.value })}>{s.label}</button>
              ))}
            </div>
            <label><span className="lbl"><UserCheck size={15} /> 3. O‘qituvchim</span>
              <select value={f.teacher_id} onChange={(e) => setF({ ...f, teacher_id: e.target.value })} disabled={!f.subject}>
                <option value="">{!f.subject ? 'avval fanni tanlang' : teachers.length ? '— o‘qituvchisiz —' : 'bu fan bo‘yicha o‘qituvchi hali yo‘q'}</option>
                {teachers.map((t) => <option key={t.id} value={t.id}>{t.name}{t.center_name ? ' · ' + t.center_name : ''}</option>)}
              </select></label>
          </div>
        )}
        {err && <p className="error">{err}</p>}
        <div className="modalbtns">
          {!user.needs_setup && <button type="button" className="ghost" onClick={onClose}>Bekor qilish</button>}
          <button className="primary" disabled={busy || !d}>{busy ? 'Saqlanmoqda…' : 'Saqlash va davom etish'}</button>
        </div>
      </form>
    </div>
  );
}

/* «Mening fanim» / «Hammasi» filtri */
function SubjectFilter({ user, all, setAll }) {
  if (!user?.study_subject) return null;
  return (
    <div className="subjfilter">
      <SlidersHorizontal size={15} />
      <button className={!all ? 'on' : ''} onClick={() => setAll(false)}>{subjLabel(user.study_subject)} bo‘yicha</button>
      <button className={all ? 'on' : ''} onClick={() => setAll(true)}>Hammasi</button>
    </div>
  );
}
const mockMatches = (m, subj) => !subj || (m.subjects || []).includes(subj);

export function useLoad(fn, deps = []) {
  const [data, setData] = useState(null);
  const [err, setErr] = useState('');
  const reload = () => fn().then(setData).catch((e) => setErr(e.message));
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { reload(); }, deps);
  return [data, reload, err];
}

export function StudentHome({ user, nav, onChoose }) {
  const [sum] = useLoad(() => call('/me/summary'));
  const [mocks] = useLoad(() => call('/mocks'));
  const [rasch] = useLoad(() => call('/rasch/me'));
  const open = (mocks || []).filter((m) => (m.state === 'open' || m.state === 'upcoming') && mockMatches(m, user.study_subject)).slice(0, 3);

  return (
    <>
      <section className="hero">
        <div>
          <h1>Bugun bir qadam oldinga</h1>
          <p>{user.study_subject
            ? `${subjLabel(user.study_subject)} bo‘yicha imtihonlar va mocklar siz uchun tanlab ko‘rsatiladi. Amaliy rejimda natija darhol, rejalashtirilgan mockda — e’lon qilingan kuni.`
            : 'DTM mock, IELTS, Multilevel yoki fan mockini tanlang. Amaliy rejimda natija darhol, rejalashtirilgan mockda — e’lon qilingan kuni.'}</p>
          <button className="lightbtn" onClick={() => nav('exams')}>Imtihon tanlash</button>
        </div>
        <div className="heroart">
          <AnswerSheet rows={6} cols={2} filled={9} mini animate={false} />
        </div>
      </section>

      <div className="mysetup">
        <div><BookOpen size={18} /><span>Fanim</span><b>{user.study_subject ? subjLabel(user.study_subject) : 'tanlanmagan'}</b></div>
        <div><UserCheck size={18} /><span>O‘qituvchim</span><b>{user.teacher_name || '—'}</b></div>
        <div><Building2 size={18} /><span>O‘quv markazi</span><b>{user.center_name || '—'}</b></div>
        <button className="ghost sm" onClick={onChoose}>O‘zgartirish</button>
      </div>

      <div className="stats">
        <Stat icon={ClipboardList} label="Topshirilgan imtihonlar" value={sum?.attempts ?? '…'} />
        <Stat icon={Target} tone="green" label="O‘rtacha natija" value={sum?.average != null ? sum.average + '%' : '—'} />
        <Stat icon={Hourglass} tone="amber" label="Natija kutilmoqda" value={sum?.awaiting_results ?? '…'} hint="rejalashtirilgan mocklar" />
        <Stat icon={PenLine} tone="orange" label="Tekshiruvdagi yozma ishlar" value={sum?.pending_writings ?? '…'} />
      </div>

      <div className="twocol">
        <div className="panel">
          <div className="panelhead"><h3>Yaqin mocklar</h3><button className="link" onClick={() => nav('mocks')}>Barchasi</button></div>
          {open.length ? open.map((m) => (
            <div className="minirow" key={m.id}>
              <div>
                <b>{m.title}</b>
                <p>{fmtDate(m.starts_at)} · Natija: {fmtDate(m.results_at)}</p>
              </div>
              <Badge color={STATE[m.state][1]}>{m.registered ? (m.paid ? 'Yozilgansiz' : 'To‘lov kutilmoqda') : STATE[m.state][0]}</Badge>
            </div>
          )) : <Empty>Ochiq mock yo‘q.</Empty>}
        </div>
        <div className="panel">
          <h3>So‘nggi natijalar dinamikasi</h3>
          {sum?.trend?.length ? (
            <div className="trend">
              {sum.trend.map((t) => (
                <div key={t.id} className="trendbar" title={`${t.title}: ${t.percent}%`}>
                  <i style={{ height: Math.max(4, t.percent) + '%' }} />
                  <small>{Math.round(t.percent)}</small>
                </div>
              ))}
            </div>
          ) : <Empty>Birinchi imtihonni topshiring — natijalar shu yerda grafikda ko‘rinadi.</Empty>}
        </div>
      </div>

      <div className="info">
        <div>
          <h3>Rasch modeli bo‘yicha ball</h3>
          <p>{rasch?.available ? `Oxirgi imtihon (${rasch.attempt_title}): ${String(rasch.ball).replace('.', ',')} / 75 ball — ${rasch.grade} (θ = ${rasch.theta}). ${rasch.note}` : rasch?.message || 'Ma’lumot yig‘ilmoqda…'}</p>
        </div>
        <Brain size={34} />
      </div>
    </>
  );
}

export function ExamsPage({ startExam, user, nav }) {
  const [f] = useLoad(() => call('/formats'));
  const [w, reloadW] = useLoad(() => call('/wallet'));
  // narx yorlig‘i: bepul / bepul sinov / X so‘m
  const cost = (kind, part = 'full') => {
    if (!w) return null;
    if (!w.practice_paid) return { label: 'bepul', price: 0 };
    const p = w.prices[kind] || {};
    const price = (kind === 'ielts' || kind === 'cefr' || kind === 'dtm') ? (p[part] ?? p.full) : p.full;
    if (!price) return { label: 'bepul', price: 0 };
    if (w.free_left > 0) return { label: 'bepul sinov', price: 0, free: true };
    return { label: fmtMoney(price), price, short: w.balance < price };
  };
  const btn = (key, kind, part) => {
    const c = cost(kind, part);
    return <>{busy === key ? 'Tayyorlanmoqda…' : 'Boshlash'}{c && busy !== key && <small className={'btnprice' + (c.short ? ' short' : '')}> · {c.label}</small>}</>;
  };
  const [pair, setPair] = useState('Kimyo|Biologiya');
  const [all, setAll] = useState(false);
  const subj = all ? '' : (user?.study_subject || '');
  useEffect(() => {
    if (!f || !user?.study_subject) return;
    const s = user.study_subject;
    const best = f.dtm.pairs.find((p) => p.available && p.group === 'direction' && p.value.split('|')[0] === s)
      || f.dtm.pairs.find((p) => p.available && p.value.split('|').includes(s));
    if (best) setPair(best.value);
  }, [f, user?.study_subject]);
  const [dtmPart, setDtmPart] = useState('full');
  const [dtmSubj, setDtmSubj] = useState('');
  const [module, setModule] = useState('academic');
  const [ieltsPart, setIeltsPart] = useState('full');
  const [cefrPart, setCefrPart] = useState('full');
  const [busy, setBusy] = useState('');
  const go = async (body, key) => { setBusy(key); await startExam({ ...body, cost: cost(body.kind, body.part) }); setBusy(''); reloadW(); };

  if (!f) return <p className="muted">Yuklanmoqda…</p>;
  const isEng = !subj || subj === 'Ingliz tili';
  const showDtm = !subj || MANDATORY.includes(subj) || f.dtm.pairs.some((p) => p.value.split('|').includes(subj));
  const subjMocks = f.subject.subjects.filter((s) => !subj || s.value === subj);
  return (
    <>
      <SubjectFilter user={user} all={all} setAll={setAll} />
      {w && w.practice_paid ? (
        <div className="walletstrip">
          <span><Wallet size={16} /> Hamyon: <b>{Number(w.balance).toLocaleString('ru-RU').replace(/,/g, ' ')} so‘m</b></span>
          {w.free_left > 0 && <span className="freechip"><Gift size={14} /> {w.free_left} ta bepul sinov</span>}
          <span className="muted">Har bir imtihon narxi boshlanganda hamyondan yechiladi. Natija va xatolar tahlili darhol ko‘rinadi.</span>
          <button className="primary sm" onClick={() => nav?.('wallet')}>Hamyonni to‘ldirish</button>
        </div>
      ) : <p className="muted">Amaliy rejim — natija va xatolar tahlili darhol ko‘rinadi. Rejalashtirilgan (reytingli) mocklar “Mock imtihonlar” bo‘limida.</p>}
      {subj && !isEng && !subjMocks.length && (
        <div className="info slim"><div><b>{subjLabel(subj)} bo‘yicha alohida fan mocki hali tayyor emas</b><p>Hozircha DTM mockda shu fan qatnashgan yo‘nalishni tanlang. O‘qituvchingiz savollarni yuklashi bilan fan mocki shu yerda paydo bo‘ladi.</p></div></div>
      )}
      <div className="examgrid">
        {showDtm && <div className="examcard wide2">
          <div className="featureicon purple"><ClipboardList /></div>
          <div className="ecbody">
            <h3>DTM test</h3>
            {(() => {
              const parts = f.dtm.parts || [{ value: 'full', label: 'To‘liq DTM', questions: f.dtm.questions, duration: f.dtm.duration, max_score: f.dtm.max_score }];
              const cur = parts.find((x) => x.value === dtmPart) || parts[0];
              const singles = f.dtm.single_subjects || [];
              const one = dtmSubj || (singles.find((x) => x.value === subj) || singles[0])?.value || '';
              return <>
                <div className="partpick">
                  {parts.map((x) => <button type="button" key={x.value} className={dtmPart === x.value ? 'on' : ''} onClick={() => setDtmPart(x.value)}>{x.label}</button>)}
                </div>
                <p>{cur.questions} savol · {cur.duration >= 120 ? cur.duration / 60 + ' soat' : cur.duration + ' daqiqa'} · maksimal {cur.max_score} ball</p>
                {dtmPart === 'full' && <>
                  <div className="blockchips">
                    {f.dtm.blocks.map((b) => <span key={b.name}>{b.name}: {b.count} × {String(b.weight).replace('.', ',')}</span>)}
                  </div>
                  <label className="inline">Yo‘nalish (1-fan + 2-fan):
                    <PairSelect pairs={f.dtm.pairs} value={pair} onChange={setPair} />
                  </label>
                  <small className="muted">Yo‘nalishni tanlang — imtihon shu yo‘nalishning ikki mutaxassislik fani bo‘yicha tuziladi. Ro‘yxatda yo‘q bo‘lsa, «Boshqa fan juftliklari»dan tanlang.</small>
                </>}
                {dtmPart === 'majburiy' && <div className="blockchips">
                  {f.dtm.blocks.slice(0, 3).map((b) => <span key={b.name}>{b.name}: {b.count} × {String(b.weight).replace('.', ',')}</span>)}
                </div>}
                {dtmPart === 'fan' && <label className="inline">Fan:
                  <select value={one} onChange={(e) => setDtmSubj(e.target.value)}>
                    {singles.map((x) => <option key={x.value} value={x.value}>{x.label}</option>)}
                  </select>
                </label>}
                {dtmPart === 'fan' && <small className="muted">Tanlangan fandan DTM uslubidagi 30 ta savol, har biri 3,1 ball.</small>}
              </>;
            })()}
          </div>
          <button className="primary" disabled={!!busy || (dtmPart === 'fan' && !(f.dtm.single_subjects || []).length)}
            onClick={() => go(dtmPart === 'full' ? { kind: 'dtm', pair, part: 'full' }
              : dtmPart === 'majburiy' ? { kind: 'dtm', part: 'majburiy' }
              : { kind: 'dtm', part: 'fan', subject: dtmSubj || ((f.dtm.single_subjects || []).find((x) => x.value === subj) || (f.dtm.single_subjects || [])[0])?.value }, 'dtm')}>
            <Play size={15} /> {btn('dtm', 'dtm', dtmPart)}</button>
        </div>}

        {f.ielts && isEng && (
          <div className="examcard">
            <div className="featureicon purple"><Globe2 /></div>
            <div className="ecbody">
              <h3>IELTS</h3>
              <p>{ieltsPart === 'full' ? `${f.ielts.listening} Listening + ${f.ielts.reading} Reading savol + Writing Task 1, 2 · ${f.ielts.duration} daqiqa`
                : ieltsPart === 'writing' ? 'Writing Task 1 + Task 2 · 60 daqiqa' : `Faqat ${PART_LABEL[ieltsPart]} · ${ieltsPart === 'listening' ? 30 : 60} daqiqa`}</p>
              <PartPick value={ieltsPart} onChange={setIeltsPart} disabled={[...(!f.ielts.listening ? ['listening', 'full'] : []), ...(!f.ielts.reading ? ['reading', 'full'] : [])]} />
              <label className="inline">Modul:
                <select value={module} onChange={(e) => setModule(e.target.value)}>
                  {f.ielts.modules.map((m) => <option key={m.value} value={m.value}>{m.label}</option>)}
                </select>
              </label>
              <div className="levels">{f.ielts.sections.map((l) => <span key={l}>{l}</span>)}<span>Band 0–9</span></div>
            </div>
            <button className="primary" disabled={!!busy || (ieltsPart === 'full' && !f.ielts.available)} onClick={() => go({ kind: 'ielts', subject: module, part: ieltsPart }, 'ielts')}><Play size={15} /> {btn('ielts', 'ielts', ieltsPart)}</button>
          </div>
        )}

        {isEng && <div className="examcard">
          <div className="featureicon teal"><Languages /></div>
          <div className="ecbody">
            <h3>Multilevel · Ingliz tili</h3>
            <p>{cefrPart === 'full' ? `${(f.cefr.sections || ['Writing']).join(' · ')} · ${f.cefr.duration} daqiqa · 75 ballik shkala` : `Faqat ${PART_LABEL[cefrPart]}`}</p>
            <PartPick value={cefrPart} onChange={setCefrPart} disabled={(f.cefr.sections || []).includes('Listening') ? [] : ['listening', 'reading']} />
            <div className="levels">{f.cefr.levels.map((l) => <span key={l}>{l}</span>)}</div>
          </div>
          <button className="primary" disabled={!!busy || (cefrPart !== 'writing' && !f.cefr.available)} onClick={() => go({ kind: 'cefr', part: cefrPart }, 'cefr')}><Play size={15} /> {btn('cefr', 'cefr', cefrPart)}</button>
        </div>}

        {subjMocks.map((s) => (
          <div className="examcard" key={s.value}>
            {(() => { const [Ic, tone] = SUBJECT_ICON[s.value] || [ClipboardList, 'purple']; return <div className={'featureicon ' + tone}><Ic /></div>; })()}
            <div className="ecbody">
              <h3>{s.label} fan mocki</h3>
              <p>{f.subject.questions} savol · {f.subject.duration} daqiqa · Milliy sertifikat uslubi</p>
              <div className="levels">{f.subject.grades.map((l) => <span key={l}>{l}</span>)}</div>
            </div>
            <button className="primary" disabled={!!busy || !s.available} onClick={() => go({ kind: 'subject', subject: s.value }, s.value)}><Play size={15} /> {btn(s.value, 'subject')}</button>
          </div>
        ))}
      </div>
    </>
  );
}

export function RankingModal({ mockId, onClose, openAttempt }) {
  const [d, setD] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => { call(`/mocks/${mockId}/ranking`).then(setD).catch((e) => setErr(e.message)); }, [mockId]);
  return (
    <div className="modalbg" onMouseDown={(e) => e.target === e.currentTarget && onClose()}>
      <div className="modal widemodal">
        <h2>Reyting{d && ': ' + d.mock.title}</h2>
        {err && <p className="error">{err}</p>}
        {d && (d.rows.length ? (
          <div className="tablewrap">
            <table className="table">
              <thead><tr><th>#</th><th>O‘quvchi</th><th>Guruh</th><th>Ball</th><th>Foiz</th><th>Daraja</th><th>Rasch (75)</th>{openAttempt && <th></th>}</tr></thead>
              <tbody>
                {d.rows.map((r) => (
                  <tr key={r.id} className={r.me ? 'me' : ''}>
                    <td><b>{r.rank <= 3 ? ['🥇', '🥈', '🥉'][r.rank - 1] : r.rank}</b></td>
                    <td>{r.name}{r.me && ' (siz)'}</td>
                    <td>{r.group_name || '—'}</td>
                    <td>{d.mock.kind === 'cefr' ? <><b>{ml75(r.percent)}</b> / 75</> : <><b>{String(r.score).replace('.', ',')}</b> / {String(r.max_score).replace('.', ',')}</>}</td>
                    <td>{r.percent}%</td>
                    <td><Badge color={levelTone(d.mock.kind, r.level)}>{r.level}</Badge></td>
                    <td>{r.rasch_ball != null && d.mock.kind === 'subject' ? <><b>{String(r.rasch_ball).replace('.', ',')}</b> <Badge color="teal">{r.rasch_grade}</Badge></> : '—'}</td>
                    {openAttempt && <td><button className="link" onClick={() => { onClose(); openAttempt(r.id); }}>Ko‘rish</button></td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <Empty>Hali hech kim topshirmagan.</Empty>)}
        <div className="modalbtns"><button className="ghost" onClick={onClose}>Yopish</button></div>
      </div>
    </div>
  );
}

export function StudentMocks({ startExam, openAttempt, notify, user, nav }) {
  const [mocks, reload] = useLoad(() => call('/mocks'));
  const [rank, setRank] = useState(null);
  const [all, setAll] = useState(false);
  const register = async (m) => {
    try { notify((await post(`/mocks/${m.id}/register`)).message); reload(); } catch (e) { notify(e.message, true); }
  };
  const pay = async (m) => {
    if (!window.confirm(`«${m.title}» uchun hamyondan ${fmtMoney(m.price)} yechilsinmi?`)) return;
    try { notify((await post(`/mocks/${m.id}/pay`)).message); reload(); } catch (e) { notify(e.message, true); if (e.status === 402) nav?.('wallet'); }
  };
  if (!mocks) return <p className="muted">Yuklanmoqda…</p>;
  return (
    <>
      <SubjectFilter user={user} all={all} setAll={setAll} />
      <p className="muted">Rejalashtirilgan mocklar bir marta topshiriladi. Natija va reyting “Natija e’lon qilinadi” sanasida ochiladi.</p>
      {!mocks.some((m) => all || mockMatches(m, user?.study_subject)) && <Empty>Faningiz bo‘yicha rejalashtirilgan mock hozircha yo‘q. «Hammasi» tugmasi bilan barcha mocklarni ko‘ring.</Empty>}
      <div className="mocklist">
        {mocks.filter((m) => all || mockMatches(m, user?.study_subject)).map((m) => {
          const done = m.attempt?.status === 'submitted';
          const inprog = m.attempt?.status === 'in_progress';
          return (
            <div className="mockitem" key={m.id}>
              <div className="mihead">
                <Badge color={KIND[m.kind].color}>{KIND[m.kind].label}</Badge>{m.part_label && m.part !== 'full' && <> <Badge color="amber">{m.part_label}</Badge></>}
                <Badge color={STATE[m.state][1]}>{STATE[m.state][0]}</Badge>
              </div>
              <h3>{m.title}</h3>
              <dl>
                <dt>Boshlanadi</dt><dd>{fmtDate(m.starts_at)}</dd>
                <dt>Tugaydi</dt><dd>{fmtDate(m.ends_at)}</dd>
                <dt>Natija e’lon qilinadi</dt><dd><b>{fmtDate(m.results_at)}</b></dd>
                <dt>Davomiyligi</dt><dd>{m.duration} daqiqa</dd>
                <dt>Narxi</dt><dd>{fmtMoney(m.price)}</dd>
              </dl>
              <div className="miactions">
                {done ? (
                  <>
                    <span className="okline"><Check size={15} /> Topshirdingiz</span>
                    <button className="ghost sm" onClick={() => openAttempt(m.attempt.id)}>Natija</button>
                    {m.state === 'results' && <button className="ghost sm" onClick={() => setRank(m.id)}>Reyting</button>}
                  </>
                ) : !m.registered ? (
                  m.state === 'waiting_results' || m.state === 'results'
                    ? <span className="muted">Muddati tugagan</span>
                    : <button className="primary sm" onClick={() => register(m)}>Ro‘yxatdan o‘tish</button>
                ) : !m.paid ? (
                  m.state === 'waiting_results' || m.state === 'results'
                    ? <span className="muted">Muddati tugagan</span>
                    : <><button className="primary sm" onClick={() => pay(m)}><Wallet size={14} /> Hamyondan to‘lash · {fmtMoney(m.price)}</button>
                      <small className="muted">yoki administratorga naqd to‘lang</small></>
                ) : m.state === 'upcoming' ? (
                  <span className="okline"><Check size={15} /> Yozilgansiz — {fmtDate(m.starts_at)} da ochiladi</span>
                ) : m.state === 'open' ? (
                  <button className="primary sm" onClick={() => startExam({ mock_id: m.id, kind: m.kind, part: m.part })}><Play size={14} /> {inprog ? 'Davom ettirish' : 'Boshlash'}</button>
                ) : <span className="muted">Muddati tugagan</span>}
              </div>
            </div>
          );
        })}
      </div>
      {rank && <RankingModal mockId={rank} onClose={() => setRank(null)} />}
    </>
  );
}

export function MyResults({ openAttempt, resume }) {
  const [rows] = useLoad(() => call('/me/attempts'));
  if (!rows) return <p className="muted">Yuklanmoqda…</p>;
  if (!rows.length) return <Empty>Hali imtihon topshirmagansiz.</Empty>;
  return (
    <div className="panel">
      <div className="tablewrap">
        <table className="table">
          <thead><tr><th>Imtihon</th><th>Sana</th><th>Natija</th><th>Daraja</th><th></th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><b>{r.title}</b><br /><small className="muted">{r.mock_id ? 'Rejalashtirilgan mock' : 'Amaliy'}</small></td>
                <td>{fmtDate(r.submitted_at || r.started_at)}</td>
                <td>
                  {r.status === 'in_progress' ? <Badge color="amber">Davom etmoqda</Badge>
                    : r.hidden ? <span className="muted">E’lon: {fmtDate(r.results_at)}{r.estimate && <><br />Taxminiy Rasch: <b>{String(r.estimate.ball).replace('.', ',')}</b> / 75 ({r.estimate.grade})</>}</span>
                      : <div className="cellbar"><b>{r.kind === 'dtm' ? `${String(r.score).replace('.', ',')} / ${String(r.max_score).replace('.', ',')}` : r.kind === 'ielts' ? `Band ${String(r.score).replace('.', ',')}` : r.kind === 'cefr' ? `${ml75(r.percent)} / 75` : r.percent + '%'}</b><Bar value={r.percent} /></div>}
                </td>
                <td>{r.level && !r.hidden ? <Badge color={levelTone(r.kind, r.level)}>{r.level}</Badge> : '—'}</td>
                <td>
                  {r.status === 'in_progress'
                    ? <button className="primary sm" onClick={() => resume(r.id)}>Davom ettirish</button>
                    : <button className="ghost sm" onClick={() => openAttempt(r.id)}>{r.hidden ? 'Holat' : 'Tahlil'}</button>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const SUBJECTS = [['Ona tili', 'Ona tili'], ['Adabiyot', 'Adabiyot'], ['Ingliz tili', 'Ingliz tili'], ['Tarix', 'O‘zbekiston tarixi'],
  ['Matematika', 'Matematika'], ['Fizika', 'Fizika'], ['Kimyo', 'Kimyo'], ['Biologiya', 'Biologiya']];

function WritingPractice({ notify, onSent }) {
  const [prompts] = useLoad(() => call('/writing/prompts'));
  const [pid, setPid] = useState('');
  const [text, setText] = useState('');
  const [started, setStarted] = useState(null);
  const [now, setNow] = useState(Date.now());
  const [busy, setBusy] = useState(false);
  const [res, setRes] = useState(null);
  useEffect(() => { if (!started) return undefined; const t = setInterval(() => setNow(Date.now()), 1000); return () => clearInterval(t); }, [started]);
  const p = (prompts || []).find((x) => x.id === pid);
  const words = text.trim() ? text.trim().split(/\s+/).length : 0;
  const el = started ? Math.floor((now - started) / 1000) : 0;
  const over = p && el > p.minutes * 60;
  const groups = Array.from(new Set((prompts || []).map((x) => x.group)));
  const send = async () => {
    setBusy(true);
    try {
      const r = await post('/writings', { subject: 'Ingliz tili', title: p.prompt, body: text, exam: p.exam, task: p.task, min_words: p.min_words });
      setRes(r.auto); setText(''); setStarted(null); notify(r.message); onSent();
    } catch (e) { notify(e.message, true); }
    setBusy(false);
  };
  return (
    <div className="panel">
      <h3>Writing mashqi (IELTS / Multilevel)</h3>
      <p className="muted">Topshiriqni tanlang — taymer ishga tushadi. Yozib bo‘lgach darhol taxminiy band / ball va maslahatlar chiqadi, so‘ng o‘qituvchi tekshiradi.</p>
      <div className="form narrow">
        <label>Topshiriq<select value={pid} onChange={(e) => { setPid(e.target.value); setStarted(e.target.value ? Date.now() : null); setRes(null); }}>
          <option value="">— tanlang —</option>
          {groups.map((g) => (
            <optgroup key={g} label={g}>
              {prompts.filter((x) => x.group === g).map((x) => <option key={x.id} value={x.id}>{x.prompt.split('\n')[0].slice(0, 90)}…</option>)}
            </optgroup>
          ))}
        </select></label>
        {p && (
          <>
            <RichTextBox text={p.prompt} />
            <textarea rows={14} value={text} onChange={(e) => setText(e.target.value)} placeholder="Write your answer here…" spellCheck={false}
              onPaste={(e) => { e.preventDefault(); notify('Mashqda matnni o‘zingiz yozing — tashqaridan qo‘yib bo‘lmaydi.', true); }} />
            <div className="formfoot">
              <small className={words < p.min_words ? 'warn' : ''}>{words} / {p.min_words} so‘z · <span className={over ? 'warn' : ''}>{String(Math.floor(el / 60)).padStart(2, '0')}:{String(el % 60).padStart(2, '0')} / {p.minutes}:00</span></small>
              <button className="primary" disabled={busy || words < 20} onClick={send}>{busy ? 'Baholanmoqda…' : 'Topshirish va baho olish'}</button>
            </div>
          </>
        )}
      </div>
      {res && <AutoEstimate auto={res} kind={p?.exam || 'ielts'} />}
    </div>
  );
}

function RichTextBox({ text }) {
  return <div className="taskprompt">{text}</div>;
}

export function StudentWritings({ notify, user }) {
  const [list, reload] = useLoad(() => call('/writings'));
  const mySubj = SUBJECTS.find(([v]) => v === user?.study_subject)?.[0];
  const [f, setF] = useState({ subject: mySubj || SUBJECTS[0][0], title: '', body: '' });
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [last, setLast] = useState(null);
  const words = f.body.trim() ? f.body.trim().split(/\s+/).length : 0;
  const addFiles = (list) => {
    const ok = [...list].filter((x) => x.size <= 8 * 1024 * 1024);
    if (ok.length < list.length) notify('8 MB dan katta fayl qo‘shilmadi', true);
    setFiles((cur) => [...cur, ...ok].slice(0, 5));
  };
  const send = async (e) => {
    e.preventDefault();
    if (f.body.trim().length < 10 && !files.length) { notify('Javobni yozing yoki fayl / rasm yuklang', true); return; }
    setBusy(true);
    try {
      const payload = await Promise.all(files.map(async (x) => ({ filename: x.name, data: await readFile(x) })));
      const r = await post('/writings', { ...f, files: payload });
      setF({ ...f, title: '', body: '' }); setFiles([]); setLast(r.auto); notify(r.message); reload();
    } catch (er) { notify(er.message, true); }
    setBusy(false);
  };
  return (
    <>
      {(!user?.study_subject || user.study_subject === 'Ingliz tili') && <WritingPractice notify={notify} onSent={reload} />}
      <div className="panel">
        <h3>Yozma ish topshirish (istalgan fan)</h3>
        <p className="muted">Insho, esse yoki masala yechimini shu yerga yozing <b>yoki</b> fayl yuklang: Word (.docx), PDF, .txt yoki qo‘lda yozilgan ishning surati (JPG/PNG). Yozilgan matn darhol avtomatik baholanadi (taxminiy), so‘ng o‘qituvchi tekshirib yakuniy ball qo‘yadi.</p>
        <form onSubmit={send} className="form narrow">
          <div className="row2">
            <label>Fan<select value={f.subject} onChange={(e) => setF({ ...f, subject: e.target.value })}>{SUBJECTS.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
            <label>Mavzu / topshiriq<input required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Masalan: Ona tilining jamiyatdagi o‘rni" /></label>
          </div>
          <label>Javob (ixtiyoriy, agar fayl yuklasangiz)<textarea rows={8} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} placeholder="Javobingizni shu yerga yozing…" /></label>
          <div className="dropzone small" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); addFiles(e.dataTransfer.files); }}>
            <Paperclip size={16} />
            <span>Faylni shu yerga tashlang yoki</span>
            <label className="ghost sm">tanlang<input type="file" multiple hidden accept=".docx,.pdf,.txt,image/png,image/jpeg,image/webp" onChange={(e) => { addFiles(e.target.files); e.target.value = ''; }} /></label>
            <small className="muted">Word, PDF, TXT yoki rasm · 5 tagacha · har biri 8 MB gacha</small>
          </div>
          {files.length > 0 && (
            <div className="filechips">{files.map((x, i) => <span key={i}>{x.name}<button type="button" onClick={() => setFiles(files.filter((_, j) => j !== i))}><X size={12} /></button></span>)}</div>
          )}
          <div className="formfoot"><small>{words} so‘z</small><button className="primary" disabled={busy}>{busy ? 'Yuborilmoqda…' : 'Yuborish va taxminiy baho olish'}</button></div>
        </form>
        {last && <AutoEstimate auto={last} />}
      </div>
      <div className="panel">
        <h3>Mening yozma ishlarim</h3>
        {list?.length ? list.map((w) => (
          <div className="writingrow" key={w.id}>
            <div>
              <b>{w.title}</b>
              <p>{w.subject} · {fmtDate(w.created_at)}{w.files?.length ? ` · ${w.files.length} ta rasm` : ''}</p>
              {w.status === 'checked' && <p className="gradedby"><Check size={13} /> {w.checked_by_name || 'O‘qituvchi'} {w.graded_from === 'auto' ? 'avtomatik taxminni tasdiqladi' : 'baho qo‘ydi'}</p>}
              <p>{w.status === 'checked' ? 'Izoh: ' + (w.feedback || 'izoh berilmagan')
                : w.auto ? `Taxminiy (avtomatik): ${w.kind === 'ielts' ? 'Band ' + String(w.auto.band).replace('.', ',') : w.auto.score + '/100'} · o‘qituvchi tekshiruvi kutilmoqda`
                  : 'O‘qituvchi tekshiruvi kutilmoqda'}</p>
              <WritingFiles files={w.file_urls || w.files} />
            </div>
            <div className="grade">{w.status === 'checked'
              ? (w.band != null ? `Band ${String(w.band).replace('.', ',')}` : `${w.score}/100`)
              : <Badge color="amber">{w.auto ? `~${w.auto.score}` : 'Kutilmoqda'}</Badge>}</div>
          </div>
        )) : <Empty>Hozircha yuborilgan ish yo‘q.</Empty>}
      </div>
    </>
  );
}

/* IELTS / Multilevel bo‘limlari alohida narxda; to‘liq test — tejamkor */
const so = (n) => Number(n).toLocaleString('ru-RU').replace(/,/g, ' ');
function SectionPrices({ sp }) {
  const rows = [['ielts', 'IELTS', 'Band 0–9 · Writing’ni o‘qituvchi tekshiradi'], ['cefr', 'Multilevel (Ingliz tili)', '75 ballik shkala · B1, B2, C1']];
  return (
    <div className="panel">
      <h3>IELTS va Multilevel — bo‘limlarni alohida topshiring</h3>
      <p className="muted">Faqat kerakli bo‘limni tanlang va faqat shuning uchun to‘lang. Hammasini birga olsangiz — arzonroq.</p>
      <div className="secprices">
        {rows.map(([k, title, sub]) => {
          const p = sp[k];
          const sum = p.listening + p.reading + p.writing;
          return (
            <div className="secprice" key={k}>
              <div className="sechead"><b>{title}</b><small>{sub}</small></div>
              {['listening', 'reading', 'writing'].map((x) => (
                <div className="secrow" key={x}><span>{PART_LABEL[x]}</span><b>{so(p[x])} so‘m</b></div>
              ))}
              <div className="secrow full"><span>To‘liq test <small>(3 bo‘lim)</small></span><b>{so(p.full)} so‘m</b></div>
              {sum > p.full && <div className="save">Tejaysiz: {so(sum - p.full)} so‘m</div>}
            </div>
          );
        })}
        <div className="secprice">
          <div className="sechead"><b>DTM va fan mocklari</b><small>Bir martalik</small></div>
          <div className="secrow"><span>DTM mock (90 savol)</span><b>{so(sp.dtm.full)} so‘m</b></div>
          <div className="secrow"><span>Fan mock (35 savol)</span><b>{so(sp.subject.full)} so‘m</b></div>
          <div className="secrow full"><span>Amaliy testlar</span><b>Bepul</b></div>
        </div>
      </div>
    </div>
  );
}

export function PricingPage() {
  const [d] = useLoad(() => call('/public/overview'));
  return (
    <>
      <div className="plans">
        {(d?.plans || []).map((p) => (
          <div className={'plan ' + (p.highlight ? 'hot' : '')} key={p.id}>
            {p.highlight ? <span className="hotlabel">Eng ommabop</span> : null}
            <h3>{p.name}</h3>
            <div className="price">{Number(p.price).toLocaleString('ru-RU')}<small> so‘m {p.period && '/ ' + p.period}</small></div>
            <ul>{p.features.map((x) => <li key={x}><Check size={14} /> {x}</li>)}</ul>
          </div>
        ))}
      </div>
      {d?.section_prices && <SectionPrices sp={d.section_prices} />}
      <div className="info block"><div><h3>To‘lov qanday amalga oshiriladi?</h3>
        <p>1) «Hamyon» bo‘limida summani tanlang va ko‘rsatilgan kartaga Click, Payme, Uzum yoki bank ilovasi orqali o‘tkazing.
        2) To‘lov chekining rasmini yuklang — administrator tekshirib tasdiqlaydi va pul hamyoningizga tushadi.
        3) Imtihonni boshlaganingizda narxi hamyondan avtomatik yechiladi. Yangi o‘quvchiga bitta bepul sinov beriladi.
        Naqd to‘lov qilsangiz, administrator summani hamyoningizga o‘zi qo‘shadi.</p></div></div>
    </>
  );
}


/* ───────────── Majburiy obuna: markaz va o‘qituvchi Telegram kanallari ───────────── */
export function SubscribeGate({ user, notify }) {
  const [st, setSt] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [opened, setOpened] = useState({});
  const load = (refresh) => call('/me/subscriptions' + (refresh ? '?refresh=true' : '')).then(setSt).catch(() => {});
  useEffect(() => { load(false); }, [user.center_id, user.teacher_id]); // eslint-disable-line react-hooks/exhaustive-deps
  // botni ulagandan so‘ng saytga qaytganda avtomatik yangilanadi
  useEffect(() => {
    const f = () => { if (document.visibilityState === 'visible' && st && !st.all_ok) load(false); };
    document.addEventListener('visibilitychange', f);
    return () => document.removeEventListener('visibilitychange', f);
  }, [st]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!st || st.all_ok || !st.channels.length) return null;

  const bot = st.mode === 'bot';
  const linkTg = async () => {
    setMsg('');
    try { const r = await post('/me/telegram/link', {}); window.open(r.url, '_blank', 'noopener'); setMsg('Telegram’da botga «Start» bosing, so‘ng shu yerga qayting.'); } catch (e) { setMsg(e.message); }
  };
  const check = async () => {
    setBusy(true); setMsg('');
    try {
      const r = await post('/me/subscriptions/confirm', {});
      setSt(r);
      if (r.all_ok) notify(r.message); else setMsg(r.message);
    } catch (e) { setMsg(e.message); }
    setBusy(false);
  };
  const allOpened = st.channels.every((c) => opened[c.channel] || c.ok);
  return (
    <div className="modalbg">
      <div className="modal choicemodal subgate">
        <h3><Send size={18} /> Majburiy obuna</h3>
        <p className="muted">Saytdan foydalanish uchun quyidagi {st.channels.length > 1 ? `${st.channels.length} ta Telegram kanalning hammasiga` : 'Telegram kanalga'} obuna bo‘ling. Yangiliklar, mock sanalari va natijalar shu yerda e’lon qilinadi.</p>
        <div className="sublist">
          {st.channels.map((c) => (
            <div className={'subrow' + (c.ok ? ' ok' : '')} key={c.channel}>
              <div>
                <small>{{ platform: 'Platforma kanali', center: 'O‘quv markazi kanali', teacher: 'O‘qituvchingiz kanali' }[c.kind]}{c.owner && ' · ' + c.owner}</small>
                <b>{c.channel}</b>
              </div>
              {c.ok ? <Badge color="green"><Check size={13} /> obuna</Badge> : (
                <a className="primary sm btnlink" href={c.link} target="_blank" rel="noopener noreferrer"
                  onClick={() => setOpened({ ...opened, [c.channel]: true })}>Obuna bo‘lish <ExternalLink size={13} /></a>
              )}
            </div>
          ))}
        </div>
        {bot && !st.linked && (
          <div className="info slim block">
            <b>1-qadam:</b> obunani tekshirishimiz uchun Telegram akkauntingizni ulang (bot @{st.bot_username || '…'}).
            <div><button className="ghost sm" onClick={linkTg}><Send size={14} /> Telegram’ni ulash</button></div>
          </div>
        )}
        {bot && st.linked && <p className="muted small">Telegram ulangan{st.tg_username && ': @' + st.tg_username}. Obunani bot tekshiradi.</p>}
        {msg && <p className="error">{msg}</p>}
        <div className="modalbtns">
          {bot ? (
            <button className="primary" disabled={busy} onClick={check}><RefreshCw size={15} /> Obunani tekshirish</button>
          ) : (
            <button className="primary" disabled={busy || !allOpened} title={allOpened ? '' : 'Avval kanallarni oching'} onClick={check}><Check size={15} /> Obuna bo‘ldim</button>
          )}
        </div>
      </div>
    </div>
  );
}
