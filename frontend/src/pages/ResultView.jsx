import React, { useState } from 'react';
import { ArrowLeft, CalendarClock, CheckCircle2, XCircle, MinusCircle, Printer } from 'lucide-react';
import { Badge, Bar, fmtDate, levelTone, RichText } from '../ui';

const LEVEL_NOTE = {
  dtm: 'Daraja: umumiy ballning maksimal ballga nisbati bo‘yicha.',
  cefr: 'Taxminiy CEFR darajasi (75 ballik shkala: B1 ≥ 38, B2 ≥ 51, C1 ≥ 65).',
  subject: 'Milliy sertifikat uslubidagi taxminiy daraja (75 ballik shkala: C ≥ 46 … A+ ≥ 70).',
};

export default function ResultView({ result, onBack }) {
  const [filter, setFilter] = useState('all');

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

  const all = result.blocks.flatMap((b) => b.questions.map((q) => ({ ...q, blockName: b.name })));
  const shown = all.filter((q) => filter === 'all' || (filter === 'wrong' ? !q.is_correct : q.is_correct));
  const num = (n) => String(n).replace('.', ',');

  return (
    <div className="resultpage">
      <div className="resulthead">
        <button className="ghost" onClick={onBack}><ArrowLeft size={16} /> Orqaga</button>
        <button className="ghost noprint" onClick={() => window.print()}><Printer size={16} /> Chop etish / PDF</button>
      </div>

      <div className="scorecard">
        <div>
          <span className="eyebrow light">{result.student ? `${result.student.name}${result.student.group_name ? ' · ' + result.student.group_name : ''}` : 'NATIJA'}</span>
          <h2>{result.title}</h2>
          <p>Topshirildi: {fmtDate(result.submitted_at)}</p>
        </div>
        <div className="bigscore">
          {result.kind === 'dtm' ? (
            <><b>{num(result.score)}</b><span>/ {num(result.max_score)} ball</span></>
          ) : (
            <><b>{num(result.percent)}%</b><span>{result.correct} / {result.total} to‘g‘ri</span></>
          )}
          {result.level && <Badge color={levelTone(result.kind, result.level)}>{result.kind === 'cefr' ? 'CEFR ' : ''}{result.level}</Badge>}
        </div>
      </div>
      <p className="muted small">{LEVEL_NOTE[result.kind]} Natija taxminiy, rasmiy sertifikat emas.{result.variant_code && ` Variant: ${result.variant_code}.`}</p>
      {result.rasch && (
        <div className="panel raschcard">
          <div>
            <h3>Rasch modeli bo‘yicha ball (Milliy sertifikat uslubida)</h3>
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

      <div className="panel">
        <h3>Bloklar bo‘yicha natija</h3>
        <table className="table compact">
          <thead><tr><th>Blok</th><th>To‘g‘ri</th><th>Ball</th><th style={{ width: '35%' }}></th></tr></thead>
          <tbody>
            {result.breakdown.map((b) => (
              <tr key={b.name}>
                <td><b>{b.name}</b>{b.weight !== 1 && <small className="muted"> · {num(b.weight)} ball</small>}</td>
                <td>{b.correct} / {b.total}</td>
                <td>{num(b.score)} / {num(b.max)}</td>
                <td><Bar value={b.correct} max={b.total} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {result.kind === 'cefr' && (
        <div className="panel">
          <h3>Writing</h3>
          {result.writing ? (
            <>
              <p className="muted">{result.writing_prompt}</p>
              <div className="workbody">{result.writing.body}</div>
              {result.writing.status === 'checked' ? (
                <div className="graded">O‘qituvchi bahosi: <b>{num(result.writing.score)}/100</b>{result.writing.feedback && ' · ' + result.writing.feedback}
                  <br />Test qismi: {num(result.mcq_percent)}% → yakuniy natija: <b>{num(result.percent)}%</b></div>
              ) : (
                <div className="pendingbox">Writing o‘qituvchi tekshiruvida. Tekshirilgach yakuniy CEFR darajasi yangilanadi.</div>
              )}
            </>
          ) : <p className="muted">Writing topshirilmagan.</p>}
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
          {shown.map((q) => (
            <div key={q.id} className={'rq ' + (q.is_correct ? 'ok' : q.chosen ? 'bad' : 'skip')}>
              <div className="rqhead">
                {q.is_correct ? <CheckCircle2 size={17} /> : q.chosen ? <XCircle size={17} /> : <MinusCircle size={17} />}
                <small>{q.blockName}{q.topic ? ' · ' + q.topic : ''}</small>
                {q.diff_w != null && (
                  <small className="diffchip" title="Kam topilgan savol ko‘proq ball beradi">
                    {q.solved}% {q.solved_real ? 'topgan' : 'taxm.'} · ×{String(q.diff_w).replace('.', ',')}
                  </small>
                )}
              </div>
              <RichText as="p" text={q.prompt} />
              <div className="rqopts">
                {q.options.map((o, j) => {
                  const L = String.fromCharCode(65 + j);
                  const cls = L === q.answer ? 'right' : L === q.chosen ? 'wrong' : '';
                  return <span key={L} className={cls}><b>{L}</b> <RichText text={o} /></span>;
                })}
              </div>
              {!q.chosen && <small className="muted">Javob berilmagan</small>}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
