#!/usr/bin/env python3
"""discover — turn a brand keyword into a targets.json across platforms.

Each platform adapter shells out to the best available tool, normalises the
result into {platform, url, title, date, stats}, and we merge everything into
one targets.json that audit.py consumes.

Tool per platform:
  bilibili     -> `bili search`            (bilibili-cli, works anonymously)
  xiaohongshu  -> `xhs search`             (xiaohongshu-cli, needs login)
  weibo        -> `weibo search`           (kabi-weibo-cli, needs login)
  douyin       -> `opencli douyin search`  (logged-in browser, needs bridge+login)
  zhihu        -> `opencli zhihu search`   (logged-in browser, needs bridge+login)
  wechat       -> `opencli weixin search`  (Sogou WeChat search, needs bridge)

Usage:
  python3 discover.py --brand "BRAND" --platforms bilibili,xiaohongshu --limit 10 --out targets.json
"""
import argparse
import json
import re
import subprocess
import sys

ALL_PLATFORMS = ["wechat", "xiaohongshu", "weibo", "douyin", "bilibili", "zhihu"]

_URL_KEYS = ["url", "link", "note_url", "share_url", "web_url", "permalink", "shareUrl"]
_TITLE_KEYS = ["title", "desc", "content", "name", "text", "display_title"]
_DATE_KEYS = ["date", "time", "created", "created_at", "publish_time",
              "pub_date", "ctime", "pubdate", "publishTime"]


def _run(cmd, timeout=90):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except FileNotFoundError:
        return None, f"command not found: {cmd[0]}"
    except subprocess.TimeoutExpired:
        return None, "timeout"
    if r.returncode != 0:
        return None, (r.stderr or r.stdout or "non-zero exit").strip()[:300]
    return r.stdout, None


def _parse_opencli_yaml(text):
    """Minimal parser for opencli's YAML list output (records of `key: value`,
    with folded scalars like `url: >-` spanning indented continuation lines).
    Good enough for opencli search results; avoids a pyyaml dependency."""
    records, cur = [], None
    fold_key = fold_buf = None
    fold_indent = 0

    def end_fold():
        nonlocal fold_key, fold_buf
        if fold_key is not None and cur is not None:
            cur[fold_key] = "".join(fold_buf).strip().strip("\"'")
        fold_key, fold_buf = None, None

    for raw in text.split("\n"):
        if not raw.strip():
            continue
        indent = len(raw) - len(raw.lstrip())
        if fold_key is not None:
            if indent > fold_indent:
                fold_buf.append(raw.strip())
                continue
            end_fold()
        stripped = raw.strip()
        if stripped.startswith("- "):
            if cur is not None:
                records.append(cur)
            cur = {}
            stripped = stripped[2:].strip()
        if cur is None:
            cur = {}
        m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", stripped)
        if m:
            k, v = m.group(1), m.group(2)
            if v in (">-", ">", "|", "|-", ""):
                fold_key, fold_buf, fold_indent = k, [], indent
            else:
                cur[k] = v.strip().strip("\"'")
    end_fold()
    if cur:
        records.append(cur)
    return records


def _parse_rows(stdout):
    """Pull a list of dict rows out of a CLI's output (JSON or opencli YAML)."""
    try:
        obj = json.loads(stdout)
    except Exception:
        rows = _parse_opencli_yaml(stdout)
        return rows if rows else []
    if isinstance(obj, dict):
        if obj.get("ok") is False:
            return []
        data = obj.get("data", obj.get("results", obj.get("items", obj)))
    else:
        data = obj
    if isinstance(data, dict):
        # one more level: {data: {items: [...]}} / {list: [...]}
        for k in ("items", "list", "notes", "videos", "results", "data"):
            if isinstance(data.get(k), list):
                data = data[k]
                break
    return data if isinstance(data, list) else []


def _pick(row, keys):
    for k in keys:
        v = row.get(k)
        if v:
            return v
    return None


def _normalize(row, platform, url_builder=None, stat_map=None):
    url = _pick(row, _URL_KEYS)
    if not url and url_builder:
        url = url_builder(row)
    item = {
        "platform": platform,
        "url": url or "",
        "title": _pick(row, _TITLE_KEYS) or "",
        "date": _pick(row, _DATE_KEYS) or "",
    }
    if stat_map:
        stats = {}
        for src, label in stat_map.items():
            if row.get(src) not in (None, ""):
                stats[label] = row[src]
        if stats:
            item["stats"] = stats
    return item


# ---- per-platform adapters -------------------------------------------------

def discover_bilibili(brand, limit):
    out, err = _run(["bili", "search", brand, "--type", "video", "-n", str(limit), "--json"])
    if err:
        return [], err
    rows = _parse_rows(out)
    items = [_normalize(
        r, "bilibili",
        url_builder=lambda r: f"https://www.bilibili.com/video/{r.get('bvid') or r.get('id','')}",
        stat_map={"play": "Plays", "danmaku": "Danmaku", "favorites": "Favorites"},
    ) for r in rows]
    return [i for i in items if i["url"]], None


def discover_xiaohongshu(brand, limit):
    out, err = _run(["xhs", "search", brand, "--json"])
    if err:
        return [], err
    rows = _parse_rows(out)[:limit]
    items = [_normalize(r, "xiaohongshu",
                        stat_map={"liked_count": "Likes", "collected_count": "Collects",
                                  "comment_count": "Comments"}) for r in rows]
    return [i for i in items if i["url"]], None


def discover_weibo(brand, limit):
    out, err = _run(["weibo", "search", brand, "--json"])
    if err:
        return [], err
    rows = _parse_rows(out)[:limit]
    items = [_normalize(r, "weibo",
                        stat_map={"reposts_count": "Reposts", "comments_count": "Comments",
                                  "attitudes_count": "Likes"}) for r in rows]
    return [i for i in items if i["url"]], None


def _discover_opencli(brand, limit, platform, oc_name):
    out, err = _run(["opencli", oc_name, "search", brand])
    if err:
        return [], err
    rows = _parse_rows(out)[:limit]
    items = [_normalize(r, platform) for r in rows]
    return [i for i in items if i["url"]], None


def discover_douyin(brand, limit):
    return _discover_opencli(brand, limit, "douyin", "douyin")


def discover_zhihu(brand, limit):
    return _discover_opencli(brand, limit, "zhihu", "zhihu")


def discover_wechat(brand, limit):
    return _discover_opencli(brand, limit, "wechat", "weixin")


ADAPTERS = {
    "bilibili": discover_bilibili,
    "xiaohongshu": discover_xiaohongshu,
    "weibo": discover_weibo,
    "douyin": discover_douyin,
    "zhihu": discover_zhihu,
    "wechat": discover_wechat,
}


def main():
    ap = argparse.ArgumentParser(description="Discover brand mentions into targets.json")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--platforms", default=",".join(ALL_PLATFORMS),
                    help="comma list; default all: " + ",".join(ALL_PLATFORMS))
    ap.add_argument("--limit", type=int, default=10, help="max results per platform")
    ap.add_argument("--out", default="targets.json")
    args = ap.parse_args()

    plats = [p.strip() for p in args.platforms.split(",") if p.strip()]
    items, report = [], []
    for p in plats:
        adapter = ADAPTERS.get(p)
        if not adapter:
            report.append((p, 0, "unknown platform"))
            continue
        found, err = adapter(args.brand, args.limit)
        items.extend(found)
        report.append((p, len(found), err or "ok"))

    with open(args.out, "w", encoding="utf-8") as f:
        json.dump({"brand": args.brand, "items": items}, f, ensure_ascii=False, indent=2)

    print(f"\nBrand: {args.brand!r}  ->  {args.out}  ({len(items)} items)")
    print(f"{'platform':14}{'found':>6}   note")
    print("-" * 60)
    for p, n, note in report:
        print(f"{p:14}{n:>6}   {note}")
    if not items:
        print("\nNo items. Run `python3 doctor.py` to see what needs login/setup.",
              file=sys.stderr)


if __name__ == "__main__":
    main()
