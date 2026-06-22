# Discovery: brand keyword → targets.json

`discover.py` automates this — it runs the right tool per platform and writes a
normalised `targets.json`. This doc explains what it does under the hood and how
to extend or debug it.

```bash
python3 discover.py --brand "BRAND" \
  --platforms bilibili,xiaohongshu,weibo,douyin,zhihu,wechat \
  --limit 10 --out targets.json
```

## What each adapter runs

| platform | command | auth | notes |
|----------|---------|------|-------|
| bilibili | `bili search KW --type video -n N --json` | none | url built from `bvid` |
| xiaohongshu | `xhs search KW --json` | login | `xhs login` after logging into the site |
| weibo | `weibo search KW --json` | login | `weibo login` |
| douyin | `opencli douyin search KW` | bridge + login | `opencli douyin login` |
| zhihu | `opencli zhihu search KW` | bridge + login | `opencli zhihu login` |
| wechat | `opencli weixin search KW` | bridge | Sogou WeChat search, no login |

Each result is normalised to `{platform, url, title, date, stats}`. discover.py
is tolerant of different JSON shapes (it digs through `data` / `items` / `list`
envelopes and tries common field names), so when a CLI updates its output it
usually keeps working. If a platform returns nothing, the per-platform note in
discover.py's summary tells you whether it errored or needs login.

## Manual / advanced discovery with opencli

For a platform with no adapter, or to refine results, drive the page yourself:

```bash
opencli browser audit open "https://s.weibo.com/weibo?q=BRAND"
opencli browser audit scroll down --amount 2000
opencli browser audit extract            # pull structured items
opencli browser analyze "https://www.douyin.com/search/BRAND"   # anti-bot posture + best pattern
```

Then map the output into items and append them to `targets.json`.

## Engagement numbers

Search results do not carry reliable read/like counts for every platform
(WeChat read counts especially). discover.py only fills `stats` from fields the
tool actually returns. Anything else must come from a real source (the platform
UI while logged in, or a data vendor) and be labelled. Leaving `stats` out is
better than guessing.
