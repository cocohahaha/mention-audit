#!/usr/bin/env python3
"""doctor — show whether each platform is ready to scrape, and how to fix it.

Prints one row per platform: READY / NEEDS LOGIN / NEEDS SETUP, plus the exact
command to run next. Nothing here mutates anything or logs in for you — logins
are interactive (QR scan) and must be done by you.
"""
import json
import shutil
import subprocess
import sys


def _run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return 1, "", "unavailable"


def _bridge_connected():
    # opencli prints status to stdout AND stderr; check both. The extension is
    # connected only when there is no [FAIL]/[MISSING] and no "not connected".
    code, out, err = _run(["opencli", "doctor"])
    text = (out or "") + (err or "")
    if "Daemon" not in text:
        return False
    bad = ("[FAIL]" in text) or ("[MISSING]" in text) or ("not connected" in text)
    return not bad


def check_bilibili():
    if not shutil.which("bili"):
        return "NEEDS SETUP", "uv tool install bilibili-cli"
    return "READY", "anonymous search works — no login needed"


def check_xiaohongshu():
    if not shutil.which("xhs"):
        return "NEEDS SETUP", "uv tool install xiaohongshu-cli"
    code, out, _ = _run(["xhs", "status"])
    if "ok: true" in out or '"authenticated": true' in out:
        return "READY", "logged in"
    return "NEEDS LOGIN", "log into xiaohongshu.com in Chrome, then: xhs login"


def check_weibo():
    if not shutil.which("weibo"):
        return "NEEDS SETUP", "uv tool install kabi-weibo-cli"
    code, out, _ = _run(["weibo", "status"])
    try:
        if json.loads(out).get("authenticated"):
            return "READY", "logged in"
    except Exception:
        pass
    return "NEEDS LOGIN", "log into weibo.com in Chrome, then: weibo login"


def _opencli_platform(name, public=False):
    if not shutil.which("opencli"):
        return "NEEDS SETUP", "npm install -g @jackwener/opencli"
    if not _bridge_connected():
        return "NEEDS SETUP", ("install the OpenCLI Chrome extension + `opencli daemon restart` "
                               "(see `opencli doctor`)")
    if public:
        return "READY", "uses Sogou search via your browser (no login)"
    return "NEEDS LOGIN", f"opencli {name} login"


def check_douyin():
    return _opencli_platform("douyin")


def check_zhihu():
    return _opencli_platform("zhihu")


def check_wechat():
    return _opencli_platform("weixin", public=True)


CHECKS = [
    ("wechat 微信公众号", check_wechat),
    ("xiaohongshu 小红书", check_xiaohongshu),
    ("weibo 微博", check_weibo),
    ("douyin 抖音", check_douyin),
    ("bilibili", check_bilibili),
    ("zhihu 知乎", check_zhihu),
]

_ICON = {"READY": "✓", "NEEDS LOGIN": "○", "NEEDS SETUP": "✗"}


def main():
    print("social-mention · platform readiness\n")
    print(f"{'platform':22}{'status':14}next step")
    print("-" * 76)
    ready = 0
    for label, fn in CHECKS:
        status, fix = fn()
        if status == "READY":
            ready += 1
        print(f"{label:22}{_ICON[status]} {status:12}{fix}")
    print("-" * 76)
    print(f"{ready}/{len(CHECKS)} platforms ready.")
    print("\nLegend: ✓ ready · ○ needs login (interactive, you must scan QR) · ✗ needs setup")
    print("Logins are interactive — run the suggested command yourself "
          "(in Claude Code, prefix with `! `).")


if __name__ == "__main__":
    main()
