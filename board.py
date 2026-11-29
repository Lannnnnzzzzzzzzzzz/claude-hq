#!/usr/bin/env python3
"""board.py - lapisan papan bersama Muse HQ di atas borgyHQ.

Satu papan untuk semua agent Muse milik user:
- registry agent (CEO bisa tambah agent dari web, tiap agent dapat token)
- status agent (bebas / kerja / penuh / offline) -> state/agents/<id>.json
- tugas + rantai lempar (state/tasks/<id>.json, riwayat di field chain)
- chat grup (state/chat.jsonl, format sama dengan borgyHQ + field kind)
- laporan + buku peristiwa (state/events.jsonl)
- registry cron (state/crons.json)

Agent mengakses lewat HTTP dengan header X-Agent-Token.
CEO mengakses dari dashboard (di belakang gerbang kata sandi saat deploy).
"""
import json, os, re, glob, uuid, secrets
from datetime import datetime

MAX_LOAD = 3  # tugas aktif maksimum per agent sebelum dianggap penuh


def now():
    return datetime.now().astimezone()


def stamp(i=0):
    from datetime import timedelta
    return (now() + timedelta(milliseconds=i)).isoformat(timespec="milliseconds")


def read(p, default=None):
    try:
        with open(p) as f:
            return json.load(f)
    except Exception:
        return default


def write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, p)


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return s or "agent"


# ---------- registry agent & token ----------

def team_path(hq):
    return os.path.join(hq, "team.json")


def team(hq):
    t = read(team_path(hq), {}) or {}
    t.setdefault("agents", [])
    return t


def agents(hq, state):
    out = []
    for a in team(hq)["agents"]:
        s = read(os.path.join(state, "agents", f"{a['id']}.json"), {}) or {}
        out.append({**a, "status": s.get("status", "offline"), "task": s.get("task", ""),
                    "updated": s.get("updated"), "load": agent_load(state, a["id"])})
    return out


def agent_by_id(hq, aid):
    return next((a for a in team(hq)["agents"] if a["id"] == aid), None)


def tokens(state):
    return read(os.path.join(state, "tokens.json"), {}) or {}


def agent_for_token(state, token):
    if not token:
        return None
    return tokens(state).get(token)


def create_agent(hq, state, name, role):
    t = team(hq)
    base = slug(name)
    aid, n = base, 2
    while agent_by_id(hq, aid):
        aid = f"{base}-{n}"
        n += 1
    token = "hq-" + secrets.token_hex(12)
    t["agents"].append({"id": aid, "name": name, "role": role or "Agent Muse", "projects": ["all"]})
    write(team_path(hq), t)
    tk = tokens(state)
    tk[token] = aid
    write(os.path.join(state, "tokens.json"), tk)
    os.makedirs(os.path.join(hq, "agents", aid), exist_ok=True)
    with open(os.path.join(hq, "agents", aid, "CLAUDE.md"), "w") as f:
        f.write(f"# {name}\n\nKartu instruksi untuk agent ini ada di file KARTU-INSTRUKSI.md di root markas.\n")
    write(os.path.join(state, "agents", f"{aid}.json"),
          {"agent": aid, "status": "idle", "task": "", "updated": stamp(), "inbox_seen": ""})
    event(state, "agent", aid, f"{name} bergabung ke markas")
    return {"id": aid, "name": name, "role": role or "Agent Muse", "token": token}


# ---------- status agent ----------

def set_status(state, aid, status, task=None):
    p = os.path.join(state, "agents", f"{aid}.json")
    s = read(p, {}) or {}
    old = s.get("status")
    s.update({"agent": aid, "status": status, "updated": stamp()})
    if task is not None:
        s["task"] = task
    write(p, s)
    if status != old:
        event(state, "status", aid, f"status -> {status}" + (f": {task}" if task else ""))
    return s


def agent_load(state, aid):
    return sum(1 for t in list_tasks(state) if t.get("to") == aid and t.get("status") in ("open", "claimed"))


# ---------- tugas + rantai lempar ----------

def task_path(state, tid):
    return os.path.join(state, "tasks", f"{tid}.json")


def list_tasks(state):
    out = []
    for p in glob.glob(os.path.join(state, "tasks", "*.json")):
        t = read(p)
        if t:
            out.append(t)
    return sorted(out, key=lambda t: t.get("created", ""), reverse=True)


def get_task(state, tid):
    return read(task_path(state, tid))


def create_task(state, frm, title, detail, to=None):
    t = {"id": uuid.uuid4().hex[:8], "title": title, "detail": detail or "", "from": frm,
         "to": to, "status": "open", "result": "",
         "chain": [{"at": stamp(), "by": frm, "action": "buat", "to": to, "note": ""}],
         "created": stamp(), "updated": stamp()}
    write(task_path(state, t["id"]), t)
    event(state, "tugas", frm, f"tugas baru '{title}'" + (f" untuk {to}" if to else " (antrean umum)"))
    return t


def _save_task(state, t, actor, action, note=""):
    t["updated"] = stamp()
    t["chain"].append({"at": stamp(), "by": actor, "action": action, "to": t.get("to"), "note": note})
    write(task_path(state, t["id"]), t)
    return t


def claim_task(state, tid, aid):
    t = get_task(state, tid)
    if not t:
        return None, "tugas tidak ditemukan"
    if t["status"] == "done":
        return None, "tugas sudah selesai"
    if t.get("to") not in (None, aid):
        return None, f"tugas ini sedang ditawarkan ke {t['to']}"
    if agent_load(state, aid) >= MAX_LOAD:
        return None, "bebanmu penuh (3 tugas aktif), lempar atau selesaikan dulu"
    t["to"] = aid
    t["status"] = "claimed"
    _save_task(state, t, aid, "ambil")
    set_status(state, aid, "working", t["title"])
    event(state, "tugas", aid, f"mengambil tugas '{t['title']}'")
    return t, None


def handoff_task(state, tid, actor, to, note=""):
    t = get_task(state, tid)
    if not t:
        return None, "tugas tidak ditemukan"
    if t["status"] == "done":
        return None, "tugas sudah selesai"
    t["to"] = to
    t["status"] = "open"
    _save_task(state, t, actor, "lempar", note)
    if actor not in ("ceo",) and agent_load(state, actor) == 0:
        set_status(state, actor, "idle", "")
    event(state, "tugas", actor, f"melempar tugas '{t['title']}' ke {to}" + (f" ({note})" if note else ""))
    return t, None


def done_task(state, tid, actor, result=""):
    t = get_task(state, tid)
    if not t:
        return None, "tugas tidak ditemukan"
    t["status"] = "done"
    t["result"] = result
    _save_task(state, t, actor, "selesai", result)
    if actor not in ("ceo",) and agent_load(state, actor) == 0:
        set_status(state, actor, "done", t["title"])
    event(state, "tugas", actor, f"menyelesaikan tugas '{t['title']}'")
    return t, None


# ---------- chat grup + laporan ----------

def chat_path(state):
    return os.path.join(state, "chat.jsonl")


def post_chat(state, who, who_name, text, to=None, to_name=None, kind="chat"):
    m = {"ts": stamp(), "chat_id": "grup", "who": who, "who_name": who_name,
         "to": to or "all", "to_name": to_name or "Semua", "reply_to": None,
         "text": text, "place": "grup", "kind": kind}
    with open(chat_path(state), "a") as f:
        f.write(json.dumps(m) + "\n")
    return m


def chat_since(state, after=""):
    rows = []
    try:
        with open(chat_path(state)) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        return []
    if after:
        rows = [r for r in rows if r.get("ts", "") > after]
    return rows


def post_report(state, aid, name, text):
    m = post_chat(state, aid, name, text, kind="report")
    s = read(os.path.join(state, "agents", f"{aid}.json"), {}) or {}
    event(state, "laporan", aid, text[:200])
    return m


# ---------- inbox agent ----------

def inbox(state, aid):
    s = read(os.path.join(state, "agents", f"{aid}.json"), {}) or {}
    seen = s.get("inbox_seen", "")
    msgs = [m for m in chat_since(state, seen)
            if m.get("who") != aid and (m.get("to") in (aid, "all") or m.get("kind") == "report_request")]
    tasks = [t for t in list_tasks(state) if t.get("to") == aid and t.get("status") == "open"]
    queue = [t for t in list_tasks(state) if t.get("to") is None and t.get("status") == "open"]
    reports = [m for m in chat_since(state, seen) if m.get("kind") == "report_request" and m.get("who") != aid]
    s["inbox_seen"] = stamp()
    write(os.path.join(state, "agents", f"{aid}.json"), s)
    return {"untukmu": tasks, "antrean_umum": queue,
            "pesan_baru": msgs, "permintaan_laporan": reports,
            "bebanmu": agent_load(state, aid), "maks_beban": MAX_LOAD}


# ---------- peristiwa (tab Laporan) ----------

def event(state, kind, actor, text):
    e = {"ts": stamp(), "kind": kind, "actor": actor, "text": text}
    with open(os.path.join(state, "events.jsonl"), "a") as f:
        f.write(json.dumps(e) + "\n")
    return e


def list_events(state, after="", limit=200):
    rows = []
    try:
        with open(os.path.join(state, "events.jsonl")) as f:
            for line in f:
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    pass
    except OSError:
        return []
    if after:
        rows = [r for r in rows if r.get("ts", "") > after]
    return rows[-limit:]


# ---------- cron ----------

def crons_path(state):
    return os.path.join(state, "crons.json")


def list_crons(state):
    return read(crons_path(state), []) or []


def save_crons(state, rows):
    write(crons_path(state), rows)
    return rows


def add_cron(state, name, schedule, owner, note=""):
    rows = list_crons(state)
    c = {"id": uuid.uuid4().hex[:8], "name": name, "schedule": schedule,
         "owner": owner or "muwan", "note": note, "enabled": True, "last_run": None}
    rows.append(c)
    save_crons(state, rows)
    event(state, "cron", "ceo", f"cron baru terdaftar: {name}")
    return c


def toggle_cron(state, cid, enabled):
    rows = list_crons(state)
    for c in rows:
        if c["id"] == cid:
            c["enabled"] = bool(enabled)
            save_crons(state, rows)
            return c
    return None
