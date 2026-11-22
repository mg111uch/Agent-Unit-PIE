"""PDF text extraction for DES/Delhi reports (H11, stdlib + system tool).

The project does not install a Python PDF library. `pdftotext` (poppler) is
already present on the development machines; when it is absent the source is
`unparsable`, not silently skipped. Layout mode preserves table columns, which
is what the Delhi series parsers rely on.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class PdfError(RuntimeError):
    """No PDF text extractor is available, or the file could not be read."""


def text(path: str | Path) -> str:
    """Return layout-preserved text for `path` or raise `PdfError`."""
    binary = shutil.which("pdftotext")
    if binary is None:
        raise PdfError("pdftotext (poppler) is not installed")
    proc = subprocess.run([binary, "-layout", str(path), "-"],
                          capture_output=True, text=True, timeout=180)
    if proc.returncode != 0:
        raise PdfError(proc.stderr.strip() or f"pdftotext exit {proc.returncode}")
    if not proc.stdout.strip():
        raise PdfError("no extractable text (scanned PDF?)")
    return proc.stdout


__all__ = ["PdfError", "text"]
