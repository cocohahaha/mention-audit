#!/usr/bin/env python3
"""social-mention — turn a list of social posts into a self-contained audit report.

Pipeline per item:  capture full-page screenshot -> OCR the screenshot ->
detect the brand mention (title + image text) -> embed as base64 JPEG ->
render one offline HTML report with per-platform tabs.

Input is a targets.json describing what to audit (see examples/targets.example.json).
Discovery (turning a brand keyword into that list of URLs) is done with opencli
or the platform CLIs — see docs/discovery-with-opencli.md.

Usage:
  python3 audit.py --targets targets.json --out report.html
  python3 audit.py --targets targets.json --out report.html --engine opencli
  python3 audit.py --targets targets.json --out report.html --no-ocr
"""
import argparse
import base64
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import capture as cap   # noqa: E402
from lib import ocr as ocrlib    # noqa: E402
from lib import report as rep     # noqa: E402


def to_jpeg_data_uri(png_path, width=480, quality=78):
    """Compress a (possibly very tall) PNG to a width-limited JPEG data URI."""
    jpg = png_path + ".jpg"
    # macOS sips — always present, no dependency
    if sys.platform == "darwin" and shutil.which("sips"):
        subprocess.run(
            ["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality),
             "--resampleWidth", str(width), png_path, "--out", jpg],
            capture_output=True,
        )
        if os.path.exists(jpg):
            return _data_uri(jpg, "image/jpeg")
    # Pillow fallback (cross-platform)
    try:
        from PIL import Image
        im = Image.open(png_path).convert("RGB")
        if im.width > width:
            im = im.resize((width, int(im.height * width / im.width)))
        im.save(jpg, "JPEG", quality=quality)
        return _data_uri(jpg, "image/jpeg")
    except Exception:
        pass
    # last resort: embed the PNG as-is
    return _data_uri(png_path, "image/png")


def _data_uri(path, mime):
    with open(path, "rb") as f:
        return f"data:{mime};base64," + base64.b64encode(f.read()).decode()


def detect_mention(brand, title, ocr_text):
    """Return (hit: bool, snippet_html: str). Highlights the brand in context."""
    if not brand:
        return False, html.escape((ocr_text or title or "")[:140])
    needle = brand.lower()
    haystacks = [("正文图片", ocr_text or ""), ("标题", title or "")]
    for _, text in haystacks:
        if needle in text.lower():
            # find the line / window around the first occurrence
            for line in text.splitlines():
                if needle in line.lower():
                    return True, _highlight(line.strip()[:160], brand)
            idx = text.lower().find(needle)
            window = text[max(0, idx - 40): idx + 80]
            return True, _highlight(window.strip(), brand)
    base = (ocr_text or title or "").strip()[:140]
    return False, html.escape(base) + ("…" if base else "（截图中未识别到品牌字样）")


def _highlight(text, brand):
    esc = html.escape(text)
    return re.sub(re.escape(html.escape(brand)),
                  lambda m: f"<mark>{m.group(0)}</mark>", esc, flags=re.IGNORECASE)


def main():
    ap = argparse.ArgumentParser(description="Build a social-mention HTML report.")
    ap.add_argument("--targets", required=True, help="targets.json input")
    ap.add_argument("--out", default="report.html", help="output HTML path")
    ap.add_argument("--engine", choices=["playwright", "opencli"], default="playwright",
                    help="screenshot engine (opencli uses your logged-in Chrome)")
    ap.add_argument("--session", default="audit", help="opencli browser session name")
    ap.add_argument("--no-ocr", action="store_true", help="skip OCR")
    ap.add_argument("--width", type=int, default=480, help="embedded image width (px)")
    ap.add_argument("--quality", type=int, default=78, help="JPEG quality 1-100")
    ap.add_argument("--brand", help="override brand name (else from targets.json)")
    args = ap.parse_args()

    with open(args.targets, encoding="utf-8") as f:
        data = json.load(f)
    brand = args.brand or data.get("brand", "")
    items = data.get("items", [])
    if not items:
        sys.exit("targets.json has no items.")

    if not args.no_ocr and not ocrlib.available():
        print("[warn] OCR unavailable (needs macOS + swiftc); continuing without it.",
              file=sys.stderr)

    workdir = tempfile.mkdtemp(prefix="social_mention_")
    print(f"Brand: {brand!r} · {len(items)} items · engine={args.engine} · OCR="
          f"{'off' if args.no_ocr else ('on' if ocrlib.available() else 'unavailable')}")

    for i, it in enumerate(items, 1):
        url = it.get("url", "")
        plat = it.get("platform", "web")
        print(f"  [{i}/{len(items)}] {plat:12} {url[:70]}")
        png = os.path.join(workdir, f"shot_{i}.png")
        shot = cap.capture(url, png, engine=args.engine,
                           session=args.session, width=414)
        ocr_text = ""
        if shot and not args.no_ocr:
            ocr_text = ocrlib.ocr_image(shot)
        if shot:
            it["data_uri"] = to_jpeg_data_uri(shot, width=args.width, quality=args.quality)
        else:
            it["data_uri"] = None
            print(f"      ! screenshot failed", file=sys.stderr)
        it["ocr_text"] = ocr_text
        hit, snippet = detect_mention(brand, it.get("title", ""), ocr_text)
        it["mention_hit"] = hit
        it["snippet_html"] = snippet

    label = f"引擎 {args.engine}。互动数据来源以 targets.json 标注为准。"
    out_html = rep.build_report(brand, items, generated_label=label)
    with open(args.out, "w", encoding="utf-8") as f:
        f.write(out_html)
    hits = sum(1 for it in items if it.get("mention_hit"))
    size_mb = os.path.getsize(args.out) / 1e6
    print(f"\nDone -> {args.out}  ({size_mb:.1f} MB, {hits}/{len(items)} mentions hit)")
    shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
