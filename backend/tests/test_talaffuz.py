"""Talaffuz mashqi (frontend/src/ovoz.js, talaffuz.js): ovoz tanlash, eshitilgan gapni solishtirish, mashq matnlari."""
import os
import shutil
import subprocess

import pytest

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend", "src")

RUN = r"""
import assert from 'node:assert/strict';
import { rank, compare, parts, SPEECH_LANG } from './ovoz.mjs';
import { TALAFFUZ } from './talaffuz.mjs';

const v = (name, lang) => ({ name, lang });
const all = [v('eSpeak English', 'en-GB'), v('Microsoft David', 'en-US'), v('Google US English', 'en-US'), v('Sonia Online (Natural)', 'en-GB'), v('Milena', 'ru_RU'), v('Google', 'zh-CN')];
assert.deepEqual(rank(all, 'en').map((x) => x.name), ['Sonia Online (Natural)', 'Google US English', 'Microsoft David', 'eSpeak English']);
assert.equal(rank(all, 'ru')[0].name, 'Milena');
assert.deepEqual(rank(all, 'ko'), []);                       // boshqa til ovozi bilan o‘qilmaydi

const marks = (t, g, l) => compare(t, g, l).marks;
assert.deepEqual(marks('I think so.', ['i sink so'], 'en'), [true, false, true]);
assert.deepEqual(marks('I think so.', ['i sink so', 'I think so'], 'en'), [true, true, true]);   // eng yaqin taxmin
assert.deepEqual(marks('Very well.', [''], 'en'), [false, false]);
assert.deepEqual(marks('Ты ищешь ещё?', ['ты ищешь еще'], 'ru'), [true, true, true]);
assert.ok(marks('你好吗？', ['你好吗'], 'zh').every(Boolean));
assert.ok(marks('이름이 뭐예요?', ['이름이뭐예요'], 'ko').every(Boolean));   // bo‘sh joy farqi xato emas
assert.ok(marks('그가 와요.', ['그가 봐요'], 'ko').includes(false));

assert.ok(marks('أنا أتعلم العربية', ['انا اتعلم العربية'], 'ar').every(Boolean));   // hamza yozilmasa ham xato emas
assert.ok(marks('Işık çok güzel.', ['ışık çok güzel'], 'tr').every(Boolean));   // katta I turkchada ı
assert.ok(marks('İyi günler', ['iyi günler'], 'tr').every(Boolean));
assert.ok(marks('شكراً يا أستاذ', ['شكرا يا استاذ'], 'ar').every(Boolean));

assert.deepEqual(Object.keys(TALAFFUZ), Object.keys(SPEECH_LANG));
for (const [lang, { sounds }] of Object.entries(TALAFFUZ)) for (const s of sounds) {
  assert.ok(s.name && s.tip && s.items.length === 6, lang + s.name);
  for (const [text, uz, read] of s.items) {
    assert.ok(text && uz && !/\d/.test(text), text);
    assert.equal(!!read, lang === 'zh', text);
    assert.ok(marks(text, [text], lang).every(Boolean), text);
    assert.ok(parts(text, lang).length > 1, text);
  }
}
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node yo‘q")
def test_talaffuz(tmp_path):
    for name in ("ovoz", "talaffuz"):
        shutil.copy(os.path.join(SRC, name + ".js"), tmp_path / (name + ".mjs"))
    (tmp_path / "run.mjs").write_text(RUN, encoding="utf-8")
    r = subprocess.run(["node", "run.mjs"], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8", timeout=60, stdin=subprocess.DEVNULL)
    assert r.returncode == 0, r.stderr
