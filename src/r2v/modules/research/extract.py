"""PDF to text and figures.

Honest about what it cannot do: tables are not reconstructed. A table read as a
stream of numbers is worse than no table, because it looks like data. The
extraction records that limitation in its own output so a later stage knows to
read the page images instead of trusting the text.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ...core.media import run


def extract_pdf(pdf: str | Path, out_dir: str | Path) -> dict:
    pdf, out = Path(pdf), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    figures = out / "figures"
    figures.mkdir(exist_ok=True)
    if not shutil.which("pdftotext"):
        raise RuntimeError("pdftotext (poppler-utils) is required to extract a PDF")

    text = run(["pdftotext", "-layout", str(pdf), "-"]).stdout
    pages = text.split("\f")
    (out / "paper.txt").write_text(text, encoding="utf-8")
    pages_dir = out / "pages"
    pages_dir.mkdir(exist_ok=True)
    for index, page in enumerate(pages, start=1):
        (pages_dir / f"p{index:03d}.txt").write_text(page, encoding="utf-8")

    figure_count = 0
    if shutil.which("pdfimages"):
        subprocess.run(["pdfimages", "-png", "-p", str(pdf), str(figures / "img")],
                       capture_output=True, text=True)
        figure_count = len(list(figures.glob("*.png")))

    return {
        "pdf": str(pdf),
        "pages": len(pages),
        "characters": len(text),
        "figures": figure_count,
        "limitation": "tables are not reconstructed; read the page images",
        "text_path": str(out / "paper.txt"),
    }
