"""2-to‘ldirish: Nemis va Xitoy tili savollari, kam bo‘limlar, bitta matn savollari yonma-yon."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import spets  # noqa: E402

NEW = bank_dtm.rows(bank_dtm.YANGI_BY_SUBJECT)


def test_new_questions_are_valid():
    old = {(s, p) for b in (None, bank_dtm.CERT_BY_SUBJECT, bank_dtm.SPETS_BY_SUBJECT) for s, _, p, *_ in bank_dtm.rows(b)}
    keys = [(s, p) for s, _, p, *_ in NEW]
    assert len(keys) == len(set(keys)) and not set(keys) & old
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (s, t)


def test_german_and_chinese_exam_follows_official_shares(client, main):
    with main.db() as c:
        for s in ("Nemis tili", "Xitoy tili"):
            ids = exams.build_blocks(c, "dtm", None, s, part="fan")[0]["question_ids"]
            rows = {r[0]: (r[1], r[2]) for r in c.execute(
                f"SELECT id, topic, prompt FROM questions WHERE id IN ({','.join('?' * 30)})", ids)}
            secs = [spets.section("dtm", s, rows[i][0]) for i in ids]
            assert [secs.count(x) for x in ("Grammatika", "Leksika", "O‘qib tushunish")] == [14, 4, 12]
            assert secs[-12:] == ["O‘qib tushunish"] * 12                    # avval grammatika va leksika, keyin o‘qish
            texts = [rows[i][1].split("\n")[0] for i in ids[-12:]]
            assert len(set(texts)) == 1 + sum(a != b for a, b in zip(texts, texts[1:]))      # bitta matn savollari yonma-yon
            assert s not in exams.subject_mock_subjects(c)                   # sertifikati boshqa formatda


def test_new_bank_reaches_existing_site_once(client, main):
    with main.db() as c:
        n = lambda: c.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
        total = n()
        c.execute("DELETE FROM questions WHERE subject='Nemis tili' AND passage_id IS NULL")        # admin o‘chirgan savollar qaytib kelmaydi
        left = n()
        main.migrate_spets_bank(c)
        assert n() == left < total
        c.execute("DELETE FROM meta WHERE key IN ('bank_spets_v2', 'bank_turk_v1')")              # yangilanishdan oldingi sayt
        main.migrate_spets_bank(c)
        assert n() == total


def test_sources_match_subjects(client, main, S):
    a = client.post("/api/attempts/start", json={"kind": "dtm", "part": "fan", "subject": "Nemis tili"}, headers=S).json()
    r = client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {}}, headers=S).json()
    assert r["sources"] == [spets.SOURCES["tafsilot"]]
    assert spets.sources(["Kimyo"]) == [spets.SOURCES["tafsilot"], spets.SOURCES["bmba"]]
