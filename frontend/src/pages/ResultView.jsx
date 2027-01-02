import React, { useEffect, useState } from 'react';
import { ArrowLeft, CalendarClock, CheckCircle2, XCircle, MinusCircle, Printer } from 'lucide-react';
import { speller } from '../alifbo';
import { Badge, Bar, Sanoq, FOREIGN_EXAMS, fmtDate, levelTone, RichText, ml75, sk, Table } from '../ui';
import { call } from '../api';
import Javob from '../Javob';
import { AutoEstimate, IeltsBands } from './English';
import { SpeakingExam } from './Speaking';
import { TopicChips } from './Student';
import BubbleField from '../BubbleField';
import { AdmissionPanel } from './Admission';
import { DuelPanel } from './Duel';
import Varaqa from './Varaqa';
import { AiWriting, bigResult, DarajaResult } from './Daraja';

const LEVEL_NOTE = {
  daraja: 'Ballar rasmiy imtihon shkalasida.',
  dtm: 'Daraja: umumiy ballning maksimal ballga nisbati bo‘yicha.',
  cefr: 'Taxminiy Multilevel darajasi (75 ballik shkala: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65). Topshirilgan ko‘nikmalar teng ulushda.',
  subject: 'Milliy sertifikat uslubidagi taxminiy daraja (75 ballik shkala: C ≥ 46 … A+ ≥ 70).',
  olimp: 'Medal: 50 balldan bronza, 70 dan kumush, 85 dan oltin.',
  dastur: 'Har to‘g‘ri javob 1 ball. Daraja to‘g‘ri javoblar ulushi bo‘yicha.',
  prava: 'Sinov imtihonida 20 savoldan kamida 18 tasi to‘g‘ri bo‘lsin.',
  maktab: 'Har to‘g‘ri javob 1 ball. Daraja to‘g‘ri javoblar ulushi bo‘yicha, maktabning o‘tish bali emas.',
  sat: 'Har bo‘lim 200–800 ball. Ball to‘g‘ri javoblar ulushidan hisoblangan.',
  ielts: 'Taxminiy IELTS band: Listening va Reading — 40 savollik rasmiy jadval bo‘yicha, Writing — Task 2 ikki barobar hisoblanadi. Overall — o‘rtacha, 0,5 gacha yaxlitlangan.',
};

const YAXSHI = 70;      // ichki foiz shundan past bo‘lmasa, boyo‘g‘li quvonadi
const TABRIK = 1100;      // ms: ball sanab bo‘lgach chiqadi

/* Natijadagi katta raqam 0 dan sanab chiqadi, oxirida aynan o‘sha yozuv turadi */
function Ball({ matn }) {
  const kasr = (matn.split(',')[1] || '').length;
  const son = Number(matn.replace(',', '.'));
  return Number.isFinite(son) ? <Sanoq son={son} ms={900} kut={150} yoz={(n) => n.toFixed(kasr).replace('.', ',')} /> : matn;
}

/* Eng ko‘p xato qilingan mavzular */
function weakTopics(blocks) {
  const wrong = blocks.filter((b) => !['listening', 'reading'].includes(b.section)).flatMap((b) => b.questions.filter((q) => !q.is_correct && q.topic).map((q) => `${b.subject}|${q.topic}`));
  return [...new Set(wrong)].map((k) => ({ subject: k.split('|')[0], topic: k.slice(k.indexOf('|') + 1), wrong: wrong.filter((x) => x === k).length }))
    .sort((a, b) => b.wrong - a.wrong).slice(0, 6);
}

export default function ResultView({ result: opened, onBack, onLearn, onRetry, notify }) {
  const [result, setResult] = useState(opened);
  const [filter, setFilter] = useState('all');
  const [tabrik, setTabrik] = useState(false);
  useEffect(() => {
    if (!opened.yangi) return undefined;
    const t = setTimeout(() => setTabrik(true), TABRIK);
    return () => clearTimeout(t);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  if (result.status === 'in_progress') {
    return <div className="panel"><p>Bu imtihon hali yakunlanmagan.</p><button className="primary" onClick={onBack}>Orqaga</button></div>;
  }

  if (result.hidden) {
    return (
      <div className="resulthidden">
        <CalendarClock size={46} />
        <h2>Ishingiz qabul qilindi!</h2>
        <p>{result.title}</p>
        <div className="announce">Natija e’lon qilinadi: <b>{fmtDate(result.results_at)}</b></div>
        {result.estimate && (
          <div className="estimate">
            <span>Taxminiy Rasch ball</span>
            <b>{String(result.estimate.ball).replace('.', ',')} <small>/ 75</small></b>
            <Badge color="teal">{result.estimate.grade}</Badge>
            {result.estimate.diff_ball != null && <span className="muted small">Qiyinlik bo‘yicha: {String(result.estimate.diff_ball).replace('.', ',')} / 75</span>}
            <p className="muted small">{result.estimate.note}</p>
          </div>
        )}
        <p className="muted">Shu kungacha barcha ishtirokchilar topshirib bo‘lishi kerak. Yakuniy natija, xatolar tahlili va reyting shu vaqtda ochiladi.</p>
        {result.variant_code && <p className="muted small">Sizning variantingiz: {result.variant_code}</p>}
        <button className="primary" onClick={onBack}>Natijalarim sahifasiga</button>
      </div>
    );
  }

  const all = result.blocks.flatMap((b) => b.questions.map((q) => ({ ...q, subject: b.subject, blockName: b.name, say: speller(b.subject, q) })));
  const shown = all.filter((q) => filter === 'all' || (filter === 'wrong' ? !q.is_correct : q.is_correct));
  const num = (n) => String(n).replace('.', ',');
  const cert = result.kind === 'subject';
  const wball = result.breakdown.find((b) => b.section === 'writing')?.ball;
  const bigScore = bigResult(result);
  const weak = onLearn ? weakTopics(result.blocks) : [];

  return (
    <div className="resultpage" translate={FOREIGN_EXAMS.includes(result.kind) ? 'no' : undefined}>
      <div className="resulthead">
        <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
        <button className="ghost noprint" onClick={() => window.print()}><Printer size={16} /> Chop etish / PDF</button>
      </div>

      {tabrik && (
        <Javob ok={result.percent >= YAXSHI} korildi title="Imtihon tugadi!" next="Natijani ko‘rish" onNext={() => setTabrik(false)}>
          <p>Natijangiz: <strong>{bigScore}</strong>. {result.percent >= YAXSHI ? 'Zo‘r ishladingiz!' : 'Xatolarni ko‘rib chiqsangiz, keyingisi yaxshiroq chiqadi.'}</p>
        </Javob>
      )}
      <div className="scorecard">
        <BubbleField text={bigScore} line="#ffffff" fill="#ffffff" />
        <div className="scoreinfo">
        <div>
          <span className="eyebrow light">{result.student ? `${result.student.name}${result.student.group_name ? ' · ' + result.student.group_name : ''}` : 'Natija'}</span>
          <h2>{result.title}</h2>
          <p>Topshirildi: {fmtDate(result.submitted_at)}</p>
        </div>
        <div className="bigscore">
          {['dtm', 'daraja', 'sat', 'quiz', 'olimp', 'maktab', 'dastur', 'prava'].includes(result.kind) ? (
            <><b><Ball matn={num(result.score)} /></b><span>/ {num(result.max_score)} ball</span></>
          ) : result.kind === 'ielts' ? (
            <><b><Ball matn={num(result.score)} /></b><span>IELTS band (Overall)</span></>
          ) : (
            <><b><Ball matn={ml75(result.percent)} /></b><span>/ 75 ball{result.total ? ` · ${result.correct} / ${result.total} to‘g‘ri` : ''}</span></>
          )}
          {result.level && result.kind !== 'ielts' && !(result.daraja && !result.daraja.complete && result.part === 'full') && <Badge color={levelTone(result.kind, result.level)}>{result.level}</Badge>}
        </div>
        </div>
      </div>
      <p className="muted small">{LEVEL_NOTE[result.kind]} Natija taxminiy, rasmiy sertifikat emas.{result.variant_code && ` Variant: ${result.variant_code}.`}</p>
      {['dtm', 'subject'].includes(result.kind) && <Varaqa result={result} />}
      {(result.speaking?.enabled || result.speaking?.done) && (
        <section>
          <p className="muted">{result.speaking.done ? 'Gapirish natijasi yakuniy ballga qo‘shilgan.'
            : result.daraja ? 'Imtihonning gapirish qismi qoldi. Uni topshirsangiz, yakuniy natija chiqadi.'
            : 'Yakuniy ball hozircha uch ko‘nikma bo‘yicha. Speaking qismini ham topshirsangiz, u to‘rttasining o‘rtachasiga aylanadi.'}</p>
          <SpeakingExam notify={notify} lang={result.speaking.lang} level={result.speaking.level} title={result.daraja?.name} attemptId={result.id}
            onScored={() => call('/attempts/' + result.id).then(setResult).catch((e) => notify(e.message, true))} />
        </section>
      )}
      {result.duel && <DuelPanel result={result} />}
      {result.rasch && !['ielts', 'cefr', 'daraja', 'sat', 'quiz', 'olimp', 'maktab', 'dastur', 'prava'].includes(result.kind) && (
        <div className="panel raschcard">
          <div>
            <h3>{wball != null ? 'Test qismi: ' : ''}Rasch modeli bo‘yicha ball (Milliy sertifikat uslubida)</h3>
            {wball != null && <p>Yakuniy ball test qismi ({num(result.rasch.ball)}) va yozma qism ({num(wball)}) o‘rtachasi: <b>{ml75(result.percent)} / 75</b>.</p>}
            <p className="muted small">{result.rasch.note} Shkala: T = 50 + 10·Z, 75 ballik; A+ ≥ 70, A ≥ 65, B+ ≥ 60, B ≥ 55, C+ ≥ 50, C ≥ 46.</p>
          </div>
          <div className="raschball">
            <b>{String(result.rasch.ball).replace('.', ',')}</b><span>/ 75</span>
            <Badge color={result.rasch.grade === 'Sertifikatsiz' ? 'gray' : 'teal'}>{result.rasch.grade}</Badge>
            <small className="muted">θ = {result.rasch.theta}</small>
          </div>
          {result.rasch.diff_ball != null && (
            <div className="raschball">
              <b>{String(result.rasch.diff_ball).replace('.', ',')}</b><span>/ 75</span>
              <small className="muted">Qiyinlik bo‘yicha ball: kam topilgan savol ~2 barobar, hamma topgan savol 1 barobar hisoblanadi</small>
            </div>
          )}
        </div>
      )}

      {result.kind === 'ielts' && <IeltsBands breakdown={result.breakdown} overall={result.score} />}

      {result.kind === 'dtm' && <AdmissionPanel attempt={result} />}

      {weak.length > 0 && (
        <div className="panel noprint">
          <h3>Xatolarni AI ustoz bilan tuzating</h3>
          <p className="muted">Mavzuni bosing, ustoz uni doskada tushuntiradi.</p>
          <TopicChips topics={weak} onPick={onLearn} />
          {all.some((q) => q.chosen && !q.is_correct && !q.passage_id) && <button className="ghost" onClick={onRetry}>Xato savollarni qayta ishlash</button>}
        </div>
      )}

      {result.daraja ? <DarajaResult report={result.daraja} breakdown={result.breakdown} /> : result.kind !== 'dtm' && <div className="panel">
        <h3>Bo‘limlar bo‘yicha natija</h3>
        <Table className="compact">
          <thead><tr><th>Blok</th><th>To‘g‘ri</th><th>Ball</th><th style={{ width: '35%' }}></th></tr></thead>
          <tbody>
            {result.breakdown.map((b) => (b.section === 'writing' || b.section === 'speaking' ? (
              <tr key={b.name} className={sk(b.section)}>
                <td><b className="skname">{b.name}</b> {b.auto ? <Badge color="amber">taxminiy</Badge> : <Badge color="green">o‘qituvchi</Badge>}</td>
                <td>—</td>
                <td>{b.band != null ? `Band ${num(b.band)}` : b.ball != null ? `${num(b.ball)} / 75` : `${num(b.score)} / 100`}</td>
                <td><Bar value={b.band ?? b.ball ?? b.score} max={b.band != null ? 9 : b.ball != null ? 75 : 100} /></td>
              </tr>
            ) : (
              <tr key={b.name} className={sk(b.section)}>
                <td><b className={b.section ? 'skname' : undefined}>{b.name}</b>{b.weight !== 1 && <small className="muted"> · {num(b.weight)} ball</small>}</td>
                <td>{b.correct} / {b.total}</td>
                <td>{b.band != null ? `Band ${num(b.band)}` : b.ball != null ? `${num(b.ball)} / 75` : `${num(b.score)} / ${num(b.max)}`}</td>
                <td><Bar value={b.correct} max={b.total} /></td>
              </tr>
            )))}
          </tbody>
        </Table>
      </div>}

      {(result.writing_tasks?.length > 0 || (result.kind === 'cefr' && result.writing)) && (
        <div className="panel">
          <h3>{cert || result.daraja ? 'Yozma qism' : 'Writing'}</h3>
          <AiWriting result={result} setResult={setResult} notify={notify} />
          {(result.writing_tasks?.length ? result.writing_tasks : [{ key: 'w1', title: 'Writing', prompt: result.writing_prompt }]).map((t) => {
            const w = (result.writings || []).find((x) => (x.task || 'w1') === t.key) || (t.key === 'w1' && !result.writings?.length ? result.writing : null);
            return (
              <div key={t.key} className="wtask">
                <h4>{t.title}</h4>
                <RichText as="p" className="muted" text={t.prompt} />
                {t.yechim && <details className="rpassage"><summary>{result.daraja ? 'Namuna javob' : 'Namuna yechim'}</summary><RichText as="div" className="passagebody" text={t.yechim} /></details>}
                {w ? (
                  <>
                    <div className="workbody">{w.body}</div>
                    {w.status === 'checked' ? (
                      <div className="graded">O‘qituvchi bahosi: <b>{result.kind === 'ielts' ? `Band ${num(w.band ?? Math.round(w.score / 100 * 18) / 2)}` : result.daraja ? `${num(Math.round(w.score * t.max) / 100)} / ${t.max}` : `${num(w.score)}/100`}</b>{w.feedback && ' · ' + w.feedback}</div>
                    ) : (
                      <div className="pendingbox">O‘qituvchi tekshiruvida. Hozircha yakuniy natijada avtomatik taxmin hisobga olingan; o‘qituvchi baholagach natija yangilanadi.</div>
                    )}
                    <AutoEstimate auto={w.auto} kind={result.kind} max={t.max} />
                  </>
                ) : <p className="muted">Topshirilmagan — 0 ball.</p>}
              </div>
            );
          })}
          {result.kind === 'cefr' && <p className="muted small">Writing 16 balldan baholanadi (1.1 va 1.2 — 5 tadan, 2-topshiriq — 6) va rasmiy jadval bo‘yicha 75 ballik shkalaga o‘tkaziladi. Yakuniy natija: <b>{ml75(result.percent)} / 75</b></p>}
        </div>
      )}

      <div className="panel">
        <div className="panelhead">
          <h3>Savollar tahlili</h3>
          <div className="seg">
            <button className={filter === 'all' ? 'on' : ''} onClick={() => setFilter('all')}>Barchasi ({all.length})</button>
            <button className={filter === 'wrong' ? 'on' : ''} onClick={() => setFilter('wrong')}>Xatolar ({all.filter((q) => !q.is_correct).length})</button>
            <button className={filter === 'right' ? 'on' : ''} onClick={() => setFilter('right')}>To‘g‘ri ({all.filter((q) => q.is_correct).length})</button>
          </div>
        </div>
        <div className="review">
          {shown.map((q, i) => (
            <React.Fragment key={q.id}>
            {q.passage_id && result.passages?.[q.passage_id] && shown[i - 1]?.passage_id !== q.passage_id && (
              <details className="rpassage">
                <summary>{result.passages[q.passage_id].section === 'listening' ? 'Tinglash matni' : result.passages[q.passage_id].section === 'reading' ? 'O‘qish matni' : 'Topshiriq sharti'}: {result.passages[q.passage_id].title}</summary>
                <RichText as="div" className="passagebody" text={speller(q.subject, { prompt: result.passages[q.passage_id].body })(result.passages[q.passage_id].body)} />
              </details>
            )}
            <div className={'rq ' + (q.is_correct ? 'ok' : q.chosen ? 'bad' : 'skip')}>
              <div className="rqhead">
                {q.is_correct ? <CheckCircle2 size={17} /> : q.chosen ? <XCircle size={17} /> : <MinusCircle size={17} />}
                <small>{q.blockName}{q.topic ? ' · ' + q.topic : ''}{q.ball ? ` · ${q.is_correct ? num(q.ball) : 0} / ${num(q.ball)} ball` : ''}</small>
                {q.diff_w != null && result.kind !== 'prava' && (
                  <small className="diffchip" title="Kam topilgan savol ko‘proq ball beradi">
                    {q.solved}% {q.solved_real ? 'topgan' : 'taxm.'} · ×{String(q.diff_w).replace('.', ',')}
                  </small>
                )}
              </div>
              <RichText as="p" text={q.say(q.prompt)} />
              {q.qtype === 'text' ? (
                <div className="rqopts">
                  {q.chosen && <span className={q.is_correct ? 'right' : 'wrong'}><b>Sizning javobingiz</b> <RichText text={q.say(q.chosen)} /></span>}
                  {!q.is_correct && <span className="right"><b>To‘g‘ri javob</b> <RichText text={q.say(q.answer)} /></span>}
                </div>
              ) : (
                <div className="rqopts">
                  {q.options.map((o, j) => {
                    const L = String.fromCharCode(65 + j);
                    const cls = L === q.answer ? 'right' : L === q.chosen ? 'wrong' : '';
                    return <span key={L} className={cls}><b>{L}</b> <RichText text={q.say(o)} /></span>;
                  })}
                </div>
              )}
              {!q.chosen && <small className="muted">Javob berilmagan</small>}
              {q.why && <p className="qwhy">{q.why}</p>}
              {q.origin && <small className="origin">{q.origin}</small>}
            </div>
            </React.Fragment>
          ))}
        </div>
        {result.kind !== 'olimp' && all.some((q) => q.ball) ? <p className="muted small">Savollar va ballarni o‘qituvchi belgilagan. Ball rasmiy DTM baliga teng emas.</p> : all.length > 0 && <p className="muted small">Savollarni DTM PRO tuzgan, ular rasmiy variant emas{result.sources?.length > 0 && '. Bo‘limlar va ulushlar manbasi: '}{(result.sources || []).map((s, i) => (
          <React.Fragment key={s.url}>{i > 0 && ', '}<a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a></React.Fragment>))}.</p>}
      </div>
    </div>
  );
}
