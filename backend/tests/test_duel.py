"""Do‘stni bellashuvga chorlash: o‘sha savollar, ikkala natija; odam qayerdan kelgani."""
import os
import sqlite3
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, all_qids, answer_key, client, login, main  # noqa: F401,E402
import telegram  # noqa: E402

BIO = {"kind": "dtm", "part": "fan", "subject": "Biologiya"}


def friend(client, name="Ali", **kw):
    r = client.post("/api/auth/register", json={"name": name + " Valiyev", "username": name.lower() + "_v", "password": "sinov-parol-1", **kw})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


def play(client, main, h, right, body=BIO):
    """Testni ishlaydi: birinchi `right` ta savolga to‘g‘ri javob beradi."""
    a = client.post("/api/attempts/start", json=body, headers=h).json()
    key = answer_key(main, a)
    return a, client.post(f"/api/attempts/{a['id']}/submit", json={"answers": {str(q): key[str(q)] for q in all_qids(a)[:right]}}, headers=h).json()


def token_of(result):
    return result["duel"]["url"].split("duel=")[1]


def test_friend_gets_same_questions_and_both_see_scores(client, main, S, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    a, mine = play(client, main, S, 3)
    tok = token_of(mine)
    assert mine["correct"] == 3 and mine["duel"]["rivals"] == [] and f"3/{mine['total']}" in mine["duel"]["text"]

    F = friend(client)
    info = client.get(f"/api/duels/{tok}", headers=F).json()
    assert (info["correct"], info["done"], info["kind"], info["part"]) == (3, None, "dtm", "fan")
    b, his = play(client, main, F, 5, {"duel": tok})
    assert sorted(all_qids(b)) == sorted(all_qids(a)) and b["title"] == a["title"]
    assert [(r["correct"], r["challenger"]) for r in his["duel"]["rivals"]] == [(3, True)]
    rivals = client.get(f"/api/attempts/{a['id']}", headers=S).json()["duel"]["rivals"]
    assert [(r["name"], r["correct"]) for r in rivals] == [("Ali Valiyev", 5)]

    # ikkinchi marta ishlab bo‘lmaydi: o‘sha natija qaytadi
    assert client.post("/api/attempts/start", json={"duel": tok}, headers=F).json()["id"] == b["id"]
    assert client.get(f"/api/duels/{tok}", headers=F).json()["done"] == b["id"]
    # chorlagan odam o‘z bellashuvini ishlay olmaydi, natijasini ko‘radi
    assert client.post("/api/attempts/start", json={"duel": tok}, headers=S).status_code == 400
    assert client.get(f"/api/duels/{tok}", headers=S).json()["done"] == a["id"]


def test_forged_unfinished_and_foreign_duels_are_refused(client, main, S, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    a, mine = play(client, main, S, 1)
    tok, F = token_of(mine), friend(client)
    for bad in (f"{a['id']}_{'0' * 16}", str(a["id"]), "x", tok.replace(str(a["id"]), str(a["id"] + 1), 1)):
        assert client.get(f"/api/duels/{bad}", headers=F).status_code == 404
        assert client.post("/api/attempts/start", json={"duel": bad}, headers=F).status_code == 404
    assert client.get(f"/api/duels/{tok}").status_code == 401
    # boshqa markazning yopiq savoli begona o‘quvchiga ochilmaydi
    with sqlite3.connect(main.DB) as c:
        c.execute("UPDATE questions SET center_id=777 WHERE id=?", (all_qids(a)[0],))
    assert client.post("/api/attempts/start", json={"duel": tok}, headers=F).status_code == 400
    # savol tugamagan mock to‘plamiga kirsa, havola uni oldindan ochib qo‘ymaydi
    with sqlite3.connect(main.DB) as c:
        c.execute("UPDATE questions SET center_id=NULL, source='yopiq' WHERE id=?", (all_qids(a)[0],))
        c.execute("INSERT INTO mocks(title,kind,starts_at,ends_at,results_at,source) VALUES('M','dtm','2000-01-01T00:00:00',"
                  "'2999-01-01T00:00:00','2999-01-01T00:00:00','yopiq')")
    assert client.post("/api/attempts/start", json={"duel": tok}, headers=F).status_code == 400
    # tugallanmagan test ulashilmaydi
    b = client.post("/api/attempts/start", json=BIO, headers=S).json()
    assert "duel" not in b
    assert client.get("/api/duels/" + main.duel.token(main.media_secret(), b["id"]), headers=F).status_code == 404


def test_duel_costs_the_same_as_a_normal_test(client, main, S, T, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    tok, F = token_of(play(client, main, S, 1)[1]), friend(client)
    client.put("/api/teacher/pay_settings/platform", headers=T, json={
        "practice_paid": True, "free_trials": 0, "card": "8600 1234 5678 9012", "holder": "V", "note": ""})
    cost = client.get(f"/api/duels/{tok}", headers=F).json()["cost"]
    assert cost["price"] > 0 and not cost["free"]
    assert client.post("/api/attempts/start", json={"duel": tok}, headers=F).status_code == 402


def test_bot_invites_friend_and_tells_the_challenger(client, main, S, T, monkeypatch):
    sent = []

    def fake_api(method, **p):
        if method == "sendMessage":
            sent.append(p)
        return {"id": 999, "username": "dtm_test_bot"} if method == "getMe" else {}

    monkeypatch.setattr(telegram, "TOKEN", "123:abc")
    monkeypatch.setattr(telegram, "api", fake_api)
    monkeypatch.setenv("PUBLIC_URL", "https://dtm.example")
    telegram._me.clear()
    telegram.bot()
    with sqlite3.connect(main.DB) as c:
        c.execute("UPDATE users SET tg_id=555 WHERE username='student'")
    _, mine = play(client, main, S, 3)
    url = mine["duel"]["url"]
    assert url.startswith("https://t.me/dtm_test_bot?start=duel_")

    hook = {"X-Telegram-Bot-Api-Secret-Token": telegram.webhook_secret()}
    say = lambda text: client.post("/api/telegram/webhook", headers=hook, json={  # noqa: E731
        "message": {"text": text, "chat": {"type": "private", "id": 7}, "from": {"id": 7}}})
    start = url.split("start=")[1]
    say("/start " + start)
    btn = sent[-1]["reply_markup"]["inline_keyboard"][0][0]
    assert "3/" in sent[-1]["text"] and btn["web_app"]["url"] == "https://dtm.example/?duel=" + start[5:]
    # manba belgisi tugmalar manziliga o‘tadi; buzuq havolada «eskirgan» deb aytiladi
    say("/start s_yt")
    assert sent[-1]["reply_markup"]["inline_keyboard"][1][0]["web_app"]["url"].endswith("&src=yt")
    say("/start duel_1_soxta")
    assert "eskirgan" in sent[-1]["text"]

    F = friend(client, source="duel")
    assert client.post("/api/attempts/start", json={"duel": start[5:]}, headers=F).status_code == 403      # avval botga ulanadi
    with sqlite3.connect(main.DB) as c:
        c.execute("UPDATE users SET tg_id=7 WHERE username='ali_v'")
    play(client, main, F, 5, {"duel": start[5:]})
    assert sent[-1]["chat_id"] == 555 and "Ali Valiyev" in sent[-1]["text"] and "5/" in sent[-1]["text"]
    n = len(sent)
    play(client, main, F, 1)              # oddiy test haqida xabar yuborilmaydi
    assert len(sent) == n
    telegram._me.clear()


def test_sources_are_counted_for_developer(client, main, S, T, monkeypatch):
    monkeypatch.setattr(telegram, "TOKEN", "")
    F = friend(client, "Ali", source="yt")
    friend(client, "Vali", source="yt")
    friend(client, "Gani", source="<script>")
    play(client, main, F, 1)
    rows = {r["source"]: r for r in client.get("/api/admin/system", headers=T).json()["sources"]}
    assert (rows["yt"]["users"], rows["yt"]["active"]) == (2, 1)
    assert set(rows) == {"", "yt"}
