"""FastAPI preview service for generated CV / cover-letter PDFs."""
from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from ..render import render_cv, render_cover_letter
from ..schema.models import CVData, CoverLetterData

app = FastAPI(title="CV Tailor Preview")


class RenderRequest(BaseModel):
    data: dict
    kind: str = "cv"  # "cv" or "cover_letter"


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/render")
def render(req: RenderRequest):
    tmp = Path(tempfile.mkdtemp())
    out = tmp / "preview.pdf"
    try:
        if req.kind == "cv":
            validated = CVData.model_validate(req.data)
            render_cv(validated.model_dump(), str(out))
        elif req.kind == "cover_letter":
            validated = CoverLetterData.model_validate(req.data)
            render_cover_letter(validated.model_dump(), str(out))
        else:
            raise HTTPException(400, "kind must be 'cv' or 'cover_letter'")
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, str(exc))
    return FileResponse(str(out), media_type="application/pdf", filename="preview.pdf")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.ui.preview:app", host="127.0.0.1", port=8000, reload=True)