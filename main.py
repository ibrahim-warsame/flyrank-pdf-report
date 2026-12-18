"""Bookstore report API: query -> render -> store -> serve."""
import threading
import uuid
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from db import ROOT, connect
from render import REPORTS_DIR, make_report

app = FastAPI(title="Bookstore report API")

# Two clicks that arrive at the same moment run in two worker threads. Without this lock both could see
# "no report today yet" and both would render a file. With it, the second one waits and then finds the first.
generate_lock = threading.Lock()


class ReportRequest(BaseModel):
    force: bool = False  # true = make a fresh report even if one exists today


def to_json(row) -> dict:
    """The record and its link. JSON never carries the file's bytes, only its address."""
    return {"id": row["id"], "created_at": row["created_at"], "file": f"/reports/{row['id']}/file"}


@app.get("/health")
def health():
    return {"status": "ok"}


# A plain `def`: FastAPI runs it in a worker thread, where Playwright's sync API is allowed.
@app.post("/reports", status_code=201)
def create_report(body: ReportRequest | None = None):
    force = bool(body and body.force)
    with generate_lock:
        today = datetime.now().astimezone().date().isoformat()  # "today" where the server runs, same as the PDF title
        if not force:
            with connect() as conn:
                existing = conn.execute(
                    "SELECT * FROM reports WHERE substr(created_at, 1, 10) = ? ORDER BY created_at DESC LIMIT 1",
                    (today,),
                ).fetchone()
            if existing is not None:
                return JSONResponse(status_code=200, content=to_json(existing))  # same request twice -> one file

        report_id = uuid.uuid4().hex[:10]
        path = make_report(REPORTS_DIR / f"{report_id}.pdf")  # takes a few seconds, on purpose, inside the request
        created_at = datetime.now().astimezone().isoformat(timespec="seconds")  # local time with its offset
        with connect() as conn:
            conn.execute("INSERT INTO reports (id, path, created_at) VALUES (?, ?, ?)",
                         (report_id, str(path.relative_to(ROOT)), created_at))
            row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    return to_json(row)


def find(report_id: str):
    with connect() as conn:
        row = conn.execute("SELECT * FROM reports WHERE id = ?", (report_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return row


@app.get("/reports/{report_id}")
def get_report(report_id: str):
    return to_json(find(report_id))


@app.get("/reports/{report_id}/file")
def get_report_file(report_id: str):
    row = find(report_id)
    path = ROOT / row["path"]
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Report file is missing on disk")
    return FileResponse(path, media_type="application/pdf", filename=f"bookstore-report-{row['created_at'][:10]}.pdf")
