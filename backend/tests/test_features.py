"""Yangi imkoniyatlar: PDF/Word yuklash, alohida variantlar, fan o‘qituvchilari, Rasch."""
import base64
import io
import os
import sys
from datetime import timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402

import importer  # noqa: E402
import rasch  # noqa: E402

SAMPLE = """KIMYO TEST — 1-variant
F.I.Sh: ____________

1. Suvning formulasi qaysi?
A) H2O B) CO2 C) NaCl D) O2
Javob: A

2. Quyidagi fikrlardan to‘g‘rilarini toping:
1) Kislorod gaz
2) Temir metall
3) Suv qattiq
A) 1,2 B) 2,3
C) 1,3 D) faqat 3

3. Eng yengil element?
A) Geliy
*B) Vodorod
C) Litiy
D) Uglerod

4. Osh tuzi formulasi
A) KCl B) NaCl C) CaCl2 D) MgCl2

Javoblar: 1-A 2-A 3-B 4-B
"""


def b64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def make_pdf(lines):
    """Kutubxonasiz eng oddiy matnli PDF."""
    esc = lambda t: t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = "BT /F1 12 Tf 50 800 Td 14 TL " + " ".join(f"({esc(t)}) Tj T*" for t in lines) + " ET"
    objs = [
        "<</Type/Catalog/Pages 2 0 R>>",
        "<</Type/Pages/Kids[3 0 R]/Count 1>>",
        "<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R/Resources<</Font<</F1 5 0 R>>>>>>",
        f"<</Length {len(stream)}>>stream\n{stream}\nendstream",
        "<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out, offs = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode()
    out += "".join(f"{o:010d} 00000 n \n" for o in offs).encode()
    out += f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{xref}\n%%EOF".encode()
    return out


# ─── fayldan ajratish ───
def test_parse_formats():
    r = importer.parse_questions(SAMPLE)
    qs = r["questions"]
    assert [q["num"] for q in qs] == [1, 2, 3, 4] and r["key_found"]
    assert qs[0]["options"] == ["H2O", "CO2", "NaCl", "O2"] and qs[0]["answer"] == "A"
    assert "1) Kislorod gaz" in qs[1]["prompt"] and qs[1]["options"][0] == "1,2"  # fikrlar ro‘yxati bo‘linmadi
    assert qs[2]["answer"] == "B" and qs[2]["options"][1] == "Vodorod"          # yulduzcha
    assert qs[3]["answer"] == "B"                                               # fayl oxiridagi kalit
    assert r["problem_numbers"] == []


def test_parse_reports_missing_answer():
    r = importer.parse_questions("1. Savol bir?\nA) x B) y C) z D) w\n2. Savol ikki?\nA) 1 B) 2")
    assert r["questions"][0]["answer"] is None and r["problem_numbers"] == [1, 2]


def test_unsupported_and_scanned_files():
    for name, data in (("test.doc", b"xx"), ("rasm.png", b"xx"), ("bo'sh.pdf", make_pdf([" "]))):
        try:
            importer.extract_text(name, data)
            raise AssertionError(name)
        except ValueError:
            pass


def test_import_pdf_via_api(client, T):
    pdf = make_pdf(["1. 2+2 nechaga teng?", "A) 3 B) 4 C) 5 D) 6", "Javob: B",
                    "2. 3*3 nechaga teng?", "A) 9 B) 6 C) 3 D) 12", "Javob: A"])
    r = client.post("/api/teacher/questions/import/preview",
                    json={"filename": "matematika-test.pdf", "data": b64(pdf)}, headers=T)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["total"] == 2 and d["ready"] == 2 and d["source"] == "matematika-test"
    assert d["questions"][0]["options"] == ["3", "4", "5", "6"] and d["questions"][0]["answer"] == "B"


def test_import_docx_highlight_and_save(client, T):
    import docx
    doc = docx.Document()
    doc.add_paragraph("1. Hujayraning energiya markazi?")
    for i, t in enumerate(["A) Yadro", "B) Mitoxondriya", "C) Ribosoma", "D) Lizosoma"]):
        run = doc.add_paragraph().add_run(t)
        if i == 1:
            run.font.highlight_color = 7  # sariq bo‘yoq
    doc.add_paragraph("2. Fotosintez qayerda boradi?")
    doc.add_paragraph("A) Xloroplast B) Yadro C) Vakuola D) Membrana")
    doc.add_paragraph("Javob: A")
    buf = io.BytesIO()
    doc.save(buf)
    d = client.post("/api/teacher/questions/import/preview",
                    json={"filename": "bio.docx", "data": b64(buf.getvalue())}, headers=T).json()
    assert [q["answer"] for q in d["questions"]] == ["B", "A"]
    assert d["questions"][0]["options"][1] == "Mitoxondriya"
    body = {"subject": "Biologiya", "source": "bio-1", "topic": "Hujayra",
            "questions": [{k: q[k] for k in ("prompt", "options", "answer")} for q in d["questions"]]}
    r = client.post("/api/teacher/questions/bulk", json=body, headers=T)
    assert r.status_code == 200 and r.json()["saved"] == 2
    lst = client.get("/api/teacher/questions?source=bio-1", headers=T).json()
    assert len(lst["questions"]) == 2 and {"source": "bio-1", "subject": "Biologiya", "count": 2, "balls": None} in lst["sources"]
    assert client.post("/api/teacher/questions/delete_source", json={"source": "bio-1"}, headers=T).json()["deleted"] == 2


# ─── har o‘quvchiga alohida variant ───
def test_each_student_gets_own_variant(client, main):
    heads = []
    for n in ("ali_v", "vali_v"):
        client.post("/api/auth/register", json={"name": n, "username": n, "password": "secret123"})
        heads.append(login(client, n, "secret123"))
    atts = [client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=h).json()
            for h in heads]
    assert atts[0]["variant_code"] and all(a["variant_code"].startswith("V-") for a in atts)
    order = [all_qids(a) for a in atts]
    opts = [{q["id"]: q["options"] for b in a["blocks"] for q in b["questions"]} for a in atts]
    common = set(order[0]) & set(order[1])
    assert order[0] != order[1] or any(opts[0][i] != opts[1][i] for i in common)
    # aralashtirilgan variantda ham to‘g‘ri javoblar to‘liq ball beradi
    for a, h in zip(atts, heads):
        key = answer_key(main, a)
        r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": key}, headers=h).json()
        assert r["correct"] == r["total"] == len(key)
        assert all(q["is_correct"] for b in r["blocks"] for q in b["questions"])


# ─── rollar ───
def test_admin_creates_subject_teacher_with_scoped_access(client, main, S, T):
    me = client.get("/api/auth/me", headers=T).json()
    assert me["is_admin"] is True
    body = {"name": "Kimyo ustozi", "username": "kimyo_ustoz", "password": "KimyoParol1", "subject": "Kimyo"}
    assert client.post("/api/admin/teachers", json=body, headers=S).status_code == 403
    assert client.post("/api/admin/teachers", json=body, headers=T).status_code == 200
    K = login(client, "kimyo_ustoz", "KimyoParol1")
    assert client.get("/api/auth/me", headers=K).json()["is_admin"] is False
    assert client.get("/api/admin/teachers", headers=K).status_code == 403
    # o‘quvchi Kimyo va Biologiya bo‘yicha test topshiradi
    ids = {}
    for subj in ("Kimyo", "Biologiya"):
        a = client.post("/api/attempts/start", json={"kind": "subject", "subject": subj}, headers=S).json()
        client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S)
        ids[subj] = a["id"]
    mine = client.get("/api/teacher/results", headers=K).json()
    assert [r["id"] for r in mine] == [ids["Kimyo"]] and mine[0]["my_block"]["subject"] == "Kimyo"
    assert len(client.get("/api/teacher/results", headers=T).json()) == 2            # admin hammasini ko‘radi
    assert client.get(f"/api/attempts/{ids['Biologiya']}", headers=K).status_code == 404
    assert client.get(f"/api/attempts/{ids['Kimyo']}", headers=K).json()["hidden"] is False
    assert client.get("/api/teacher/stats", headers=K).json()["attempts"] == 1
    # savollar: faqat o‘z fani
    q = {"subject": "Biologiya", "prompt": "Savol?", "options": ["a", "b"], "answer": "A"}
    assert client.post("/api/teacher/questions", json=q, headers=K).status_code == 403
    assert client.post("/api/teacher/questions", json={**q, "subject": "Kimyo"}, headers=K).status_code == 200
    assert set(client.get("/api/teacher/questions", headers=K).json()["subjects"]) == {"Kimyo"}
    # mock: faqat o‘z fanidan «Fan mock»; to‘lov — faqat admin
    mk = {"title": "Kimyo oraliq", "kind": "subject", "subject": "Kimyo", "starts_at": "2027-01-10T09:00",
          "ends_at": "2027-01-10T12:00", "results_at": "2027-01-12T18:00", "price": 0}
    assert client.post("/api/teacher/mocks", json=mk, headers=K).status_code == 200
    assert client.post("/api/teacher/mocks", json={**mk, "subject": "Biologiya"}, headers=K).status_code == 403
    assert client.post("/api/teacher/mocks", json={**mk, "kind": "dtm", "pair": "Kimyo|Biologiya"}, headers=K).status_code == 403
    assert client.post("/api/teacher/registrations/1/paid", json={"paid": True}, headers=K).status_code == 403
    # admin parolni tiklaydi va o‘qituvchini o‘chiradi
    tid = next(t["id"] for t in client.get("/api/admin/teachers", headers=T).json()["teachers"] if t["subject"] == "Kimyo")
    assert client.post(f"/api/admin/teachers/{tid}/password", json={"password": "YangiParol22"}, headers=T).status_code == 200
    assert client.get("/api/auth/me", headers=K).status_code == 401
    assert client.delete(f"/api/admin/teachers/{tid}", headers=T).status_code == 200
    admin_id = client.get("/api/auth/me", headers=T).json()["id"]
    assert client.delete(f"/api/admin/teachers/{admin_id}", headers=T).status_code == 403


# ─── Rasch ───
def test_rasch_calibration_orders_people_and_items():
    import random
    rnd = random.Random(7)
    true_b = {i: -2 + i * 0.2 for i in range(20)}
    true_t = {p: -2 + p * 0.1 for p in range(40)}
    resp = {p: {i: int(rnd.random() < 1 / (1 + 2.718281828 ** -(t - true_b[i]))) for i in true_b}
            for p, t in true_t.items()}
    th, b = rasch.calibrate(resp)
    assert abs(sum(b.values())) < 1e-6
    assert b[19] > b[0] and th[39] > th[0]
    ts, method = rasch.t_scores(th)
    assert method == "cohort" and abs(sum(ts.values()) / len(ts) - 50) < 1e-6
    assert rasch.grade(70) == "A+" and rasch.grade(46) == "C" and rasch.grade(45.9) == "Sertifikatsiz"
    assert rasch.ball75(90) == 75 and rasch.ball75(-3) == 0


def test_mock_rasch_ranking(client, main, T, monkeypatch):
    mk = {"title": "Biologiya Rasch mock", "kind": "subject", "subject": "Biologiya",
          "starts_at": (main.now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
          "ends_at": (main.now() + timedelta(hours=2)).strftime("%Y-%m-%dT%H:%M"),
          "results_at": (main.now() + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M"), "price": 0}
    m = client.post("/api/teacher/mocks", json=mk, headers=T).json()
    attempts = []
    for k, right in enumerate((30, 20, 10)):
        u = f"rasch_{k}"
        client.post("/api/auth/register", json={"name": u, "username": u, "password": "secret123"})
        h = login(client, u, "secret123")
        assert client.post(f"/api/mocks/{m['id']}/register", headers=h).status_code == 200
        a = client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=h).json()
        key = answer_key(main, a)
        ans = dict(list(key.items())[:right])
        r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": ans}, headers=h).json()
        assert r["hidden"] is True
        attempts.append((a["id"], h))
    r = client.post(f"/api/teacher/mocks/{m['id']}/rasch", headers=T).json()
    assert r["participants"] == 3 and r["method"] == "logit"
    rows = client.get(f"/api/mocks/{m['id']}/ranking", headers=T).json()["rows"]
    balls = [x["rasch_ball"] for x in rows]
    assert balls == sorted(balls, reverse=True) and balls[0] > balls[-1] and rows[0]["rasch_grade"]
    res = client.get("/api/teacher/results?mock_id=%d" % m["id"], headers=T).json()
    assert all(x["rasch_ball"] is not None and x["variant_code"] for x in res)
    # e’lon kunidan keyin o‘quvchi Rasch ballini ko‘radi
    real_now = main.now
    monkeypatch.setattr(main, "now", lambda: real_now() + timedelta(days=2))
    full = client.get(f"/api/attempts/{attempts[0][0]}", headers=attempts[0][1]).json()
    assert full["hidden"] is False and full["rasch"]["ball"] == rows[0]["rasch_ball"]
    assert full["rasch"]["method"].startswith("mock")


# ─── jonli kuzatuv, taxminiy natija, Rasch’ni bekor qilish ───
def test_live_monitor_shows_progress(client, main, S, T):
    a = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=S).json()
    qid = str(all_qids(a)[0])
    client.put(f"/api/attempts/{a['id']}/answers", json={"answers": {qid: "A"}}, headers=S)
    live = client.get("/api/teacher/live", headers=T).json()
    row = live["active"][0]
    assert row["student_name"] == "Demo O‘quvchi" and row["answered"] == 1 and row["total"] == len(all_qids(a)) == 40
    assert row["seconds_left"] > 0 and row["variant_code"]
    assert client.get("/api/teacher/live", headers=S).status_code == 403
    client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {qid: "A"}}, headers=S)
    live = client.get("/api/teacher/live", headers=T).json()
    assert live["active"] == [] and live["recent"][0]["id"] == a["id"]


def test_hidden_result_shows_estimate_and_rasch_reset(client, main, T, monkeypatch):
    mk = {"title": "Kimyo taxmin mock", "kind": "subject", "subject": "Kimyo",
          "starts_at": (main.now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
          "ends_at": (main.now() + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M"),
          "results_at": (main.now() + timedelta(days=3)).strftime("%Y-%m-%dT%H:%M"), "price": 0}
    m = client.post("/api/teacher/mocks", json=mk, headers=T).json()
    heads = []
    for k in range(8):      # savollar tasodifiy: 6 kishida hech bir savol yetarli marta tushmay qolishi mumkin edi
        u = f"taxmin_{k}"
        client.post("/api/auth/register", json={"name": u, "username": u, "password": "secret123"})
        h = login(client, u, "secret123")
        client.post(f"/api/mocks/{m['id']}/register", headers=h)
        a = client.post("/api/attempts/start", json={"mock_id": m["id"]}, headers=h).json()
        key = answer_key(main, a)
        r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": dict(list(key.items())[:5 + k * 4])},
                        headers=h).json()
        # e’lon kunigacha: ball yashirin, lekin taxminiy Rasch va e’lon sanasi ko‘rinadi
        assert r["hidden"] is True and "score" not in r and r["results_at"] == m["results_at"]
        assert r["estimate"]["ball"] is not None and r["estimate"]["grade"]
        heads.append((a["id"], h))
    row = client.get("/api/me/attempts", headers=heads[0][1]).json()[0]
    assert row["hidden"] and row["estimate"]["ball"] is not None
    with main.db() as c:
        before = {r[0]: r[1] for r in c.execute("SELECT id, difficulty FROM questions WHERE subject='Kimyo'")}
    # mock tugadi → Rasch avtomatik kalibrlanadi
    real_now = main.now
    monkeypatch.setattr(main, "now", lambda: real_now() + timedelta(hours=2))
    rows = client.get(f"/api/mocks/{m['id']}/ranking", headers=T).json()["rows"]
    with main.db() as c:
        meth = {r[0] for r in c.execute("SELECT rasch_method FROM attempts WHERE mock_id=?", (m["id"],))}
        changed = c.execute("SELECT COUNT(*) FROM questions WHERE base_difficulty IS NOT NULL").fetchone()[0]
    assert meth == {"mock-logit"} and changed > 0 and len(rows) == 8
    # bekor qilish → asl holi: qiyinliklar va ballar dastlabki holatga qaytadi, qayta avtomatik hisoblanmaydi
    r = client.post(f"/api/teacher/mocks/{m['id']}/rasch/reset", headers=T).json()
    assert r["reset"] == 8
    client.get(f"/api/mocks/{m['id']}/ranking", headers=T)
    with main.db() as c:
        after = {r[0]: r[1] for r in c.execute("SELECT id, difficulty FROM questions WHERE subject='Kimyo'")}
        meth = {r[0] for r in c.execute("SELECT rasch_method FROM attempts WHERE mock_id=?", (m["id"],))}
    assert after == before and meth == {"bank"}
    # qayta yoqish
    assert client.post(f"/api/teacher/mocks/{m['id']}/rasch", headers=T).json()["participants"] == 8


# ─── rasm, formula va qiyinlik bo‘yicha ball ───
def _png(w=40, h=30):
    import pymupdf
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, w, h), False)
    pix.clear_with(200)
    return pix.tobytes("png")


def test_docx_images_and_formulas(client, T):
    import docx
    from docx.oxml import parse_xml
    M = "http://schemas.openxmlformats.org/officeDocument/2006/math"
    doc = docx.Document()
    p = doc.add_paragraph("1. Hisoblang: ")
    p._p.append(parse_xml(
        f'<m:oMath xmlns:m="{M}"><m:f><m:num><m:r><m:t>a+b</m:t></m:r></m:num><m:den><m:r><m:t>2</m:t></m:r></m:den></m:f>'
        f'<m:r><m:t>+</m:t></m:r><m:sSup><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup></m:sSup>'
        f'<m:r><m:t>+</m:t></m:r><m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/><m:e><m:r><m:t>9</m:t></m:r></m:e></m:rad>'
        f'</m:oMath>'))
    doc.add_paragraph().add_run().add_picture(io.BytesIO(_png()))
    for t in ("A) 1", "B) 2", "C) 3"):
        doc.add_paragraph(t)
    q = doc.add_paragraph("D) ")
    q.add_run().add_picture(io.BytesIO(_png(30, 30)))
    doc.add_paragraph("Javob: D")
    buf = io.BytesIO()
    doc.save(buf)
    d = client.post("/api/teacher/questions/import/preview",
                    json={"filename": "formula.docx", "data": b64(buf.getvalue())}, headers=T).json()
    q = d["questions"][0]
    assert "(a+b)/2+x²+√9" in q["prompt"] and "[[img:" in q["prompt"]
    assert q["options"][3].startswith("[[img:") and q["answer"] == "D" and not q["warnings"]
    name = q["options"][3][6:-2]
    r = client.get(f"/api/media/{name}")
    assert r.status_code == 200 and r.content[:4] == b"\x89PNG"
    assert client.get("/api/media/..%2Fmain.py").status_code == 404


def test_pdf_images_via_pymupdf(client, T):
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for t in ("1. Rasmda qaysi shakl?",):
        page.insert_text((50, y), t); y += 20
    page.insert_image(pymupdf.Rect(50, y, 120, y + 50), stream=_png()); y += 70
    for t in ("A) Kvadrat B) Doira C) Uchburchak D) Romb", "Javob: A", "2. Ikkinchi savol matni?",
              "A) bir B) ikki C) uch D) tort", "Javob: C"):
        page.insert_text((50, y), t); y += 20
    d = client.post("/api/teacher/questions/import/preview",
                    json={"filename": "rasmli.pdf", "data": b64(doc.tobytes())}, headers=T).json()
    assert d["total"] == 2 and "[[img:" in d["questions"][0]["prompt"]
    assert d["questions"][0]["options"][0] == "Kvadrat" and d["questions"][1]["answer"] == "C"


def test_tidy_math():
    assert importer.tidy_math("H_{2}O + x^{2} + a^{n+1} + y^{k}") == "H₂O + x² + aⁿ⁺¹ + y^{k}"


def test_hard_questions_weigh_more(client, main):
    heads = []
    for k in range(6):
        u = f"vazn_{k}"
        client.post("/api/auth/register", json={"name": u, "username": u, "password": "secret123"})
        heads.append(login(client, u, "secret123"))
    with main.db() as c:  # bitta savolni "qiyin" (1/6 topgan), boshqasini "oson" (6/6 topgan) qilamiz
        qs = [r[0] for r in c.execute("SELECT id FROM questions WHERE subject='Kimyo' ORDER BY id LIMIT 2")]
        c.execute("INSERT INTO question_stats(qid,n,ok) VALUES(?,6,1),(?,6,6)", (qs[0], qs[1]))
    a = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=heads[0]).json()
    key = answer_key(main, a)
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": key}, headers=heads[0]).json()
    qmap = {q["id"]: q for b in r["blocks"] for q in b["questions"]}
    if qs[0] in qmap and qs[1] in qmap:
        hard, easy = qmap[qs[0]], qmap[qs[1]]
        assert hard["diff_w"] > easy["diff_w"] and hard["solved"] == 17 and easy["solved"] == 100
    assert r["rasch"]["diff_ball"] == 75.0   # hammasi to‘g‘ri → maksimal
    # yarmi to‘g‘ri bo‘lsa ham vaznli ball qaysi savollar topilganiga bog‘liq
    a2 = client.post("/api/attempts/start", json={"kind": "subject", "subject": "Kimyo"}, headers=heads[1]).json()
    r2 = client.post(f"/api/attempts/{a2['id']}/submit", json={"answers": {}}, headers=heads[1]).json()
    assert r2["rasch"]["diff_ball"] == 0.0


def test_key_from_any_file(client, T):
    """Kalit Word jadvali, PDF, matn yoki javobi belgilangan savollardan o‘qiladi, noaniq bo‘lsa xato beradi."""
    import docx
    assert importer.key_pairs("Kimyo 5-mavzu\nJavoblar: 1-A 2) b\n3.С") == {1: "A", 2: "B", 3: "C"}      # oxirgisi kirillcha
    assert importer.key_pairs("abcd a") == {1: "A", 2: "B", 3: "C", 4: "D", 5: "A"}
    for bad in ("1 2 3\nA B", "1a 1b", "1-5 ABCDA"):
        with pytest.raises(ValueError):
            importer.key_pairs(bad)
    d = docx.Document()
    d.add_paragraph("Javoblar kaliti")
    t = d.add_table(rows=4, cols=3)
    for r, row in enumerate(("123", "ABD", "456", "CCA")):
        for k, v in enumerate(row):
            t.cell(r, k).text = v
    buf = io.BytesIO()
    d.save(buf)

    def read(name, data):
        return client.post("/api/teacher/key/read", json={"filename": name, "data": b64(data)}, headers=T)
    assert read("kalit.docx", buf.getvalue()).json()["text"] == "1A 2B 3D 4C 5C 6A"
    assert read("kalit.pdf", make_pdf(["1a 2b 3c"])).json()["text"] == "1A 2B 3C"
    assert read("test.txt", SAMPLE.encode()).json()["text"] == "1A 2" + importer.parse_questions(SAMPLE)["questions"][1]["answer"] + " 3B 4B"
    assert read("x.txt", "Salom dunyo".encode()).status_code == 422 and read("x.docx", b"buzuq fayl").status_code == 422
    # savollar faylining oxiridagi jadval kalit ham to‘g‘ri o‘qiladi
    q = importer.parse_questions("1. Bir?\nA) x B) y\n2. Ikki?\nA) x B) y\nJavoblar:\n1\n2\nB\nA")["questions"]
    assert [x["answer"] for x in q] == ["B", "A"]


def test_photo_question_letters_stay_in_place(client, main, T):
    """Suratdagi savolda variantlar surat ichida: harflar aralashsa, to‘g‘ri belgilagan o‘quvchi xato chiqadi."""
    name = client.post("/api/teacher/media", json={"filename": "s.png", "data": b64(_png())}, headers=T).json()["marker"]
    body = {"subject": "Kimyo", "source": "surat-1", "questions": [{"prompt": name, "options": list("ABCD"), "answer": "C"},
                                                                     {"prompt": "Oddiy", "options": ["bir", "ikki", "uch", "tort"], "answer": "A"}]}
    assert client.post("/api/teacher/questions/bulk", json=body, headers=T).json()["saved"] == 2
    with main.db() as c:
        ids = [r[0] for r in c.execute("SELECT id FROM questions WHERE source='surat-1' ORDER BY id")]
        perm = main.exams.make_variant(c, [{"question_ids": ids}])["perm"]
    assert str(ids[0]) not in perm and str(ids[1]) in perm
    client.post("/api/teacher/questions/delete_source", json={"source": "surat-1"}, headers=T)
