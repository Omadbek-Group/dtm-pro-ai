"""Yangi fanlar (Rus tili, Geografiya, Huquqshunoslik) va tilni nima maqsadda, qaysi darajadan o‘rganish."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_lessons import _right, _study, gapir  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import level_topics  # noqa: E402
import otish  # noqa: E402
import sertifikat  # noqa: E402
import speaking  # noqa: E402
import spets  # noqa: E402

NEW = bank_dtm.rows(bank_dtm.FAN_BY_SUBJECT)


def test_new_questions_are_valid():
    keys = [(s, p) for s, _, p, *_ in NEW]
    assert len(keys) == len(set(keys)) and {s for s, _ in keys} == set(bank_dtm.FAN_BY_SUBJECT)
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (s, t)
    for s in bank_dtm.FAN_BY_SUBJECT:                       # ketma-ket 3 ta test takrorsiz chiqadi
        for x in spets.layout(s, 30):
            assert sum(spets.section("dtm", s, r[1]) == x["name"] for r in NEW if r[0] == s) >= 3 * x["count"], (s, x)


def test_new_subjects_reach_an_existing_site_once(client, main):
    with main.db() as c:
        n = lambda: c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        total = n()
        c.execute("DELETE FROM questions WHERE subject='Geografiya' AND source=?", (bank_dtm.SPETS_SOURCE,))
        c.execute("INSERT INTO questions(subject,topic,level,prompt,options,answer,center_id) VALUES('Geografiya','Test','','Markaz savoli','[\"a\",\"b\"]','A',1)")
        c.execute("DELETE FROM meta WHERE key='bank_fanlar_v1'")          # yangilanishdan oldingi sayt: fanni markaz o‘zi qo‘shgan
        c.execute("INSERT INTO meta(key,value) VALUES('custom_subjects',?)", (json.dumps(["Geografiya", "Informatika"]),))
        main.migrate_spets_bank(c)
        main.migrate_spets_bank(c)
        assert n() == total + 1
        assert main.custom_subjects(c) == ["Informatika"]                 # endi asosiy fan, o‘chirib bo‘lmaydi
        assert main.all_subjects(c).count("Geografiya") == 1
        assert set(bank_dtm.FAN_BY_SUBJECT) & set(sertifikat.FANLAR) <= set(exams.subject_mock_subjects(c))      # milliy sertifikati bor


def test_russian_is_not_a_foreign_language_choice(client, S):
    assert not otish.is_lang("Rus tili") and otish.programs("Rus tili|Ona tili")
    r = client.post("/api/attempts/start", json={"kind": "dtm", "part": "full", "pair": "Rus tili|Tarix"}, headers=S).json()
    client.post(f"/api/attempts/{r['id']}/submit", json={"answers": {}}, headers=S)
    a = client.post(f"/api/attempts/{r['id']}/admission", json={}, headers=S).json()
    assert a["max"] == 189 and a["parts"][-2]["max"] == 93 and a["programs"] and not a["lang_first"]
    assert spets.sources(["Huquqshunoslik"]) == [spets.SOURCES["platforma"], spets.SOURCES["bmba"]]      # DTM taqsimoti rasmiy deb aytilmaydi, sertifikatniki BMBA dan


def test_purpose_and_level(client, main, S, T, gapir):
    home = _study(client, S, "Rus tili")
    assert [x["id"] for x in home["purposes"]] == list(level_topics.PURPOSES) and len(home["levels"]) == 6
    assert "Ish suhbati savollari" in home["purposes"][1]["topics"]["B1"]
    by = {x["n"]: x for x in home["lessons"]}
    assert not by[2]["open"] and {x["purpose"] for x in by.values()} == {"", "ish", "muloqot", "sayohat", "oqish"}
    ready = [n for n, x in by.items() if x["purpose"]]
    assert all(by[n]["open"] for n in ready)                              # maqsad darslari navbatsiz
    assert client.get(f"/api/lessons/ru/{ready[0]}", headers=S).status_code == 200
    assert client.post(f"/api/lessons/ru/{ready[0]}/finish", json={"answers": _right("ru", ready[0])}, headers=S).json()["passed"]

    assert client.put("/api/me/lang", json={"goal": "boylik", "level": "A1"}, headers=S).status_code == 422
    assert client.put("/api/me/lang", json={"goal": "ish", "level": "Z9"}, headers=S).status_code == 422
    u = client.put("/api/me/lang", json={"goal": "ish", "level": "B1"}, headers=S).json()
    assert (u["lang_goal"], u["lang_level"]) == ("ish", "B1")
    u = client.put("/api/me/choice", json={"subject": "Rus tili", "center_id": None, "lang_goal": "sayohat"}, headers=S).json()["user"]
    assert (u["lang_goal"], u["lang_level"]) == ("sayohat", "B1")
    row = next(r for r in client.get("/api/teacher/students", headers=T).json() if r["id"] == u["id"])
    assert row["lang_goal"] == "sayohat"                                  # ustoz ham ko‘radi

    # Gapir rus tilini til sifatida o‘rgatadi: dars, savol va jonli suhbatga til kodi va daraja ketadi; imtihoni esa yo‘q
    i = client.post("/api/lessons/topic", json={"subject": "Rus tili", "topic": "Aeroportda", "level": "A1"}, headers=S).json()["id"]
    sent = gapir[-1][1]
    assert (sent["lang"], sent["title"], sent["level"]) == ("ru", "Aeroportda", "A1") and "subject" not in sent
    assert home["talk"] and not home["exam"] and by[ready[0]]["level"] == "A2" and "ru" not in speaking.LANGS
    for q in ("", f"?code=ru&n={ready[0]}"):
        assert "/?lang=ru&" in client.get("/api/speaking/live" + q, headers=S).json()["url"]
    assert client.post("/api/speaking/start", json={"lang": "ru"}, headers=S).status_code == 422
    assert client.get(f"/api/lessons/t/{i}", headers=S).json()["title"] == "Aeroportda"
    assert _study(client, S, "Kimyo")["purposes"] == []


def test_latin_russian_lessons_are_removed_once(client, main):
    rows = [("Rus tili", "orfografiya"), ("Rus tili", main.lessons.topic_key("Bozorda (Rus tili, A2 daraja, chet tili sifatida)")),
            ("Rus tili", "morfologiya"), ("Ona tili", "orfografiya")]
    with main.db() as c:
        c.execute("DELETE FROM meta WHERE key='rus_lessons_v1'")
        c.execute("DELETE FROM topic_lessons")
        add = lambda r: c.execute("INSERT INTO topic_lessons(subject,key,lesson) VALUES(?,?,'{}')", r)
        for r in rows:
            add(r)
        main.migrate_rus_lessons(c)
        left = lambda: [tuple(r) for r in c.execute("SELECT subject, key FROM topic_lessons ORDER BY id")]
        assert left() == rows[2:]
        add(rows[0])                                # keyin tayyorlangan yaxshi dars qoladi
        main.migrate_rus_lessons(c)
        assert rows[0] in left()
        c.execute("DELETE FROM topic_lessons")
