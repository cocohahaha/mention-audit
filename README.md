# mention-audit

Turn a brand's social posts into a single, shareable **mention-audit report**:
every post becomes a card with a full-page screenshot, its original permalink,
the engagement stats you provide, and OCR-extracted text so mentions printed
*inside images* are not missed. The whole report is one self-contained HTML file
(images embedded as base64) that works offline.

Built for Chinese platforms where mentions often live inside designed images
(WeChat Official Accounts, Weibo, Xiaohongshu, Bilibili). Combines with
[opencli](https://github.com/jackwener/OpenCLI) for discovery and capture.

![pipeline](docs/pipeline.svg)

## Why OCR matters here

A typical WeChat marketing article is almost entirely designed images with the
text baked in. Scraping the HTML misses most of it. mention-audit screenshots
the whole article, then OCRs the screenshot with the macOS Vision framework, so
a brand name that only appears inside an image is still detected.

## Install

```bash
git clone https://github.com/<you>/mention-audit.git
cd mention-audit
pip install -r requirements.txt
playwright install chromium
```

OCR is automatic on macOS (uses the built-in Vision framework via `swiftc`, which
ships with the Xcode Command Line Tools). On other systems OCR is skipped and the
rest of the pipeline still runs.

Optional discovery tools:

```bash
npm install -g @jackwener/opencli         # opencli (logged-in browser)
uv tool install xiaohongshu-cli           # xhs
uv tool install kabi-weibo-cli            # weibo
uv tool install bilibili-cli              # bili  (command is `bili`)
```

## Use

**1. Build a `targets.json`** describing the posts (schema below, and a working
example in [`examples/targets.example.json`](examples/targets.example.json)).
See [docs/discovery-with-opencli.md](docs/discovery-with-opencli.md) for turning
a brand keyword into this list with opencli or the platform CLIs.

```json
{
  "brand": "Acme Hotels",
  "items": [
    {"platform": "wechat", "url": "https://mp.weixin.qq.com/s/…",
     "title": "Acme Hotels 春季活动", "date": "2026-03-20",
     "stats": {"Reads": 501, "Likes": 26, "Comments": 68}}
  ]
}
```

**2. Build the report.**

```bash
python3 audit.py --targets targets.json --out report.html
```

| Flag | Meaning |
|------|---------|
| `--engine playwright` | (default) headless Chromium. Best for public pages like WeChat articles. |
| `--engine opencli` | drive your logged-in Chrome via opencli. Use for login-walled platforms (Weibo, Xiaohongshu). |
| `--no-ocr` | skip OCR (faster, or non-macOS). |
| `--width` / `--quality` | embedded JPEG size/quality (default 480px / 78). |
| `--brand` | override the brand name from targets.json. |

## Platforms

`wechat`, `weibo`, `xiaohongshu` (or `red`), `bilibili`, `douyin`, `twitter`,
`web`. Unknown values still render under a generic tab.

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
