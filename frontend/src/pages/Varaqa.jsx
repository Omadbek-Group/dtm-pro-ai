import React from 'react';
import { fmtDate } from '../ui';
import { num } from './English';

const QISM = { test: 'Test sinovi natijasi', writing: 'Yozma ish natijasi' };

/* Fan sertifikati: qatorlar haqiqiy Milliy sertifikatdagi tartibda */
function certRows({ subject, varaqa: v }) {
  const part = (key, ball) => [QISM[key], ball == null ? 'topshirilmagan' : `${num(ball)} ball`];
  return {
    main: [['Umumta’lim fani', subject], ['Umumiy to‘plagan bali', num(v.ball), 'yirik'],
      ['Umumiy ballga nisbatan foiz ko‘rsatkichi', `${num(v.foiz)} %`], ['Sertifikat darajasi', v.daraja, 'yirik']],
    parts: v.yozma_bor || v.yozma != null ? [part('test', v.test), part('writing', v.yozma)] : [part('test', v.test)],
    note: v.qoshilgan ? `${v.qoshilgan === 'writing' ? 'Yozma qism' : 'Test qismi'} balli shu fandan oxirgi alohida topshirgan ishingizdan olindi.`
      : v.yozma_bor && (v.test == null || v.yozma == null) ? 'Umumiy ball hozircha bitta qism bo‘yicha. Ikkinchi qismni ham topshirsangiz, ikkalasining o‘rtachasi chiqadi.' : '',
  };
}

function dtmRows(r) {
  return {
    main: [['Fanlar majmuasi', (r.pair || r.subject || '').split('|').join(' + ')], ['Umumiy to‘plagan bali', `${num(r.score)} / ${num(r.max_score)}`, 'yirik'],
      ['Umumiy ballga nisbatan foiz ko‘rsatkichi', `${num(r.percent)} %`], ['Natija bahosi', r.level, 'yirik']].filter(([, x]) => x),
    parts: r.breakdown.map((b) => [b.name, `${num(b.score)} / ${num(b.max)} ball`, `${b.correct} / ${b.total} to‘g‘ri`]),
    note: Object.keys(r.certs || {}).length ? 'Sertifikat bilan qo‘shiladigan ballar pastdagi «Kirish balli» bo‘limida hisoblangan.' : '',
  };
}

export default function Varaqa({ result }) {
  const cert = result.kind === 'subject';
  const { main, parts, note } = cert ? certRows(result) : dtmRows(result);
  return (
    <section className="varaqa" aria-labelledby="varaqa-title">
      <div className="vtitle"><b>DTM PRO AI</b>
        <h3 id="varaqa-title">{cert ? 'Umumta’lim fanini bilish darajasi' : 'DTM testi'}<br />natija varaqasi</h3>
      </div>
      <dl>
        <div><dt>Natija raqami</dt><dd>{result.id}</dd></div>
        {result.student && <div><dt>Ism-familiya</dt><dd translate="no">{result.student.name}</dd></div>}
      </dl>
      <dl>{main.map(([k, v, size]) => <div key={k} className={size}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      <dl>{parts.map(([k, v, extra]) => <div key={k}><dt>{k}{extra && <small>{extra}</small>}</dt><dd>{v}</dd></div>)}</dl>
      {note && <p>{note}</p>}
      <footer><span>Topshirilgan sana: <b>{fmtDate(result.submitted_at, false)}</b></span><span>Taxminiy natija, rasmiy sertifikat emas</span></footer>
    </section>
  );
}
