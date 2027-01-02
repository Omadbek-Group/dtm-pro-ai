"""Qog‘oz javob varaqasi: chop etiladi, bo‘yalgani suratdan o‘qiladi, ustoz saqlaydi (saytda va botda)."""
import base64
import os
import random
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import choose, staff  # noqa: E402
from test_mustaqil import fresh  # noqa: E402
import telegram  # noqa: E402
import varaqa  # noqa: E402

USTOZ = 7301


def photo(pdf, answers, deg=0, page=0, two=None, shade=0.3):
    """Varaqani bo‘yab, qorong‘i stol ustida qiyshiq suratga oladi."""
    import pymupdf
    doc, rnd = pymupdf.open(stream=pdf), random.Random(5)
    p = doc[page]
    for n, a in enumerate(answers):
        for k in ([ord(a) - 65] if a != "-" else []) + ([two[1]] if two and two[0] == n else []):
            x, y = varaqa.bubble(n, k)
            for _ in range(4):
                p.draw_circle((x + rnd.uniform(-1.3, 1.3), y + rnd.uniform(-1.3, 1.3)), 5.4, color=0.15, fill=0.15)
    table = pymupdf.open().new_page(width=700, height=930)
    table.draw_rect(table.rect, color=None, fill=(.35, .25, .18))
    table.insert_image(pymupdf.Rect(50, 45, 650, 890), pixmap=p.get_pixmap(dpi=150))
    for i in range(12):
        table.draw_rect(pymupdf.Rect(i * 60, 0, i * 60 + 61, 930), color=None, fill=0, fill_opacity=i / 12 * shade)
    return table.get_pixmap(matrix=pymupdf.Matrix(1.8, 1.8).prerotate(deg)).tobytes("jpg", jpg_quality=65)


@pytest.mark.parametrize("deg", (0, 5, 90, 180))
def test_photo_at_any_angle(deg):
    right = "".join(random.Random(deg).choice("ABCD-") for _ in range(90))
    raw = photo(varaqa.pdf("DTM", "48213", 90, 4, [(1042, "Ali")]), right, deg, two=(3, 1 if right[3] != "B" else 2) if right[3] != "-" else None)
    r, = varaqa.read("a.jpg", raw, lambda code: (90, 4) if code == "48213" else None)
    want = right if right[3] == "-" else right[:3] + "?" + right[4:]
    assert (r["code"], r["student"], r["answers"]) == ("48213", 1042, want)


def test_not_a_sheet():
    import pymupdf
    page = pymupdf.open().new_page()
    page.insert_text((50, 80), "1. Savol matni?  A) bir  B) ikki", fontsize=18)
    assert varaqa.read("a.png", page.get_pixmap(dpi=120).tobytes("png"), lambda c: (10, 4)) == [{}]


def test_long_screenshot_is_skipped(monkeypatch):
    """Juda uzun rasm o‘qilmaydi: 400 MB xotira olardi, serverda esa 500 MB."""
    import pymupdf
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 200, 4000))
    pix.clear_with(255)
    monkeypatch.setattr(varaqa, "_locate", lambda page: pytest.fail("uzun rasm o‘qilmasin"))
    assert varaqa.read("a.jpg", pix.tobytes("jpg"), lambda c: (10, 4)) == [{}]


@pytest.fixture
def school(client, main, T, monkeypatch):
    monkeypatch.setattr(main, "later", lambda s, fn, *a: fn(*a) if s == 0 else None)
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    b, B = center(client, T, "Beta markaz", "beta_admin")
    k, K = staff(client, A, "Kimyo", "alfa_kimyo")
    _, O = staff(client, B, "Kimyo", "beta_kimyo")
    h, _ = fresh(client, "Varaqa_1")
    choose(client, h, center_id=a, teacher_id=k)
    uid = client.get("/api/auth/me", headers=h).json()["id"]
    code = client.post("/api/teacher/keytests", headers=K, json={"title": "Kimyo, 5-mavzu", "key": "abcdabcdab"}).json()["code"]
    return {"K": K, "O": O, "h": h, "uid": uid, "code": code}


def test_print_scan_save(client, school):
    K, url = school["K"], f"/api/teacher/keytests/{school['code']}/sheet"
    assert client.get(url, headers=school["O"]).status_code == 404 and client.get(url + "?who=yoq", headers=K).status_code == 422
    blank, mine = client.get(url, headers=K).content, client.get(url + "?who=*", headers=K).content
    scan = lambda raw, H=K: client.post("/api/teacher/sheets/read", headers=H, json={"files": [{"filename": "a.jpg", "data": base64.b64encode(raw).decode()}]}).json()[0]      # noqa: E731
    r = scan(photo(blank, "ABCDABCD--"))
    assert r["student"] is None and (r["correct"], r["total"]) == (8, 10)
    r = scan(photo(mine, "ABCDABCDBB", 3))
    assert r["student"] == {"id": school["uid"], "name": "Varaqa_1"} and r["answers"] == "ABCDABCDBB" and not r["done"]
    assert "sizning testingiz emas" in scan(photo(mine, "AAAAAAAAAA"), school["O"])["error"]
    row = {"code": school["code"], "student_id": school["uid"], "answers": r["answers"]}
    save = lambda H, **kw: client.post("/api/teacher/sheets/save", headers=H, json={"rows": [{**row, **kw}]})      # noqa: E731
    assert save(school["O"]).status_code == 404 and save(K, answers="AB").status_code == 422
    assert save(K).json()["saved"] == 1 and "Oldin topshirgan: Varaqa_1" in save(K, answers="AAAAAAAAAA").json()["message"]
    assert client.get("/api/keytests", headers=school["h"]).json()[0]["correct"] == 9
    assert scan(photo(mine, "ABCDABCDBB"))["done"]


def test_bot_photo_of_a_sheet(client, main, bot, school, monkeypatch):
    mine = client.get(f"/api/teacher/keytests/{school['code']}/sheet?who=*", headers=school["K"]).content
    monkeypatch.setattr(telegram, "download", lambda fid: photo(mine, "ABCDABCDA-"))
    bot.say("/start " + client.post("/api/me/telegram/link", headers=school["K"]).json()["url"].split("start=")[1], USTOZ)
    bot.update(message={"chat": {"type": "private", "id": USTOZ}, "from": {"id": USTOZ}, "photo": [{"file_id": "x"}]})
    show = bot.sent[-1][1]
    assert "Varaqa_1" in show["text"] and "9/10" in show["text"] and "Javobsiz: 10" in show["text"]
    data = buttons(show)[0]["callback_data"]
    bot.press(data)                                          # begona odam
    assert client.get("/api/keytests", headers=school["h"]).json() == []
    for want in ("Saqlandi: Varaqa_1, 9/10", "allaqachon saqlangan"):
        bot.update(callback_query={"id": "q", "from": {"id": USTOZ}, "data": data, "message": {"chat": {"type": "private", "id": USTOZ}, "text": "x"}})
        assert want in bot.sent[-1][1]["text"]
