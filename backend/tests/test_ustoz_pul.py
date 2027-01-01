"""Ustozning pullik testi: kimga ochiq, 70/30, faqat platformaga tushgan pul, qaytarish, kartaga chiqarish."""
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_bot_admin import acts, panel  # noqa: F401,E402
from test_botquiz import ME, bot, buttons  # noqa: F401,E402
from test_groups import center  # noqa: E402
from test_ikki_fan import choose, staff  # noqa: E402
from test_mustaqil import fresh  # noqa: E402
import ustoz_pul  # noqa: E402

CARD = "8600 1234 5678 9012"


@pytest.fixture
def shop(client, main, T):
    a, A = center(client, T, "Pulli markaz", "pul_admin")
    k, K = staff(client, A, "Kimyo", "pul_kimyo")

    class Shop:
        cid, admin, tid, teacher = a, A, k, K

        def test(self, price=10000, audience="all", title="5-mavzu"):
            code = client.post("/api/teacher/keytests", headers=K, json={"title": title, "key": "abcd"}).json()["code"]
            r = self.edit(code, price=price, audience=audience)
            assert r.status_code == 200, r.text
            return code

        def edit(self, code, **kw):
            return client.put("/api/teacher/keytests/" + code, headers=K, json={"title": "5-mavzu", "key": "abcd", **kw})

        def student(self, login, mine=False):
            h, _ = fresh(client, login)
            choose(client, h, center_id=a, **({"teacher_id": k} if mine else {}))
            return h, client.get("/api/auth/me", headers=h).json()["id"]

        def give(self, sid, amount, by=T):
            assert client.post(f"/api/teacher/students/{sid}/balance", json={"amount": amount}, headers=by).status_code == 200

        def buy(self, sid, code, price=10000):
            try:
                with main.db() as c:
                    u = main.user_out(c.execute(f"SELECT {main.USER_COLS} FROM users u WHERE u.id=?", (sid,)).fetchone())
                    main.buy_key_test(c, u, code, price)
                return 200
            except main.HTTPException as e:
                return e.status_code

        def money(self, h=K):
            return client.get("/api/teacher/earnings", headers=h).json()

        def have(self, h):
            return client.get("/api/wallet", headers=h).json()["balance"]
    return Shop()


def test_buy_once_then_teacher_gets_his_share(client, main, shop):
    code, (h, sid) = shop.test(), shop.student("Xarid_1")
    d = client.get(f"/api/keytests/{code}", headers=h).json()
    assert d["price"] == 10000 and d["files"] == []
    assert client.post(f"/api/keytests/{code}", json={"answers": "abcd"}, headers=h).status_code == 402
    assert shop.buy(sid, code) == 402
    shop.give(sid, 25000)
    assert shop.buy(sid, code, 3000) == 409 and shop.have(h) == 25000       # o‘quvchi ko‘rgan narx eskirgan
    with ThreadPoolExecutor(5) as ex:
        assert set(ex.map(lambda _: shop.buy(sid, code), range(5))) == {200}
    assert shop.have(h) == 15000
    m = shop.money()
    assert (m["balance"], m["waiting"]) == (0, 7000)                        # topshirmaguncha chiqarib bo‘lmaydi
    assert client.post(f"/api/keytests/{code}", json={"answers": "abca"}, headers=h).json()["correct"] == 3
    m = shop.money()
    assert (m["balance"], m["waiting"], m["tests"][0]["n"], m["tests"][0]["share"]) == (7000, 0, 1, 7000)
    assert client.delete("/api/teacher/keytests/" + code, headers=shop.teacher).status_code == 409
    shop.edit(code, closed=True)
    assert shop.have(h) == 15000 and shop.money()["balance"] == 7000        # topshirgan o‘quvchiga qaytmaydi


def test_center_money_cannot_become_teacher_money(client, main, shop, T):
    code, (h, sid) = shop.test(), shop.student("Xarid_2")
    shop.give(sid, 50000, by=shop.admin)                                    # markaz admini pulsiz qo‘shgan qoldiq
    assert shop.have(h) == 50000 and shop.buy(sid, code) == 402 and shop.have(h) == 50000
    shop.give(sid, 10000)
    with main.db() as c:                                                    # oddiy xarajat avval markaz pulidan ketadi
        main.wallet_move(c, sid, -45000, "exam", "DTM")
        assert main.wallet_cash(c, sid) == 10000
    assert shop.buy(sid, code) == 200 and shop.have(h) == 5000
    with main.db() as c:
        assert main.wallet_cash(c, sid) == 0


def test_mock_refund_returns_the_same_money(client, main, shop):
    h, sid = shop.student("Xarid_3")
    shop.give(sid, 20000)
    with main.db() as c:
        main.wallet_move(c, sid, -15000, "mock", "Mock", ref=900001)
        assert main.wallet_cash(c, sid) == 5000
        reg = {"user_id": sid, "mock_id": 900001, "created_at": ""}
        assert main.refund_mock(c, reg, "Mock", 1) == 15000 and main.wallet_cash(c, sid) == 20000
        assert main.refund_mock(c, reg, "Mock", 1) == 0 and main.wallet_cash(c, sid) == 20000


def test_closing_or_deleting_pays_back_who_did_not_take_it(client, main, shop):
    for act in ("close", "delete"):
        code, (h, sid) = shop.test(), shop.student("Xarid_" + act)
        shop.give(sid, 10000)
        assert shop.buy(sid, code) == 200 and shop.have(h) == 0
        r = shop.edit(code, closed=True) if act == "close" else client.delete("/api/teacher/keytests/" + code, headers=shop.teacher)
        assert "qaytarildi" in r.json()["message"] and shop.have(h) == 10000 and shop.money()["waiting"] == 0
        with main.db() as c:
            assert main.wallet_cash(c, sid) == 10000
        if act == "close":
            assert shop.buy(sid, code) == 409


def test_only_own_students(client, main, shop):
    code = shop.test(price=0, audience="own")
    (h1, _), (h2, _) = shop.student("Begona_1"), shop.student("Ozimniki_1", mine=True)
    assert client.get(f"/api/keytests/{code}", headers=h1).status_code == 403
    assert client.post(f"/api/keytests/{code}", json={"answers": "abcd"}, headers=h1).status_code == 403
    assert client.post(f"/api/keytests/{code}", json={"answers": "abcd"}, headers=h2).json()["correct"] == 4
    for bad in ({"price": 500}, {"price": -1}, {"price": 2_000_000}, {"audience": "x"}):
        assert shop.edit(code, **bad).status_code == 422
    assert shop.edit(code).status_code == 200                               # eski ilova narxni yubormasa, sozlama o‘zgarmaydi
    assert client.get("/api/teacher/keytests", headers=shop.teacher).json()["tests"][0]["audience"] == "own"


def test_payout_from_request_to_paid(client, main, shop, T, S, bot, panel):
    code = shop.test(price=20000)
    for i in range(2):
        h, sid = shop.student(f"Xarid_4{i}")
        shop.give(sid, 20000)
        assert shop.buy(sid, code, 20000) == 200
        with main.db() as c:                                                # bot yoqilgan: saytdan topshirish avval kanalga obuna so‘raydi
            main.kalit.save(c, main.kalit.find(c, code), sid, "ABCD", main.ts(main.now()))
    ask = lambda **kw: client.post("/api/teacher/payouts", headers=shop.teacher, json={"amount": 28000, "card": CARD, "holder": "ALI VALI", **kw})      # noqa: E731
    assert ask(amount=28001).status_code == 402 and ask(amount=5000).status_code == ask(card="8600").status_code == 422
    bot.say("/start " + client.post("/api/me/telegram/link", headers=T).json()["url"].split("start=")[1], 8200)
    with ThreadPoolExecutor(4) as ex:
        codes = sorted(r.status_code for r in ex.map(lambda _: ask(), range(4)))
    assert codes == [200, 409, 409, 409] and shop.money()["balance"] == 0
    pid = shop.money()["payouts"][0]["id"]
    for H in (S, shop.teacher, shop.admin):                                 # hal qilish faqat platforma egasida
        assert client.get("/api/teacher/payouts", headers=H).status_code == client.post(f"/api/teacher/payouts/{pid}", json={"paid": True}, headers=H).status_code == 403
    assert client.delete(f"/api/admin/teachers/{shop.tid}", headers=shop.admin).status_code == 409
    assert f"/admin c{pid}" in acts(next(p for _, p in reversed(bot.sent) if p.get("chat_id") == 8200))

    decide = lambda **kw: client.post(f"/api/teacher/payouts/{pid}", json=kw, headers=T)      # noqa: E731
    assert decide(paid=False).status_code == 422 and decide(paid=False, reason="Karta xato").status_code == 200
    assert shop.money()["balance"] == 28000 and decide(paid=True).status_code == 409
    assert ask().status_code == 200
    pid = shop.money()["payouts"][0]["id"]
    assert "8600123456789012" in panel.tap(f"c{pid}", 8200)["text"]
    assert "hal qilingan" not in panel.tap(f"c{pid} ha", 8200)["text"] and "hal qilingan" in panel.tap(f"c{pid} ha", 8200)["text"]
    m = shop.money()
    assert (m["balance"], m["out"], m["payouts"][0]["status"]) == (0, 28000, "paid")
    with main.db() as c:
        assert not c.execute("SELECT 1 FROM audit_log WHERE detail LIKE '%8600123456789012%'").fetchone()
    assert client.delete(f"/api/admin/teachers/{shop.tid}", headers=shop.admin).status_code == 200


def test_bot_sells_and_sets_price(client, main, shop, S, T, bot):
    code = shop.test(price=10000)
    bot.say("/start " + client.post("/api/me/telegram/link", headers=shop.teacher).json()["url"].split("start=")[1], 8300)
    bot.say(f"/quizlarim {code} narx 5000", 8300)
    bot.say(f"/quizlarim {code} narx 99999999", 8300)
    assert "⚠️" in bot.sent[-1][1]["text"]
    me = client.get("/api/auth/me", headers=S).json()["id"]
    shop.give(me, -shop.have(S)) if shop.have(S) else None
    bot.say(code)
    offer = f"/kod {code} sotib 5000"
    assert offer in acts(bot.sent[-1][1]) and "5 000" in bot.sent[-1][1]["text"].replace("\xa0", " ")
    bot.press(offer)
    assert "⚠️" in bot.sent[-1][1]["text"] and "/hamyon toldir" in acts(bot.sent[-1][1])
    shop.give(me, 5000)
    bot.press(offer)
    assert shop.have(S) == 0 and f"{code} 1a2b3c" in bot.sent[-1][1]["text"]
    bot.press(offer)                                                        # ikkinchi bosish pul yechmaydi
    bot.say(f"{code} abcd")
    assert "4/4" in bot.sent[-1][1]["text"] and shop.money()["balance"] == 3500
    bot.say("/daromad", 8300)
    assert "3 500" in bot.sent[-1][1]["text"].replace("\xa0", " ")
    bot.say("/daromad")
    assert "ustozlar uchun" in bot.sent[-1][1]["text"]
    bot.say(f"/quizlarim {code} kim own", 8300)
    assert f"/quizlarim {code} kim all" in acts(bot.sent[-1][1])


def test_deleted_student_keeps_teacher_money(client, main, shop):
    code, (h, sid) = shop.test(), shop.student("Xarid_5")
    shop.give(sid, 10000)
    shop.buy(sid, code)
    login_name = client.get("/api/auth/me", headers=h).json()["username"]
    assert client.post("/api/me/delete", json={"username": login_name}, headers=h).status_code == 200
    assert shop.money()["balance"] == 7000
    with main.db() as c:
        assert c.execute("SELECT user_id FROM test_buys WHERE owner_id=?", (shop.tid,)).fetchone()[0] is None


def test_old_balance_from_platform_card_still_works(client, main):
    """Eski bazada cash ustuni yo‘q edi: dasturchi tasdiqlagan puldan qolgani saqlanadi, markaz qo‘shgani hisoblanmaydi."""
    with main.db() as c:
        dev = c.execute("SELECT id FROM users WHERE role='teacher' AND IFNULL(subject,'')='' AND center_id IS NULL").fetchone()[0]
        for name, by in (("eski_a", dev), ("eski_b", None)):
            uid = c.execute("INSERT INTO users(username,password_hash,name,role,balance) VALUES(?,'x','x','student',3000)", (name,)).lastrowid
            c.execute("INSERT INTO wallet_tx(user_id,amount,kind,by_user) VALUES(?,9000,'topup',?),(?,-6000,'exam',NULL)", (uid, by, uid))
        before = {r[0]: r[1] for r in c.execute("SELECT id, balance FROM users")}
        c.execute("ALTER TABLE wallet_tx DROP COLUMN cash")
        main.migrate(c)
        got = {r[0]: main.wallet_cash(c, r[1]) for r in c.execute("SELECT username, id FROM users WHERE username LIKE 'eski!__' ESCAPE '!'").fetchall()}
        assert got == {"eski_a": 3000, "eski_b": 0} and before == {r[0]: r[1] for r in c.execute("SELECT id, balance FROM users")}
        c.execute("DELETE FROM wallet_tx WHERE user_id IN (SELECT id FROM users WHERE username LIKE 'eski!__' ESCAPE '!')")
        c.execute("DELETE FROM users WHERE username LIKE 'eski!__' ESCAPE '!'")
