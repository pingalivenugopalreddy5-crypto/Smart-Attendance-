"""RollCall, a single-faculty offline classroom pilot."""

import os

os.environ.setdefault("OPENCV_FFMPEG_LOGLEVEL", "-8")
os.environ.setdefault("OPENCV_IO_MAX_IMAGE_PIXELS", "5000000")
import csv
import io
import re
import secrets
import sqlite3
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pydantic import BaseModel, Field
from vision import Vision, Consensus
from camera import Stream

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("ROLLCALL_DATA", str(ROOT / "private")))
DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
KEY = secrets.token_urlsafe(32)
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "testserver"]
)
lock = threading.Lock()
model = None
stream = Stream()
memory = {}
RTSP = os.getenv("ROLLCALL_RTSP", "").startswith(("rtsp://", "rtsps://"))


def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")


@contextmanager
def db():
    c = sqlite3.connect(DATA / "register.sqlite3", timeout=8)
    c.row_factory = sqlite3.Row
    try:
        with c:
            c.execute("PRAGMA secure_delete=ON")
            c.execute("BEGIN IMMEDIATE")
            yield c
    finally:
        c.close()


with db() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS students(roll TEXT PRIMARY KEY, name TEXT, cohort TEXT, face BLOB, consent TEXT, active INTEGER DEFAULT 1);
    CREATE TABLE IF NOT EXISTS lectures(id INTEGER PRIMARY KEY, subject TEXT, cohort TEXT, started TEXT, finished TEXT);
    CREATE TABLE IF NOT EXISTS marks(lecture INTEGER, roll TEXT, name TEXT, status TEXT, method TEXT, changed TEXT, note TEXT, PRIMARY KEY(lecture,roll));
    CREATE TABLE IF NOT EXISTS webcam_runs(lecture INTEGER PRIMARY KEY, source TEXT);
    CREATE TABLE IF NOT EXISTS changes(lecture INTEGER, roll TEXT, old TEXT, new TEXT, reason TEXT, stamp TEXT);
    """)


def require(ok, why, code=400):
    if not ok:
        raise HTTPException(code, why)


@app.middleware("http")
async def access(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        if not secrets.compare_digest(
            request.headers.get("authorization", "").encode(),
            ("Bearer " + KEY).encode(),
        ):
            return Response("Open the link from the running launcher.", 401)
        if int(request.headers.get("content-length", "0")) > 2500000:
            return Response("Image too large", 413)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; object-src 'none'"
    )
    return response


def rows(c, sql, args=()):
    return [dict(x) for x in c.execute(sql, args)]


@app.get("/api/state")
def state():
    with db() as c:
        return dict(
            students=rows(
                c,
                "SELECT roll,name,cohort,face IS NOT NULL AS enrolled FROM students WHERE active=1 ORDER BY roll",
            ),
            lectures=rows(c, "SELECT * FROM lectures ORDER BY id DESC"),
            marks=rows(c, "SELECT * FROM marks ORDER BY lecture DESC,roll"),
            changes=rows(c, "SELECT * FROM changes ORDER BY rowid DESC"),
            rtsp=RTSP,
        )


class Student(BaseModel):
    name: str = Field(max_length=70)
    roll: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9_-]{0,29}$")
    cohort: str = Field(max_length=40)


@app.post("/api/students")
def add(s: Student):
    require(s.name.strip() and s.cohort.strip(), "Enter name and class")
    with db() as c:
        try:
            c.execute(
                "INSERT INTO students(roll,name,cohort) VALUES(?,?,?)",
                (s.roll.upper(), s.name.strip(), s.cohort.strip()),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(
                409, "Roll number already exists, including archived students"
            )
    return True


def vision():
    global model
    if model is None:
        model = Vision()
    return model


def decode(raw):
    require(
        10 < len(raw) < 2500000 and raw.startswith(b"\xff\xd8"), "JPEG frame required"
    )
    try:
        im = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except cv2.error:
        im = None
    require(im is not None and min(im.shape[:2]) >= 100, "Invalid camera frame")
    return im


def gallery(c):
    return {
        r["roll"]: np.frombuffer(r["face"], np.float32)
        for r in c.execute(
            "SELECT roll,face FROM students WHERE active=1 AND face IS NOT NULL"
        )
    }


from fastapi import Body

FrameBody = Body(media_type="image/jpeg")


@app.post("/api/enroll/{roll}")
def enroll(roll: str, consent: bool = False, raw: bytes = FrameBody):
    require(consent, "Consent required")
    img = decode(raw)
    with lock:
        ai = vision()
        faces = ai.detect(img)
        require(len(faces) == 1, "Exactly one face must be visible")
        issue = ai.quality(img, faces[0], 110)
        require(not issue, issue)
        v = ai.embed(img, faces[0])
        with db() as c:
            others = gallery(c)
            others.pop(roll, None)
            require(
                all(float(v @ u) < 0.50 for u in others.values()),
                "Possible duplicate face. Check roster.",
            )
            require(
                c.execute(
                    "UPDATE students SET face=?,consent=? WHERE roll=? AND active=1",
                    (v.tobytes(), now(), roll),
                ).rowcount,
                "Student unavailable",
            )
        memory.clear()
    return True


@app.delete("/api/enroll/{roll}")
def forget(roll: str):
    with lock, db() as c:
        c.execute("UPDATE students SET face=NULL,consent=NULL WHERE roll=?", (roll,))
        memory.clear()
    return True


@app.delete("/api/students/{roll}")
def archive(roll: str):
    with lock, db() as c:
        require(
            not c.execute(
                "SELECT 1 FROM marks m JOIN lectures l ON l.id=m.lecture WHERE m.roll=? AND l.finished IS NULL",
                (roll,),
            ).fetchone(),
            "Finish open sessions first",
        )
        c.execute(
            "UPDATE students SET face=NULL,consent=NULL,active=0 WHERE roll=?", (roll,)
        )
        memory.clear()
    return True


class Lecture(BaseModel):
    subject: str = Field(max_length=80)
    cohort: str = Field(max_length=40)


@app.post("/api/lectures")
def start(s: Lecture):
    require(s.subject.strip(), "Enter the subject")
    with db() as c:
        require(
            not c.execute("SELECT 1 FROM lectures WHERE finished IS NULL").fetchone(),
            "Resume your open session first",
        )
        i = c.execute(
            "INSERT INTO lectures(subject,cohort,started) VALUES(?,?,?)",
            (s.subject.strip(), s.cohort, now()),
        ).lastrowid
        total = c.execute(
            """INSERT INTO marks SELECT ?,roll,name,'Unseen','',?,''
            FROM students WHERE active=1 AND cohort=?""",
            (i, now(), s.cohort),
        ).rowcount
        require(total, "Add students to this class first")
        return i


@app.get("/api/cctv")
def cctv():
    require(RTSP, "Set ROLLCALL_RTSP before launching")
    frame = stream.read()
    if not frame or time.monotonic_ns() - frame[0] > 1000000000:
        return Response(status_code=204)
    return Response(
        frame[1], media_type="image/jpeg", headers={"X-Frame": str(frame[0])}
    )


def webcam_transition(c, i, roll, old, new, method):
    ts = now()
    c.execute(
        "UPDATE marks SET status=?,method=?,changed=?,note='' WHERE lecture=? AND roll=?",
        (new, method, ts, i, roll),
    )
    c.execute(
        "INSERT INTO changes VALUES(?,?,?,?,?,?)", (i, roll, old, new, method, ts)
    )


@app.post("/api/webcam/{i}/start")
def begin_webcam(i: int, source: str):
    require(0 < len(source) <= 80, "Invalid camera ID")
    with lock, db() as c:
        require(
            c.execute(
                "SELECT 1 FROM lectures WHERE id=? AND finished IS NULL", (i,)
            ).fetchone(),
            "Session closed",
        )
        c.execute("INSERT OR REPLACE INTO webcam_runs VALUES(?,?)", (i, source))
        for row in rows(
            c, "SELECT roll FROM marks WHERE lecture=? AND status='Unseen'", (i,)
        ):
            webcam_transition(c, i, row["roll"], "Unseen", "Absent", "Not seen yet")
        memory.clear()
    return True


@app.post("/api/scan/{i}")
def scan(
    i: int,
    seq: int,
    source: str,
    detail: bool = False,
    webcam: bool = False,
    raw: bytes = FrameBody,
):
    require(lock.acquire(False), "AI busy", 429)
    try:
        with db() as c:
            lecture = c.execute(
                "SELECT * FROM lectures WHERE id=? AND finished IS NULL", (i,)
            ).fetchone()
            require(lecture, "Session closed")
            if webcam:
                require(
                    c.execute(
                        "SELECT 1 FROM webcam_runs WHERE lecture=? AND source=?",
                        (i, source),
                    ).fetchone(),
                    "Webcam restarted in another window",
                    409,
                )
            eligible = {
                r[0] for r in c.execute("SELECT roll FROM marks WHERE lecture=?", (i,))
            }
            people = {k: v for k, v in gallery(c).items() if k in eligible}
        if memory.get("key") != (i, source, detail, webcam):
            memory.clear()
            memory.update(
                key=(i, source, detail, webcam), seq=-1, consensus=Consensus()
            )
        require(seq > memory["seq"], "Repeated frame", 409)
        memory["seq"] = seq
        img = decode(raw)
        boxes, ids, ms = vision().scan(img, people, memory["consensus"], detail, webcam)
        changed = 0
        with db() as c:
            if webcam:
                recognized = {}
                for roll in set(ids):
                    row = c.execute(
                        """SELECT m.status,m.name,m.method FROM marks m JOIN lectures l ON m.lecture=l.id
                        WHERE m.lecture=? AND m.roll=? AND l.finished IS NULL""",
                        (i, roll),
                    ).fetchone()
                    if not row:
                        continue
                    status = row["status"]
                    if status in ("Unseen", "Review") or (
                        status == "Absent" and row["method"] == "Not seen yet"
                    ):
                        webcam_transition(c, i, roll, status, "Present", "Webcam")
                        status = "Present"
                        changed += 1
                    recognized[roll] = row["name"] + " | " + status
                for item in boxes:
                    if item.get("roll") in recognized:
                        item["label"] = recognized[item["roll"]]
                return dict(boxes=boxes, ms=ms, changed=changed, enrolled=len(people))
            for roll in ids:
                changed += c.execute(
                    """UPDATE marks SET status='Review',method='AI suggestion',changed=?
                    WHERE lecture=? AND roll=? AND status='Unseen'
                    AND EXISTS(SELECT 1 FROM lectures WHERE id=? AND finished IS NULL)""",
                    (now(), i, roll, i),
                ).rowcount
        return dict(boxes=boxes, ms=ms, changed=changed, enrolled=len(people))
    finally:
        lock.release()


class Decision(BaseModel):
    status: str
    reason: str = Field(default="", max_length=200)


@app.put("/api/marks/{i}/{roll}")
def update(i: int, roll: str, d: Decision):
    require(d.status in ("Present", "Absent", "Late", "Excused"), "Invalid status")
    with db() as c:
        r = c.execute(
            "SELECT m.*,l.finished FROM marks m JOIN lectures l ON l.id=m.lecture WHERE lecture=? AND roll=?",
            (i, roll),
        ).fetchone()
        require(r, "Unknown record", 404)
        require(not r["finished"] or d.reason.strip(), "A correction needs a reason")
        stamp = now()
        c.execute(
            "INSERT INTO changes VALUES(?,?,?,?,?,?)",
            (i, roll, r["status"], d.status, d.reason.strip(), stamp),
        )
        method = (
            "Reviewed AI"
            if r["status"] == "Review" and d.status in ("Present", "Late")
            else "Faculty"
        )
        c.execute(
            "UPDATE marks SET status=?,method=?,changed=?,note=? WHERE lecture=? AND roll=?",
            (d.status, method, stamp, d.reason.strip(), i, roll),
        )
    return True


@app.post("/api/finish/{i}")
def finish(i: int):
    with db() as c:
        require(
            not c.execute(
                "SELECT 1 FROM marks WHERE lecture=? AND status IN ('Review','Unseen')",
                (i,),
            ).fetchone(),
            "Review every student before finishing",
        )
        require(
            c.execute(
                "UPDATE lectures SET finished=? WHERE id=? AND finished IS NULL",
                (now(), i),
            ).rowcount,
            "No open session",
        )
        c.execute("DELETE FROM webcam_runs WHERE lecture=?", (i,))
        c.execute(
            "UPDATE marks SET method='Webcam absence' WHERE lecture=? AND method='Not seen yet'",
            (i,),
        )
    return True


@app.get("/api/export/{i}/{fmt}")
def report(i: int, fmt: str):
    require(fmt in ("pdf", "csv", "xlsx"), "Unknown format")
    with db() as c:
        lecture = c.execute(
            "SELECT * FROM lectures WHERE id=? AND finished IS NOT NULL", (i,)
        ).fetchone()
        require(lecture, "Finish the session first")
        table = [
            [
                "Roll",
                "Name",
                "Status",
                "Method",
                "Updated",
                "Class",
                "Subject",
                "Session start",
                "Note",
            ]
        ]
        for r in c.execute("SELECT * FROM marks WHERE lecture=? ORDER BY roll", (i,)):
            table.append(
                [r[k] for k in ["roll", "name", "status", "method", "changed"]]
                + [lecture["cohort"], lecture["subject"], lecture["started"], r["note"]]
            )
    out = io.BytesIO()
    if fmt == "pdf":
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import simpleSplit

        pdf = Canvas(out, pagesize=A4)
        for j, row in enumerate(table[1:]):
            if j % 29 == 0:
                if j:
                    pdf.showPage()
                pdf.setFont("Helvetica-Bold", 16)
                pdf.drawString(35, 794, f"RollCall  /  Session {i}")
                pdf.setFont("Helvetica", 10)
                pdf.drawString(
                    35, 768, (lecture["cohort"] + " / " + lecture["subject"])[:92]
                )
                pdf.drawString(35, 750, lecture["started"])
                for x, v in zip([35, 150, 370, 464], table[0]):
                    pdf.drawString(x, 718, v)
            for x, v, n in zip([35, 150, 370, 464], row, [18, 35, 12, 17]):
                pdf.drawString(x, 690 - (j % 29) * 22, v[:n])
        pdf.save()
    else:
        safe = [
            [
                ("'" + v if v.lstrip().startswith(("=", "+", "-", "@")) else v)
                for v in row
            ]
            for row in table
        ]
        if fmt == "csv":
            text = io.StringIO()
            csv.writer(text).writerows(safe)
            out.write(text.getvalue().encode("utf-8-sig"))
        else:
            from openpyxl import Workbook

            book = Workbook()
            ws = book.active
            ws.title = "Attendance"
            for row in safe:
                ws.append(row)
            ws.freeze_panes = "A2"
            ws.auto_filter.ref = ws.dimensions
            for k in "ABCDEFGHI":
                ws.column_dimensions[k].width = 28
            book.save(out)
    return Response(
        out.getvalue(),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f'attachment; filename="attendance-{i}.{fmt}"'},
    )


app.mount("/", StaticFiles(directory=ROOT / "dist", html=True), name="web")

if __name__ == "__main__":
    import webbrowser, uvicorn, socket

    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    url = f"http://127.0.0.1:{sock.getsockname()[1]}/#{KEY}"
    print("Private faculty link (do not share):", url, flush=True)
    if not os.getenv("ROLLCALL_NO_BROWSER"):
        threading.Timer(1.2, webbrowser.open, args=(url,)).start()
    uvicorn.Server(uvicorn.Config(app, access_log=False)).run(sockets=[sock])
