"""DTM PRO AI — API (FastAPI + SQLite)."""
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from typing import Iterator, Literal, Optional
import csv
import hashlib
import hmac
import io
import json
import math
import os
import random
import re
import secrets
import sqlite3

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import exams
from bank import CEFR_WRITING_TASKS, QUESTIONS

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB = os.environ.get("DTM_DB", os.path.join(BASE_DIR, "dtm_pro_v2.db"))
CORS_ORIGINS = os.environ.get(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
).split(",")
TZ = timezone(timedelta(hours=5))  # Toshkent vaqti (UTC+5, yozgi vaqt yo‘q)
GRACE_SECONDS = 90  # tarmoq kechikishi uchun qo‘shimcha vaqt
TIME_FMT = "%Y-%m-%dT%H:%M:%S"


def now() -> datetime:
    return datetime.now(TZ).replace(tzinfo=None, microsecond=0)


def ts(d: datetime) -> str:
    return d.strftime(TIME_FMT)


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s)


# ───────────────────────────── DB ─────────────────────────────
@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def hash_pw(pw: str, salt: Optional[str] = None) -> str:
    salt = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 120_000)
    return f"pbkdf2${salt}${dk.hex()}"


def check_pw(pw: str, stored: str) -> bool:
    try:
        _, salt, h = stored.split("$")
    except ValueError:
        return False
    return hmac.compare_digest(hash_pw(pw, salt).split("$")[2], h)


SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY, username TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
    name TEXT NOT NULL, role TEXT NOT NULL, phone TEXT DEFAULT '', group_name TEXT DEFAULT '',
    created_at TEXT);
CREATE TABLE IF NOT EXISTS tokens(
    token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TEXT);
CREATE TABLE IF NOT EXISTS questions(
    id INTEGER PRIMARY KEY, subject TEXT NOT NULL, topic TEXT DEFAULT '', level TEXT DEFAULT '',
    prompt TEXT NOT NULL, options TEXT NOT NULL, answer TEXT NOT NULL, difficulty REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS mocks(
    id INTEGER PRIMARY KEY, title TEXT NOT NULL, kind TEXT NOT NULL, pair TEXT, subject TEXT,
    starts_at TEXT NOT NULL, ends_at TEXT NOT NULL, results_at TEXT NOT NULL,
    price INTEGER DEFAULT 0, location TEXT DEFAULT 'Onlayn', created_at TEXT);
CREATE TABLE IF NOT EXISTS registrations(
    id INTEGER PRIMARY KEY, mock_id INTEGER NOT NULL REFERENCES mocks(id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, paid INTEGER DEFAULT 0,
    created_at TEXT, UNIQUE(mock_id, user_id));
CREATE TABLE IF NOT EXISTS attempts(
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT NOT NULL, pair TEXT, subject TEXT, mock_id INTEGER, title TEXT,
    blocks TEXT NOT NULL, answers TEXT DEFAULT '{}', status TEXT DEFAULT 'in_progress',
    started_at TEXT, deadline TEXT, submitted_at TEXT,
    score REAL, max_score REAL, percent REAL, mcq_percent REAL, level TEXT,
    correct INTEGER, total INTEGER, breakdown TEXT, detail TEXT,
    writing_prompt TEXT, writing_id INTEGER);
CREATE TABLE IF NOT EXISTS writings(
    id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    kind TEXT DEFAULT 'free', attempt_id INTEGER, subject TEXT, title TEXT, body TEXT,
    status TEXT DEFAULT 'pending', score REAL, feedback TEXT, created_at TEXT, checked_at TEXT);
CREATE TABLE IF NOT EXISTS plans(
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, price INTEGER NOT NULL, period TEXT,
    features TEXT, highlight INTEGER DEFAULT 0, sort INTEGER DEFAULT 0);
"""

DEFAULT_PLANS = [
    ("Bepul", 0, "doimiy", ["Amaliy testlar (cheklanmagan)", "Natijalar tarixi", "To‘g‘ri javoblar tahlili"], 0),
    ("Bitta mock", 50000, "bir martalik", ["DTM formatidagi 90 savollik mock", "Blok bo‘yicha ball (189 ballik)", "Umumiy reyting", "Natija e’lon qilingan kuni tahlil"], 0),
    ("Pro oylik", 149000, "oyiga", ["Barcha mocklar: DTM, CEFR, Kimyo, Biologiya", "CEFR Writing’ni o‘qituvchi tekshiradi", "Yozma ishlar tekshiruvi", "Shaxsiy Rasch tahlili"], 1),
    ("O‘quv markazi", 990000, "oyiga", ["O‘qituvchi paneli va guruhlar", "Mock sessiyalarini rejalashtirish", "Natijalarni CSV/Excel’ga eksport", "Savollar bazasini boshqarish"], 0),
]


def seed(c: sqlite3.Connection) -> None:
    t = ts(now())
    if not c.execute("SELECT 1 FROM users LIMIT 1").fetchone():
        c.executemany(
            "INSERT INTO users(username,password_hash,name,role,group_name,created_at) VALUES(?,?,?,?,?,?)",
            [
                ("student", hash_pw("student123"), "Demo O‘quvchi", "student", "11-A", t),
                ("teacher", hash_pw("teacher123"), "Demo O‘qituvchi", "teacher", "", t),
            ],
        )
    if not c.execute("SELECT 1 FROM questions LIMIT 1").fetchone():
        c.executemany(
            "INSERT INTO questions(subject,topic,level,prompt,options,answer,difficulty) VALUES(?,?,?,?,?,?,?)",
            [(s, tp, lv, p, json.dumps(o, ensure_ascii=False), a, d) for s, tp, lv, p, o, a, d in QUESTIONS],
        )
    if not c.execute("SELECT 1 FROM plans LIMIT 1").fetchone():
        c.executemany(
            "INSERT INTO plans(name,price,period,features,highlight,sort) VALUES(?,?,?,?,?,?)",
            [(n, p, per, json.dumps(f, ensure_ascii=False), h, i) for i, (n, p, per, f, h) in enumerate(DEFAULT_PLANS)],
        )
    if not c.execute("SELECT 1 FROM mocks LIMIT 1").fetchone():
        today = now().replace(hour=0, minute=0, second=0)
        mocks = [
            ("DTM Mock №1 — Kimyo + Biologiya", "dtm", "Kimyo|Biologiya", None, 0, 14, 15, 50000),
            ("CEFR Mock — Ingliz tili", "cefr", None, None, 0, 14, 16, 70000),
            ("Kimyo fan mocki", "subject", None, "Kimyo", 0, 10, 11, 40000),
            ("Biologiya fan mocki", "subject", None, "Biologiya", 0, 10, 11, 40000),
            ("DTM Mock №2 — Biologiya + Kimyo", "dtm", "Biologiya|Kimyo", None, 21, 22, 23, 50000),
        ]
        c.executemany(
            "INSERT INTO mocks(title,kind,pair,subject,starts_at,ends_at,results_at,price,created_at) VALUES(?,?,?,?,?,?,?,?,?)",
            [
                (title, kind, pair, subj, ts(today + timedelta(days=s)),
                 ts(today + timedelta(days=e, hours=23, minutes=59)),
                 ts(today + timedelta(days=r, hours=18)), price, t)
                for title, kind, pair, subj, s, e, r, price in mocks
            ],
        )


DEMO_PASSWORDS = (("student", "student123"), ("teacher", "teacher123"))


def demo_enabled() -> bool:
    """DEMO_ACCOUNTS=0 bo‘lsa, README’dagi ochiq demo parollar ishlamaydi."""
    return os.environ.get("DEMO_ACCOUNTS", "1").strip() not in ("0", "false", "no")


def apply_account_policy(c: sqlite3.Connection) -> None:
    """
    Ishga tushishda akkaunt xavfsizligini qo‘llaydi:
      * ADMIN_PASSWORD berilgan bo‘lsa — ADMIN_USERNAME (standart: teacher) o‘qituvchi akkaunti
        shu parol bilan yaratiladi yoki paroli yangilanadi (eski sessiyalar o‘chiriladi);
      * DEMO_ACCOUNTS=0 bo‘lsa — hali demo parolda turgan akkauntlar tasodifiy parol bilan yopiladi.
    """
    admin_user = os.environ.get("ADMIN_USERNAME", "teacher").strip().lower() or "teacher"
    admin_pw = os.environ.get("ADMIN_PASSWORD", "")
    if admin_pw:
        row = c.execute("SELECT * FROM users WHERE username=?", (admin_user,)).fetchone()
        if not row:
            c.execute(
                "INSERT INTO users(username,password_hash,name,role,created_at) VALUES(?,?,?,?,?)",
                (admin_user, hash_pw(admin_pw), "Administrator", "teacher", ts(now())))
        elif row["role"] != "teacher" or not check_pw(admin_pw, row["password_hash"]):
            c.execute("UPDATE users SET password_hash=?, role='teacher' WHERE id=?", (hash_pw(admin_pw), row["id"]))
            c.execute("DELETE FROM tokens WHERE user_id=?", (row["id"],))
    if not demo_enabled():
        for uname, pw in DEMO_PASSWORDS:
            row = c.execute("SELECT * FROM users WHERE username=?", (uname,)).fetchone()
            if row and check_pw(pw, row["password_hash"]):
                c.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_pw(secrets.token_hex(24)), row["id"]))
                c.execute("DELETE FROM tokens WHERE user_id=?", (row["id"],))


def init_db() -> None:
    os.makedirs(os.path.dirname(os.path.abspath(DB)), exist_ok=True)
    with db() as c:
        c.executescript(SCHEMA)
        seed(c)
        apply_account_policy(c)


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(title="DTM PRO AI API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Content-Type", "Authorization"],
)


# ───────────────────────────── Auth ─────────────────────────────
USER_COLS = "u.id,u.username,u.name,u.role,u.phone,u.group_name"


def current_user(authorization: Optional[str] = Header(default=None)) -> dict:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Iltimos, tizimga kiring")
    tok = authorization[7:].strip()
    with db() as c:
        u = c.execute(
            f"SELECT {USER_COLS} FROM tokens t JOIN users u ON u.id=t.user_id WHERE t.token=?", (tok,)
        ).fetchone()
    if not u:
        raise HTTPException(401, "Sessiya tugagan, qayta kiring")
    return dict(u)


def teacher_only(u: dict = Depends(current_user)) -> dict:
    if u["role"] != "teacher":
        raise HTTPException(403, "Faqat o‘qituvchi uchun")
    return u


def student_only(u: dict = Depends(current_user)) -> dict:
    if u["role"] != "student":
        raise HTTPException(403, "Faqat o‘quvchi uchun")
    return u


def issue_token(c: sqlite3.Connection, user_id: int) -> str:
    tok = secrets.token_urlsafe(32)
    c.execute("INSERT INTO tokens(token,user_id,created_at) VALUES(?,?,?)", (tok, user_id, ts(now())))
    return tok


class Login(BaseModel):
    username: str
    password: str


class Register(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=6, max_length=128)
    phone: str = Field(default="", max_length=30)
    group_name: str = Field(default="", max_length=40)


@app.get("/api/health")
def health():
    return {"status": "ok", "time": ts(now())}


@app.post("/api/auth/login")
def login(x: Login):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE username=?", (x.username.strip().lower(),)).fetchone()
        if not row or not check_pw(x.password, row["password_hash"]):
            raise HTTPException(401, "Login yoki parol noto‘g‘ri")
        tok = issue_token(c, row["id"])
        user = c.execute(f"SELECT {USER_COLS} FROM users u WHERE u.id=?", (row["id"],)).fetchone()
    return {"token": tok, "user": dict(user)}


@app.post("/api/auth/register")
def register(x: Register):
    username = x.username.strip().lower()
    if not re.fullmatch(r"[a-z0-9_.]+", username):
        raise HTTPException(422, "Login faqat lotin harflari, raqam, '_' va '.' dan iborat bo‘lsin")
    with db() as c:
        if c.execute("SELECT 1 FROM users WHERE username=?", (username,)).fetchone():
            raise HTTPException(409, "Bu login band, boshqasini tanlang")
        cur = c.execute(
            "INSERT INTO users(username,password_hash,name,role,phone,group_name,created_at) VALUES(?,?,?,?,?,?,?)",
            (username, hash_pw(x.password), x.name.strip(), "student", x.phone.strip(), x.group_name.strip(), ts(now())),
        )
        tok = issue_token(c, cur.lastrowid)
        user = c.execute(f"SELECT {USER_COLS} FROM users u WHERE u.id=?", (cur.lastrowid,)).fetchone()
    return {"token": tok, "user": dict(user)}


@app.get("/api/auth/me")
def me(u: dict = Depends(current_user)):
    return u


@app.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(default=None), u: dict = Depends(current_user)):
    with db() as c:
        c.execute("DELETE FROM tokens WHERE token=?", (authorization[7:].strip(),))
    return {"ok": True}


class PasswordIn(BaseModel):
    old_password: str
    new_password: str = Field(min_length=8, max_length=128)


@app.post("/api/auth/password")
def change_password(x: PasswordIn, authorization: Optional[str] = Header(default=None),
                    u: dict = Depends(current_user)):
    if any(x.new_password == pw for _, pw in DEMO_PASSWORDS):
        raise HTTPException(422, "Bu demo parol — boshqasini tanlang")
    with db() as c:
        row = c.execute("SELECT password_hash FROM users WHERE id=?", (u["id"],)).fetchone()
        if not check_pw(x.old_password, row["password_hash"]):
            raise HTTPException(400, "Joriy parol noto‘g‘ri")
        c.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_pw(x.new_password), u["id"]))
        # boshqa qurilmalardagi sessiyalar yopiladi, joriy sessiya qoladi
        c.execute("DELETE FROM tokens WHERE user_id=? AND token<>?", (u["id"], authorization[7:].strip()))
    return {"ok": True, "message": "Parol o‘zgartirildi"}


# ───────────────────────────── Public ─────────────────────────────
def plan_rows(c):
    return [{**dict(r), "features": json.loads(r["features"] or "[]")}
            for r in c.execute("SELECT * FROM plans ORDER BY sort, id")]


def mock_public(m: sqlite3.Row) -> dict:
    d = dict(m)
    n = now()
    starts, ends, res = parse_ts(d["starts_at"]), parse_ts(d["ends_at"]), parse_ts(d["results_at"])
    d["state"] = "upcoming" if n < starts else ("open" if n <= ends else ("waiting_results" if n < res else "results"))
    d["kind_label"] = exams.KIND_LABEL.get(d["kind"], d["kind"])
    d["duration"] = exams.duration_for(d["kind"])
    return d


@app.get("/api/public/overview")
def overview():
    with db() as c:
        mocks = [mock_public(m) for m in c.execute(
            "SELECT * FROM mocks WHERE results_at >= ? ORDER BY starts_at", (ts(now() - timedelta(days=7)),))]
        stats = {
            "questions": c.execute("SELECT COUNT(*) FROM questions").fetchone()[0],
            "students": c.execute("SELECT COUNT(*) FROM users WHERE role='student'").fetchone()[0],
            "attempts": c.execute("SELECT COUNT(*) FROM attempts WHERE status='submitted'").fetchone()[0],
        }
        return {"plans": plan_rows(c), "mocks": mocks, "formats": exams.formats(c), "stats": stats,
                "demo": demo_enabled(),
                "now": ts(now())}


@app.get("/api/formats")
def get_formats():
    with db() as c:
        return exams.formats(c)


# ───────────────────────────── Attempts ─────────────────────────────
def finalize_expired(c: sqlite3.Connection) -> None:
    """Vaqti tugagan, ammo yuborilmagan urinishlarni saqlangan javoblar bilan yakunlaydi."""
    limit = ts(now() - timedelta(seconds=GRACE_SECONDS))
    for a in c.execute("SELECT * FROM attempts WHERE status='in_progress' AND deadline < ?", (limit,)).fetchall():
        _finish(c, a, json.loads(a["answers"] or "{}"), submitted_at=a["deadline"])


def _finish(c, a, answers: dict, writing: Optional[str] = None, submitted_at: Optional[str] = None) -> None:
    res = exams.grade(c, a["kind"], json.loads(a["blocks"]), answers)
    writing_id = a["writing_id"]
    if a["kind"] == "cefr" and writing and writing.strip() and not writing_id:
        cur = c.execute(
            "INSERT INTO writings(user_id,kind,attempt_id,subject,title,body,created_at) VALUES(?,?,?,?,?,?,?)",
            (a["user_id"], "cefr", a["id"], "Ingliz tili (CEFR Writing)", a["writing_prompt"] or "CEFR Writing",
             writing.strip()[:20000], ts(now())),
        )
        writing_id = cur.lastrowid
    c.execute(
        """UPDATE attempts SET status='submitted', answers=?, submitted_at=?, score=?, max_score=?,
           percent=?, mcq_percent=?, level=?, correct=?, total=?, breakdown=?, detail=?, writing_id=?
           WHERE id=?""",
        (json.dumps(answers), submitted_at or ts(now()), res["score"], res["max_score"], res["percent"],
         res["percent"], res["level"], res["correct"], res["total"],
         json.dumps(res["breakdown"], ensure_ascii=False), json.dumps(res["detail"]), writing_id, a["id"]),
    )


def results_visible(c, a, viewer: dict) -> tuple[bool, Optional[str]]:
    if viewer["role"] == "teacher" or not a["mock_id"]:
        return True, None
    m = c.execute("SELECT results_at FROM mocks WHERE id=?", (a["mock_id"],)).fetchone()
    if not m:
        return True, None
    return parse_ts(m["results_at"]) <= now(), m["results_at"]


def load_questions(c, blocks: list[dict], with_answers=False) -> list[dict]:
    ids = [q for b in blocks for q in b["question_ids"]]
    rows = {}
    if ids:
        rows = {r["id"]: r for r in c.execute(
            f"SELECT * FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)}
    out = []
    for b in blocks:
        qs = []
        for qid in b["question_ids"]:
            r = rows.get(qid)
            if not r:
                continue
            q = {"id": r["id"], "prompt": r["prompt"], "options": json.loads(r["options"]),
                 "topic": r["topic"], "level": r["level"]}
            if with_answers:
                q["answer"] = r["answer"]
            qs.append(q)
        out.append({"name": b["name"], "subject": b["subject"], "weight": b["weight"], "questions": qs})
    return out


def attempt_payload(c, a, viewer: dict) -> dict:
    base = {k: a[k] for k in ("id", "kind", "title", "status", "started_at", "deadline", "submitted_at",
                              "mock_id", "pair", "subject", "user_id")}
    base["server_now"] = ts(now())
    if a["status"] == "in_progress":
        base["blocks"] = load_questions(c, json.loads(a["blocks"]))
        base["answers"] = json.loads(a["answers"] or "{}")
        base["writing_prompt"] = a["writing_prompt"]
        return base
    visible, results_at = results_visible(c, a, viewer)
    if not visible:
        base.update({"hidden": True, "results_at": results_at})
        return base
    detail = json.loads(a["detail"] or "{}")
    blocks = load_questions(c, json.loads(a["blocks"]), with_answers=True)
    for b in blocks:
        for q in b["questions"]:
            d = detail.get(str(q["id"]), {})
            q["chosen"] = d.get("chosen")
            q["is_correct"] = d.get("is_correct", False)
    writing = None
    if a["writing_id"]:
        w = c.execute("SELECT id,title,body,status,score,feedback,checked_at FROM writings WHERE id=?",
                      (a["writing_id"],)).fetchone()
        writing = dict(w) if w else None
    student = c.execute("SELECT name, username, group_name FROM users WHERE id=?", (a["user_id"],)).fetchone()
    base.update({
        "hidden": False, "score": a["score"], "max_score": a["max_score"], "percent": a["percent"],
        "mcq_percent": a["mcq_percent"], "level": a["level"], "correct": a["correct"], "total": a["total"],
        "breakdown": json.loads(a["breakdown"] or "[]"), "blocks": blocks, "writing": writing,
        "writing_prompt": a["writing_prompt"], "student": dict(student) if student else None,
    })
    return base


class StartIn(BaseModel):
    kind: Optional[Literal["dtm", "cefr", "subject"]] = None
    pair: Optional[str] = None
    subject: Optional[str] = None
    mock_id: Optional[int] = None


@app.post("/api/attempts/start")
def start_attempt(x: StartIn, u: dict = Depends(student_only)):
    with db() as c:
        finalize_expired(c)
        kind, pair, subject, mock_id, title = x.kind, x.pair, x.subject, None, None
        if x.mock_id:
            m = c.execute("SELECT * FROM mocks WHERE id=?", (x.mock_id,)).fetchone()
            if not m:
                raise HTTPException(404, "Mock topilmadi")
            n = now()
            if n < parse_ts(m["starts_at"]):
                raise HTTPException(400, f"Mock hali boshlanmagan. Boshlanish vaqti: {m['starts_at'].replace('T', ' ')}")
            if n > parse_ts(m["ends_at"]):
                raise HTTPException(400, "Mock topshirish muddati tugagan")
            reg = c.execute("SELECT * FROM registrations WHERE mock_id=? AND user_id=?", (m["id"], u["id"])).fetchone()
            if not reg:
                raise HTTPException(400, "Avval mockka ro‘yxatdan o‘ting")
            if m["price"] > 0 and not reg["paid"]:
                raise HTTPException(402, "To‘lov tasdiqlanmagan. O‘qituvchi/administrator to‘lovni tasdiqlagach boshlay olasiz")
            done = c.execute("SELECT id, status FROM attempts WHERE mock_id=? AND user_id=?", (m["id"], u["id"])).fetchone()
            if done and done["status"] == "submitted":
                raise HTTPException(400, "Siz bu mockni allaqachon topshirgansiz. Har bir mock faqat bir marta topshiriladi")
            if done:
                return attempt_payload(c, c.execute("SELECT * FROM attempts WHERE id=?", (done["id"],)).fetchone(), u)
            kind, pair, subject, mock_id, title = m["kind"], m["pair"], m["subject"], m["id"], m["title"]
        if not kind:
            raise HTTPException(422, "Imtihon turini tanlang")
        if not mock_id:
            # tugallanmagan shu turdagi amaliy urinish bo‘lsa — davom ettiriladi
            open_a = c.execute(
                """SELECT * FROM attempts WHERE user_id=? AND status='in_progress' AND mock_id IS NULL
                   AND kind=? AND IFNULL(pair,'')=IFNULL(?,'') AND IFNULL(subject,'')=IFNULL(?,'')""",
                (u["id"], kind, pair if kind == "dtm" else None, subject if kind == "subject" else None),
            ).fetchone()
            if open_a:
                return attempt_payload(c, open_a, u)
        try:
            blocks = exams.build_blocks(c, kind, pair, subject)
        except ValueError as e:
            raise HTTPException(400, str(e))
        start = now()
        deadline = start + timedelta(minutes=exams.duration_for(kind))
        cur = c.execute(
            """INSERT INTO attempts(user_id,kind,pair,subject,mock_id,title,blocks,started_at,deadline,writing_prompt)
               VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (u["id"], kind, pair if kind == "dtm" else None, subject if kind == "subject" else None, mock_id,
             title or exams.title_for(kind, pair, subject), json.dumps(blocks), ts(start), ts(deadline),
             random.choice(CEFR_WRITING_TASKS) if kind == "cefr" else None),
        )
        a = c.execute("SELECT * FROM attempts WHERE id=?", (cur.lastrowid,)).fetchone()
        return attempt_payload(c, a, u)


def own_attempt(c, attempt_id: int, u: dict):
    a = c.execute("SELECT * FROM attempts WHERE id=?", (attempt_id,)).fetchone()
    if not a or (u["role"] != "teacher" and a["user_id"] != u["id"]):
        raise HTTPException(404, "Urinish topilmadi")
    return a


@app.get("/api/attempts/{attempt_id}")
def get_attempt(attempt_id: int, u: dict = Depends(current_user)):
    with db() as c:
        finalize_expired(c)
        return attempt_payload(c, own_attempt(c, attempt_id, u), u)


class AnswersIn(BaseModel):
    answers: dict[str, str] = {}


class SubmitIn(AnswersIn):
    writing: Optional[str] = Field(default=None, max_length=20000)


@app.put("/api/attempts/{attempt_id}/answers")
def save_answers(attempt_id: int, x: AnswersIn, u: dict = Depends(student_only)):
    with db() as c:
        a = own_attempt(c, attempt_id, u)
        if a["status"] != "in_progress":
            raise HTTPException(409, "Imtihon allaqachon yakunlangan")
        if now() > parse_ts(a["deadline"]) + timedelta(seconds=GRACE_SECONDS):
            raise HTTPException(409, "Vaqt tugagan")
        c.execute("UPDATE attempts SET answers=? WHERE id=?", (json.dumps(x.answers), attempt_id))
    return {"ok": True, "saved_at": ts(now())}


@app.post("/api/attempts/{attempt_id}/submit")
def submit_attempt(attempt_id: int, x: SubmitIn, u: dict = Depends(student_only)):
    with db() as c:
        a = own_attempt(c, attempt_id, u)
        if a["status"] == "in_progress":
            late = now() > parse_ts(a["deadline"]) + timedelta(seconds=GRACE_SECONDS)
            # vaqtdan keyin kelgan javoblar qabul qilinmaydi — oxirgi saqlangan javoblar baholanadi
            answers = json.loads(a["answers"] or "{}") if late else x.answers
            _finish(c, a, answers, writing=None if late else x.writing,
                    submitted_at=a["deadline"] if late else None)
        a = c.execute("SELECT * FROM attempts WHERE id=?", (attempt_id,)).fetchone()
        return attempt_payload(c, a, u)


def attempt_row(c, a, viewer) -> dict:
    visible, results_at = results_visible(c, a, viewer)
    d = {k: a[k] for k in ("id", "kind", "title", "status", "started_at", "submitted_at", "mock_id")}
    d["hidden"] = not visible
    d["results_at"] = results_at
    if visible and a["status"] == "submitted":
        d.update({k: a[k] for k in ("score", "max_score", "percent", "level", "correct", "total")})
    return d


@app.get("/api/me/attempts")
def my_attempts(u: dict = Depends(student_only)):
    with db() as c:
        finalize_expired(c)
        rows = c.execute("SELECT * FROM attempts WHERE user_id=? ORDER BY id DESC", (u["id"],)).fetchall()
        return [attempt_row(c, a, u) for a in rows]


@app.get("/api/me/summary")
def my_summary(u: dict = Depends(student_only)):
    with db() as c:
        finalize_expired(c)
        rows = c.execute("SELECT * FROM attempts WHERE user_id=? AND status='submitted' ORDER BY id", (u["id"],)).fetchall()
        visible = [a for a in rows if results_visible(c, a, u)[0]]
        best = {}
        for a in visible:
            best[a["kind"]] = max(best.get(a["kind"], 0), a["percent"] or 0)
        pending = c.execute("SELECT COUNT(*) FROM writings WHERE user_id=? AND status='pending'", (u["id"],)).fetchone()[0]
        return {
            "attempts": len(rows),
            "average": round(sum(a["percent"] or 0 for a in visible) / len(visible), 1) if visible else None,
            "best": best,
            "trend": [{"id": a["id"], "title": a["title"], "percent": a["percent"], "date": a["submitted_at"]} for a in visible[-10:]],
            "pending_writings": pending,
            "awaiting_results": len(rows) - len(visible),
        }


# ───────────────────────────── Mocks ─────────────────────────────
@app.get("/api/mocks")
def list_mocks(u: dict = Depends(current_user)):
    with db() as c:
        out = []
        for m in c.execute("SELECT * FROM mocks ORDER BY starts_at DESC").fetchall():
            d = mock_public(m)
            if u["role"] == "student":
                reg = c.execute("SELECT id, paid FROM registrations WHERE mock_id=? AND user_id=?", (m["id"], u["id"])).fetchone()
                att = c.execute("SELECT id, status FROM attempts WHERE mock_id=? AND user_id=?", (m["id"], u["id"])).fetchone()
                d["registered"] = bool(reg)
                d["paid"] = bool(reg and (reg["paid"] or m["price"] == 0))
                d["attempt"] = dict(att) if att else None
            else:
                d["registrations"] = c.execute("SELECT COUNT(*) FROM registrations WHERE mock_id=?", (m["id"],)).fetchone()[0]
                d["unpaid"] = c.execute("SELECT COUNT(*) FROM registrations WHERE mock_id=? AND paid=0", (m["id"],)).fetchone()[0] if m["price"] else 0
                d["submitted"] = c.execute("SELECT COUNT(*) FROM attempts WHERE mock_id=? AND status='submitted'", (m["id"],)).fetchone()[0]
            out.append(d)
        return out


@app.post("/api/mocks/{mock_id}/register")
def register_mock(mock_id: int, u: dict = Depends(student_only)):
    with db() as c:
        m = c.execute("SELECT * FROM mocks WHERE id=?", (mock_id,)).fetchone()
        if not m:
            raise HTTPException(404, "Mock topilmadi")
        if now() > parse_ts(m["ends_at"]):
            raise HTTPException(400, "Ro‘yxatdan o‘tish muddati tugagan")
        c.execute("INSERT OR IGNORE INTO registrations(mock_id,user_id,paid,created_at) VALUES(?,?,?,?)",
                  (mock_id, u["id"], 1 if m["price"] == 0 else 0, ts(now())))
    return {"ok": True, "message": "Ro‘yxatdan o‘tdingiz" + (". To‘lov tasdiqlanishi kutilmoqda" if m["price"] else "")}


@app.get("/api/mocks/{mock_id}/ranking")
def ranking(mock_id: int, u: dict = Depends(current_user)):
    with db() as c:
        finalize_expired(c)
        m = c.execute("SELECT * FROM mocks WHERE id=?", (mock_id,)).fetchone()
        if not m:
            raise HTTPException(404, "Mock topilmadi")
        if u["role"] != "teacher" and parse_ts(m["results_at"]) > now():
            raise HTTPException(403, f"Reyting {m['results_at'].replace('T', ' ')} da e’lon qilinadi")
        rows = c.execute(
            """SELECT a.id, a.user_id, u.name, u.group_name, a.score, a.max_score, a.percent, a.level, a.breakdown, a.submitted_at
               FROM attempts a JOIN users u ON u.id=a.user_id
               WHERE a.mock_id=? AND a.status='submitted' ORDER BY a.score DESC, a.submitted_at""", (mock_id,)).fetchall()
        out = []
        for i, r in enumerate(rows, 1):
            d = dict(r)
            d["rank"] = i
            d["breakdown"] = json.loads(d["breakdown"] or "[]")
            d["me"] = d["user_id"] == u["id"]
            out.append(d)
        return {"mock": mock_public(m), "rows": out}


class MockIn(BaseModel):
    title: str = Field(min_length=3, max_length=120)
    kind: Literal["dtm", "cefr", "subject"]
    pair: Optional[str] = None
    subject: Optional[str] = None
    starts_at: str
    ends_at: str
    results_at: str
    price: int = Field(default=0, ge=0, le=100_000_000)
    location: str = Field(default="Onlayn", max_length=120)


def _norm_ts(s: str) -> str:
    try:
        d = datetime.fromisoformat(s.strip())
    except ValueError:
        raise HTTPException(422, f"Sana noto‘g‘ri: {s}")
    return ts(d.replace(tzinfo=None))


@app.post("/api/teacher/mocks")
def create_mock(x: MockIn, u: dict = Depends(teacher_only)):
    s, e, r = _norm_ts(x.starts_at), _norm_ts(x.ends_at), _norm_ts(x.results_at)
    if not s < e:
        raise HTTPException(422, "Tugash vaqti boshlanish vaqtidan keyin bo‘lishi kerak")
    if r < s:
        raise HTTPException(422, "Natija e’lon qilish vaqti boshlanishdan oldin bo‘lishi mumkin emas")
    if x.kind == "dtm" and (not x.pair or tuple(x.pair.split("|", 1)) not in exams.DTM_PAIRS):
        raise HTTPException(422, "DTM uchun fan juftligini tanlang")
    if x.kind == "subject" and x.subject not in exams.SUBJECT_MOCK_SUBJECTS:
        raise HTTPException(422, "Fan mock uchun fanni tanlang")
    with db() as c:
        cur = c.execute(
            "INSERT INTO mocks(title,kind,pair,subject,starts_at,ends_at,results_at,price,location,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",
            (x.title.strip(), x.kind, x.pair if x.kind == "dtm" else None, x.subject if x.kind == "subject" else None,
             s, e, r, x.price, x.location.strip() or "Onlayn", ts(now())),
        )
        return mock_public(c.execute("SELECT * FROM mocks WHERE id=?", (cur.lastrowid,)).fetchone())


@app.put("/api/teacher/mocks/{mock_id}")
def update_mock(mock_id: int, x: MockIn, u: dict = Depends(teacher_only)):
    s, e, r = _norm_ts(x.starts_at), _norm_ts(x.ends_at), _norm_ts(x.results_at)
    if not s < e or r < s:
        raise HTTPException(422, "Sanalar tartibi noto‘g‘ri")
    with db() as c:
        cur = c.execute(
            "UPDATE mocks SET title=?, starts_at=?, ends_at=?, results_at=?, price=?, location=? WHERE id=?",
            (x.title.strip(), s, e, r, x.price, x.location.strip() or "Onlayn", mock_id))
        if not cur.rowcount:
            raise HTTPException(404, "Mock topilmadi")
        return mock_public(c.execute("SELECT * FROM mocks WHERE id=?", (mock_id,)).fetchone())


@app.delete("/api/teacher/mocks/{mock_id}")
def delete_mock(mock_id: int, u: dict = Depends(teacher_only)):
    with db() as c:
        if c.execute("SELECT 1 FROM attempts WHERE mock_id=?", (mock_id,)).fetchone():
            raise HTTPException(409, "Bu mockda topshirilgan ishlar bor — o‘chirib bo‘lmaydi")
        c.execute("DELETE FROM mocks WHERE id=?", (mock_id,))
    return {"ok": True}


@app.get("/api/teacher/mocks/{mock_id}/registrations")
def mock_registrations(mock_id: int, u: dict = Depends(teacher_only)):
    with db() as c:
        rows = c.execute(
            """SELECT r.id, r.paid, r.created_at, u.name, u.username, u.phone, u.group_name,
                      (SELECT status FROM attempts a WHERE a.mock_id=r.mock_id AND a.user_id=r.user_id) AS attempt_status
               FROM registrations r JOIN users u ON u.id=r.user_id WHERE r.mock_id=? ORDER BY r.created_at""",
            (mock_id,)).fetchall()
        return [dict(r) for r in rows]


class PaidIn(BaseModel):
    paid: bool


@app.post("/api/teacher/registrations/{reg_id}/paid")
def set_paid(reg_id: int, x: PaidIn, u: dict = Depends(teacher_only)):
    with db() as c:
        cur = c.execute("UPDATE registrations SET paid=? WHERE id=?", (int(x.paid), reg_id))
        if not cur.rowcount:
            raise HTTPException(404, "Ro‘yxat topilmadi")
    return {"ok": True, "paid": x.paid}


# ───────────────────────────── Teacher: results & stats ─────────────────────────────
def _results_query(c, kind: Optional[str], mock_id: Optional[int], q: Optional[str]):
    sql = """SELECT a.*, u.name AS student_name, u.username, u.group_name FROM attempts a
             JOIN users u ON u.id=a.user_id WHERE a.status='submitted'"""
    args: list = []
    if kind:
        sql += " AND a.kind=?"
        args.append(kind)
    if mock_id:
        sql += " AND a.mock_id=?"
        args.append(mock_id)
    if q:
        sql += " AND (u.name LIKE ? OR u.username LIKE ? OR u.group_name LIKE ?)"
        args += [f"%{q}%"] * 3
    return c.execute(sql + " ORDER BY a.submitted_at DESC", args).fetchall()


def _minutes(a) -> Optional[int]:
    try:
        return max(1, round((parse_ts(a["submitted_at"]) - parse_ts(a["started_at"])).total_seconds() / 60))
    except (TypeError, ValueError):
        return None


@app.get("/api/teacher/results")
def teacher_results(kind: Optional[str] = None, mock_id: Optional[int] = None, q: Optional[str] = None,
                    u: dict = Depends(teacher_only)):
    with db() as c:
        finalize_expired(c)
        out = []
        for a in _results_query(c, kind, mock_id, q):
            out.append({
                "id": a["id"], "student_name": a["student_name"], "username": a["username"],
                "group_name": a["group_name"], "kind": a["kind"], "title": a["title"], "mock_id": a["mock_id"],
                "score": a["score"], "max_score": a["max_score"], "percent": a["percent"], "level": a["level"],
                "correct": a["correct"], "total": a["total"], "submitted_at": a["submitted_at"],
                "minutes": _minutes(a), "breakdown": json.loads(a["breakdown"] or "[]"),
                "writing_id": a["writing_id"],
            })
        return out


@app.get("/api/teacher/results.csv")
def teacher_results_csv(kind: Optional[str] = None, mock_id: Optional[int] = None, q: Optional[str] = None,
                        u: dict = Depends(teacher_only)):
    with db() as c:
        rows = _results_query(c, kind, mock_id, q)
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["ID", "O‘quvchi", "Login", "Guruh", "Imtihon", "Ball", "Maksimal", "Foiz", "Daraja",
                    "To‘g‘ri", "Savollar", "Bloklar", "Vaqt (daq.)", "Topshirilgan"])
        for a in rows:
            blocks = "; ".join(f"{b['name']}: {b['correct']}/{b['total']} ({b['score']} b)"
                               for b in json.loads(a["breakdown"] or "[]"))
            w.writerow([a["id"], a["student_name"], a["username"], a["group_name"], a["title"], a["score"],
                        a["max_score"], a["percent"], a["level"], a["correct"], a["total"], blocks,
                        _minutes(a), (a["submitted_at"] or "").replace("T", " ")])
    data = "﻿" + buf.getvalue()  # Excel o‘zbek harflarini to‘g‘ri o‘qishi uchun BOM
    return Response(data, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="natijalar.csv"'})


@app.get("/api/teacher/stats")
def teacher_stats(u: dict = Depends(teacher_only)):
    with db() as c:
        finalize_expired(c)
        one = lambda sql, *a: c.execute(sql, a).fetchone()[0]
        by_kind = {r["kind"]: {"count": r["n"], "avg": round(r["avg"] or 0, 1)} for r in c.execute(
            "SELECT kind, COUNT(*) n, AVG(percent) avg FROM attempts WHERE status='submitted' GROUP BY kind")}
        top = [dict(r) for r in c.execute(
            """SELECT u.name, u.group_name, ROUND(AVG(a.percent),1) AS avg, COUNT(*) AS n FROM attempts a
               JOIN users u ON u.id=a.user_id WHERE a.status='submitted' GROUP BY a.user_id
               ORDER BY avg DESC LIMIT 5""")]
        weak = []
        sums: dict = {}
        for r in c.execute("SELECT breakdown FROM attempts WHERE status='submitted'"):
            for b in json.loads(r["breakdown"] or "[]"):
                s = sums.setdefault(b["subject"], [0, 0])
                s[0] += b["correct"]
                s[1] += b["total"]
        for subj, (ok, tot) in sums.items():
            if tot:
                weak.append({"subject": exams.label(subj), "percent": round(ok / tot * 100, 1), "answers": tot})
        weak.sort(key=lambda x: x["percent"])
        return {
            "students": one("SELECT COUNT(*) FROM users WHERE role='student'"),
            "attempts": one("SELECT COUNT(*) FROM attempts WHERE status='submitted'"),
            "in_progress": one("SELECT COUNT(*) FROM attempts WHERE status='in_progress'"),
            "pending_writings": one("SELECT COUNT(*) FROM writings WHERE status='pending'"),
            "unpaid": one("SELECT COUNT(*) FROM registrations r JOIN mocks m ON m.id=r.mock_id WHERE r.paid=0 AND m.price>0"),
            "questions": one("SELECT COUNT(*) FROM questions"),
            "by_kind": by_kind, "top": top, "subjects": weak,
        }


@app.get("/api/teacher/students")
def teacher_students(u: dict = Depends(teacher_only)):
    with db() as c:
        rows = c.execute(
            """SELECT u.id, u.name, u.username, u.phone, u.group_name, u.created_at,
                      COUNT(a.id) AS attempts, ROUND(AVG(a.percent),1) AS avg, MAX(a.submitted_at) AS last
               FROM users u LEFT JOIN attempts a ON a.user_id=u.id AND a.status='submitted'
               WHERE u.role='student' GROUP BY u.id ORDER BY u.name""").fetchall()
        return [dict(r) for r in rows]


# ───────────────────────────── Questions ─────────────────────────────
class QuestionIn(BaseModel):
    subject: str = Field(min_length=2, max_length=60)
    topic: str = Field(default="", max_length=80)
    level: str = Field(default="", max_length=4)
    prompt: str = Field(min_length=3, max_length=2000)
    options: list[str] = Field(min_length=2, max_length=6)
    answer: str = Field(pattern=r"^[A-F]$")
    difficulty: float = Field(default=0, ge=-4, le=4)


@app.get("/api/teacher/questions")
def list_questions(subject: Optional[str] = None, u: dict = Depends(teacher_only)):
    with db() as c:
        sql, args = "SELECT * FROM questions", []
        if subject:
            sql, args = sql + " WHERE subject=?", [subject]
        rows = c.execute(sql + " ORDER BY subject, id", args).fetchall()
        return {"subjects": exams.subject_counts(c),
                "questions": [{**dict(r), "options": json.loads(r["options"])} for r in rows]}


@app.post("/api/teacher/questions")
def add_question(x: QuestionIn, u: dict = Depends(teacher_only)):
    opts = [o.strip() for o in x.options]
    if any(not o for o in opts):
        raise HTTPException(422, "Barcha variantlarni to‘ldiring")
    if ord(x.answer) - 65 >= len(opts):
        raise HTTPException(422, "To‘g‘ri javob variantlar ichida bo‘lishi kerak")
    with db() as c:
        cur = c.execute(
            "INSERT INTO questions(subject,topic,level,prompt,options,answer,difficulty) VALUES(?,?,?,?,?,?,?)",
            (x.subject.strip(), x.topic.strip(), x.level.strip(), x.prompt.strip(),
             json.dumps(opts, ensure_ascii=False), x.answer, x.difficulty))
        return {"id": cur.lastrowid}


@app.delete("/api/teacher/questions/{qid}")
def delete_question(qid: int, u: dict = Depends(teacher_only)):
    with db() as c:
        c.execute("DELETE FROM questions WHERE id=?", (qid,))
    return {"ok": True}


# ───────────────────────────── Plans ─────────────────────────────
class PlanIn(BaseModel):
    name: str = Field(min_length=2, max_length=60)
    price: int = Field(ge=0, le=100_000_000)
    period: str = Field(default="", max_length=40)
    features: list[str] = Field(default=[], max_length=12)
    highlight: bool = False


@app.put("/api/teacher/plans/{plan_id}")
def update_plan(plan_id: int, x: PlanIn, u: dict = Depends(teacher_only)):
    with db() as c:
        cur = c.execute("UPDATE plans SET name=?, price=?, period=?, features=?, highlight=? WHERE id=?",
                        (x.name, x.price, x.period, json.dumps([f for f in x.features if f.strip()], ensure_ascii=False),
                         int(x.highlight), plan_id))
        if not cur.rowcount:
            raise HTTPException(404, "Tarif topilmadi")
        return plan_rows(c)


# ───────────────────────────── Writings ─────────────────────────────
class WritingIn(BaseModel):
    subject: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=10, max_length=20000)


class GradeIn(BaseModel):
    score: float = Field(ge=0, le=100)
    feedback: str = Field(default="", max_length=2000)


@app.post("/api/writings")
def submit_writing(x: WritingIn, u: dict = Depends(student_only)):
    with db() as c:
        cur = c.execute(
            "INSERT INTO writings(user_id,kind,subject,title,body,created_at) VALUES(?,?,?,?,?,?)",
            (u["id"], "free", x.subject, x.title, x.body, ts(now())))
    return {"id": cur.lastrowid, "status": "pending", "message": "Yozma ish o‘qituvchiga yuborildi"}


@app.get("/api/writings")
def list_writings(u: dict = Depends(current_user)):
    with db() as c:
        if u["role"] == "teacher":
            rows = c.execute(
                """SELECT w.*, u.name AS student_name, u.group_name FROM writings w JOIN users u ON u.id=w.user_id
                   ORDER BY (w.status='pending') DESC, w.created_at DESC""").fetchall()
        else:
            rows = c.execute("SELECT * FROM writings WHERE user_id=? ORDER BY created_at DESC", (u["id"],)).fetchall()
        return [dict(r) for r in rows]


@app.post("/api/writings/{writing_id}/grade")
def grade_writing(writing_id: int, x: GradeIn, u: dict = Depends(teacher_only)):
    with db() as c:
        cur = c.execute(
            "UPDATE writings SET status='checked', score=?, feedback=?, checked_at=? WHERE id=?",
            (x.score, x.feedback, ts(now()), writing_id))
        if cur.rowcount == 0:
            raise HTTPException(404, "Yozma ish topilmadi")
        w = c.execute("SELECT * FROM writings WHERE id=?", (writing_id,)).fetchone()
        if w["kind"] == "cefr" and w["attempt_id"]:
            a = c.execute("SELECT * FROM attempts WHERE id=?", (w["attempt_id"],)).fetchone()
            if a and a["status"] == "submitted":
                share = exams.CEFR_WRITING_SHARE
                overall = round((a["mcq_percent"] or 0) * (1 - share) + x.score * share, 1)
                c.execute("UPDATE attempts SET percent=?, level=? WHERE id=?",
                          (overall, exams.cefr_level(overall), a["id"]))
        return {"id": w["id"], "status": w["status"], "score": w["score"], "feedback": w["feedback"]}


# ───────────────────────────── Rasch ─────────────────────────────
@app.get("/api/rasch/me")
def rasch(u: dict = Depends(student_only)):
    """
    1PL (Rasch) qobiliyat bahosi — oxirgi ko‘rinadigan urinish bo‘yicha (Newton-Raphson MLE).
    Savol qiyinliklari kalibrlanmagan, shuning uchun bu sinov bahosi.
    """
    with db() as c:
        rows = c.execute("SELECT * FROM attempts WHERE user_id=? AND status='submitted' ORDER BY id DESC", (u["id"],)).fetchall()
        at = next((a for a in rows if results_visible(c, a, u)[0]), None)
        if not at:
            return {"available": False, "message": "Rasch bahosi uchun kamida bitta yakunlangan test kerak."}
        detail = json.loads(at["detail"] or "{}")
        ids = [int(k) for k in detail]
        diffs = {r[0]: r[1] for r in c.execute(
            f"SELECT id, difficulty FROM questions WHERE id IN ({','.join('?' * len(ids))})", ids)} if ids else {}
    items = [(diffs[i], 1 if detail[str(i)]["is_correct"] else 0) for i in ids if i in diffs]
    if len(items) < 3:
        return {"available": False, "message": "Yetarli javob ma’lumoti yo‘q."}
    n_ok = sum(y for _, y in items)
    if n_ok in (0, len(items)):
        return {"available": False,
                "message": "Barcha javoblar bir xil natija berdi — qobiliyatni baholash uchun turli qiyinlikdagi savollar kerak."}
    theta = 0.0
    for _ in range(60):
        grad = hess = 0.0
        for b, y in items:
            p = 1 / (1 + math.exp(max(-30, min(30, -(theta - b)))))
            grad += y - p
            hess += p * (1 - p)
        step = grad / max(hess, 1e-8)
        theta = max(-4, min(4, theta + step))
        if abs(step) < 1e-5:
            break
    return {"available": True, "theta": round(theta, 3), "scale": "logit", "calibrated": False,
            "attempt_title": at["title"],
            "note": "Sinov bahosi: savol qiyinliklari hali kalibrlanmagan, rasmiy Rasch o‘lchovi emas."}


# ───────────────────────────── Frontend (build) ─────────────────────────────
DIST = os.path.realpath(os.path.join(BASE_DIR, "..", "frontend", "dist"))
if os.path.isdir(DIST):
    if os.path.isdir(os.path.join(DIST, "assets")):
        app.mount("/assets", StaticFiles(directory=os.path.join(DIST, "assets")), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404, "Topilmadi")
        f = os.path.realpath(os.path.join(DIST, path))
        if path and f.startswith(DIST + os.sep) and os.path.isfile(f):
            return FileResponse(f)
        return FileResponse(os.path.join(DIST, "index.html"))
