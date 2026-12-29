"""Test qoralamasi: fayl, rasm yoki bazadan savollar, yo‘q javobni AI taklif qiladi, ustoz saytda yoki botda tasdiqlaydi."""
import base64
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import staff  # noqa: E402
from test_kod import docx_file  # noqa: E402
import importer  # noqa: E402
import kalit  # noqa: E402
import qoralama  # noqa: E402
import speaking  # noqa: E402
import telegram  # noqa: E402

USTOZ = 701
savol = lambda n: f"{n}. {n}-savol matni?\nA) bir\nB) ikki\nC) uch\n"      # noqa: E731
TEXT = "".join(map(savol, range(1, 13)))
up = lambda name, raw: {"filename": name, "data": base64.b64encode(raw).decode()}      # noqa: E731


@pytest.fixture
def ai(monkeypatch):
    """Gapir: hamma savolga B deydi, 3-savolda ikkilanadi. down=True — ishlamaydi."""
    calls = []

    def api(path, body, timeout):
        assert path == "/api/ask" and len(body["text"]) <= 500 and len(body["board"]) <= 6000      # Gapir chegaralari
        calls.append(body)
        if state["down"]:
            raise speaking.GapirError("AI hozir javob bera olmadi")
        nums = re.findall(r"^(\d+)\. ", body["board"], re.M)
        return json.dumps({"question": "", "say": "Mana", "board": [{"kind": "title", "text": "Javoblar", "uz": ""}] + [
            {"kind": "example", "text": f"**{n}-{'?' if n == '3' else 'B'}**", "uz": "chunki ikki"} for n in nums]}).encode()
    state = {"down": False, "calls": calls}
    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", api)
    return state


@pytest.fixture
def ustoz(client, T, main, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    _, A = center(client, T, "Alfa markaz", "alfa_admin")
    return staff(client, A, "Kimyo", "alfa_kimyo")[1], staff(client, A, "Biologiya", "alfa_bio")[1]


def test_site_upload_ai_answers_teacher_confirms(client, main, ustoz, ai):
    K, B = ustoz
    new = lambda **kw: client.post("/api/teacher/drafts", headers=K, json={"title": "Kimyo, 1-mavzu", **kw})      # noqa: E731
    assert new().status_code == 422 and new(text="salom dunyo").status_code == 422
    d = new(files=[up("test.docx", docx_file(TEXT + "Javoblar: 1-A 2-C"))], count=10).json()
    q = d["questions"]
    assert len(q) == 10 and [(x["answer"], x["by"]) for x in q[:4]] == [("A", "file"), ("C", "file"), ("", ""), ("B", "ai")] and q[3]["why"] == "chunki ikki"
    assert len(ai["calls"]) == 2 and "1-savol" not in ai["calls"][0]["board"] and ai["calls"][0]["subject"] == "Kimyo"      # javobi borlari AI ga bormaydi
    assert client.get("/api/teacher/keytests", headers=K).json()["tests"] == []      # tasdiqsiz test yo‘q
    assert client.get("/api/teacher/drafts", headers=K).json()["drafts"][0]["id"] == d["id"]

    url = f"/api/teacher/drafts/{d['id']}"
    body = {"title": "Kimyo, 1-mavzu", "questions": [{k: x[k] for k in ("prompt", "options", "answer")} for x in q]}
    assert client.post(url + "/confirm", headers=K, json=body).status_code == 422      # 3-savol javobsiz
    body["questions"][2]["answer"] = "D"
    assert client.post(url + "/confirm", headers=K, json=body).status_code == 422      # bunday variant yo‘q
    body["questions"][2]["answer"] = "C"
    assert client.post(url + "/confirm", headers=B, json=body).status_code == client.delete(url, headers=B).status_code == 404
    code = client.post(url + "/confirm", headers=K, json=body).json()["code"]
    with main.db() as c:
        t = kalit.find(c, code)
    assert t["key"] == "ACC" + "B" * 7 and len(t["quiz"]) == 10 and t["quiz"][0]["prompt"] == "1-savol matni?"
    assert client.post(url + "/confirm", headers=K, json=body).status_code == 404      # ikkinchi marta yaratilmaydi
    assert client.get("/api/teacher/drafts", headers=K).json()["drafts"] == []


def test_ai_failure_and_daily_limit_keep_the_draft(client, main, ustoz, ai, monkeypatch):
    K, _ = ustoz
    ai["down"] = True
    d = client.post("/api/teacher/drafts", headers=K, json={"text": TEXT, "count": 5}).json()
    assert "o‘zingiz belgilang" in d["note"] and qoralama.missing(d["questions"]) == [1, 2, 3, 4, 5]
    ai["down"] = False
    monkeypatch.setattr(qoralama, "DAILY", 1)
    n = len(ai["calls"])
    d = client.post("/api/teacher/drafts", headers=K, json={"text": TEXT, "count": 5}).json()
    assert "Bugun AI" in d["note"] and len(ai["calls"]) == n


def test_test_from_question_bank(client, main, ustoz):
    K, _ = ustoz
    home = client.get("/api/teacher/drafts", headers=K).json()
    assert home["subject"] == "Kimyo" and home["topics"]
    for n in qoralama.COUNTS:
        d = client.post("/api/teacher/drafts/bank", headers=K, json={"count": n}).json()
        assert len(d["questions"]) == n and not qoralama.missing(d["questions"])
    d = client.post("/api/teacher/drafts/bank", headers=K, json={"count": 10, "topic": home["topics"][0]}).json()
    with main.db() as c:
        assert {c.execute("SELECT topic FROM questions WHERE subject='Kimyo' AND prompt=?", (q["prompt"],)).fetchone()[0] for q in d["questions"]} == {home["topics"][0]}


def texts(bot):
    return [p.get("text", "") for m, p in bot.sent if m == "sendMessage"]


def test_bot_file_count_fix_confirm(client, main, bot, ustoz, ai, monkeypatch):
    K, _ = ustoz
    files = {"toza": docx_file(TEXT), "rasm": b"\xff\xd8\xff rasm"}
    monkeypatch.setattr(telegram, "download", lambda fid: files[fid])
    monkeypatch.setattr(importer, "ocr", lambda name, raw: "".join(map(savol, range(1, 5))))
    bot.say("/start " + client.post("/api/me/telegram/link", headers=K).json()["url"].split("start=")[1], USTOZ)
    send = lambda caption="", **kw: bot.update(message={"chat": {"type": "private", "id": USTOZ}, "from": {"id": USTOZ}, "caption": caption, **kw})      # noqa: E731
    tap = lambda data: bot.update(callback_query={"id": "q", "from": {"id": USTOZ}, "data": data, "message": {"chat": {"type": "private", "id": USTOZ}, "text": "x"}})      # noqa: E731

    send("Kimyo 5", document={"file_id": "toza", "file_name": "test.docx"})
    keys = buttons(bot.sent[-1][1])
    assert "12 ta savol o‘qildi" in texts(bot)[-1] and [b["text"] for b in keys] == ["10 ta", "Hammasi: 12 ta"] and not ai["calls"]
    tap(keys[0]["callback_data"])
    show = bot.sent[-1][1]
    assert "10 ta savol" in show["text"] and "→ B 🤖" in show["text"] and "Javobi topilmadi: 3" in show["text"]
    assert not any(b.get("callback_data", "").endswith(" ok") for b in buttons(show))      # javobsiz savol bor: tasdiqlab bo‘lmaydi
    bot.update(message={"chat": {"type": "private", "id": USTOZ}, "from": {"id": USTOZ}, "text": "3c 7a", "reply_to_message": {"text": show["text"]}})
    show = bot.sent[-1][1]
    ok = next(b["callback_data"] for b in buttons(show) if b.get("callback_data", "").endswith(" ok"))
    assert "→ C ✍️" in show["text"] and "→ A ✍️" in show["text"]
    bot.press(ok)                                            # begona odam bosdi
    assert client.get("/api/teacher/keytests", headers=K).json()["tests"] == []
    tap(ok)
    assert "Test kodi:" in texts(bot)[-1]
    t, = client.get("/api/teacher/keytests", headers=K).json()["tests"]
    assert t["key"] == "BBCBBBABBB" and t["title"] == "Kimyo 5"
    tap(ok)
    assert "topilmadi" in texts(bot)[-1] and len(client.get("/api/teacher/keytests", headers=K).json()["tests"]) == 1

    send(photo=[{"file_id": "kichik"}, {"file_id": "rasm"}])      # rasm, izohsiz: 4 ta savol, darhol yechiladi
    assert "Rasmdan test" in texts(bot)[-1] and "4 ta savol" in texts(bot)[-1]
    tap(re.search(r"/qoralama \d+", next(b["callback_data"] for b in buttons(bot.sent[-1][1]) if "/qoralama" in b.get("callback_data", "")))[0] + " yoq")
    assert client.get("/api/teacher/drafts", headers=K).json()["drafts"] == []
    bot.say("/test", USTOZ)
    assert [b["callback_data"] for b in buttons(bot.sent[-1][1])] == ["/tayyor 10", "/tayyor 20", "/tayyor 30"]
    tap("/tayyor 20")
    assert "20 ta savol" in texts(bot)[-1] and any(b.get("callback_data", "").endswith(" ok") for b in buttons(bot.sent[-1][1]))


def test_photo_without_language_files_is_explained(client, ustoz, monkeypatch):
    K, _ = ustoz
    monkeypatch.setattr(importer, "ocr_dir", lambda: "")
    r = client.post("/api/teacher/drafts", headers=K, json={"files": [up("a.jpg", b"\xff\xd8\xff")]})
    assert r.status_code == 422 and "Rasmdan o‘qish" in r.json()["detail"]


def test_long_draft_fits_telegram():
    qs = [{"prompt": "Uzun savol matni " * 30, "options": ["a", "b"], "answer": "A", "by": "ai", "why": ""} for _ in range(qoralama.MOST)]
    assert len(qoralama.bot_text({"id": 1, "title": "T" * 120, "questions": qs})) <= 4096


def test_ocr_text_uses_one_script():
    text = importer.one_script("1. Suv formulasi?\nA) СО2 B) H2O С) NaCl D) тuz")      # OCR kirill «С)» va «СО» qaytargan
    assert qoralama.read(text)[0][0]["options"] == ["CO2", "H2O", "NaCl", "тuz"]
    assert importer.one_script("1. Столица России? А) Москва") == "1. Столица России? А) Москва"


@pytest.mark.skipif(not importer.ocr_dir(), reason="Tesseract til fayllari o‘rnatilmagan")
def test_photo_is_really_read():
    import pymupdf
    page = pymupdf.open().new_page(width=595, height=300)
    page.insert_htmlbox(pymupdf.Rect(40, 30, 560, 280), "<div style='font-family:serif;font-size:13px'>" + TEXT.replace("\n", "<br>").split("4. ")[0] + "</div>")
    qs, _ = qoralama.read(importer.ocr("rasm.png", page.get_pixmap(dpi=200).tobytes("png")))
    assert [q["options"] for q in qs] == [["bir", "ikki", "uch"]] * 3


def test_reorder_replace_and_second_variant(client, main, bot, ustoz, T):
    K, B = ustoz
    d = client.post("/api/teacher/drafts/bank", headers=K, json={"count": 10}).json()
    have = [q["prompt"] for q in d["questions"]]
    new = client.post("/api/teacher/drafts/other", headers=K, json={"prompts": have}).json()
    assert new["prompt"] not in have and new["answer"]
    bot.say("/start " + client.post("/api/me/telegram/link", headers=K).json()["url"].split("start=")[1], USTOZ)
    now = lambda: [q["prompt"] for q in client.get("/api/teacher/drafts", headers=K).json()["drafts"][0]["questions"]]      # noqa: E731
    say = lambda act: bot.say(f"/qoralama {d['id']} {act}", USTOZ)      # noqa: E731
    say("2=5")
    assert now()[1] == have[4] and now()[4] == have[1]
    say("4?")
    assert now()[3] not in have and len(set(now())) == 10
    kept = set(now())
    say("aralash")
    assert set(now()) == kept
    say("2=99")
    assert "1 dan 10 gacha" in texts(bot)[-1] and set(now()) == kept
    say("ok")
    code = client.get("/api/teacher/keytests", headers=K).json()["tests"][0]["code"]
    copy = client.post(f"/api/teacher/keytests/{code}/copy", headers=K).json()
    assert "2-variant" in copy["title"] and {q["prompt"] for q in copy["questions"]} == kept and not qoralama.missing(copy["questions"])
    assert client.post(f"/api/teacher/keytests/{code}/copy", headers=B).status_code == 404
    admin = client.get("/api/teacher/drafts?subject=Kimyo", headers=T).json()      # admin fanni o‘zi tanlaydi
    assert "Kimyo" in admin["subjects"] and admin["topics"]
    assert len(client.post("/api/teacher/drafts/bank", headers=T, json={"subject": "Kimyo", "count": 20}).json()["questions"]) == 20
