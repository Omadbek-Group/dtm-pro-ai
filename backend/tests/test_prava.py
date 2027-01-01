"""Prava: haydovchilik testiga tayyorlov. Savollar to‘g‘ri tuzilgan, imtihon 20/18, DTM va boshqa imtihonlarga aralashmaydi."""
import json
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, client, login, main  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_olimp import submit  # noqa: E402
import alifbo  # noqa: E402
import bank_prava  # noqa: E402
import botquiz  # noqa: E402
import exams  # noqa: E402

FRONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend", "src")


def test_bank_is_sound_and_every_sign_is_drawn():
    rows = bank_prava.rows()
    assert len({r[2] for r in rows}) == len(rows) and all(bank_prava.WHY.values())
    assert all(len({o.lower() for o in r[3]}) == 4 for r in rows)
    assert sum(exams.PRAVA.values()) == 20 and all(len(v) >= exams.PRAVA_TOPIC for v in bank_prava.BY_TOPIC.values())
    src = open(os.path.join(FRONT, "Belgi.jsx"), encoding="utf-8").read().split("const SIGNS = {")[1].split("\n};")[0]
    drawn = set(re.findall(r"^  '?([a-z0-9-]+)'?:", src, re.M))
    assert {s["sign"] for s in bank_prava.signs()} == drawn


@pytest.mark.parametrize("wrong,level", [(2, "O‘tdi"), (3, "O‘tmadi")])
def test_exam_passes_with_18(client, main, S, wrong, level):
    a = client.post("/api/attempts/start", json={"kind": "prava", "subject": "imtihon"}, headers=S).json()
    qs = a["blocks"][0]["questions"]
    assert len(qs) == 20 and {q["topic"] for q in qs} == set(exams.PRAVA) and not any("why" in q for q in qs)      # izoh imtihon paytida berilmaydi
    r = submit(client, main, S, a, wrong)
    assert (r["score"], r["level"], r["title"]) == (20 - wrong, level, "Prava · sinov imtihoni") and all(q["why"] for q in r["blocks"][0]["questions"])


def test_topic_practice(client, main, S):
    a = client.post("/api/attempts/start", json={"kind": "prava", "subject": "Tezlik"}, headers=S).json()
    assert {q["topic"] for q in a["blocks"][0]["questions"]} == {"Tezlik"} and len(a["blocks"][0]["questions"]) == 10
    submit(client, main, S, a)
    assert client.post("/api/attempts/start", json={"kind": "prava", "subject": "Kimyo"}, headers=S).status_code == 400


def test_stays_apart_from_dtm(client, main, S):
    with main.db() as c, exams.center_scope(None):
        for pool in ("dtm", "cert", "sat", "olimp", "maktab", "dastur", None):
            assert not c.execute(f"SELECT 1 FROM questions WHERE pool='prava' AND {exams.pool_sql(pool)}").fetchone(), pool
        assert "Prava" not in main.all_subjects(c) and "Prava" not in exams.subject_counts(c)
        ids = botquiz.pool(c)["Prava"]
        assert not c.execute(f"SELECT 1 FROM questions WHERE id IN ({','.join(map(str, ids))}) AND prompt LIKE '%[[belgi%'").fetchone()
    assert len(client.get("/api/formats", headers=S).json()["prava"]["signs"]) >= 30


def test_bot_command(client, main, bot):
    bot.say("/prava")
    p = bot.sent[-1][1]
    assert "20 savol" in p["text"] and {"/quiz Prava", "/im prava"} <= {b.get("callback_data") for b in buttons(p)} and "open=prava" in json.dumps(p["reply_markup"])
    bot.press("/quiz Prava")
    assert bot.polls()[-1]["question"].startswith("1/10. ")


def test_new_letters_keep_the_sign_name():
    for s in bank_prava.signs():
        assert alifbo.to_new(f"[[belgi:{s['sign']}]]") == f"[[belgi:{s['sign']}]]"
