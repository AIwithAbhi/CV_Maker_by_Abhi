"""ReportLab template filling. Layout is FIXED; only content changes.

Re-exports the original (unmodified) builders from cv.py / cover_letter.py.
"""
try:
    from .build_pdf import build_pdf
    from .cv import render as render_cv, check as check_cv, SECTION_ORDER, HEADINGS
    from .cover_letter import render as render_cover_letter, check as check_cover_letter
except ImportError:  # running as scripts from this folder
    from build_pdf import build_pdf
    from cv import render as render_cv, check as check_cv, SECTION_ORDER, HEADINGS
    from cover_letter import render as render_cover_letter, check as check_cover_letter

__all__ = ["build_pdf", "render_cv", "check_cv", "render_cover_letter", "check_cover_letter",
           "SECTION_ORDER", "HEADINGS"]