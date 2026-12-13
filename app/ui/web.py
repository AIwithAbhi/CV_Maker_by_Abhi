"""FastAPI web UI for CV tailoring."""
from __future__ import annotations

import asyncio
import json
import os
import re
import tempfile
import uuid
from pathlib import Path
from typing import Any, Dict, List

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response, StreamingResponse
from pydantic import BaseModel

from ..fetch.company import extract_company_profile, fetch_company_text
from ..llm.cover_letter import generate_cover_letter
from ..llm.jd_parser import parse_jd
from ..llm.tailor import tailor_cv
from ..render.build_pdf import build_pdf
from ..render.cover_letter import render as render_cover_letter
from ..schema.profile import load_master_profile
from ..validate.keywords import keyword_score
from ..validate.roundtrip import roundtrip
from ..validate.truth import truth_check

app = FastAPI(title="CV Tailor")

BASE_DIR = Path(__file__).parent
HTML_PATH = BASE_DIR / "index.html"

sessions: Dict[str, Dict[str, Any]] = {}


class TailorRequest(BaseModel):
    jd: str
    company_url: str = ""


class RejectRequest(BaseModel):
    session_id: str
    change_index: int


def _render_pdf_bytes(tailored) -> bytes:
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    build_pdf(tailored, path)
    data = Path(path).read_bytes()
    try:
        os.remove(path)
    except OSError:
        pass
    return data


async def _run_pipeline(session: Dict[str, Any]):
    loop = asyncio.get_event_loop()
    q = session["queue"]

    def emit(event: str, data: Any):
        q.put_nowait({"event": event, "data": data})

    try:
        emit("progress", "Fetching company")
        company_url = session["company_url"]
        company_text = ""
        if company_url:
            company_text = await loop.run_in_executor(None, fetch_company_text, company_url)
        company = await loop.run_in_executor(None, extract_company_profile, company_text or "")
        session["company_obj"] = company

        emit("progress", "Reading JD")
        jd = await loop.run_in_executor(None, parse_jd, session["jd"])
        session["jd_obj"] = jd

        emit("progress", "Tailoring")
        profile = load_master_profile("data/master_profile.json")
        master_dict = profile.model_dump()
        session["before_score"] = keyword_score(master_dict, jd)["score_percent"]

        tailored = await loop.run_in_executor(None, tailor_cv, profile, jd, company)
        tr = truth_check(tailored.model_dump(), master_dict)
        if tr:
            emit("progress", "Checking")
            tailored = await loop.run_in_executor(None, tailor_cv, profile, jd, company, tr)
            tr = truth_check(tailored.model_dump(), master_dict)

        session["tailored"] = tailored
        session["truth_violations"] = tr
        session["after_score"] = keyword_score(tailored.model_dump(), jd)["score_percent"]
        session["gaps"] = tailored.gaps
        session["changes"] = [c.model_dump() for c in tailored.changes]

        emit("progress", "Rendering")
        pdf_bytes = await loop.run_in_executor(None, _render_pdf_bytes, tailored)
        session["pdf_bytes"] = pdf_bytes

        first, last = (profile.name.split() + ["", ""])[:2]
        title = (jd.job_title or "CV").replace(" ", "_")
        session["filename"] = f"{first}-{last}-{title}.pdf"

        rr = roundtrip  # not needed now
        session["roundtrip"] = None
        emit("done", {"session_id": session["id"]})
    except Exception as exc:  # noqa: BLE001
        emit("error", str(exc))


@app.get("/", response_class=HTMLResponse)
def index():
    return HTMLResponse(HTML_PATH.read_text(encoding="utf-8"))


@app.post("/api/tailor")
async def api_tailor(req: TailorRequest):
    sid = uuid.uuid4().hex
    session = {
        "id": sid,
        "jd": req.jd,
        "company_url": req.company_url,
        "queue": asyncio.Queue(),
    }
    sessions[sid] = session
    asyncio.create_task(_run_pipeline(session))
    return {"session_id": sid}


@app.get("/api/stream/{sid}")
async def stream(sid: str):
    if sid not in sessions:
        raise HTTPException(404, "unknown session")
    q = sessions[sid]["queue"]

    async def gen():
        while True:
            msg = await q.get()
            yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'])}\n\n"
            if msg["event"] in ("done", "error"):
                break

    return StreamingResponse(gen(), media_type="text/event-stream")


@app.get("/api/results/{sid}")
def results(sid: str):
    s = sessions.get(sid)
    if not s or "tailored" not in s:
        raise HTTPException(404, "not ready")
    tailored = s["tailored"]
    # round-trip now
    rr = roundtrip  # placeholder
    # compute roundtrip
    try:
        import tempfile, os
        fd, p = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        Path(p).write_bytes(s["pdf_bytes"])
        r = roundtrip(p, tailored)
        try:
            os.remove(p)
        except OSError:
            pass
        s["roundtrip"] = r
    except Exception as exc:  # noqa: BLE001
        s["roundtrip"] = {"passed": False, "problems": [str(exc)], "pages": 0}

    return {
        "before_score": s["before_score"],
        "after_score": s["after_score"],
        "gaps": s["gaps"],
        "changes": s["changes"],
        "truth_violations": s["truth_violations"],
        "roundtrip": s["roundtrip"],
        "filename": s["filename"],
    }


@app.get("/api/pdf/{sid}")
def pdf(sid: str, download: int = 0):
    s = sessions.get(sid)
    if not s or "pdf_bytes" not in s:
        raise HTTPException(404, "not ready")
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{s["filename"]}"'
    else:
        headers["Content-Disposition"] = f'inline; filename="{s["filename"]}"'
    return Response(content=s["pdf_bytes"], media_type="application/pdf", headers=headers)


@app.post("/api/reject")
def reject(req: RejectRequest):
    s = sessions.get(req.session_id)
    if not s or "tailored" not in s:
        raise HTTPException(404, "not ready")
    tailored = s["tailored"]
    changes = tailored.changes
    if req.change_index < 0 or req.change_index >= len(changes):
        raise HTTPException(400, "bad change index")
    change = changes[req.change_index]

    # revert bullet
    field = change.field or ""
    m = re.search(r"(experience|education)\[(\d+)\]\.bullets\[(\d+)\]\.text", field)
    if m:
        sec, i, j = m.group(1), int(m.group(2)), int(m.group(3))
        items = getattr(tailored, sec)
        if i < len(items) and j < len(items[i].bullets):
            items[i].bullets[j].text = change.before or items[i].bullets[j].text
    # remove change
    tailored.changes.pop(req.change_index)

    s["tailored"] = tailored
    s["changes"] = [c.model_dump() for c in tailored.changes]
    s["pdf_bytes"] = _render_pdf_bytes(tailored)
    return {"ok": True, "changes": s["changes"]}


@app.post("/api/cover-letter/{sid}")
def api_cover_letter(sid: str):
    s = sessions.get(sid)
    if not s or "tailored" not in s:
        raise HTTPException(404, "not ready")
    tailored = s["tailored"]
    jd = s.get("jd_obj")
    company = s.get("company_obj")
    if jd is None or company is None:
        raise HTTPException(400, "missing jd/company")
    cl = generate_cover_letter(tailored, jd, company)
    # render
    fd, path = tempfile.mkstemp(suffix=".pdf")
    os.close(fd)
    render_cover_letter(cl.model_dump(), path)
    data = Path(path).read_bytes()
    try:
        os.remove(path)
    except OSError:
        pass
    s["cover_letter_bytes"] = data
    s["cover_letter_filename"] = f"Cover_Letter_{s['filename']}"
    return {"ok": True}


@app.get("/api/cover-letter/pdf/{sid}")
def cover_letter_pdf(sid: str, download: int = 0):
    s = sessions.get(sid)
    if not s or "cover_letter_bytes" not in s:
        raise HTTPException(404, "not ready")
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{s["cover_letter_filename"]}"'
    else:
        headers["Content-Disposition"] = f'inline; filename="{s["cover_letter_filename"]}"'
    return Response(content=s["cover_letter_bytes"], media_type="application/pdf", headers=headers)