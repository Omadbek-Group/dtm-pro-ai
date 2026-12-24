"""O‘qituvchi DTM savolini qo‘lda yozadi, har savolga ball qo‘yadi va shu testni o‘quvchilariga ochadi."""
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, answer_key, client, login, main  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import choose, staff  # noqa: E402
from test_mustaqil import fresh  # noqa: E402

SET = "Kimyo, 1-chorak"


def write(client, h, n, ball, **kw):
    return client.post("/api/teacher/questions", headers=h, json={
        "subject": "Kimyo", "prompt": f"Qo‘lda yozilgan {n}-savol", "options": ["bir", "ikki", "uch", "to‘rt"], "answer": "B",
        "source": SET, "ball": ball, **kw})


def mock(client, main, h, **kw):
    n = main.now()
    return client.post("/api/teacher/mocks", headers=h, json={
        "title": "Chorak testi", "kind": "dtm", "part": "fan", "subject": "Kimyo", "source": SET, "starts_at": main.ts(n - timedelta(hours=1)),
        "ends_at": main.ts(n + timedelta(hours=1)), "results_at": main.ts(n - timedelta(minutes=30)), **kw})


def test_teacher_writes_questions_with_points(client, main, T):
    a, A = center(client, T, "Alfa markaz", "alfa_admin")
    k, K = staff(client, A, "Kimyo", "alfa_kimyo")
    _, O = staff(client, A, "Biologiya", "alfa_bio")
    ids = [write(client, K, i, b).json()["id"] for i, b in enumerate((2, 3.5, None))]
    row = next(x for x in client.get("/api/teacher/questions", headers=K).json()["sources"] if x["source"] == SET)
    assert (row["count"], row["balls"]) == (3, 8.6)                                  # bali yozilmagani — rasmiy 3,1

    m = mock(client, main, K)
    assert m.status_code == 200, m.text
    h, _ = fresh(client, "Ball_1")
    choose(client, h, center_id=a, teacher_id=k)
    client.post(f"/api/mocks/{m.json()['id']}/register", headers=h)
    att = client.post("/api/attempts/start", json={"mock_id": m.json()["id"]}, headers=h).json()
    qs = att["blocks"][0]["questions"]
    assert {q["id"]: q["ball"] for q in qs} == dict(zip(ids, (2, 3.5, 3.1)))         # faqat o‘z savollari, bazadan qo‘shilmaydi

    assert client.put(f"/api/teacher/questions/{ids[1]}/ball", json={"ball": 50}, headers=K).status_code == 200
    key = answer_key(main, att)
    r = client.post(f"/api/attempts/{att['id']}/submit", json={"answers": {str(i): key[str(i)] for i in ids[:2]}}, headers=h).json()
    assert (r["score"], r["max_score"]) == (5.5, 8.6)                                # keyin o‘zgargan ball boshlangan ishga tegmaydi
    assert r["breakdown"][0]["correct"] == 2 and r["percent"] == 64.0

    # begona fan o‘qituvchisi va boshqa markaz bu savolga tegolmaydi
    _, B = center(client, T, "Beta markaz", "beta_admin")
    for H in (O, B):
        assert client.put(f"/api/teacher/questions/{ids[0]}/ball", json={"ball": 1}, headers=H).status_code == 403


def test_limits_and_official_points_stay(client, main, T):
    _, A = center(client, T, "Alfa markaz", "alfa_admin")
    _, K = staff(client, A, "Kimyo", "alfa_kimyo")
    for bad in ({"ball": 0}, {"ball": -1}, {"ball": 101}, {"ball": 2, "source": ""}, {"ball": 2, "source": "DTM PRO: rasmiy dastur bo‘yicha savollar"}):
        assert write(client, K, 1, **{"ball": 2, **bad}).status_code == 422, bad
    assert write(client, K, 1, 9).status_code == 200
    # fan o‘qituvchisi to‘liq DTM yoki begona fan testini ocholmaydi
    for bad in ({"part": "full", "pair": "Kimyo|Biologiya"}, {"part": "majburiy"}, {"subject": "Biologiya"}):
        assert mock(client, main, K, **bad).status_code == 403, bad
    platform = client.get("/api/teacher/questions?subject=Kimyo", headers=T).json()["questions"]
    pid = next(q["id"] for q in platform if not q["center_id"])
    assert client.put(f"/api/teacher/questions/{pid}/ball", json={"ball": 5}, headers=T).status_code == 422
    # rasmiy testda ball 3,1 bo‘lib qoladi
    h, _ = fresh(client, "Ball_2")
    choose(client, h)
    att = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Kimyo"}, headers=h).json()
    assert att["blocks"][0]["weight"] == 3.1 and not any("ball" in q for q in att["blocks"][0]["questions"])
