"""Guruh himoyasi: reklama va havola o‘chadi, yozish uchun odam qo‘shish sharti, faqat guruh admini sozlaydi."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_api import S, T, client, login, main  # noqa: F401,E402
from test_botquiz import bot  # noqa: F401,E402
import qorovul  # noqa: E402
import telegram  # noqa: E402

CHAT, BOSS, ALI = -1007, 50, 51


@pytest.fixture
def g(main, bot, monkeypatch):
    old, state, n = telegram.api, {"rights": True}, [100]

    def api(method, **p):
        if method == "getChatMember" and p["chat_id"] == CHAT:
            return ({"status": "administrator", "can_delete_messages": state["rights"]} if p["user_id"] == 999 else
                    {"status": "creator" if p["user_id"] == BOSS else "member"})
        if method == "getChat" and p["chat_id"] != "@kanal_reklama":
            raise telegram.TgError("chat not found")
        if method == "getChat":
            return {"type": "channel"}
        return {"message_id": 1, **old(method, **p)}
    monkeypatch.setattr(telegram, "api", api)
    bot.sent.clear()

    class G:
        rights = staticmethod(lambda on: state.update(rights=on))

        def say(self, text="", who=ALI, key="message", **kw):
            """True — xabar guruhda qoldi."""
            n[0] += 1
            ents = [{"type": "url", "offset": len(text[:text.index(w)].encode("utf-16-le")) // 2, "length": len(w)} for w in text.split() if "." in w]
            ents += [{"type": "mention", "offset": text.index(w), "length": len(w)} for w in text.split() if w[0] == "@"]
            bot.update(**{key: {"message_id": n[0], "chat": {"type": "supergroup", "id": CHAT, "title": "11-A"}, "from": {"id": who, "first_name": "Ali"},
                                **({"text": text, "entities": ents} if text else {}), **kw}})
            return not any(m == "deleteMessage" and p["message_id"] == n[0] for m, p in bot.sent)

        def press(self, data, who=BOSS):
            bot.update(callback_query={"id": "q", "from": {"id": who}, "data": data, "message": {"chat": {"type": "supergroup", "id": CHAT, "title": "11-A"}, "message_id": 9}})
            return next(p for m, p in reversed(bot.sent) if m == "answerCallbackQuery")
    yield G()
    main.WARNED.clear()
    with main.db() as c:
        c.execute("DELETE FROM group_rules")
        c.execute("DELETE FROM group_adds")


def notes(bot):
    return [p["text"] for m, p in bot.sent if m == "sendMessage"]


def test_only_group_admin_switches_rules(main, bot, g):
    assert g.say("salom https://reklama.uz") and not notes(bot)      # boshida o‘chiq
    g.say("/himoya")
    assert "faqat guruh admini" in notes(bot)[-1]
    assert g.press("/himoya havola", who=ALI)["show_alert"]
    g.rights(False)
    assert "huquqini bering" in g.press("/himoya havola")["text"] and g.say("https://reklama.uz")
    g.rights(True)
    g.say("/start@dtm_test_bot himoya", who=BOSS)
    assert "11-A" in notes(bot)[-1]
    g.press("/himoya havola")
    assert "o‘chiriladi" in [p for m, p in bot.sent if m == "editMessageText"][-1]["text"] and not g.say("https://reklama.uz")
    g.rights(False)
    g.press("/himoya havola")                                        # o‘chirish uchun huquq shart emas
    assert g.say("https://reklama.uz")


def test_ads_and_links_go_people_stay(main, bot, g):
    with main.db() as c:
        qorovul.save(c, CHAT, links=1)
    assert g.say("Ertaga dars bormi?") and g.say("@ustoz_ali savol bor edi") and g.say("https://reklama.uz", who=BOSS)
    assert g.say("testni oching t.me/dtm_test_bot?start=t_12345") and g.say("https://dtm.example/?src=kanal")
    assert not g.say("🔥🔥 arzon reklama.uz") and not g.say("kiring @kanal_reklama")
    assert not g.say("https://dtm.example.yomon.uz") and not g.say("yomon.uz/t.me/dtm_test_bot")
    assert not g.say(caption="mana", photo=[{}], forward_origin={"type": "channel"})
    assert not g.say(caption="bu yerda", photo=[{}], caption_entities=[{"type": "text_link", "offset": 0, "length": 2, "url": "https://x.uz"}])
    assert not g.say("salom", reply_markup={"inline_keyboard": [[{"text": "Kirish", "url": "https://x.uz"}]]})
    assert not g.say("x.uz", key="edited_message", edit_date=5)
    assert not g.say("kanalim x.uz", sender_chat={"id": -300, "type": "channel"}) and g.say("e’lon x.uz", sender_chat={"id": CHAT, "type": "supergroup"})
    assert g.say("kanal posti x.uz", sender_chat={"id": -300, "type": "channel"}, is_automatic_forward=True)
    assert len([t for t in notes(bot) if "reklama" in t]) == 1      # har o‘chirishga emas, 30 soniyada bir marta


def test_must_add_people_before_writing(main, bot, g):
    g.press("/himoya odam 3")
    assert not g.say("salom") and "yana 3 ta" in notes(bot)[-1] and g.say("salom", who=BOSS)
    new = lambda *ids, **kw: [{"id": i, **kw} for i in ids]      # noqa: E731
    assert g.say(new_chat_members=new(ALI))                          # o‘zi kirdi: xizmat xabari o‘chmaydi, sanalmaydi
    g.say(new_chat_members=new(61, 62))
    g.say(new_chat_members=new(62) + new(70, is_bot=True))           # o‘sha odam qayta va bot
    main.WARNED.clear()
    assert not g.say(sticker={}) and "yana 1 ta" in notes(bot)[-1]
    g.say(new_chat_members=new(63))
    assert "endi guruhga yoz" in notes(bot)[-1] and g.say("rahmat")
    g.say(migrate_to_chat_id=-2000)
    with main.db() as c:
        assert qorovul.rules(c, -2000)["need"] == 3 and qorovul.added(c, -2000, ALI) == 3 and not qorovul.rules(c, CHAT)["need"]
    g.press("/himoya odam 77")
    assert g.say("salom", who=52)
