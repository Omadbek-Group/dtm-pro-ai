import json

import ai_limit
import speaking
from test_api import S, T, client, login, main  # noqa: F401,E402


def snap(boot, day="2026-12-24", **models):
    return {"boot": boot, "day": day, "live": {"talks": 1, "minuteTokens": 13000, "minuteLimit": 65000, "refusedAt": 0},
            "models": {m.replace("_", "-"): {"requests": n, "tokens": 10, "errors": 0, "limit": lim, "full": full}
                       for m, (n, lim, full) in models.items()}}


def test_foiz_kun_va_qayta_ishga_tushish():
    d = ai_limit.merge({"day": "", "boots": {}, "limits": {}, "live": None}, snap("a", m1=(3, 20, False), m2=(5, None, False)))
    d = ai_limit.merge(d, snap("a", m1=(4, 20, False)))          # o‘sha server: son almashadi, qo‘shilmaydi
    d = ai_limit.merge(d, snap("b", m1=(6, None, False)))        # server qayta ishga tushdi: qo‘shiladi, chegara esda
    r = ai_limit.report(d)
    assert (r["rows"][0]["used"], r["rows"][0]["left"]) == (10, 50) and r["live"]["left"] == 80
    d = ai_limit.merge(d, snap("b", m1=(7, 20, True)))
    assert ai_limit.report(d)["rows"][0]["left"] == 0            # Google «tugadi» dedi
    d = ai_limit.merge(d, snap("b", day="2026-12-25", m1=(1, None, False)))
    assert ai_limit.report(d)["rows"][0]["left"] == 95           # yangi kun


def test_faqat_dasturchi_koradi(client, S, T, monkeypatch):
    assert client.get("/api/admin/ai", headers=T).json() == {"enabled": False}
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    monkeypatch.setattr(speaking, "api", lambda path, body, timeout: json.dumps(snap("a", gemini_x=(5, None, False))).encode())
    assert client.get("/api/admin/ai", headers=S).status_code == 403
    assert client.post("/api/admin/ai/limit", json={"model": "gemini-x", "limit": 50}, headers=S).status_code == 403
    left = lambda r: {x["model"]: x["left"] for x in r["rows"]}  # noqa: E731
    r = left(client.get("/api/admin/ai", headers=T).json())
    assert r["gemini-x"] is None and r["gemini-flash-latest"] == 100
    assert client.post("/api/admin/ai/limit", json={"model": "gemini-x", "limit": 50}, headers=T).status_code == 200
    r = client.get("/api/admin/ai", headers=T).json()
    assert r["fresh"] and left(r)["gemini-x"] == 90

    def broken(*a, **k):
        raise speaking.GapirError("yo‘q")
    monkeypatch.setattr(speaking, "api", broken)
    r = client.get("/api/admin/ai", headers=T).json()
    assert not r["fresh"] and left(r)["gemini-x"] == 90         # server yo‘q bo‘lsa ham oxirgi son ko‘rinadi
