"""Ustozning pullik testlari: kim sotib oldi, ustozning ulushi va kartaga pul chiqarish so‘rovlari.

Ulush o‘quvchi testni topshirgach ustoz hisobiga o‘tadi. Topshirilmagan testning puli o‘quvchiga qaytishi mumkin, shuning uchun u hali chiqarilmaydi.
Pulni platforma egasi o‘z bank ilovasidan o‘tkazadi va «O‘tkazdim» deb belgilaydi: bu kod kartaga pul yubormaydi.
"""

SHARE = 70                                   # ustozga, foizda; qolgani platformada
PRICE_MIN, PRICE_MAX = 1000, 1_000_000       # pullik test narxi, so‘m
PAYOUT_MIN = 10_000

SCHEMA = """
CREATE TABLE IF NOT EXISTS test_buys(
    id INTEGER PRIMARY KEY AUTOINCREMENT, test_id INTEGER NOT NULL, user_id INTEGER, owner_id INTEGER NOT NULL,
    price INTEGER NOT NULL, share INTEGER NOT NULL, done INTEGER NOT NULL DEFAULT 0, at TEXT, UNIQUE(test_id, user_id));
CREATE INDEX IF NOT EXISTS idx_test_buys_owner ON test_buys(owner_id);
CREATE TABLE IF NOT EXISTS payouts(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, amount INTEGER NOT NULL, card TEXT NOT NULL, holder TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', reason TEXT DEFAULT '', at TEXT, decided_at TEXT, decided_by INTEGER);
"""
COLUMNS = (
    ("key_tests", "price", "INTEGER NOT NULL DEFAULT 0"),
    ("key_tests", "audience", "TEXT NOT NULL DEFAULT 'all'"),      # all — kodni bilgan hamma, own — faqat ustozning o‘quvchilari
)


def account(c, uid: int) -> dict:
    """balance — hozir chiqarsa bo‘ladigan pul, waiting — o‘quvchi hali topshirmagan testlardan, out — so‘ralgan va o‘tkazilgan."""
    done, wait = c.execute("SELECT IFNULL(SUM(share*done),0), IFNULL(SUM(share*(1-done)),0) FROM test_buys WHERE owner_id=?", (uid,)).fetchone()
    out = c.execute("SELECT IFNULL(SUM(amount),0) FROM payouts WHERE user_id=? AND status<>'rejected'", (uid,)).fetchone()[0]
    return {"balance": done - out, "waiting": wait, "out": out}


def owed(c, uid: int) -> bool:
    """Ustozda chiqarilmagan pul yoki kutilayotgan so‘rov bor: akkauntini o‘chirib bo‘lmaydi."""
    a = account(c, uid)
    return a["balance"] > 0 or a["waiting"] > 0 or bool(c.execute("SELECT 1 FROM payouts WHERE user_id=? AND status='pending'", (uid,)).fetchone())


def sales(c, uid: int) -> list[dict]:
    return [dict(r) for r in c.execute(
        "SELECT k.code, k.title, k.price, COUNT(b.id) AS n, IFNULL(SUM(b.share),0) AS share FROM key_tests k LEFT JOIN test_buys b ON b.test_id=k.id "
        "WHERE k.owner_id=? GROUP BY k.id HAVING n>0 OR k.price>0 ORDER BY k.id DESC", (uid,))]
