"""Savollar banki tuzatishlari: takrorlar almashtiriladi, ishlab turgan bazaga bir marta qo‘llanadi, eski natijalar buzilmaydi."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import client, main  # noqa: F401,E402

import bank_dtm  # noqa: E402
import bank_tuzatish as bt  # noqa: E402

ALL = [r for b in (None, bank_dtm.CERT_BY_SUBJECT, bank_dtm.SPETS_BY_SUBJECT, bank_dtm.YANGI_BY_SUBJECT) for r in bank_dtm.rows(b)]


def test_bank_has_fixed_texts():
    bank = {(s, p): o for s, _, p, o, _, _ in ALL}
    for s, old, new, opts in bt.TAHRIR:
        o = bank[(s, new or old)]
        assert (not new or (s, old) not in bank) and not set(opts) & set(o) and set(opts.values()) <= set(o)
    for s, old, new in bt.ALMASH:
        assert (s, old) not in bank and len(set(bank[(s, new)])) == 4


def test_existing_site_is_fixed_once(client, main):
    with main.db() as c:
        active = lambda: c.execute("SELECT COUNT(*) FROM questions WHERE pool<>'archive'").fetchone()[0]
        total = active()
        # tuzatishdan oldingi sayt holati
        for s, old, new, opts in bt.TAHRIR:
            r = c.execute("SELECT id, options FROM questions WHERE subject=? AND prompt=?", (s, new or old)).fetchone()
            back = {v: k for k, v in opts.items()}
            c.execute("UPDATE questions SET prompt=?, options=? WHERE id=?",
                      (old, json.dumps([back.get(o, o) for o in json.loads(r["options"])], ensure_ascii=False), r["id"]))
        for s, old, new in bt.ALMASH:
            c.execute("UPDATE questions SET prompt=? WHERE subject=? AND prompt=?", (old, s, new))
        gone = bt.ALMASH[0]
        c.execute("DELETE FROM questions WHERE subject=? AND prompt=?", gone[:2])      # admin o‘chirgan savol
        before = {r["id"]: r["answer"] for r in c.execute("SELECT id, answer FROM questions")}
        c.execute("DELETE FROM meta WHERE key='bank_fix_v1'")
        main.migrate_bank_fixes(c)
        assert active() == total - 1
        assert not c.execute("SELECT 1 FROM questions WHERE subject=? AND prompt=?", (gone[0], gone[2])).fetchone()
        after = {r["id"]: r["answer"] for r in c.execute("SELECT id, answer FROM questions")}
        assert all(after[i] == a for i, a in before.items())                           # eski javob harflari o‘zgarmagan
        for s, old, new, opts in bt.TAHRIR:
            o = json.loads(c.execute("SELECT options FROM questions WHERE subject=? AND prompt=?", (s, new or old)).fetchone()[0])
            assert set(opts.values()) <= set(o) and not set(opts) & set(o)
        for s, old, new in bt.ALMASH[1:]:
            assert c.execute("SELECT pool FROM questions WHERE subject=? AND prompt=?", (s, old)).fetchone()[0] == "archive"
            if not old.startswith("Hardly"):      # Inversion DTM dasturida yo‘q: savol allaqachon arxivda, o‘rniga yangisi qo‘shilmaydi
                assert c.execute("SELECT pool FROM questions WHERE subject=? AND prompt=?", (s, new)).fetchone()[0] != "archive"
        n = active()
        main.migrate_bank_fixes(c)
        assert active() == n
        c.rollback()


def test_wording_is_clarified_once(client, main):
    bank = {(s, p) for s, _, p, _, _, _ in ALL}
    with main.db() as c:
        s, old, new = bt.MATN[0]
        assert all((s, n) in bank and (s, o) not in bank for s, o, n in bt.MATN)
        r = c.execute("SELECT id, answer FROM questions WHERE subject=? AND prompt=?", (s, new)).fetchone()
        c.execute("UPDATE questions SET prompt=? WHERE id=?", (old, r["id"]))
        c.execute("DELETE FROM meta WHERE key='bank_fix_v2'")
        main.migrate_bank_wording(c)
        now = c.execute("SELECT prompt, answer FROM questions WHERE id=?", (r["id"],)).fetchone()
        assert (now["prompt"], now["answer"]) == (new, r["answer"])
        c.rollback()
