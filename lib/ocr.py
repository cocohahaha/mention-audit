"""macOS Vision OCR wrapper.

Compiles the bundled ocr.swift on first use and caches the binary in the
system temp dir. Returns "" (no error) when OCR is unavailable, so callers
can degrade gracefully on non-macOS or when swiftc is missing.
"""
import os
import shutil
import subprocess
import sys
import tempfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_SWIFT = os.path.join(_HERE, "ocr.swift")
_BIN = os.path.join(tempfile.gettempdir(), "social_mention_ocr")


def available() -> bool:
    return sys.platform == "darwin" and shutil.which("swiftc") is not None


def _ensure_binary():
    if not available():
        return None
    needs_build = (
        not os.path.exists(_BIN)
        or os.path.getmtime(_SWIFT) > os.path.getmtime(_BIN)
    )
    if needs_build:
        r = subprocess.run(
            ["swiftc", "-O", _SWIFT, "-o", _BIN],
            capture_output=True, text=True,
        )
        if r.returncode != 0:
            sys.stderr.write(f"[ocr] swiftc failed: {r.stderr}\n")
            return None
    return _BIN


def ocr_image(image_path: str, timeout: int = 180) -> str:
    """Return recognised text (reading order), or "" if OCR is unavailable."""
    binary = _ensure_binary()
    if not binary:
        return ""
    try:
        r = subprocess.run(
            [binary, image_path], capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        sys.stderr.write(f"[ocr] timeout on {image_path}\n")
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""
