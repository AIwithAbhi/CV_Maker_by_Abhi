"""Fill the (fixed) ReportLab template with a TailoredCV. Layout untouched."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from .cv import render as render_cv


def build_pdf(tailored_cv: Any, out_path: str) -> str:
    data = tailored_cv.model_dump() if hasattr(tailored_cv, "model_dump") else dict(tailored_cv)
    # render uses 'profile' for summary and 'competencies' for skills; keep as-is.
    render_cv(data, out_path)
    return out_path


if __name__ == "__main__":
    import json
    import sys

    if len(sys.argv) < 3:
        print("Usage: python -m app.render.build_pdf <tailored.json> <out.pdf>")
        sys.exit(1)
    data = json.loads(Path(sys.argv[1]).read_text())
    build_pdf(data, sys.argv[2])
    print("PDF:", sys.argv[2])