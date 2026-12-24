"""Har bir fan testi rasmiy DTM tafsilotiga mos: bo‘limlar, savollar soni, yo‘nalish juftliklari."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402

import bank_dtm  # noqa: E402
import exams  # noqa: E402
import otish  # noqa: E402
import spets  # noqa: E402

NEW = bank_dtm.rows(bank_dtm.RASMIY_BY_SUBJECT)
OZIMIZ = {"Rus tili", "Huquqshunoslik"}      # qabul natijalari jadvalida bu juftliklar yo‘q
LANG = {"Grammatika": 14, "Leksika": 4, "O‘qib tushunish": 12}
OFFICIAL = {       # Davlat test markazining test varianti tafsilotlari: 30 savol
    "Ingliz tili": LANG, "Nemis tili": LANG, "Xitoy tili": LANG,
    "Kimyo": {"Umumiy kimyo": 12, "Anorganik kimyo": 9, "Organik kimyo": 5, "Amaliy mashg‘ulot": 4},
    "Tarix": {"Siyosiy tarix": 18, "Ijtimoiy-iqtisodiy tarix": 4, "Madaniyat tarixi": 4, "Amaliy topshiriqlar": 4},
    "Ona tili": {"Ona tili": 18, "Adabiyot": 12},
    "Rus tili": {"Rus tili": 18, "Rus adabiyoti": 12},
    "Geografiya": {"Tabiiy geografiya": 10, "Iqtisodiy-ijtimoiy geografiya": 11, "Amaliy topshiriqlar va masalalar": 9},
}


def test_new_questions_are_valid():
    old = {(s, p) for b in (None, bank_dtm.CERT_BY_SUBJECT, bank_dtm.SPETS_BY_SUBJECT, bank_dtm.YANGI_BY_SUBJECT)
           for s, _, p, *_ in bank_dtm.rows(b)}
    keys = [(s, p) for s, _, p, *_ in NEW]
    assert len(keys) == len(set(keys)) and not set(keys) & old
    for s, t, p, o, a, d in NEW:
        assert len(o) == 4 == len(set(o)) and a in "ABCD" and -3 <= d <= 3, p
        assert spets.section("dtm", s, t), (s, t)


def test_every_subject_has_the_official_layout(client, main):
    with main.db() as c:
        shown = {x["value"]: x["sections"] for x in exams.formats(c)["dtm"]["single_subjects"]}
        assert set(shown) >= {"Fizika", "Biologiya", "Matematika", *OFFICIAL}
        for s, sections in shown.items():
            want = {x["name"]: x["count"] for x in sections}
            assert sum(want.values()) == 30 and want == OFFICIAL.get(s, want), s
            ids = exams.build_blocks(c, "dtm", None, s, part="fan")[0]["question_ids"]
            got = [spets.section("dtm", s, r[0]) for r in c.execute(
                f"SELECT topic FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)]
            assert {n: got.count(n) for n in want} == want, s


def test_mandatory_history_is_only_uzbekistan(client, main):
    with main.db() as c:
        for _ in range(20):
            b = exams.build_blocks(c, "dtm", "Tarix|Ona tili", None)
            assert [x["name"] for x in b][2:4] == ["O‘zbekiston tarixi", "Tarix (1-mutaxassislik)"]
            topics = {r[0] for r in c.execute(
                f"SELECT topic FROM questions WHERE id IN ({','.join('?' * 10)})", b[2]["question_ids"])}
            assert not topics & {"Jahon tarixi", "Amaliy topshiriqlar"}


def test_directions_match_the_official_list():
    """Qabul natijalaridagi (rasmiy majmua) hamma juftlik bor va ortiqchasi yo‘q."""
    lang = lambda s: "Chet tili" if otish.is_lang(s) else s
    ours = {f"{lang(a)}|{lang(b)}" for _, a, b in exams.DIRECTIONS if not {a, b} & OZIMIZ}
    assert ours == set(otish._data()["rows"])
    assert ("Xorijiy til va adabiyoti, tarjimonlik", "Nemis tili", "Ona tili") in exams.DIRECTIONS


def test_new_bank_is_dtm_only_and_off_syllabus_is_archived(client, main):
    with main.db() as c:
        pools = {r[0] for r in c.execute("SELECT DISTINCT pool FROM questions WHERE topic IN ('Jahon tarixi','Amaliy topshiriqlar')")}
        assert pools == {"dtm"}
        off = {r[0] for r in c.execute("SELECT DISTINCT pool FROM questions WHERE subject='Ingliz tili' AND topic IN ('Inversion','Subjunctive')")}
        assert off == {"archive"}
        assert all(len(json.loads(r[0])) == 4 for r in c.execute("SELECT options FROM questions WHERE pool='dtm'"))
