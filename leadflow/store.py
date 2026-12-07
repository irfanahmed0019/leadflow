"""SQLite CRM: leads, activity history, audit log, error queue, outbox.

Every status change goes through set_status, which checks models.TRANSITIONS.
"""
import json
import sqlite3
import time

from .guard import mask
from .models import TRANSITIONS, InvalidTransition, NEW

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads(
  id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT, name TEXT, email TEXT, phone TEXT, handle TEXT,
  company TEXT, last_text TEXT, fields TEXT, label TEXT, points INTEGER, confidence REAL, reason TEXT,
  status TEXT, owner TEXT, auto_msgs INTEGER DEFAULT 0, flags TEXT DEFAULT '[]',
  created_at REAL, updated_at REAL);
CREATE TABLE IF NOT EXISTS lead_keys(key TEXT PRIMARY KEY, lead_id INTEGER);
CREATE TABLE IF NOT EXISTS events(event_key TEXT PRIMARY KEY, lead_id INTEGER, ts REAL);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER, ts REAL, event TEXT, detail TEXT);
CREATE TABLE IF NOT EXISTS outbox(id INTEGER PRIMARY KEY AUTOINCREMENT, lead_id INTEGER, ts REAL, template TEXT, channel TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, event_key TEXT, input_masked TEXT,
  model TEXT, prompt_version TEXT, rubric_version TEXT, output TEXT, decision TEXT, action TEXT);
CREATE TABLE IF NOT EXISTS error_queue(id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, event_key TEXT, stage TEXT, error TEXT, payload TEXT, resolved INTEGER DEFAULT 0);
"""


class Store:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    # ---- keys and events -------------------------------------------------
    def seen_event(self, event_key):
        return self.db.execute("SELECT lead_id FROM events WHERE event_key=?", (event_key,)).fetchone()

    def record_event(self, event_key, lead_id):
        self.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?)", (event_key, lead_id, time.time()))

    def find_lead(self, keys):
        for k in keys:
            row = self.db.execute("SELECT lead_id FROM lead_keys WHERE key=?", (k,)).fetchone()
            if row:
                return row["lead_id"]
        return None

    def add_keys(self, lead_id, keys):
        for k in keys:
            self.db.execute("INSERT OR IGNORE INTO lead_keys VALUES(?,?)", (k, lead_id))

    # ---- leads -----------------------------------------------------------
    def create_lead(self, lead):
        now = time.time()
        cur = self.db.execute(
            "INSERT INTO leads(source,name,email,phone,handle,company,last_text,status,owner,created_at,updated_at)"
            " VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (lead["source"], lead["name"], lead["email"], lead["phone"], lead["handle"], lead["company"],
             lead["text"], NEW, "unassigned", now, now))
        return cur.lastrowid

    def get(self, lead_id):
        return self.db.execute("SELECT * FROM leads WHERE id=?", (lead_id,)).fetchone()

    def update(self, lead_id, **cols):
        cols["updated_at"] = time.time()
        sets = ", ".join(k + "=?" for k in cols)
        self.db.execute("UPDATE leads SET %s WHERE id=?" % sets, (*cols.values(), lead_id))

    def set_status(self, lead_id, new, why=""):
        cur = self.get(lead_id)["status"]
        if new not in TRANSITIONS[cur]:
            raise InvalidTransition("%s -> %s is not allowed" % (cur, new))
        self.update(lead_id, status=new)
        self.log(lead_id, "status", "%s -> %s %s" % (cur, new, why))

    # ---- history, audit, outbox, errors ----------------------------------
    def log(self, lead_id, event, detail=""):
        self.db.execute("INSERT INTO history(lead_id,ts,event,detail) VALUES(?,?,?,?)",
                        (lead_id, time.time(), event, detail))

    def audit(self, event_key, text, model, prompt_version, rubric, output, decision, action):
        # contact details are masked before they reach the log
        self.db.execute(
            "INSERT INTO audit(ts,event_key,input_masked,model,prompt_version,rubric_version,output,decision,action)"
            " VALUES(?,?,?,?,?,?,?,?,?)",
            (time.time(), event_key, mask_text(text), model, prompt_version, rubric, json.dumps(output), decision, action))

    def send(self, lead_id, template, channel, body):
        self.db.execute("INSERT INTO outbox(lead_id,ts,template,channel,body) VALUES(?,?,?,?,?)",
                        (lead_id, time.time(), template, channel, body))
        self.db.execute("UPDATE leads SET auto_msgs=auto_msgs+1 WHERE id=?", (lead_id,))

    def queue_error(self, event_key, stage, error, payload):
        self.db.execute("INSERT INTO error_queue(ts,event_key,stage,error,payload) VALUES(?,?,?,?,?)",
                        (time.time(), event_key, stage, str(error)[:500], json.dumps(payload)[:2000]))

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()


def mask_text(text):
    import re
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", lambda m: mask(m.group(0)), text)
    return re.sub(r"\+?\d[\d\s-]{8,}\d", lambda m: mask("".join(c for c in m.group(0) if c.isdigit())), text)
