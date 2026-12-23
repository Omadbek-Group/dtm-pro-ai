"""IELTS / CEFR: Listening, Reading, Writing alohida topshiriladi; bo‘lim narxlari va hamyonbop tariflar."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402
from test_english import GOOD  # noqa: E402

import exams  # noqa: E402


def submit_all_right(client, main, S, att, writings=None):
    key = answer_key(main, att)
    body = {"answers": {str(i): key[str(i)] for i in all_qids(att)}}
    if writings:
        body["writings"] = writings
    r = client.post(f"/api/attempts/{att['id']}/submit", json=body, headers=S)
    assert r.status_code == 200, r.text
    return r.json()


def test_ielts_sections_separately(client, main, S, T):
    lis = client.post("/api/attempts/start", json={"kind": "ielts", "part": "listening"}, headers=S).json()
    assert [b["name"] for b in lis["blocks"]] == ["Listening"] and not lis["writing_tasks"]
    assert lis["part"] == "listening" and lis["title"].endswith("· Listening")
    r = submit_all_right(client, main, S, lis)
    assert r["score"] == 9 and [b["name"] for b in r["breakdown"]] == ["Listening"]

    rd = client.post("/api/attempts/start", json={"kind": "ielts", "part": "reading"}, headers=S).json()
    assert [b["name"] for b in rd["blocks"]] == ["Reading"] and rd["title"].endswith("· Reading")
    assert submit_all_right(client, main, S, rd)["score"] == 9

    wr = client.post("/api/attempts/start", json={"kind": "ielts", "part": "writing"}, headers=S).json()
    assert wr["blocks"] == [] and [t["key"] for t in wr["writing_tasks"]] == ["t1", "t2"]
    r = submit_all_right(client, main, S, wr, {"t1": GOOD, "t2": GOOD})
    wb = next(b for b in r["breakdown"] if b["name"] == "Writing")
    assert [b["name"] for b in r["breakdown"]] == ["Writing"] and r["score"] == wb["band"] > 0
    # o‘qituvchi bahosi — Writing natijasi shu bo‘ladi
    ws = {w["task"]: w for w in client.get("/api/writings", headers=T).json() if w.get("attempt_id") == wr["id"]}
    client.post(f"/api/writings/{ws['t1']['id']}/grade", json={"band": 6}, headers=T)
    client.post(f"/api/writings/{ws['t2']['id']}/grade", json={"band": 7}, headers=T)
    assert client.get(f"/api/attempts/{wr['id']}", headers=S).json()["score"] == 6.5
    # bo‘limlar vaqti alohida
    assert exams.duration_for("ielts", part="writing") == 60 and exams.duration_for("ielts", part="listening") == 30


def test_cefr_sections_separately(client, main, S, T):
    for part in ("listening", "reading"):
        a = client.post("/api/attempts/start", json={"kind": "cefr", "part": part}, headers=S).json()
        assert [b["section"] for b in a["blocks"]] == [part] and not a["writing_tasks"]
        r = submit_all_right(client, main, S, a)
        assert r["percent"] == 100 and all(b.get("section") != "writing" for b in r["breakdown"])
    w = client.post("/api/attempts/start", json={"kind": "cefr", "part": "writing"}, headers=S).json()
    assert w["blocks"] == [] and [t["key"] for t in w["writing_tasks"]] == ["t11", "t12", "t2"]
    r = submit_all_right(client, main, S, w, {"t11": GOOD, "t12": GOOD, "t2": GOOD})
    ws = {x["task"]: x["id"] for x in client.get("/api/writings", headers=T).json() if x.get("attempt_id") == w["id"]}
    for k, sc in (("t11", 60), ("t12", 80), ("t2", 90)):
        client.post(f"/api/writings/{ws[k]}/grade", json={"score": sc}, headers=T)
    # rasmiy 36 ball: 1.1 — 4,8, 1.2 — 7,2, 2 — 24 dan; 60/80/90 baho 30,24 xom ball = 66,4 / 75
    assert client.get(f"/api/attempts/{w['id']}", headers=S).json()["percent"] == round(66.4 / 0.75, 2)
    # to‘liq CEFR o‘zgarmagan: Writing bilan
    full = client.post("/api/attempts/start", json={"kind": "cefr"}, headers=S).json()
    assert full["part"] == "full" and full["writing_tasks"]


def test_section_mock_and_prices(client, main, S, T):
    d = client.get("/api/public/overview").json()
    sp = d["section_prices"]
    assert sp["ielts"]["full"] < sp["ielts"]["listening"] + sp["ielts"]["reading"] + sp["ielts"]["writing"]
    assert sp["cefr"]["full"] < sum(v for k, v in sp["cefr"].items() if k != "full")
    prices = {p["name"]: p["price"] for p in d["plans"]}
    assert prices["Bitta mock"] == 10000 and prices["Pro oylik"] == 29000      # hamyonbop narxlar
    # dasturchi bo‘lim narxini o‘zgartiradi
    r = client.put("/api/teacher/section_prices", json={"prices": {"ielts": {"listening": 12000}}}, headers=T).json()
    assert r["section_prices"]["ielts"]["listening"] == 12000 and r["section_prices"]["ielts"]["reading"] == 5000
    # faqat Listening mocki
    m = client.post("/api/teacher/mocks", json={
        "title": "IELTS Listening mock", "kind": "ielts", "part": "listening", "price": 12000,
        "starts_at": "2026-01-01T00:00", "ends_at": "2099-01-01T00:00", "results_at": "2026-01-01T00:00"}, headers=T).json()
    assert m["part"] == "listening" and m["part_label"] == "Listening" and m["duration"] == 30
    client.post(f"/api/mocks/{m['id']}/register", headers=S)
    reg = next(r for r in client.get(f"/api/teacher/mocks/{m['id']}/registrations", headers=T).json())
    client.post(f"/api/teacher/registrations/{reg['id']}/paid", json={"paid": True}, headers=T)
    a = client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=S).json()
    assert [b["name"] for b in a["blocks"]] == ["Listening"] and not a["writing_tasks"]


def test_old_default_prices_migrate(main):
    import sqlite3, json  # noqa: E401
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(main.SCHEMA)
    c.execute("ALTER TABLE mocks ADD COLUMN part TEXT DEFAULT 'full'")
    c.execute("INSERT INTO plans(name,price,features) VALUES('Pro oylik',79000,'[]'),('Bitta mock',35000,'[]'),"
              "('O‘quv markazi',990000,'[]')")
    for kind, price in (("dtm", 50000), ("cefr", 70000), ("subject", 33000)):
        c.execute("INSERT INTO mocks(title,kind,starts_at,ends_at,results_at,price,created_at) VALUES('m',?,'','','',?,'')",
                  (kind, price))
    main.migrate_prices(c)
    p = {r["name"]: r["price"] for r in c.execute("SELECT * FROM plans")}
    assert p["Pro oylik"] == 29000 and p["O‘quv markazi"] == 149000
    assert p["Bitta mock"] == 35000                                 # admin o‘zgartirgan narx tegilmaydi
    m = {r["kind"]: r["price"] for r in c.execute("SELECT * FROM mocks")}
    assert m == {"dtm": 10000, "cefr": 10000, "subject": 33000}
    main.migrate_prices(c)                                          # ikkinchi marta hech narsa qilmaydi
