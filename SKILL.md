---
name: mention-audit
description: >-
  Audit how a brand is mentioned across Chinese social platforms (WeChat
  Official Accounts, Weibo, Xiaohongshu, Bilibili). It discovers posts with
  opencli or the platform CLIs, captures a full-page screenshot of each with its
  original permalink, runs local OCR so mentions baked inside images are not
  missed, and renders one self-contained HTML report with per-platform tabs.
  Use when asked for a "mention audit", "social listening snapshot", "share of
  voice evidence pack", or "competitor mention report" on Chinese platforms.
---

# mention-audit

Two phases: **discover** the posts, then **build** the report.

## Prerequisites

- `python3` with Playwright: `pip install playwright && playwright install chromium`
- macOS for OCR (uses the built-in Vision framework via `swiftc`). On other OSes
  the pipeline still runs, OCR is just skipped.
- Optional discovery tools:
  - `opencli` (cross-platform, drives your logged-in Chrome) — `npm i -g @jackwener/opencli`
  - `xhs` (Xiaohongshu) — `uv tool install xiaohongshu-cli`
  - `weibo` — `uv tool install kabi-weibo-cli`
  - `bili` (Bilibili; note the command is `bili`) — `uv tool install bilibili-cli`

## Phase 1 — discover (build targets.json)

Search the brand on each platform and collect URLs + metadata into a
`targets.json` (schema in `examples/targets.example.json`). Pick whichever
source is available; combine several.

Platform CLIs (structured output, fast):

```bash
xhs search "BRAND" --json
weibo search "BRAND" --json
bili search "BRAND" --json
```

opencli (uses YOUR logged-in browser, good for login-walled platforms):

```bash
opencli xiaohongshu search "BRAND"
opencli bilibili search "BRAND"
# or drive any site manually:
opencli browser audit open "https://s.weibo.com/weibo?q=BRAND"
opencli browser audit extract
```

Map each result into one item: `{platform, url, title, date, stats}`.
Put engagement numbers in `stats` ONLY if you have a real source for them
(platform UI, vendor data). Do not invent them — see "Data integrity" below.

## Phase 2 — build the report

```bash
# public pages (e.g. WeChat articles): headless, no login
python3 audit.py --targets targets.json --out report.html

# login-walled platforms (Weibo, Xiaohongshu): use your logged-in Chrome
python3 audit.py --targets targets.json --out report.html --engine opencli

# skip OCR (faster, or non-macOS)
python3 audit.py --targets targets.json --out report.html --no-ocr
```

The report is one self-contained HTML file (screenshots embedded as base64
JPEG), works offline, shareable as-is.

## How it works (and the two traps it handles)

1. **Lazy-loaded images.** WeChat/feeds put the real image in `data-src` and
   only load it on scroll. The capture step forces `data-src` → `src` and
   scrolls to the bottom before shooting, otherwise the body is blank.
2. **OCR on tall images.** Vision downsamples very tall screenshots until text
   is unreadable, so `lib/ocr.swift` slices the image into ~2000px bands with
   overlap and OCRs each band. This is why mentions printed inside marketing
   images (common on WeChat) are still caught.

## Data integrity (read before client work)

- Screenshots, original links, titles, and OCR text are reproducible evidence.
- Engagement numbers (reads, likes, comments, shares) are NOT obtainable from a
  public screenshot. Supply them only from a real source and label it. WeChat
  read/like counts in particular require the account backend or a data vendor.
- These tools rely on reverse-engineered or session-based access. Respect each
  platform's terms, throttle, and use accounts you can afford to lose.
