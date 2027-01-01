"""Payme Merchant API (developer.help.paycom.uz): o‘quvchi Payme’da to‘laydi, hamyon o‘zi to‘ladi.

Har to‘lov — bitta buyurtma (account maydoni: order_id). Payme serveri POST /api/payme ga JSON-RPC yuboradi. Karta ma’lumoti bizga kelmaydi.
Sozlama serverda: PAYME_MERCHANT (kassa ID), PAYME_KEY (kassa kaliti), PAYME_TEST=1 — sinov kassasi (test kaliti): hamyonga pul tushmaydi.
"""
import base64
import hmac
import os

SCHEMA = """
CREATE TABLE IF NOT EXISTS payme_order(
    id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL, amount INTEGER NOT NULL, test INTEGER NOT NULL DEFAULT 0, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS payme_tx(
    n INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT UNIQUE NOT NULL, order_id INTEGER NOT NULL, time INTEGER NOT NULL, amount INTEGER NOT NULL, create_time INTEGER NOT NULL,
    perform_time INTEGER NOT NULL DEFAULT 0, cancel_time INTEGER NOT NULL DEFAULT 0, state INTEGER NOT NULL DEFAULT 1, reason INTEGER, topup_id INTEGER);
CREATE UNIQUE INDEX IF NOT EXISTS idx_payme_bitta ON payme_tx(order_id) WHERE state>0;
CREATE INDEX IF NOT EXISTS idx_payme_time ON payme_tx(time);
"""
TIMEOUT = 43_200_000      # 12 soat (ms): shundan keyin yakunlanmagan to‘lov bekor bo‘ladi
TEXT = {
    -31001: ("Summa buyurtmanikiga mos emas", "Неверная сумма", "Incorrect amount"),
    -31003: ("To‘lov topilmadi", "Транзакция не найдена", "Transaction not found"),
    -31007: ("Pul hamyondan sarflangan, qaytarib bo‘lmaydi", "Средства уже израсходованы, отмена невозможна", "Funds are already spent, cannot cancel"),
    -31008: ("Bu amalni bajarib bo‘lmaydi", "Невозможно выполнить операцию", "Cannot perform the operation"),
    -31050: ("Buyurtma topilmadi", "Заказ не найден", "Order not found"),
    -31051: ("Buyurtma allaqachon to‘langan", "Заказ уже оплачен", "Order is already paid"),
    -32300: ("So‘rov POST bo‘lishi kerak", "Запрос должен быть POST", "POST request expected"),
    -32400: ("Serverda xato", "Системная ошибка", "System error"),
    -32504: ("Ruxsat yo‘q", "Недостаточно привилегий", "Insufficient privileges"),
    -32600: ("So‘rovda maydon yetishmaydi", "Неверный запрос", "Invalid request"),
    -32601: ("Bunday metod yo‘q", "Метод не найден", "Method not found"),
    -32700: ("JSON o‘qilmadi", "Ошибка разбора JSON", "JSON parse error"),
}


class Error(Exception):
    def __init__(self, code: int, data: str = ""):
        super().__init__(code)
        self.code, self.data = code, data


def error(e: Error, rid) -> dict:
    uz, ru, en = TEXT[e.code]
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": e.code, "message": {"ru": ru, "uz": uz, "en": en}, "data": e.data}}


def enabled() -> bool:
    return bool(os.environ.get("PAYME_MERCHANT") and os.environ.get("PAYME_KEY"))


def test_mode() -> bool:
    return os.environ.get("PAYME_TEST", "") not in ("", "0")


def authorized(header: str) -> bool:
    """Basic login:kalit. Loginni Payme beradi, hujjatda u qat’iy emas; sir — kalit."""
    try:
        kind, _, token = header.partition(" ")
        key = base64.b64decode(token, validate=True).partition(b":")[2]
    except ValueError:
        return False
    return enabled() and kind.lower() == "basic" and hmac.compare_digest(key, os.environ["PAYME_KEY"].encode())


def new_order(c, user_id: int, amount: int, at: str) -> int:
    return c.execute("INSERT INTO payme_order(user_id,amount,test,at) VALUES(?,?,?,?)", (user_id, amount, int(test_mode()), at)).lastrowid


def checkout(order: int, amount: int, back: str) -> str:
    params = f"m={os.environ['PAYME_MERCHANT']};ac.order_id={order};a={amount * 100};l=uz" + (f";c={back}" if back else "")
    return ("https://test.paycom.uz/" if test_mode() else "https://checkout.paycom.uz/") + base64.b64encode(params.encode()).decode()


def _int(p: dict, name: str) -> int:
    v = p.get(name)
    if type(v) is not int or not 0 <= v < 2**53:
        raise Error(-32600, name)
    return v


def _order(c, p: dict):
    """To‘lash mumkin bo‘lgan buyurtma. Sinov buyurtmasi haqiqiy kassada, haqiqiysi sinovda o‘tmaydi."""
    acc, amount = p.get("account"), _int(p, "amount")
    oid = str(acc.get("order_id", "")) if isinstance(acc, dict) else ""
    o = c.execute("SELECT * FROM payme_order WHERE id=? AND test=? AND (test=1 OR EXISTS(SELECT 1 FROM users WHERE id=user_id))",
                  (int(oid), int(test_mode()))).fetchone() if oid.isascii() and oid.isdigit() and len(oid) < 13 else None
    if not o:
        raise Error(-31050, "order_id")
    if c.execute("SELECT 1 FROM payme_tx WHERE order_id=? AND state IN (2,-2)", (o["id"],)).fetchone():
        raise Error(-31051, "order_id")
    if amount != o["amount"] * 100:
        raise Error(-31001)
    return o


def _tx(c, p: dict):
    t = c.execute("SELECT * FROM payme_tx WHERE id=?", (str(p.get("id")),)).fetchone()
    if not t:
        raise Error(-31003)
    return t


def _expired(c, t, now: int) -> bool:
    """12 soatda yakunlanmagan to‘lovni bekor qiladi."""
    if t["state"] != 1 or now - t["create_time"] <= TIMEOUT:
        return False
    c.execute("UPDATE payme_tx SET state=-1, reason=4, cancel_time=? WHERE id=?", (now, t["id"]))
    return True


def _out(t, *fields: str) -> dict:
    return {"transaction": str(t["n"]), "state": t["state"], **{f: t[f] for f in fields}}


def check_perform(c, p: dict, now: int, move) -> dict:
    _order(c, p)
    return {"allow": True}


def create(c, p: dict, now: int, move) -> dict:
    if not isinstance(p.get("id"), str) or not 0 < len(p["id"]) <= 64:
        raise Error(-32600, "id")
    at = _int(p, "time")
    t = c.execute("SELECT * FROM payme_tx WHERE id=?", (p["id"],)).fetchone()
    if not t:
        o = _order(c, p)
        busy = c.execute("SELECT * FROM payme_tx WHERE order_id=? AND state=1", (o["id"],)).fetchone()
        if busy and not _expired(c, busy, now):
            raise Error(-31008)
        c.execute("INSERT INTO payme_tx(id,order_id,time,amount,create_time) VALUES(?,?,?,?,?)", (p["id"], o["id"], at, p["amount"], now))
        t = _tx(c, p)
    if t["state"] != 1 or _expired(c, t, now):
        raise Error(-31008)
    return _out(t, "create_time")


def perform(c, p: dict, now: int, move) -> dict:
    t = _tx(c, p)
    if t["state"] == 1:
        if _expired(c, t, now):
            raise Error(-31008)
        o = c.execute("SELECT * FROM payme_order WHERE id=?", (t["order_id"],)).fetchone()
        topup = None if o["test"] else move(c, o, None)
        c.execute("UPDATE payme_tx SET state=2, perform_time=?, topup_id=? WHERE id=?", (now, topup, t["id"]))
        t = _tx(c, p)
    if t["state"] != 2:
        raise Error(-31008)
    return _out(t, "perform_time")


def cancel(c, p: dict, now: int, move) -> dict:
    t, reason = _tx(c, p), _int(p, "reason")
    if t["state"] > 0:
        o = c.execute("SELECT * FROM payme_order WHERE id=?", (t["order_id"],)).fetchone()
        if t["state"] == 2 and not o["test"]:
            move(c, o, t["topup_id"])
        c.execute("UPDATE payme_tx SET state=?, reason=?, cancel_time=? WHERE id=?", (-t["state"], reason, now, t["id"]))
        t = _tx(c, p)
    return _out(t, "cancel_time")


def check(c, p: dict, now: int, move) -> dict:
    return _out(_tx(c, p), "create_time", "perform_time", "cancel_time", "reason")


def statement(c, p: dict, now: int, move) -> dict:
    rows = c.execute("SELECT t.* FROM payme_tx t JOIN payme_order o ON o.id=t.order_id WHERE t.time BETWEEN ? AND ? AND o.test=? ORDER BY t.time, t.n",
                     (_int(p, "from"), _int(p, "to"), int(test_mode()))).fetchall()
    return {"transactions": [{"id": t["id"], "time": t["time"], "amount": t["amount"], "account": {"order_id": str(t["order_id"])},
                              **_out(t, "create_time", "perform_time", "cancel_time", "reason")} for t in rows]}


METHODS = {"CheckPerformTransaction": check_perform, "CreateTransaction": create, "PerformTransaction": perform,
           "CancelTransaction": cancel, "CheckTransaction": check, "GetStatement": statement}


def handle(c, body, now: int, move) -> dict:
    """Bitta so‘rov. move(c, buyurtma, topup_id) — hamyonga tushiradi (topup_id=None) yoki qaytarib oladi; qaytarib bo‘lmasa Error(-31007)."""
    rid = body.get("id") if isinstance(body, dict) else None
    try:
        if not isinstance(body, dict) or not isinstance(body.get("method"), str) or not isinstance(body.get("params"), dict):
            raise Error(-32600)
        if body["method"] not in METHODS:
            raise Error(-32601, body["method"][:60])
        c.execute("BEGIN IMMEDIATE")      # Payme bitta so‘rovni ikki marta yuborishi mumkin: navbat bilan bajariladi
        return {"jsonrpc": "2.0", "id": rid, "result": METHODS[body["method"]](c, body["params"], now, move)}
    except Error as e:                    # xato qaytsa ham 12 soatlik bekor qilish bazada qoladi
        return error(e, rid)
