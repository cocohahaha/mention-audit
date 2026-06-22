"""Build a single self-contained HTML report (no external assets).

Every screenshot is embedded as a base64 JPEG data URI, so the report is one
file that works offline and can be shared as-is (e.g. over WeChat).
"""
import html

# platform key -> (display label, accent colour)
PLATFORMS = {
    "wechat":      ("WeChat 公众号", "#07A35A"),
    "weibo":       ("Weibo 微博",    "#E6162D"),
    "xiaohongshu": ("小红书",         "#FF2442"),
    "red":         ("小红书",         "#FF2442"),
    "bilibili":    ("Bilibili",      "#FB7299"),
    "douyin":      ("抖音",           "#161823"),
    "twitter":     ("X / Twitter",   "#1DA1F2"),
    "web":         ("Web",           "#736b63"),
}
_DEFAULT = ("其他", "#736b63")

_CSS = """
*{box-sizing:border-box}
body{margin:0;background:#f7f4ef;color:#1a1714;line-height:1.55;
 font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:0 22px 90px}
header{padding:34px 0 6px}
.kicker{font-size:12px;letter-spacing:.18em;text-transform:uppercase;color:#FF4266;font-weight:700;margin-bottom:8px}
h1{font-size:30px;margin:0 0 6px;font-weight:680}
.sub{color:#736b63;font-size:14.5px;max-width:760px;margin:8px 0 0}
.kpis{display:flex;flex-wrap:wrap;gap:14px;margin:26px 0 6px}
.kpi{flex:1 1 190px;background:#fff;border:1px solid #e7e1d9;border-radius:14px;padding:16px 18px}
.kpi.accent{background:#1a1714;color:#fff;border-color:#1a1714}
.kpi .big{font-size:34px;font-weight:720;line-height:1}
.kpi .cap{font-size:12.5px;color:#736b63;margin-top:7px}.kpi.accent .cap{color:#cfc7bd}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:26px 0 4px;position:sticky;top:0;
 background:rgba(247,244,239,.92);backdrop-filter:blur(8px);padding:10px 0;z-index:20}
.tab{border:1px solid #e7e1d9;background:#fff;font:inherit;font-size:13px;font-weight:600;
 padding:7px 14px;border-radius:30px;cursor:pointer}
.tab .c{color:#9a9085;margin-left:5px}
.tab.active{background:#1a1714;color:#fff;border-color:#1a1714}.tab.active .c{color:#cabfb2}
.page{display:none}.page.active{display:block}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:18px;margin-top:18px}
.card{background:#fff;border:1px solid #e7e1d9;border-radius:14px;overflow:hidden;
 display:flex;flex-direction:column}
.card .top{height:4px}
.screen{height:540px;overflow-y:auto;background:#fff;border-bottom:1px solid #e7e1d9;position:relative}
.screen img{display:block;width:100%}
.screen .hint{position:sticky;top:8px;float:right;margin:8px;background:rgba(26,23,20,.72);
 color:#fff;font-size:10px;font-weight:600;padding:3px 9px;border-radius:20px;pointer-events:none}
.noimg{height:160px;display:flex;align-items:center;justify-content:center;color:#a99f92;
 background:#f0ebe3;font-size:13px}
.body{padding:14px 15px 15px;display:flex;flex-direction:column;flex:1}
.chead{display:flex;align-items:center;gap:8px;margin-bottom:8px;font-size:11.5px;color:#736b63}
.bd{font-size:10px;font-weight:700;letter-spacing:.04em;padding:3px 8px;border-radius:20px;text-transform:uppercase}
.bd.in{background:#fde7ec;color:#c8244a}.bd.out{background:#f1ede7;color:#8a8178}
.date{margin-left:auto;font-variant-numeric:tabular-nums}
h4{font-size:15px;margin:0 0 9px;font-weight:640;line-height:1.34}
.snip{font-size:13px;color:#4a443d;background:#faf8f4;border-radius:8px;padding:8px 10px}
mark{background:#ffe08a;padding:0 2px;border-radius:3px}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin-top:11px}
.st .v{font-size:15px;font-weight:700;font-variant-numeric:tabular-nums}
.st .l{font-size:10.5px;color:#9a9085;text-transform:uppercase;letter-spacing:.04em}
.lnk{margin-top:auto;padding-top:12px;font-size:13px;font-weight:600;text-decoration:none}
details{margin-top:10px;font-size:12px;color:#4a443d}
details pre{white-space:pre-wrap;background:#faf8f4;border:1px solid #eee;border-radius:8px;
 padding:10px;max-height:260px;overflow:auto}
footer{color:#9a9085;font-size:12px;margin-top:40px;border-top:1px solid #e7e1d9;padding-top:16px}
"""

_JS = """
function show(p){
 document.querySelectorAll('.tab').forEach(function(e){e.classList.remove('active')});
 document.getElementById('t-'+p).classList.add('active');
 document.querySelectorAll('#grid .card').forEach(function(c){
   c.style.display = (p==='_all' || c.classList.contains('plat-'+p)) ? '' : 'none';
 });
}
"""


def _esc(s):
    return html.escape(str(s) if s is not None else "")


def _card(it):
    label, color = PLATFORMS.get(it.get("platform", ""), _DEFAULT)
    img = it.get("data_uri")
    if img:
        screen = (f'<div class="screen"><span class="hint">↕ 整页 · 可滚动</span>'
                  f'<img loading="lazy" src="{img}"></div>')
    else:
        screen = '<div class="noimg">（无截图）</div>'
    hit = it.get("mention_hit")
    badge = ('<span class="bd in">提及命中</span>' if hit
             else '<span class="bd out">未命中</span>')
    stats = ""
    if it.get("stats"):
        cells = "".join(
            f'<div class="st"><div class="v">{_esc(v)}</div><div class="l">{_esc(k)}</div></div>'
            for k, v in it["stats"].items()
        )
        stats = f'<div class="stats">{cells}</div>'
    ocr = it.get("ocr_text") or ""
    details = ""
    if ocr:
        details = (f'<details><summary>OCR 全文（{len(ocr)} 字）</summary>'
                   f'<pre>{_esc(ocr)}</pre></details>')
    url = it.get("url", "")
    plat = it.get("platform", "web")
    return f"""<article class="card plat-{_esc(plat)}">
  <div class="top" style="background:{color}"></div>
  {screen}
  <div class="body">
    <div class="chead">{badge}<span class="date">{_esc(it.get('date',''))}</span></div>
    <h4>{_esc(it.get('title','(无标题)'))}</h4>
    <div class="snip">{it.get('snippet_html','')}</div>
    {stats}
    <a class="lnk" style="color:{color}" href="{_esc(url)}" target="_blank" rel="noopener">查看原文 ↗</a>
    {details}
  </div>
</article>"""


def build_report(brand, items, generated_label=""):
    # group by platform, preserving first-seen order
    order, groups = [], {}
    for it in items:
        p = it.get("platform", "web")
        if p not in groups:
            groups[p] = []
            order.append(p)
        groups[p].append(it)

    total = len(items)
    hits = sum(1 for it in items if it.get("mention_hit"))
    dates = sorted([it["date"] for it in items if it.get("date")])
    span = f"{dates[0]} → {dates[-1]}" if dates else "—"

    tabs = [f'<button class="tab active" id="t-_all" onclick="show(\'_all\')">全部'
            f'<span class="c">{total}</span></button>']
    for p in order:
        label, _ = PLATFORMS.get(p, _DEFAULT)
        tabs.append(f'<button class="tab" id="t-{_esc(p)}" onclick="show(\'{_esc(p)}\')">'
                    f'{_esc(label)}<span class="c">{len(groups[p])}</span></button>')

    # Render every card exactly once; tabs filter by CSS class (keeps the file
    # small — each base64 image is embedded a single time).
    grid = ('<section class="page active"><div class="grid" id="grid">'
            + "".join(_card(it) for it in items) + '</div></section>')

    kpi_platforms = " · ".join(
        f"{PLATFORMS.get(p, _DEFAULT)[0]} {len(groups[p])}" for p in order)

    return f"""<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_esc(brand)} — Mention Audit</title>
<style>{_CSS}</style></head><body>
<div class="wrap">
<header>
  <div class="kicker">Mention Audit</div>
  <h1>{_esc(brand)} · 提及审计</h1>
  <div class="sub">跨平台抓取该品牌的提及，每条保留整页截图与原文链接，并对截图做 OCR
  以捕捉图片内的文字提及。{_esc(generated_label)}</div>
</header>
<div class="kpis">
  <div class="kpi accent"><div class="big">{total}</div><div class="cap">提及条目</div></div>
  <div class="kpi"><div class="big">{hits}</div><div class="cap">OCR/标题命中品牌</div></div>
  <div class="kpi"><div class="big" style="font-size:20px">{_esc(span)}</div><div class="cap">时间跨度</div></div>
  <div class="kpi"><div class="big" style="font-size:15px;line-height:1.4">{_esc(kpi_platforms)}</div><div class="cap">平台分布</div></div>
</div>
<div class="tabs">{''.join(tabs)}</div>
{grid}
<footer>本报告由 social-mention 生成，截图为整页快照，互动数据需在 targets.json 中提供并标注来源。
所有图片以 base64 内嵌，文件自包含、可离线查看。</footer>
</div>
<script>{_JS}</script>
</body></html>"""
