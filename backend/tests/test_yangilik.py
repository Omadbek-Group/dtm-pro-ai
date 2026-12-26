"""Rasmiy yangiliklar: gov.uz sahifasidan ro‘yxat ajratish, saqlash va ikkala rolga ko‘rsatish."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import yangilik  # noqa: E402


def page(rows):
    """Ro‘yxat haqiqiy sahifadagidek bir nechta bo‘lakka bo‘linib keladi."""
    s = '6:["$",{"authority":"uzbmb","data":' + json.dumps({"data": rows}, ensure_ascii=False, separators=(",", ":")) + "}]"
    return "<html>" + "".join(f"<script>self.__next_f.push([1,{json.dumps(p, ensure_ascii=False)}])</script>" for p in (s[:60], s[60:]))


def row(i, title, anons="", date="2026-12-24 12:50:00"):
    return {"id": i, "category_id": 1, "date": date, "title": title, "anons": anons}


def test_parse():
    rows = yangilik.parse(page([row(1, 'Çet tili "B2" imtihoni', "Şu <b>hafta</b>\r\n böladi"), row(2, "Uzun", "$2a"), row(3, "Sanasiz", date="")]), "uzbmb")
    assert rows == [(1, "uzbmb", 'Chet tili "B2" imtihoni', "Shu hafta bo‘ladi", "2026-12-24T12:50:00"), (2, "uzbmb", "Uzun", "", "2026-12-24T12:50:00")]
    edu = yangilik.parse(page([row(4, "OTMga qabul boşlandi"), row(5, "Quvnoqlar va zukkolar OLIY ligasi")]), "edu")
    assert [r[0] for r in edu] == [4]                       # vazirlikdan faqat imtihon va qabulga oidi
    with pytest.raises(ValueError):
        yangilik.parse("<html>texnik ishlar</html>", "uzbmb")


def test_both_roles_see_news(client, main, S, T, monkeypatch):
    def fetch(source):
        if source == "edu":
            raise OSError("sayt ochilmadi")
        return yangilik.parse(page([row(1, "Eski sarlavha", date="2026-12-01 10:00:00"), row(2, "Yangi")]), source)
    monkeypatch.setattr(yangilik, "fetch", fetch)
    assert client.get("/api/news").status_code == 401
    assert main.refresh_news() is False                     # bitta manba ishlamasa ham ikkinchisi saqlanadi
    monkeypatch.setattr(yangilik, "fetch", lambda source: [(1, source, "Tuzatilgan sarlavha", "", "2026-12-01T10:00:00")] if source == "uzbmb" else [])
    assert main.refresh_news() is True
    for h in (S, T):
        got = client.get("/api/news", headers=h).json()
        assert [n["title"] for n in got] == ["Yangi", "Tuzatilgan sarlavha"]
        assert got[0]["url"] == "https://gov.uz/oz/uzbmb/news/view/2"
    with main.db() as c:
        c.execute("DELETE FROM yangilik")
