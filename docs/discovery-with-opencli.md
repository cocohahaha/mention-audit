# Discovery: brand keyword → targets.json

`audit.py` consumes a `targets.json` list of posts. This doc shows how to build
that list. Two routes — combine them as needed.

## Route A — platform CLIs (fast, structured)

```bash
xhs    search "BRAND" --json     # Xiaohongshu  (uv tool install xiaohongshu-cli)
weibo  search "BRAND" --json     # Weibo        (uv tool install kabi-weibo-cli)
bili   search "BRAND" --json     # Bilibili     (uv tool install bilibili-cli)
```

Each returns structured results. Map the fields you need into one item:

```jsonc
{
  "platform": "xiaohongshu",
  "url":   "<permalink from result>",
  "title": "<title/desc from result>",
  "date":  "<publish date if present>",
  "stats": { "Likes": 0, "Collects": 0, "Comments": 0 }   // only if real
}
```

A small jq sketch (adapt field names to the actual CLI output):

```bash
xhs search "BRAND" --json \
  | jq '{brand:"BRAND", items:[.data[] | {platform:"xiaohongshu", url:.url, title:.title, date:.time}]}' \
  > targets.json
```

## Route B — opencli (uses your logged-in Chrome)

Best when a platform needs login to show full content, or when there is no
dedicated CLI (Douyin, Tmall, brand sites).

Built-in adapters:

```bash
opencli list                       # see available site commands
opencli xiaohongshu search "BRAND"
opencli bilibili search "BRAND"
```

Drive any search page manually:

```bash
opencli browser audit open "https://s.weibo.com/weibo?q=BRAND"
opencli browser audit scroll down --amount 2000
opencli browser audit extract           # pull structured items from the page
opencli browser audit state             # list interactive elements / links
```

`opencli browser analyze <url>` tells you the anti-bot posture and the best
extraction pattern for a site you have not adapted yet.

## Engagement numbers

Search results and screenshots do **not** carry reliable read/like counts for
every platform (WeChat read counts especially). Fill `stats` only from a real
source — the platform UI while logged in, or a data vendor — and note that
source. Leaving `stats` out is better than guessing.

## Then build

```bash
python3 audit.py --targets targets.json --out report.html              # public pages
python3 audit.py --targets targets.json --out report.html --engine opencli   # login-walled
```
