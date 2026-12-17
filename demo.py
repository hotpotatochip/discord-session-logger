"""Replay synthetic chat events locally, including a database reconnect."""
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS sessions (
            channel INTEGER PRIMARY KEY, active INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY, channel INTEGER NOT NULL, author TEXT NOT NULL,
            body TEXT NOT NULL, reply_to INTEGER, status TEXT DEFAULT ''
        );
    """)
    return db


def set_active(db, channel, active, *, admin):
    if not admin:
        raise PermissionError("Only administrators can change session state")
    with db:
        db.execute("INSERT OR REPLACE INTO sessions VALUES (?, ?)", (channel, active))


def record(db, channel, message_id, author, body, reply_to=None):
    with db:
        db.execute("""
            INSERT INTO messages (id, channel, author, body, reply_to)
            SELECT ?, channel, ?, ?, ? FROM sessions WHERE channel = ? AND active
            ON CONFLICT(id) DO NOTHING
        """, (message_id, author, body, reply_to, channel))


def revise(db, channel, message_id, body):
    status = "deleted" if body is None else "edited"
    with db:
        db.execute("""
            UPDATE messages SET body = ?, status = ?
            WHERE channel = ? AND id = ? AND status != 'deleted'
            AND channel IN (SELECT channel FROM sessions WHERE active)
        """, (body or "", status, channel, message_id))


def render(db, channel, markdown=False):
    lines = []
    for key, author, body, parent, status in db.execute(
        "SELECT id, author, body, reply_to, status FROM messages WHERE channel=? ORDER BY id",
        (channel,),
    ):
        label = f"**{author}**" if markdown else author
        reply = f" (reply to #{parent})" if parent is not None else ""
        tag = f" [{status}]" if status else ""
        lines.append(f"#{key} {label}{reply}{tag}: {body}".rstrip())
    return ("\n\n" if markdown else "\n").join(lines) + "\n"


def replay(directory):
    path = directory / "session.sqlite"
    with closing(connect(path)) as db:
        set_active(db, 7, True, admin=True)
        record(db, 7, 1, "Alex", "Ready?")
        record(db, 7, 2, "Sam", "One minute", reply_to=1)

    with closing(connect(path)) as db:
        record(db, 7, 2, "Sam", "One minute", reply_to=1)
        revise(db, 7, 2, "Ready now")
        record(db, 7, 3, "Alex", "Old room link")
        revise(db, 7, 3, None)
        set_active(db, 7, False, admin=True)
        record(db, 7, 4, "Sam", "Outside the session")
        set_active(db, 7, True, admin=True)
        record(db, 7, 5, "Alex", "Welcome back")
        for suffix in ("txt", "md"):
            output = render(db, 7, markdown=suffix == "md")
            (directory / f"session.{suffix}").write_text(output, encoding="utf-8")
        return render(db, 7)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        print(replay(Path(folder)))
