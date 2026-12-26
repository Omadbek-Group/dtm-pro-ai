import React, { useEffect, useState } from 'react';
import { GraduationCap, Search } from 'lucide-react';
import { post } from '../api';
import { Badge, Empty, langLevel, Table } from '../ui';

const num = (n) => (n == null ? '—' : String(n).replace('.', ','));
const MANDATORY = ['Ona tili', 'Matematika', 'Tarix'];
// «Chet tili» o‘rnidagi til; rus tili alohida mutaxassislik fani (backend: otish.is_lang)
export const isLang = (s) => s.endsWith(' tili') && !['Ona tili', 'Rus tili'].includes(s);
const NEAR = 10;   // shuncha ball yetmasa «yaqin» deb ko‘rsatiladi

/* Sertifikat tanlash: {fan: {level, percent, use}} */
export function CertForm({ pair, value, onChange, locked = [] }) {
  const spec = pair.split('|');
  const set = (s, patch) => {
    const next = { ...value, [s]: { ...value[s], ...patch } };
    if (!next[s].level) delete next[s];
    onChange(next);
  };
  return (
    <div className="certform">
      {[...new Set([...spec, ...MANDATORY])].map((s) => {
        const c = value[s] || {};
        const partial = spec.includes(s) && ['B+', 'B', 'C+', 'C'].includes(c.level);
        return (
          <div key={s} className="certrow">
            <label>{s}
              <select value={c.level || ''} disabled={locked.includes(s)} onChange={(e) => set(s, { level: e.target.value, percent: null, use: true })}>
                <option value="">Sertifikat yo‘q</option>
                {(isLang(s) ? ['C2', 'C1', 'B2', 'B1'] : ['A+', 'A', 'B+', 'B', 'C+', 'C']).map((l) => <option key={l} value={l}>{langLevel(s, l)}</option>)}
              </select>
            </label>
            {partial && c.use !== false && (
              <label>Sertifikatdagi foiz
                <input key={c.level} type="number" inputMode="decimal" step="0.01" min="70" max="100" placeholder="masalan 84,62" defaultValue={c.percent ?? ''}
                  onBlur={(e) => { const v = e.target.value ? Number(e.target.value) : null; if (v !== (c.percent ?? null)) set(s, { percent: v }); }} />
              </label>
            )}
            {partial && !locked.includes(s) && (
              <label className="certuse"><input type="checkbox" checked={c.use !== false} onChange={(e) => set(s, { use: e.target.checked })} />
                Mutaxassislik fani uchun ham ishlataman</label>
            )}
          </div>
        );
      })}
      <p className="muted small">{spec.filter(isLang).map((s) => `${s}: ${langLevel(s, 'B1')} maksimal ballning 75 foizini, ${langLevel(s, 'B2')} va undan yuqorisi to‘liq ballni beradi${s === 'Ingliz tili' ? ' (IELTS 5,5 = B2)' : ''}. `)} Majburiy fanda istalgan daraja 11 ball. Foizni yozmasangiz, darajaning eng past foizi olinadi.</p>
    </div>
  );
}

/* Har OTMdan bittadan yo‘nalish: yetadiganlari (avval grant, keyin o‘tish balli yuqorisi), bo‘lmasa eng yaqin uchtasi */
export function bestMatches(rows) {
  const first = (list, n) => list.filter((r, i) => list.findIndex((x) => x.otm === r.otm) === i).slice(0, n);
  const bar = (r) => (r.g ? r.grant : r.contract);
  const ok = first(rows.filter((r) => r.g || r.k).sort((a, b) => b.g - a.g || bar(b) - bar(a)), 6);
  return { ok, near: ok.length ? [] : first(rows.filter((r) => r.gap > 0).sort((a, b) => a.gap - b.gap), 3) };
}

/* Har qanday DTM natijasidan keyin: sertifikat bilan umumiy ball va qaysi OTMga yetishi */
export function AdmissionPanel({ attempt }) {
  const [d, setD] = useState(null);
  const [certs, setCerts] = useState(null);
  const [err, setErr] = useState('');
  const [form, setForm] = useState('Kunduzgi');
  const [pickedLang, setLang] = useState(null);
  const [show, setShow] = useState('');
  const [q, setQ] = useState('');
  const [limit, setLimit] = useState(20);
  useEffect(() => {
    let live = true;
    post(`/attempts/${attempt.id}/admission`, { certs }).then((r) => { if (live) { setD(r); setErr(''); } }).catch((e) => { if (live) setErr(e.message); });
    return () => { live = false; };
  }, [attempt.id, certs]);
  useEffect(() => setLimit(20), [form, pickedLang, show, q, certs]);
  if (!d) return err ? <p className="error">{err}</p> : <div className="panel"><p className="muted">Kirish balli hisoblanmoqda…</p></div>;

  const lang = pickedLang ?? (d.programs.some((p) => p[3] === 'O‘zbek') ? 'O‘zbek' : '');   // rus tili yo‘nalishlari faqat rus guruhida
  const one = (x) => num(Math.round(x * 10) / 10);
  const every = d.programs.map(([otm, name, f, l, grant, contract]) => {
    const g = grant != null && d.total >= grant;
    const k = contract != null && d.total >= contract;
    return { otm, name, f, l, grant, contract, g, k, gap: Math.min(...[grant, contract].filter((x) => x != null)) - d.total };
  }).filter((r) => (!form || r.f === form) && (!lang || r.l === lang));
  const best = bestMatches(every);
  const rows = every.filter((r) => `${r.otm} ${r.name}`.toLowerCase().includes(q.trim().toLowerCase()));
  const groups = { ok: rows.filter((r) => r.g || r.k), near: rows.filter((r) => !r.g && !r.k && r.gap <= NEAR), all: rows };
  const tab = show || (groups.ok.length ? 'ok' : groups.near.length ? 'near' : 'all');
  const list = groups[tab];
  const options = (i) => [...new Set(d.programs.map((p) => p[i]))];
  // imtihon boshida sertifikat bilan o‘tkazib yuborilgan fan: test balli yo‘q, shuning uchun o‘zgartirilmaydi
  const locked = Object.keys(attempt.certs || {});
  const guessed = d.parts.filter((p) => p.guess).map((p) => p.name);
  const short = ['majburiy', 'fan', 'ikki'].includes(attempt.part);
  return (
    <div className="panel admission">
      <h3><GraduationCap size={19} /> Kirish balli va universitetlar</h3>
      <div className="admtotal"><b>{num(d.total)}</b><span>/ {num(d.max)} ball</span>
        <Badge color={d.total >= d.min_grant ? 'green' : d.total >= d.min_contract ? 'amber' : 'red'}>
          {d.total >= d.min_grant ? 'Grant minimumidan yuqori' : d.total >= d.min_contract ? 'Kontrakt minimumidan yuqori' : 'Eng past balldan kam'}</Badge></div>
      {short && <p className="muted">Fanlar: {d.pair.split('|').join(' + ')}. Bu qisqa test edi, shuning uchun qolgan fanlar oxirgi natijalaringizdan olindi.{guessed.length > 0 && <> <b>Taxminan qo‘shildi: {guessed.join(', ')}.</b> Aniq ball uchun to‘liq DTM topshiring.</>}</p>}
      {!short && d.missing.length > 0 && <p className="error">{d.missing.join(', ')}: bu testda savoli yo‘q edi, 0 ball deb olindi. Sertifikatingiz bo‘lsa, pastda tanlang.</p>}
      {d.lang_first && <p className="error">Chet tili birinchi fan bo‘lgan yo‘nalishga hujjat topshirish uchun kamida {langLevel(d.pair.split('|')[0], 'B1')} sertifikat kerak.</p>}
      {(best.ok.length > 0 || best.near.length > 0) && (
        <section className="admbest" aria-label="Mos o‘qishlar">
          <h4>{best.ok.length ? 'Mana shu o‘qishlarga kirishingiz mumkin' : 'Sizga eng yaqin o‘qishlar'}</h4>
          <p className="muted small">{best.ok.length ? `${d.year} qabulidagi o‘tish ballari bo‘yicha ehtimolingiz bor, lekin bu kafolat emas.` : `${d.year} qabulidagi o‘tish ballariga hozircha yetmadi. Mana shuncha ball qo‘shsangiz, ehtimol paydo bo‘ladi.`}{form || lang ? ` Ko‘rsatilgani: ${[form, lang && `${lang} tilida`].filter(Boolean).join(', ')}.` : ''}</p>
          <ul>{(best.ok.length ? best.ok : best.near).map((r) => (
            <li key={r.otm}><div><b>{r.otm}</b><span>{r.name}</span></div>
              {r.g ? <Badge color="green">Grant: {num(r.grant)} ball edi</Badge> : r.k ? <Badge color="teal">Kontrakt: {num(r.contract)} ball edi</Badge> : <Badge>{one(r.gap)} ball yetmaydi</Badge>}</li>))}</ul>
        </section>
      )}
      <Table className="compact">
        <thead><tr><th>Fan</th><th>Test</th><th>Sertifikat</th><th>Hisobga olindi</th></tr></thead>
        <tbody>{d.parts.map((p, i) => (
          <tr key={i}><td>{p.name}{i > 2 ? ` (${i - 2}-mutaxassislik)` : ' (majburiy)'}</td><td>{num(p.test)}</td><td>{num(p.cert)}</td><td><b>{num(p.score)}</b> / {num(p.max)}{p.guess && ' (taxminan)'}</td></tr>
        ))}</tbody>
      </Table>
      <details className="certs noprint" open={!!Object.keys(d.certs).length}>
        <summary>Sertifikatim bor</summary>
        <CertForm pair={d.pair} value={certs || d.certs} onChange={setCerts} locked={locked} />
      </details>
      {err && <p className="error" role="alert">{err}</p>}

      <h4>Barcha yo‘nalishlar</h4>
      <p className="muted small">{d.year} qabulidagi o‘tish ballari bilan solishtirildi. Ballar har yili o‘zgaradi, bu qabul kafolati emas. Grant tanlovi uchun kamida {num(d.min_grant)}, kontrakt uchun {num(d.min_contract)} ball kerak.</p>
      {d.programs.length ? (
        <>
          <div className="filters noprint">
            <select aria-label="Ta’lim shakli" value={form} onChange={(e) => setForm(e.target.value)}><option value="">Barcha shakllar</option>{options(2).map((x) => <option key={x}>{x}</option>)}</select>
            <select aria-label="Ta’lim tili" value={lang} onChange={(e) => setLang(e.target.value)}><option value="">Barcha tillar</option>{options(3).map((x) => <option key={x}>{x}</option>)}</select>
            <div className="searchbox"><Search size={15} /><input aria-label="Universitet yoki yo‘nalish" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Universitet yoki yo‘nalish…" /></div>
            <div className="seg">{[['ok', 'Yetadi'], ['near', 'Yaqin'], ['all', 'Hammasi']].map(([k, t]) => (
              <button key={k} className={tab === k ? 'on' : ''} aria-pressed={tab === k} onClick={() => setShow(k)}>{t}<small> {groups[k].length}</small></button>))}</div>
          </div>
          {list.length ? (
            <div className="tablewrap"><Table>
              <thead><tr><th>Yo‘nalish va universitet</th><th>Grant</th><th>Kontrakt</th><th>Holat</th></tr></thead>
              <tbody>{list.slice(0, limit).map((r, i) => (
                <tr key={i}><td className="c-wide"><b>{r.name}</b><br />{r.otm}<br /><small className="muted">{r.f} · {r.l}</small></td><td>{num(r.grant)}</td><td>{num(r.contract)}</td>
                  <td>{r.g ? <Badge color="green">Grantga yetadi</Badge> : r.k ? <Badge color="teal">Kontraktga yetadi</Badge> : <Badge>{one(r.gap)} ball yetmaydi</Badge>}</td></tr>
              ))}</tbody>
            </Table></div>
          ) : <Empty>{tab === 'ok' ? 'Bu ball bilan mos yo‘nalish topilmadi. «Yaqin» ro‘yxatini oching yoki filtrni o‘zgartiring.' : 'Yo‘nalish topilmadi. Filtrni o‘zgartiring.'}</Empty>}
          {list.length > limit && <button className="ghost noprint" onClick={() => setLimit(limit + 40)}>Yana ko‘rsatish ({list.length - limit})</button>}
        </>
      ) : <Empty>Bu fan juftligi uchun o‘tish ballari jadvalimizda yo‘q. Ballingiz yuqorida to‘g‘ri hisoblangan.</Empty>}
      <p className="muted small">Ballar: <a href="https://edu-talim.uz/otish-ballari-2026" target="_blank" rel="noreferrer">edu-talim.uz</a> va <a href="https://oliygoh.uz/oliygohlar/2026" target="_blank" rel="noreferrer">oliygoh.uz</a> (UZBMB ma’lumoti). Sertifikat qoidasi: <a href="https://lex.uz/uz/docs/7726569" target="_blank" rel="noreferrer">578-son qaror</a>. Ijodiy imtihonli yo‘nalishlar va tumanlar uchun maqsadli joylar kiritilmagan.</p>
    </div>
  );
}
