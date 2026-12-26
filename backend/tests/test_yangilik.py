"""Rasmiy yangiliklar: kanal sahifasidan xabarlarni ajratish, saqlash va ikkala rolga ko‘rsatish."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import yangilik  # noqa: E402


def post(n, text, at="2026-12-25T20:09:40+00:00", source="BaholashUz"):
    body = f'<div class="tgme_widget_message_text js-message_text" dir="auto">{text}</div>' if text else ""
    return (f'<div class="tgme_widget_message_wrap js-widget_message_wrap"><div class="tgme_widget_message" data-post="{source}/{n}">'
            f'{body}<time datetime="{at}" class="time">20:09</time></div></div>')


def test_parse():
    page = "<html>" + "".join([
        post(7, '<a href="?q=x"><b>#Milliy_sertifikat</b></a><br/><br/><tg-emoji><i class="emoji"><b>✍️</b></i></tg-emoji> <b>Çet tili &quot;B2&quot; imtihoni</b><br/><br/>Şu hafta<br/>böladi<br/><br/>Rasmiy sahifalarga obuna boʻling:<br/><a href="#">Telegram</a> |<a href="#">Facebook</a> | YouTube'),
        post(8, ""), post(9, "Prezident qarori qabul qilindi"), post(10, "OTMga qabul boşlandi")])
    rows, oldest = yangilik.parse(page, "BaholashUz")
    assert rows == [(70, "BaholashUz", 'Chet tili "B2" imtihoni', "Shu hafta bo‘ladi", "2026-12-26T01:09:40"),      # Toshkent vaqti
                    (100, "BaholashUz", "OTMga qabul boshlandi", "", "2026-12-26T01:09:40")]
    assert oldest == 7
    assert yangilik.parse(post(7, "Imtihon", source="eduuz"), "eduuz")[0][0][0] == 71       # ikki kanalning bir xil raqami to‘qnashmaydi
    with pytest.raises(ValueError):
        yangilik.parse("<html>texnik ishlar</html>", "BaholashUz")


def test_both_roles_see_news(client, main, S, T, monkeypatch):
    def fetch(source):
        if source == "eduuz":
            raise OSError("kanal ochilmadi")
        return yangilik.parse(post(1, "Eski imtihon", "2026-12-01T10:00:00+00:00") + post(2, "Yangi imtihon"), source)[0]
    monkeypatch.setattr(yangilik, "fetch", fetch)
    assert client.get("/api/news").status_code == 401
    assert main.refresh_news() is False                     # bitta manba ishlamasa ham ikkinchisi saqlanadi
    monkeypatch.setattr(yangilik, "fetch", lambda source: [(10, source, "Tuzatilgan sarlavha", "", "2026-12-01T10:00:00")] if source == "BaholashUz" else [])
    assert main.refresh_news() is True
    for h in (S, T):
        got = client.get("/api/news", headers=h).json()
        assert [n["title"] for n in got] == ["Yangi imtihon", "Tuzatilgan sarlavha"]
        assert got[0]["url"] == "https://t.me/BaholashUz/2"
    with main.db() as c:
        c.execute("DELETE FROM yangilik")
