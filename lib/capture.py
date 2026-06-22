"""Full-page screenshot of a URL, two interchangeable engines.

playwright  -- headless Chromium, no login. Best for public pages such as
               WeChat Official Account articles (mp.weixin.qq.com).
opencli     -- drives YOUR logged-in Chrome through opencli's browser bridge.
               Use it for platforms that hide content behind a login wall
               (Weibo, Xiaohongshu, etc.). Requires `opencli` installed and
               the Browser Bridge extension connected (`opencli doctor`).

Both engines apply the same lazy-load fix first: WeChat and many feeds put the
real image in `data-src` and only swap it into `src` when scrolled into view.
We force that swap, then scroll to the bottom, then capture.
"""
import os
import subprocess
import sys

MOBILE_UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0 like Mac OS X) "
    "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.0 Mobile/15E148 Safari/604.1"
)

# Force lazy-loaded images to load and drop native lazy loading.
LAZYLOAD_JS = (
    "document.querySelectorAll('img[data-src]').forEach(function(i){"
    "i.src=i.getAttribute('data-src');i.removeAttribute('loading');});'ok'"
)


def capture_playwright(url: str, out_png: str, width: int = 414,
                       max_scrolls: int = 80) -> str | None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.stderr.write(
            "[capture] playwright not installed. Run:\n"
            "  pip install playwright && playwright install chromium\n"
        )
        return None
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(
            viewport={"width": width, "height": 896},
            device_scale_factor=2, user_agent=MOBILE_UA,
        )
        page = ctx.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        page.evaluate(LAZYLOAD_JS)
        for _ in range(max_scrolls):
            page.mouse.wheel(0, 1400)
            page.wait_for_timeout(250)
            at_bottom = page.evaluate(
                "window.scrollY + window.innerHeight "
                ">= document.documentElement.scrollHeight - 5"
            )
            if at_bottom:
                break
        try:
            page.wait_for_load_state("networkidle", timeout=15000)
        except Exception:
            pass
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(1200)
        page.screenshot(path=out_png, full_page=True)
        browser.close()
    return out_png if os.path.exists(out_png) else None


def capture_opencli(url: str, out_png: str, session: str = "audit",
                    width: int = 414, scrolls: int = 12) -> str | None:
    def run(*args):
        return subprocess.run(
            ["opencli", "browser", session, *args],
            capture_output=True, text=True,
        )

    if run("open", url).returncode != 0:
        sys.stderr.write(f"[capture] opencli failed to open {url}. "
                         f"Is the browser bridge connected? Try `opencli doctor`.\n")
        return None
    run("eval", LAZYLOAD_JS)
    for _ in range(scrolls):
        run("scroll", "down", "--amount", "1400")
    shot = run("screenshot", out_png, "--full-page", "--width", str(width))
    if shot.returncode != 0:
        sys.stderr.write(f"[capture] opencli screenshot failed: {shot.stderr}\n")
        return None
    return out_png if os.path.exists(out_png) else None


def capture(url: str, out_png: str, engine: str = "playwright", **kw) -> str | None:
    if engine == "opencli":
        return capture_opencli(url, out_png, **{k: v for k, v in kw.items()
                                                if k in ("session", "width", "scrolls")})
    return capture_playwright(url, out_png, **{k: v for k, v in kw.items()
                                               if k in ("width", "max_scrolls")})
