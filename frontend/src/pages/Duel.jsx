import React from 'react';
import { Swords, Send } from 'lucide-react';
import { Grip, Table } from '../ui';

/* Do‘st havoladan kirganda chiqadigan chorlov */
export function DuelInvite({ duel, onStart, onClose }) {
  return (
    <div className="modalbg">
      <div className="modal" role="dialog" aria-modal="true" aria-labelledby="duel-title">
        <Grip onClose={onClose} />
        <h2 id="duel-title"><Swords size={22} /> {duel.owner} sizni bellashuvga chorladi</h2>
        <p><b>{duel.title}</b>: {duel.correct} / {duel.total} to‘g‘ri javob.</p>
        <p className="muted">Siz ham aynan shu savollarni ishlaysiz. Natijangiz sizga va {duel.owner}ga ko‘rinadi.</p>
        <div className="modalbtns">
          <button className="ghost" onClick={onClose}>Hozir emas</button>
          <button className="primary" onClick={onStart}>Qabul qilish</button>
        </div>
      </div>
    </div>
  );
}

const verdict = (mine, his) => (mine > his ? 'Siz yutdingiz! 🏆' : mine < his ? 'Bu safar do‘stingiz kuchliroq' : 'Durang!');

/* Natija sahifasida: raqiblar va do‘stni chorlash */
export function DuelPanel({ result }) {
  const { url, text, rivals } = result.duel;
  const challenger = rivals.find((r) => r.challenger);
  const path = '/share/url?' + new URLSearchParams({ url: new URL(url, window.location.href).href, text });
  const share = (e) => {
    if (!window.TelegramWebviewProxy) return; // brauzerda oddiy havola ochiladi
    e.preventDefault();
    window.TelegramWebviewProxy.postEvent('web_app_open_tg_link', JSON.stringify({ path_full: path }));
  };
  return (
    <div className="panel noprint">
      <h3><Swords size={18} /> {challenger ? verdict(result.correct, challenger.correct) : rivals.length ? 'Bellashuv natijasi' : 'Do‘stingiz ham shuncha topa oladimi?'}</h3>
      {rivals.length > 0 && (
        <Table className="compact">
          <thead><tr><th>Bellashuv</th><th>To‘g‘ri</th></tr></thead>
          <tbody>
            <tr><td><b>Siz</b></td><td><b>{result.correct} / {result.total}</b></td></tr>
            {rivals.map((r, i) => <tr key={i}><td>{r.name}</td><td>{r.correct} / {r.total}</td></tr>)}
          </tbody>
        </Table>
      )}
      <p className="muted">Do‘stingiz aynan shu savollarni ishlaydi, natijalaringiz yonma-yon chiqadi.</p>
      <a className="primary btnlink" href={'https://t.me' + path} target="_blank" rel="noopener noreferrer" onClick={share}><Send size={15} /> Do‘stni chorlash</a>
    </div>
  );
}
