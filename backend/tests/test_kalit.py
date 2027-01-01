"""Kalitli test: ustoz kalit kiritadi, o‘quvchi javobni sayt yoki botdan yuboradi. Va yozilgan savolni tahrirlash."""
import base64
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, answer_key, client, login, main  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import choose, staff  # noqa: E402
from test_mustaqil import fresh  # noqa: E402
from test_qolda_ball import SET, mock, write  # noqa: E402
import importer  # noqa: E402
import kalit  # noqa: E402
import telegram  # noqa: E402

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 40
PDF = b"%PDF-1.4 test"


def test_parser():
    for text in ("1a2b3c", "1-A, 2-B\n3) c", "abc", "A B C", "1.а 2.в 3.с", "3c1a2b"):      # uchinchidan oxirgisi — kirill harflar
        assert kalit.parse(text) == "ABC", text
    assert kalit.parse("2b", 3) == "-B-" and kalit.parse("a-c", 3) == "A-C"
    for text, n in (("", None), ("salom", None), ("1a3c", None), ("a-c", None), ("1a1b", None), ("0a1b", None), ("ab", 3),
                    ("4a", 3), ("---", 3), ("1a2g", 3), ("201a", None), ("a" * 201, None), ("1б2а", None)):
        with pytest.raises(ValueError):
            kalit.parse(text, n)
    assert kalit.title_and_key("Kimyo 5\n1a2b") == ("Kimyo 5", "AB")
    assert kalit.title_and_key("1-A\n2-B") == ("Kalitli test", "AB")
    with pytest.raises(ValueError):
        kalit.parse("1a" + " " * 5000 + "2" * 5000)      # buzuq matn serverni band qilib qo‘ymasin


def test_site_flow_and_rights(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    k, K = staff(client, A, "Kimyo", "alfa_kimyo")
    _, O = staff(client, A, "Biologiya", "alfa_bio")
    _, B = center(client, T, "Beta markaz", "beta_admin")
    up = lambda name, raw: {"filename": name, "data": base64.b64encode(raw).decode()}      # noqa: E731
    new = lambda **kw: client.post("/api/teacher/keytests", headers=K, json={"title": "5-mavzu", "key": "1a2b3c4e", **kw})      # noqa: E731
    assert new(key="1a3c").status_code == 422
    assert new(files=[up("x.pdf", b"<html>")]).status_code == 422 and new(files=[up("x.exe", b"MZ")]).status_code == 422
    r = new(files=[up("savollar.txt", "1. Savol?\x01\nA) bir B) ikki".encode())])      # yozma savol Word fayl bo‘ladi
    f = client.get("/api/teacher/keytests", headers=K).json()["tests"][0]["files"][0]
    assert f.endswith(".docx") and importer.extract_text(f, client.get(f"/api/media/{f}").content) == "1. Savol?\nA) bir B) ikki"
    client.delete("/api/teacher/keytests/" + r.json()["code"], headers=K)
    r = new(files=[up("a.png", PNG), up("b.pdf", PDF)])
    assert r.status_code == 200, r.text
    code = r.json()["code"]

    h, _ = fresh(client, "Kalit_1")
    choose(client, h, center_id=a, teacher_id=k)
    d = client.get(f"/api/keytests/{code}", headers=h).json()
    assert (d["total"], d["letters"], d["result"]) == (4, "ABCDE", None) and "key" not in d and len(d["files"]) == 2
    assert client.get(f"/api/media/{d['files'][1]}").headers["content-type"] == "application/pdf"
    assert client.post(f"/api/keytests/{code}", json={"answers": "abc"}, headers=h).status_code == 422
    r = client.post(f"/api/keytests/{code}", json={"answers": "AD-E"}, headers=h).json()
    assert (r["correct"], r["total"], r["percent"], r["wrong"], r["empty"], r["key"]) == (2, 4, 50, [2], [3], None)
    assert "2/4" in client.post(f"/api/keytests/{code}", json={"answers": "ABCE"}, headers=h).json()["detail"]      # ikkinchi marta yo‘q
    assert client.get("/api/keytests/00000", headers=h).status_code == 404

    url = f"/api/teacher/keytests/{code}"
    edit = {"title": "5-mavzu", "key": "adce"}
    for H in (O, B):                                         # begona ustoz va boshqa markaz
        assert client.get("/api/teacher/keytests", headers=H).json()["tests"] == []
        assert client.get(url, headers=H).status_code == client.put(url, headers=H, json=edit).status_code == client.delete(url, headers=H).status_code == 404
    assert client.get(url, headers=h).status_code == 403
    assert client.get("/api/teacher/keytests", headers=A).json()["tests"][0]["n"] == 1

    client.put(url, headers=K, json=edit)                    # xato kalit tuzatilsa natija o‘zi to‘g‘rilanadi
    assert client.get(url, headers=K).json()[0]["correct"] == 3
    client.put(url, headers=K, json={**edit, "closed": True})
    assert client.get("/api/keytests", headers=h).json()[0]["key"] == "ADCE"      # yopilgach to‘g‘ri javoblar ochiladi
    h2, _ = fresh(client, "Kalit_2")
    assert client.post(f"/api/keytests/{code}", json={"answers": "ABCE"}, headers=h2).status_code == 409
    assert client.delete(url, headers=K).status_code == 200 and client.get("/api/keytests", headers=h).json() == []


def test_bot_flow(client, main, T, monkeypatch):
    sent = []

    def fake_api(method, **p):
        if method == "getMe":
            return {"id": 999, "username": "dtm_test_bot"}
        if method == "getFile":
            return {"file_path": p["file_id"]}
        if method == "sendDocument":
            raise telegram.TgError("wrong type of the web page content")
        sent.append((method, p))
        return {}

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    monkeypatch.setattr(telegram, "download", lambda fid: {"rasm": PNG, "pdf": PDF, "bet2": PNG + b"2"}[fid])
    telegram._me.clear()
    _, A = center(client, T, "Alfa markaz", "alfa_admin")
    _, K = staff(client, A, "Kimyo", "alfa_kimyo")
    h, _ = fresh(client, "Kalit_bot")
    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}

    def say(who, text="", **kw):
        sent.clear()
        body = {"message": {"chat": {"type": "private", "id": who}, "from": {"id": who}, **({"caption": text} if kw else {"text": text}), **kw}}
        assert client.post("/api/telegram/webhook", json=body, headers=hook).status_code == 200
        return "\n".join(p.get("text", "") for _, p in sent)

    photo = {"photo": [{"file_id": "kichik"}, {"file_id": "rasm"}]}
    assert "yoqilmagan" in say(1, "Kimyo\n1a2b3c", **photo)      # ulanmagan odam o‘ziga quiz tuzadi, ustoz testi yaratolmaydi
    for who, H in ((1, K), (2, h)):
        assert "✅" in say(who, "/start " + client.post("/api/me/telegram/link", headers=H).json()["url"].split("start=")[1])

    out = say(1, "Kimyo, 5-mavzu\n1a2b3c", **photo)
    assert "1A 2B 3C" in out
    assert "1A 2B 3C" not in sent[1][1]["text"]                         # o‘quvchiga uzatiladigan xabarda kalit yo‘q
    code = re.search(r"kodi: (\d{5})", out)[1]
    assert "qo‘shildi" in say(1, code, photo=[{"file_id": "bet2"}])
    assert "qo‘shildi" in say(1, code, document={"file_id": "pdf", "file_name": "Test.PDF"})
    assert "PDF yoki Word" in say(1, code, document={"file_id": "pdf", "file_name": "virus.exe"})
    assert "savolning javobi yo‘q" in say(1, "Kimyo\n1a3c", **photo)

    out = say(2, code)
    assert [m for m, _ in sent] == ["sendPhoto", "sendPhoto", "sendMessage", "sendMessage"]      # olinmagan fayl o‘rniga havola
    assert ".pdf" in out and "1A" not in out
    assert "tushunarsiz" in say(2, code + " salom")
    assert "2/3 (67%)" in say(2, code + " 1a2b3d")
    assert "topshirgansiz: 2/3" in say(2, code + "*abc")
    assert "topilmadi" in say(2, ("10000" if code != "10000" else "10001") + " abc")
    assert "3/3" in say(3, code + " abc")                               # akkaunti yo‘q odamga akkaunt o‘zi ochiladi
    with main.db() as c:
        c.execute("DELETE FROM users WHERE tg_id=3")
    assert "Kalit_bot: 2/3" in say(1, code)
    assert "Assalomu alaykum" in say(2, "salom") and "Test yaratish" in say(1, "salom")
    assert client.get(f"/api/teacher/keytests/{code}", headers=K).json()[0]["wrong"] == [3]      # bot va sayt bitta baza

    # ustozning Telegram’i boshqa ustozga ulansa, eskisidan uziladi
    say(1, "/start " + client.post("/api/me/telegram/link", headers=A).json()["url"].split("start=")[1])
    assert client.get("/api/teacher/keytests", headers=K).json()["linked"] is False


def test_edit_question(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    k, K = staff(client, A, "Kimyo", "alfa_kimyo")
    _, O = staff(client, A, "Biologiya", "alfa_bio")
    ids = [write(client, K, i, 2).json()["id"] for i in range(2)]
    body = {"subject": "Kimyo", "prompt": "Tuzatilgan savol", "options": ["1", "2", "3"], "answer": "C", "source": SET, "ball": 4}
    put = lambda qid, H=K, **kw: client.put(f"/api/teacher/questions/{qid}", headers=H, json={**body, **kw})      # noqa: E731
    assert put(ids[0], O).status_code == 403 and put(ids[0], answer="D").status_code == 422 and put(ids[0], source="").status_code == 422
    assert put(1).status_code in (403, 422) and put(999999).status_code == 404
    assert put(ids[0]).json()["id"] == ids[0]                # hali ishlatilmagan savol joyida o‘zgaradi

    m = mock(client, main, K).json()["id"]
    h, _ = fresh(client, "Tahrir_1")
    choose(client, h, center_id=a, teacher_id=k)
    client.post(f"/api/mocks/{m}/register", headers=h)
    att = client.post("/api/attempts/start", json={"mock_id": m}, headers=h).json()
    assert {q["ball"] for q in att["blocks"][0]["questions"]} == {4, 2}
    key = answer_key(main, att)
    new = put(ids[0], prompt="Yana tuzatildi", answer="A", ball=5).json()["id"]
    assert new != ids[0]                                      # ishlatilgan savolning nusxasi olinadi
    r = client.post(f"/api/attempts/{att['id']}/submit", json={"answers": key}, headers=h).json()
    assert (r["score"], r["max_score"]) == (6, 6)             # boshlangan ish eski javob va ball bilan tekshiriladi
    rows = {q["id"]: q for q in client.get("/api/teacher/questions?subject=Kimyo&source=" + SET, headers=K).json()["questions"]}
    assert (rows[new]["prompt"], rows[new]["answer"], rows[new]["ball"], rows[new]["center_id"]) == ("Yana tuzatildi", "A", 5, a)
    with main.db() as c:
        old = c.execute("SELECT prompt, pool FROM questions WHERE id=?", (ids[0],)).fetchone()
    assert tuple(old) == ("Tuzatilgan savol", "archive")
