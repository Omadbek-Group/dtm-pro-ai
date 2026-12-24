"""Admin yangi fan qo‘shadi, unga o‘qituvchi biriktiradi; o‘quvchi shu fanni tanlay oladi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402


def test_admin_adds_subject_and_teacher(client, S, T):
    assert client.post("/api/admin/subjects", json={"subject": "Informatika"}, headers=S).status_code == 403
    r = client.post("/api/admin/subjects", json={"subject": "  informatika "}, headers=T)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Informatika"
    # takror va mavjud fan nomlari (yorlig‘i bilan ham) qabul qilinmaydi
    for dup in ("Informatika", "INFORMATIKA", "Kimyo", "O‘zbekiston tarixi"):
        assert client.post("/api/admin/subjects", json={"subject": dup}, headers=T).status_code == 409, dup
    assert client.post("/api/admin/subjects", json={"subject": "1<script>"}, headers=T).status_code == 422
    subs = {s["name"]: s for s in client.get("/api/admin/subjects", headers=T).json()}
    assert subs["Informatika"]["custom"] is True and subs["Kimyo"]["custom"] is False
    assert "Informatika" in client.get("/api/admin/teachers", headers=T).json()["subjects"]
    # o‘qituvchi faqat mavjud fanga qo‘shiladi
    bad = client.post("/api/admin/teachers", json={"name": "Ali Valiyev", "subject": "Astrologiya"}, headers=T)
    assert bad.status_code == 422
    t = client.post("/api/admin/teachers", json={"name": "Ali Valiyev", "subject": "Informatika"}, headers=T)
    assert t.status_code == 200, t.text
    # o‘quvchi tanlov ro‘yxatida ham ko‘rinadi
    ch = client.get("/api/choices", headers=S).json()
    assert any(s["value"] == "Informatika" for s in ch["subjects"])
    # o‘qituvchisi bor fan o‘chmaydi; o‘qituvchi o‘chirilgach o‘chadi; asosiy fan o‘chmaydi
    assert client.delete("/api/admin/subjects/Informatika", headers=T).status_code == 409
    assert client.delete(f"/api/admin/teachers/{t.json()['id']}", headers=T).status_code == 200
    assert client.delete("/api/admin/subjects/Informatika", headers=T).status_code == 200
    assert client.delete("/api/admin/subjects/Kimyo", headers=T).status_code == 403
    assert "Informatika" not in client.get("/api/admin/teachers", headers=T).json()["subjects"]
