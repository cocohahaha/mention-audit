# social-mention

Turn a brand's social posts into a single, shareable **mention-audit report**:
every post becomes a card with a full-page screenshot, its original permalink,
the engagement stats you have, and OCR-extracted text so mentions printed
*inside images* are not missed. The whole report is one self-contained HTML file
(images embedded as base64) that works offline.

Covers the Chinese platforms where brand mentions actually live: **WeChat
Official Accounts, Xiaohongshu, Weibo, Douyin, Bilibili, Zhihu**. Combines the
platform CLIs with [opencli](https://github.com/jackwener/OpenCLI) for discovery
and logged-in-browser capture.

![pipeline](docs/pipeline.svg)

## Why OCR matters here

A typical WeChat or Xiaohongshu post is mostly designed images with the text
baked in. Scraping the HTML misses most of it. social-mention screenshots the
whole post, then OCRs the screenshot with the macOS Vision framework, so a brand
name that only appears inside an image is still detected.

## Workflow

```bash
python3 doctor.py                                   # 0. what is ready / needs login
python3 discover.py --brand "BRAND" --out t.json    # 1. keyword -> posts
python3 audit.py --targets t.json --out report.html # 2. posts -> report
```

### 0. doctor — readiness

`doctor.py` prints one row per platform (READY / NEEDS LOGIN / NEEDS SETUP) with
the exact fix command. Logins are interactive (QR scan) and must be done by you.

### 1. discover — keyword to targets.json

```bash
python3 discover.py --brand "BRAND" \
  --platforms bilibili,xiaohongshu,weibo,douyin,zhihu,wechat \
  --limit 10 --out targets.json
```

| platform | discovery tool | auth needed |
|----------|----------------|-------------|
| bilibili | `bili search` | none (anonymous) |
| xiaohongshu | `xhs search` | log into xiaohongshu.com, then `xhs login` |
| weibo | `weibo search` | log into weibo.com, then `weibo login` |
| douyin | `opencli douyin search` | opencli bridge + `opencli douyin login` |
| zhihu | `opencli zhihu search` | opencli bridge + `opencli zhihu login` |
| wechat | `opencli weixin search` (Sogou) | opencli bridge (no login) |

You can also hand-write `targets.json` — schema in
[`examples/targets.example.json`](examples/targets.example.json).

### 2. audit — build the report

```bash
python3 audit.py --targets targets.json --out report.html              # public pages
python3 audit.py --targets targets.json --out report.html --engine opencli   # login-walled
```

| Flag | Meaning |
|------|---------|
| `--engine playwright` | (default) headless Chromium. Best for public pages (WeChat articles, bilibili). |
| `--engine opencli` | drive your logged-in Chrome via opencli. Use for Weibo, Xiaohongshu, Douyin, Zhihu — and for WeChat: headless hits on Sogou redirect links often land on an anti-bot page, so `opencli` (real session) captures the full article far more reliably. |
| `--no-ocr` | skip OCR (faster, or non-macOS). |
| `--width` / `--quality` | embedded JPEG size/quality (default 480px / 78). |
| `--brand` | override the brand name from targets.json. |

## Install

```bash
git clone https://github.com/cocohahaha/social-mention.git
cd social-mention
pip install -r requirements.txt && playwright install chromium

# discovery tools
uv tool install bilibili-cli            # bili  (anonymous search, works now)
uv tool install xiaohongshu-cli         # xhs   (needs login)
uv tool install kabi-weibo-cli          # weibo (needs login)
npm install -g @jackwener/opencli       # douyin / zhihu / wechat (needs bridge)
```

OCR is automatic on macOS (built-in Vision framework via `swiftc`). On other
systems OCR is skipped and the rest of the pipeline still runs.

## Data integrity

Screenshots, links, titles and OCR text are reproducible evidence. **Engagement
numbers are not** — they cannot be read from a public screenshot. Provide them
only from a real source (platform UI or a data vendor) and label that source.
WeChat read/like counts in particular require the account backend or a vendor
like Newrank. Do not fabricate metrics.

These tools rely on reverse-engineered or session-based access. Respect each
platform's terms of service, throttle your requests, and use accounts you can
afford to lose.

## License

MIT
