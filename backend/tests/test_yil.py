"""«Yilnoma»: yil yakuni faqat haqiqiy va ko‘rinadigan natijalardan tuziladi."""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import yil  # noqa: E402

BUGUN = date(2026, 12, 30)


def oquvchi(client, nom):
    r = client.post("/api/auth/register", json={"name": "Yil Sinov", "username": nom, "password": "Sinov-2026x"})
    H = {"Authorization": "Bearer " + r.json()["token"]}
    return H, client.get("/api/auth/me", headers=H).json()["id"]


def savollar(c, mavzu, n, fan="Kimyo"):
    return [c.execute("INSERT INTO questions(subject,prompt,options,answer,topic) VALUES(?,?,'[\"a\",\"b\"]','B',?)", (fan, f"{mavzu} {i}", mavzu)).lastrowid for i in range(n)]


def imtihon(c, uid, at, togri, xato=(), percent=10, kind="subject", mock_id=None, bosh=()):
    detail = {**{q: {"chosen": "B", "is_correct": True} for q in togri}, **{q: {"chosen": "A", "is_correct": False} for q in xato},
              **{q: {"chosen": None, "is_correct": False} for q in bosh}}
    c.execute("INSERT INTO attempts(user_id,kind,subject,title,blocks,answers,started_at,deadline,submitted_at,status,percent,mock_id,detail) "
              "VALUES(?,?,'Kimyo','t','[]',?,?,?,?,'submitted',?,?,?)", (uid, kind, json.dumps({"1": "A"} if togri or xato else {}), at, at, at, percent, mock_id, json.dumps(detail)))


def hisob(main, uid, bugun=BUGUN):
    with main.db() as c:
        rows = c.execute("SELECT * FROM attempts WHERE user_id=? ORDER BY id", (uid,)).fetchall()
        return yil.hisobla(c, uid, bugun, [a for a in rows if main.results_visible(c, a, {"role": "student"})[0]])


def test_which_year():
    assert [yil.qaysi_yil(d) for d in (date(2026, 12, 15), date(2027, 1, 31), date(2027, 12, 15))] == [2026, 2026, 2027]


def test_empty_student(client, main, T):
    H, uid = oquvchi(client, "yil_bosh")
    assert client.get("/api/me/yil").status_code == 401
    assert client.get("/api/me/yil", headers=T).status_code == 403
    assert client.get("/api/me/yil", headers=H).json()["tayyor"] is False
    with main.db() as c:                                   # ochib, bitta ham javob bermagan
        imtihon(c, uid, "2026-12-20T10:00:00", [], bosh=savollar(c, "Bo‘sh", 2))
    assert hisob(main, uid)["tayyor"] is False


def test_year_is_counted(client, main):
    _, uid = oquvchi(client, "yil_tola")
    with main.db() as c:
        kuchli, zaif, kam = savollar(c, "Metallar", 4), savollar(c, "Genetika", 4, "Biologiya"), savollar(c, "Bitta", 1)
        yashirin = c.execute("INSERT INTO mocks(title,kind,starts_at,ends_at,results_at) VALUES('m','subject','2026-01-01T00:00:00','2026-01-01T01:00:00','2099-01-01T00:00:00')").lastrowid
        imtihon(c, uid, "2025-12-31T10:00:00", kuchli)                                  # o‘tgan yil
        imtihon(c, uid, "2026-12-20T10:00:00", kuchli[:3], [*zaif, *kam], percent=30)
        imtihon(c, uid, "2026-12-21T10:00:00", kuchli, percent=60)
        imtihon(c, uid, "2026-12-23T10:00:00", kuchli, percent=100, mock_id=yashirin)   # natijasi hali yopiq
    d = hisob(main, uid)
    assert (d["yil"], d["tayyor"], d["birinchi_kun"], d["kunlar"], d["qator"]) == (2026, True, "2026-12-20", 3, 2)
    assert (d["testlar"], d["savollar"], d["togri"], d["aniqlik"], d["varaq"]) == (2, 12, 7, 58, "111000001111")
    assert d["fanlar"][0] == {"nom": "Kimyo", "soni": 8, "foiz": 88}
    assert [m["nom"] for m in d["mavzular"]] == ["Metallar"] and d["zaif"]["nom"] == "Genetika"
    assert d["osish"] == {"tur": "subject", "fan": "Kimyo", "nuqtalar": [35, 69], "birinchi": 35, "eng": 69, "soni": 2}
    assert d["xarakter"] == {"tur": "raketa", "son": 34}


def test_character():
    tun, tong, kun = (["2026-12-20T%s:00:00" % s] * 3 for s in ("23", "06", "14"))
    osish = {"birinchi": 20, "eng": 40}
    assert yil.xarakter(kun, 5, 50, 90, osish) == {"tur": "marafon", "son": 5}
    assert yil.xarakter(kun, 1, 50, 90, osish) == {"tur": "raketa", "son": 20}
    assert yil.xarakter(tun, 1, 50, 90, None) == {"tur": "mergan", "son": 90}
    assert yil.xarakter(tun, 1, 50, 40, None) == {"tur": "tun", "son": 100}
    assert yil.xarakter(tong, 1, 50, 40, None) == {"tur": "tong", "son": 100}
    assert yil.xarakter(kun, 1, 50, 40, None) == {"tur": "boron", "son": 50}
    assert yil.xarakter(kun, 1, 30, 40, None, 4) == {"tur": "qirrali", "son": 4}
    assert yil.xarakter(tun[:2], 1, 30, 40, None) == {"tur": "kashfiyot", "son": 30}   # ikki martadan odat chiqmaydi


def test_compared_with_others(client, main):
    _, men = oquvchi(client, "yil_men")
    _, boshqa = oquvchi(client, "yil_boshqa")
    with main.db() as c:
        q = savollar(c, "Tenglik", 1)
        c.execute("DELETE FROM attempts WHERE user_id NOT IN (?,?)", (men, boshqa))
        imtihon(c, boshqa, "2026-12-20T10:00:00", q)
        for kun in (21, 22):
            imtihon(c, men, f"2026-12-{kun}T10:00:00", q)
    assert (hisob(main, men)["ortda"], hisob(main, boshqa)["ortda"]) == (100, 0)
    assert hisob(main, men)["mavzular"] == [] and hisob(main, men)["zaif"] is None       # ikki savoldan mavzu bahosi chiqmaydi
