---
name: social-mention
description: >-
  Audit how a brand is mentioned across Chinese social platforms — WeChat
  Official Accounts, Xiaohongshu, Weibo, Douyin, Bilibili, and Zhihu. It
  discovers posts by keyword (platform CLIs + opencli), captures a full-page
  screenshot of each with its original permalink, runs local OCR so mentions
  baked inside images are not missed, and renders one self-contained HTML
  report with per-platform tabs. Use when asked for a "mention audit", "social
  listening snapshot", "share of voice evidence pack", or "competitor mention
  report" on Chinese platforms.
---

# social-mention

Three phases: **doctor** (check what is ready) → **discover** (keyword → posts)
→ **build** (posts → report).

## Phase 0 — check readiness

```bash
python3 doctor.py
```

Shows, per platform, whether it is READY / NEEDS LOGIN / NEEDS SETUP and the
exact next command. Logins are interactive (QR scan) and must be done by the
human — never claim a platform works until `doctor.py` shows it READY.

## Phase 1 — discover (keyword -> targets.json)

```bash
python3 discover.py --brand "BRAND" \
  --platforms bilibili,xiaohongshu,weibo,douyin,zhihu,wechat \
  --limit 10 --out targets.json
```

Tool used per platform:

| platform | tool | auth |
|----------|------|------|
| bilibili | `bili search` (bilibili-cli) | none — works anonymously |
| xiaohongshu | `xhs search` | log into xiaohongshu.com in Chrome, then `xhs login` |
| weibo | `weibo search` | log into weibo.com in Chrome, then `weibo login` |
| douyin | `opencli douyin search` | opencli bridge + `opencli douyin login` |
| zhihu | `opencli zhihu search` | opencli bridge + `opencli zhihu login` |
| wechat | `opencli weixin search` (Sogou) | opencli bridge (no login) |

discover.py skips any platform that is not ready and prints why. Put engagement
numbers in `stats` only when the tool returns them or you have a real source —
never invent them (see Data integrity).

## Phase 2 — build the report

```bash
# public pages (e.g. WeChat / bilibili): headless, no login
python3 audit.py --targets targets.json --out report.html

# login-walled platforms (Weibo, Xiaohongshu, Douyin, Zhihu): your logged-in Chrome
python3 audit.py --targets targets.json --out report.html --engine opencli

python3 audit.py --targets targets.json --out report.html --no-ocr   # skip OCR
```

One self-contained HTML file (screenshots embedded as base64 JPEG), works
offline, shareable as-is.

## How it works (two traps it handles)

1. **Lazy-loaded images.** WeChat/feeds put the real image in `data-src` and
   only load it on scroll. Capture forces `data-src` → `src` and scrolls to the
   bottom before shooting, otherwise the body is blank.
2. **OCR on tall images.** Vision downsamples very tall screenshots until text
   is unreadable, so `lib/ocr.swift` slices the image into ~2000px bands with
   overlap and OCRs each. That is why mentions printed inside marketing images
   (common on WeChat / Xiaohongshu) are still caught.

## Data integrity (read before client work)

- Screenshots, original links, titles and OCR text are reproducible evidence.
- Engagement numbers (reads/likes/comments/shares) cannot be read from a public
  screenshot. Use them only from a real source and label it. WeChat read/like
  counts in particular require the account backend or a data vendor.
- These tools rely on reverse-engineered or session-based access. Respect each
  platform's terms, throttle, and use accounts you can afford to lose.
