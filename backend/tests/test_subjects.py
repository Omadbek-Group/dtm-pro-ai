"""Admin yangi fan qo‘shadi, unga o‘qituvchi biriktiradi; o‘quvchi shu fanni tanlay oladi."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402


def test_admin_adds_subject_and_teacher(client, S, T):
    assert client.post("/api/admin/subjects", json={"subject": "Geografiya"}, headers=S).status_code == 403
    r = client.post("/api/admin/subjects", json={"subject": "  geografiya "}, headers=T)
    assert r.status_code == 200, r.text
    assert r.json()["name"] == "Geografiya"
    # takror va mavjud fan nomlari (yorlig‘i bilan ham) qabul qilinmaydi
    for dup in ("Geografiya", "GEOGRAFIYA", "Kimyo", "O‘zbekiston tarixi"):
        assert client.post("/api/admin/subjects", json={"subject": dup}, headers=T).status_code == 409, dup
    assert client.post("/api/admin/subjects", json={"subject": "1<script>"}, headers=T).status_code == 422
    subs = {s["name"]: s for s in client.get("/api/admin/subjects", headers=T).json()}
    assert subs["Geografiya"]["custom"] is True and subs["Kimyo"]["custom"] is False
    assert "Geografiya" in client.get("/api/admin/teachers", headers=T).json()["subjects"]
    # o‘qituvchi faqat mavjud fanga qo‘shiladi
    bad = client.post("/api/admin/teachers", json={"name": "Ali Valiyev", "subject": "Astrologiya"}, headers=T)
    assert bad.status_code == 422
    t = client.post("/api/admin/teachers", json={"name": "Ali Valiyev", "subject": "Geografiya"}, headers=T)
    assert t.status_code == 200, t.text
    # o‘quvchi tanlov ro‘yxatida ham ko‘rinadi
    ch = client.get("/api/choices", headers=S).json()
    assert any(s["value"] == "Geografiya" for s in ch["subjects"])
    # o‘qituvchisi bor fan o‘chmaydi; o‘qituvchi o‘chirilgach o‘chadi; asosiy fan o‘chmaydi
    assert client.delete("/api/admin/subjects/Geografiya", headers=T).status_code == 409
    assert client.delete(f"/api/admin/teachers/{t.json()['id']}", headers=T).status_code == 200
    assert client.delete("/api/admin/subjects/Geografiya", headers=T).status_code == 200
    assert client.delete("/api/admin/subjects/Kimyo", headers=T).status_code == 403
    assert "Geografiya" not in client.get("/api/admin/teachers", headers=T).json()["subjects"]
