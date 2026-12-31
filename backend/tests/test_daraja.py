"""Darajali til sertifikatlari (Goethe-Zertifikat): daraja tanlash, rasmiy tuzilish va ball, Sprechen, AI yozma bahosi."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, main  # noqa: E402,F401
import daraja  # noqa: E402
import sertifikat  # noqa: E402
import speaking  # noqa: E402

DE = "Nemis tili"
LEVELS = [(s, lv) for s, im in daraja.IMTIHON.items() for lv in im["levels"] if daraja.bor(s, lv)]


def start(client, S, subject, level, part="full"):
    r = client.post("/api/attempts/start", json={"kind": "daraja", "subject": subject, "pair": level, "part": part}, headers=S)
    assert r.status_code == 200, r.text
    return r.json()


def submit(client, S, a, answers, writings=None):
    return client.post(f"/api/attempts/{a['id']}/submit", json={"answers": answers, "writings": writings or {}}, headers=S).json()


@pytest.mark.parametrize("subject,level", LEVELS)
def test_file_matches_official_structure(subject, level):
    sp, parts = daraja.spec(subject, level), daraja.load(subject, level)
    for m in daraja.modules(subject, level):
        for rule in sp[m][2]:
            variants = [p for p in parts if p["part"] == rule[0]]
            assert len(variants) >= (2 if subject == DE else 1), rule[0]
            for p in variants:
                if m == "speaking":
                    assert len(p["says"]) == len(rule[3])
                elif daraja.is_text(rule) and m == "writing":
                    assert p["body"] and p["model"]
                else:
                    assert len(p["questions"]) == rule[1]


@pytest.mark.parametrize("subject,level", LEVELS)
def test_every_listening_part_has_its_recording(subject, level):
    """Yozuv nomi matn xeshidan: matn o‘zgarsa, ovozi ham qayta yozilishi kerak."""
    code = daraja.IMTIHON[subject]["code"]
    assert not [p["part"] for p in daraja.load(subject, level) if p["section"] == "listening" and not sertifikat.voice_file(code, p["script"])]


def test_recordings_made_later_reach_loaded_questions(client, main):
    """Savollar saytga ovozsiz chiqib, yozuvi keyin qo‘shilsa ham, har qism aynan o‘z yozuvini oladi, savollar qayta yuklanmaydi."""
    sql = "SELECT id, audio FROM passages WHERE source=? AND section='listening' AND archived=0 ORDER BY id"
    with main.db() as c:
        before = [tuple(r) for r in c.execute(sql, (daraja.SOURCE,))]
        assert before and all(a for _, a in before)
        for old in ("", "ochirilgan_eski_yozuv.mp3"):
            c.execute("UPDATE passages SET audio=? WHERE source=? AND section='listening' AND archived=0", (old, daraja.SOURCE))
            main.migrate_daraja_bank(c)
            assert [tuple(r) for r in c.execute(sql, (daraja.SOURCE,))] == before


@pytest.mark.parametrize("subject,level", LEVELS)
def test_every_level_is_its_own_exam(client, main, S, subject, level):
    a, sp = start(client, S, subject, level), daraja.spec(subject, level)
    assert a["title"] == daraja.titles(subject, level)
    size = {b["section"]: len(b["questions"]) for b in a["blocks"]}
    for m in ("listening", "reading"):
        assert size[m] == sum(p[1] for p in sp[m][2])
    plays = {p["part"]: p["plays"] for p in a["passages"].values() if p["section"] == "listening"}
    assert plays == {p[0]: p[2] for p in sp["listening"][2]}
    assert (main.parse_ts(a["deadline"]) - main.parse_ts(a["started_at"])).total_seconds() == daraja.minutes(subject, level, "full") * 60
    assert not any("yechim" in t or "mezon" in t for t in a["writing_tasks"])
    r = submit(client, S, a, answer_key(main, a))
    ball = {m["module"]: m["ball"] for m in r["daraja"]["modules"]}
    assert ball["listening"] == sp["listening"][1] and ball["reading"] == sp["reading"][1] and ball.get("speaking") is None
    if subject != DE:                                  # HSK: hozircha har qismdan bitta variant
        return
    b = start(client, S, subject, level)
    assert not set(all_qids(a)) & set(all_qids(b))      # ikkinchi marta boshqa savollar


def test_single_module(client, main, S):
    a = start(client, S, DE, "A1", "listening")
    assert a["title"] == "Goethe-Zertifikat A1 · Hören" and len(all_qids(a)) == 15 and not a["writing_tasks"]
    r = submit(client, S, a, {})
    assert r["score"] == 0 and r["max_score"] == 25 and r["level"] == "O‘tmadi" and r["speaking"] is None
    w = start(client, S, DE, "B1", "writing")
    assert not all_qids(w) and [t["key"] for t in w["writing_tasks"]] == ["W1", "W2", "W3"]
    assert client.post("/api/attempts/start", json={"kind": "daraja", "subject": DE, "pair": "Z9"}, headers=S).status_code == 422


def test_official_scores():
    b1 = lambda n: daraja.module_ball(DE, "B1", "reading", n)
    assert [b1(n) for n in (0, 1, 5, 14, 17, 18, 29, 30)] == [0, 3, 17, 47, 57, 60, 97, 100]
    assert daraja.report(DE, "B1", {"reading": 100, "listening": 59})["passed"] is False
    assert daraja.report(DE, "A1", {"reading": 25, "listening": 25, "writing": 10, "speaking": 0})["passed"]
    assert not daraja.report(DE, "A2", {"reading": 25, "listening": 25, "writing": 20, "speaking": 14})["passed"]
    assert not daraja.report(DE, "A2", {"reading": 14, "listening": 15, "writing": 15, "speaking": 25})["passed"]


def test_ai_checks_writing_then_speaking(client, main, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    sent = []

    def api(path, payload, timeout):
        sent.append(payload)
        return json.dumps({"parts": [{"part": p["part"], "score": p["max"], "comment": "yaxshi"} for p in payload["exam"]["parts"]],
                           "answers": ["ja"] * len(payload["items"]), "tips": ["mashq"], "mistakes": []}).encode()

    monkeypatch.setattr(speaking, "api", api)
    a = start(client, S, DE, "A1")
    r = submit(client, S, a, answer_key(main, a), {"W2": "Liebe Anna, " + "ich komme am Montag und bringe Kuchen mit. " * 4})
    assert r["ai_writing"] and r["writings"][0]["auto_score"] == 70
    r = client.post(f"/api/attempts/{a['id']}/ai-writing", headers=S).json()
    assert not r["ai_writing"] and r["writings"][0]["auto"]["ai"]["comment"] == "yaxshi" and r["score"] == 75
    assert sent[0]["items"][0]["text"].startswith("Liebe Anna") and sent[0]["exam"]["parts"][0]["max"] == 10
    assert client.post(f"/api/attempts/{a['id']}/ai-writing", headers=S).status_code == 400      # faqat bir marta
    body = {"lang": "de", "attempt_id": a["id"], "level": "A1"}
    assert client.post("/api/speaking/start", json={**body, "level": "B1"}, headers=S).status_code == 400
    sp = client.post("/api/speaking/start", json=body, headers=S).json()
    assert sp["title"] == "Goethe-Zertifikat A1" and [t["part"] for t in sp["tasks"]] == ["S1"] * 3 + ["S2"] * 4 + ["S3"] * 4
    done = client.post(f"/api/speaking/{sp['id']}/submit", json={"answers": [{"mime": "audio/webm", "data": "AAAA"}] * 11}, headers=S).json()
    assert done["level"] == "O‘tdi"
    r = client.get(f"/api/attempts/{a['id']}", headers=S).json()
    assert r["score"] == 100 and r["daraja"]["complete"] and r["daraja"]["passed"] and r["speaking"]["done"]


def test_speaking_alone(client, S, monkeypatch):
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    sp = client.post("/api/speaking/start", json={"lang": "de", "level": "A2"}, headers=S)
    assert sp.status_code == 200 and len(sp.json()["tasks"]) == 11 and sp.json()["tasks"][0]["card"]


def test_formats_and_mock(client, T):
    f = client.get("/api/formats").json()
    de = next(x for x in f["daraja"]["langs"] if x["value"] == DE)
    hoeren = {lv["value"]: next(m["questions"] for m in lv["modules"] if m["value"] == "listening") for lv in de["levels"]}
    assert hoeren["A1"] == 15 and hoeren["A2"] == 20 and hoeren["B1"] == 30
    assert [x["value"] for x in f["cefr"]["langs"]] == ["Ingliz tili", "Turk tili", "Arab tili"]      # nemis, xitoy va koreys tilining o‘z imtihoni bor
    body = {"title": "Goethe mock", "kind": "daraja", "subject": DE, "pair": "A2", "starts_at": "2026-01-01T00:00",
            "ends_at": "2099-01-01T00:00", "results_at": "2099-01-01T00:00", "price": 0}
    m = client.post("/api/teacher/mocks", json=body, headers=T).json()
    assert m["subjects"] == [DE] and m["duration"] == 90 and m["kind_label"] == "Goethe-Zertifikat A2"
    assert client.post("/api/teacher/mocks", json={**body, "pair": "X"}, headers=T).status_code == 422


def test_chinese_is_hsk_only(client, S, T, monkeypatch):
    """Xitoy tilida B1/B2/C1 beradigan Multilevel ochilmaydi: faqat HSK."""
    monkeypatch.setattr(speaking, "SECRET", "test-kalit")
    assert client.post("/api/attempts/start", json={"kind": "cefr", "subject": "Xitoy tili"}, headers=S).status_code == 422
    assert client.post("/api/speaking/start", json={"lang": "zh"}, headers=S).status_code == 422
    body = {"title": "Xitoy tili mock", "kind": "cefr", "subject": "Xitoy tili", "starts_at": "2026-01-01T00:00",
            "ends_at": "2099-01-01T00:00", "results_at": "2099-01-01T00:00", "price": 0}
    assert client.post("/api/teacher/mocks", json=body, headers=T).status_code == 422
    a = client.post("/api/attempts/start", json={"kind": "daraja", "subject": "Xitoy tili", "pair": "3", "part": "reading"}, headers=S).json()
    assert {q["level"] for b in a["blocks"] for q in b["questions"]} == {"HSK 3"}


def test_topik_points_and_grades():
    """Rasmiy ballar yig‘indisi 100, bosqich umumiy ballga qarab beriladi."""
    ko = "Koreys tili"
    for m, n in (("listening", 30), ("reading", 40)):
        assert daraja.xom_max(ko, "I", m) == 100 == daraja.vaznli(ko, "I", m, [True] * n)
    assert daraja.vaznli(ko, "I", "listening", [True] * 3 + [False] * 27) == 11      # 4 + 4 + 3
    def label(level, **balls):
        return daraja.report(ko, level, balls)["daraja"]
    assert [label("I", listening=x, reading=x) for x in (39, 40, 69, 70)] == ["O‘tmadi", "1-bosqich", "1-bosqich", "2-bosqich"]
    assert [label("II", listening=a, reading=b, writing=c) for a, b, c in ((40, 40, 39), (40, 40, 40), (50, 50, 50), (70, 70, 50), (80, 80, 70))] == \
        ["O‘tmadi", "3-bosqich", "4-bosqich", "5-bosqich", "6-bosqich"]


def test_topik_writing_is_counted_in_characters(client, main, S):
    a = start(client, S, "Koreys tili", "II", "writing")
    assert [t["key"] for t in a["writing_tasks"]] == ["W1", "W2", "W3", "W4"]
    r = submit(client, S, a, {}, {"W1": "㉠ 만날 수 없게 되었습니다 ㉡ 바꿔도 될까요", "W3": "이용자 수가 늘었다. " * 9})      # 53: 200 belgidan 107 tasi
    got = {w["task"]: w["auto_score"] for w in r["writings"]}
    assert got["W1"] == 70 and 30 < got["W3"] < 45
