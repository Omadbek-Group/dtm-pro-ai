"""Yozma mashq: masalalar to‘g‘riligi, javobni o‘qish, yo‘llar."""
import math
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
import lessons  # noqa: E402
import mashq  # noqa: E402


def _value(expr: str, x: float) -> float:
    e = re.sub(r"\^\{([^}]*)\}", r"**(\1)", expr).replace("−", "-").replace("²", "**2").replace("⁴", "**4").replace(",", ".")
    e = re.sub(r"log_\{(\d)\}\(([^)]*)\)", r"math.log(\2,\1)", e).replace("√", "math.sqrt")
    e = re.sub(r"\|([^|]*)\|", r"abs(\1)", e)
    e = re.sub(r"(\d)(x)", r"\1*\2", e)
    return eval(e, {"math": math, "abs": abs, "x": x})      # faqat o‘zimizning masalalar


def test_equations_hold_for_their_answers():
    n = 0
    for q in mashq.BANK.values():
        if q["topic"] != "tenglama" or "sini yeching" not in q["prompt"].replace("Tenglamani yeching", "sini yeching") and "barcha ildiz" not in q["prompt"]:
            continue
        lines = q["prompt"].split("\n")
        if len(lines) != 2:
            continue
        left, right = lines[1].split(" = ")
        for r in q["right"]:
            assert math.isclose(_value(left, float(r)), _value(right, float(r)), abs_tol=1e-6), q
        n += 1
    assert n >= 36


def test_bank_is_clean():
    assert len(mashq.BANK) >= 150
    assert len({q["prompt"] for q in mashq.BANK.values()}) == len(mashq.BANK)
    for q in mashq.BANK.values():
        assert all(x.denominator in (1, 2, 4, 5, 8, 10, 20) for x in q["right"]), q      # aniq o‘nli kasr
        assert len(set(q["right"])) == len(q["right"]) and q["solution"]
        assert mashq.check(q, mashq.answer_text(q)) is True, q
        assert q["topic"] == "tenglama" or all(x > 0 for x in q["right"]), q
    for topic in mashq.TOPICS:
        assert {q["level"] for q in mashq.BANK.values() if q["topic"] == topic} == {1, 2, 3}


@pytest.mark.parametrize("right,text,ok", [
    ([3], "x = 3", True), ([3], "3 sm", True), ([48], "48 sm²", True), ([48], "48 sm2", True), ([54], "54 km/soat", True),
    ([2.5], "2,5", True), ([2.5], "5/2", True), ([2.5], "2.50", True), ([-2], "−2", True), ([-2], "- 2", True), ([-2], "2", False),
    ([2, 7], "2 va 7", True), ([2, 7], "x1=7, x2=2", True), ([2, 7], "2,7", True), ([2, 7], "x₁ = 2; x₂ = 7", True), ([2, 7], "2", False),
    ([1, -1, 3, -3], "±1, ±3", True), ([3], "3 yoki 4", False), ([3], "bilmayman", None), ([3], "", None), ([3], "1/0", None), ([3], "9" * 60, None),
    ([12], "12π", True), ([40], "40°", True), ([8], "8%", True), ([3], "x=3.", True)])
def test_check_reads_what_students_write(right, text, ok):
    assert mashq.check({"right": right}, text) is ok


@pytest.fixture()
def gapir(monkeypatch):
    import json
    import speaking
    calls = []
    monkeypatch.setattr(speaking, "SECRET", "test-secret")
    monkeypatch.setattr(speaking, "api", lambda path, body, timeout: calls.append((path, body)) or json.dumps(
        {"question": "", "say": "Ikkinchi qatorda ishora xato.", "board": [{"kind": "example", "text": "2x = 4", "uz": ""}]}).encode())
    return calls


def test_answering_a_task(client, S, T, gapir):
    assert client.get("/api/mashq", headers=T).status_code == 403
    home = client.get("/api/mashq", headers=S).json()
    assert [t["id"] for t in home["topics"]] == list(mashq.TOPICS)
    task = client.get("/api/mashq/next?topic=geometriya&level=2", headers=S).json()["task"]
    assert task["level"] == 2 and "right" not in task and "solution" not in task
    url, right = f"/api/mashq/{task['id']}", mashq.answer_text(mashq.BANK[task["id"]])
    assert client.post(url, json={"answer": "bilmayman"}, headers=S).status_code == 422      # o‘qib bo‘lmadi: xato sanalmaydi
    assert client.post(url, json={"answer": "987654"}, headers=S).json() == {"ok": False}
    second = client.post(url, json={"answer": "987654"}, headers=S).json()
    assert not second["ok"] and second["answer"] == right and second["solution"]
    assert client.post(url, json={"answer": right}, headers=S).json()["ok"] is True
    assert client.post(url, json={"answer": "987654"}, headers=S).json()["ok"] is False
    done = client.get("/api/mashq", headers=S).json()["topics"]
    assert next(t["done"] for t in done if t["id"] == "geometriya") == 1      # keyingi xato yechilganini o‘chirmaydi
    assert client.post("/api/mashq/yoq-1", json={"answer": "1"}, headers=S).status_code == 404

    r = client.post(url + "/work", json={"text": "Avval balandlikni topdim, keyin yuzini"}, headers=S)
    assert r.status_code == 200 and r.json()["say"].startswith("Ikkinchi")
    path, body = gapir[-1]
    assert path == "/api/ask" and len(body["text"]) <= 500 and len(body["board"]) <= 6000
    assert "Avval balandlikni" in body["board"] and right in body["board"]


def test_pick_moves_to_next_level_and_ends():
    first = {q["id"] for q in mashq.BANK.values() if q["topic"] == "masala" and q["level"] == 1}
    assert mashq.pick("masala", 1, set())["level"] == 1
    assert mashq.pick("masala", 1, first)["level"] == 2
    assert mashq.pick("masala", 3, {q["id"] for q in mashq.BANK.values() if q["level"] == 3})["level"] == 2
    assert mashq.pick("masala", 1, set(mashq.BANK)) is None


def test_work_after_lesson(client, S, gapir):
    r = client.post("/api/lessons/en/1/work", json={"text": "I am a student. She is my friend."}, headers=S)
    assert r.status_code == 200, r.text
    assert "She is my friend" in gapir[-1][1]["board"]
    assert client.post("/api/lessons/en/1/work", json={"text": "qisqa"}, headers=S).status_code == 422


def test_bir_xil_ish_bir_marta_tekshiriladi(client, S, gapir, monkeypatch):
    monkeypatch.setattr(lessons, "DAILY_ASKS", 2)
    url, x = "/api/lessons/en/1/work", {"text": "He is a doctor. We are happy."}
    first = client.post(url, json=x, headers=S).json()
    again = [client.post(url, json={"text": " He is a doctor.\n We are happy. "}, headers=S) for _ in range(3)]
    assert all(r.status_code == 200 and r.json() == first for r in again) and len(gapir) == 1      # kunlik hisobga ham kirmadi
    assert client.post(url, json={"text": "He are a doctor. We is happy."}, headers=S).status_code == 200
    assert len(gapir) == 2                                             # boshqa ish alohida tekshiriladi
    assert client.post(url, json={"text": "They are my friends today."}, headers=S).status_code == 429
    assert client.post(url, json=x, headers=S).status_code == 200      # limit tugasa ham tayyori ochiq


def test_goal_and_level(client, S, T):
    otm = client.get("/api/programs", headers=S).json()["otms"][0]
    rows = [p for o in client.get("/api/programs", headers=S).json()["otms"][:30]
            for p in [{**x, "otm": o} for x in client.get("/api/programs", params={"otm": o}, headers=S).json()["programs"]]]
    row = next(p for p in rows if p["pair"] == "Kimyo|Biologiya" or p["pair"] == "Biologiya|Kimyo")
    goal = {k: row[k] for k in ("otm", "name", "form", "lang", "pair")}
    me = client.get("/api/auth/me", headers=S).json()
    base = {"subject": "Kimyo", "center_id": me["center_id"]}
    assert client.put("/api/me/choice", json={**base, "goal": {**goal, "name": "Yo‘q"}}, headers=S).status_code == 422
    u = client.put("/api/me/choice", json={**base, "goal": goal, "level": 2}, headers=S).json()["user"]
    assert u["goal"] == goal and u["study_level"] == 2
    u = client.put("/api/me/choice", json=base, headers=S).json()["user"]      # eski ilova: maqsad yo‘qolmaydi
    assert u["goal"] == goal and u["study_level"] == 2
    g = client.get("/api/me/goal", headers=S).json()
    assert g["grant"] == row["grant"] and g["contract"] == row["contract"] and len(g["parts"]) == 5 and g["max"] == 189
    assert client.put("/api/me/choice", json={**base, "goal": None}, headers=S).json()["user"]["goal"] is None
    assert client.get("/api/me/goal", headers=S).json() == {"goal": None}
    assert client.get("/api/programs", params={"otm": otm}, headers=T).status_code == 403


def test_goal_report_uses_latest_result_of_each_subject():
    import otish
    goal = {"otm": "-", "name": "-", "form": "-", "lang": "-", "pair": "Matematika|Fizika"}
    half = {"score": 15, "max": 30}
    r = otish.goal_report(goal, {("Matematika", False): half, ("Matematika", True): {"score": 11, "max": 11}}, {})
    by = {(p["name"], p["max"]): p for p in r["parts"]}
    assert by[("Matematika", 93)]["test"] == 46.5 and by[("Matematika", 11)]["test"] == 11      # majburiy va mutaxassislik aralashmaydi
    assert r["total"] == 57.5 and "Fizika" in r["missing"] and r["grant"] is None
