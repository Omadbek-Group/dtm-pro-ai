"""Yangi alifbo: bot (alifbo.py) va sayt (alifbo.js) bir xil o‘giradi, savolning ma’nosi buzilmaydi."""
import json
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import client, main  # noqa: F401,E402
import alifbo  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402

JS = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "src", "alifbo.js")


def test_letters():
    for old, new in (("O‘qish, G'alaba, SHAHAR va choy", "Öqiş, Ğalaba, ŞAHAR va çoy"), ("ma’no va san'at", "ma’no va san'at"),
                     ("CH₃COOH, CH≡CH, g'(x) va g’(2)", "CH₃COOH, CH≡CH, g'(x) va g’(2)"), ("/dasturlash va /quiz", "/dasturlash va /quiz"), ("Click, @shox_chat, https://t.me/shox", "Click, @shox_chat, https://t.me/shox")):
        assert alifbo.to_new(old) == new


def test_bot_request_keeps_links_and_commands():
    btn = {"text": "Bosh sahifa", "url": "https://t.me/x?start=sh"}, {"text": "Orqaga qaytish", "callback_data": "/quiz Rus tili ch"}
    out = alifbo.shown({"chat_id": 1, "text": "Boshlang", "reply_markup": {"inline_keyboard": [list(btn)]}})
    assert out == {"chat_id": 1, "text": "Boşlang", "reply_markup": {"inline_keyboard": [[
        {"text": "Boş sahifa", "url": "https://t.me/x?start=sh"}, {"text": "Orqaga qaytiş", "callback_data": "/quiz Rus tili ch"}]]}}


def test_language_questions_stay():
    q = {"prompt": "«Shahar» so‘zida nechta tovush bor?", "options": ["5 ta", "6 ta"], "answer": "B"}
    assert botquiz.poll(q, 1, 5, "Ona tili")["question"] == "1/5. «Shahar» so‘zida nechta tovush bor?"
    assert botquiz.poll({**q, "prompt": "Qaysi shahar poytaxt?"}, 1, 5, "Tarix")["question"] == "1/5. Qaysi şahar poytaxt?"
    assert not alifbo.convertible("Nemis tili", "Buch") and not alifbo.convertible("Matematika", "Which number is odd?")


def test_open_answer_in_either_alphabet():
    assert exams.text_ok("Çirçiq", "Chirchiq") and exams.text_ok("to‘g‘ri", "töğri") and not exams.text_ok("Cirçiq", "Chirchiq")


@pytest.mark.skipif(not shutil.which("node"), reason="node yo‘q")
def test_site_and_bot_agree_on_whole_bank(client, main, tmp_path):
    with main.db() as c:
        qs = [{"subject": r["subject"], "prompt": r["prompt"], "options": json.loads(r["options"])} for r in c.execute("SELECT * FROM questions")]
    assert len(qs) > 1000
    (tmp_path / "a.mjs").write_bytes(open(JS, "rb").read())
    (tmp_path / "q.json").write_text(json.dumps(qs), encoding="utf-8")
    (tmp_path / "run.mjs").write_text("""globalThis.localStorage = { getItem: () => null };
const { speller } = await import('./a.mjs'); const fs = await import('fs');
const qs = JSON.parse(fs.readFileSync(new URL('q.json', import.meta.url)));
fs.writeFileSync(new URL('out.json', import.meta.url), JSON.stringify(qs.map((q) => [q.prompt, ...q.options].map(speller(q.subject, q)))));""", encoding="utf-8")
    subprocess.run(["node", "run.mjs"], cwd=tmp_path, check=True, timeout=60, stdin=subprocess.DEVNULL)
    changed = 0
    for q, js in zip(qs, json.loads((tmp_path / "out.json").read_text(encoding="utf-8")), strict=True):
        texts = [q["prompt"], *q["options"]]
        py = [alifbo.to_new(t) for t in texts] if alifbo.convertible(q["subject"], " ".join(texts)) else texts
        assert py == js, q["prompt"]
        assert len(set(py)) == len(set(texts)), q["prompt"]        # o‘girilgach ikki variant bir xil bo‘lib qolmaydi
        changed += py != texts
    assert changed > 500
