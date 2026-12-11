# 理论研究站点生成：studies.py → index.html + reports/<slug>.html（摘要页/Markdown 报告页）+ files/ 附件 + studies.json
import os, re, shutil, json, html, datetime
import markdown, importlib.util
from studies import STUDIES, CATS
import report_lib

ROOT = os.path.dirname(os.path.abspath(__file__))
E = html.escape
VER = datetime.datetime.now().strftime("%Y%m%d%H%M")
PILL = {"成立": "good", "部分成立": "warn", "不成立": "bad"}
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700&family=Noto+Sans+SC:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">')


BACKJS = """<script>
/* 返回键：从本站页面进来就回到上一页（保留滚动位置），直接打开时跳到 href */
document.querySelectorAll("[data-back]").forEach(function (a) { a.addEventListener("click", function (e) {
  try { if (document.referrer && new URL(document.referrer).origin === location.origin && history.length > 1) { e.preventDefault(); history.back(); } } catch (err) {}
}); });
</script>"""


def page(title, body, depth=0, desc="", back=None, hist="", tail=""):
    pre = "../" * depth
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
{FONTS}<link rel="stylesheet" href="{pre}assets/site.css?v={VER}"><script>if(top!==self)document.documentElement.className+=" in-app"</script>
</head><body>
<header class="top"><div class="bar"><a class="hub" href="https://wanan99999.github.io/strategy-hub/" title="返回策略汇总">← 策略汇总</a><a class="brand" href="{pre}index.html">理论研究</a>
<nav><a href="{pre}index.html#index">指数与大盘</a><a href="{pre}index.html#stock">个股规律</a><a href="{pre}index.html#sector">行业与板块</a></nav></div></header>
<main class="wrap">{f'<nav class="crumb"><a class="back" href="{back}" data-back>返回</a></nav>' if back else ""}{body}</main>
{BACKJS if back else ""}
<footer class="foot"><div class="wrap-f">理论研究 · 用数据检验市场说法 · 仅供研究参考，不构成投资建议{f" · 历史版本：{hist}" if hist else ""}</div></footer>{tail}
</body></html>"""


def copy_files(st):
    out = []
    for label, src in st.get("files", []):
        if not os.path.exists(src):
            print("  缺文件", src); continue
        d = os.path.join(ROOT, "files", st["slug"]); os.makedirs(d, exist_ok=True)
        dst = os.path.join(d, os.path.basename(src))
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src):
            shutil.copy2(src, dst)
        out.append((label, f"files/{st['slug']}/{os.path.basename(src)}", os.path.getsize(src)))
    return out


def clean_md(t):
    # 去掉本机路径（含用户名的临时目录等），只保留研究内容
    lines = [l for l in t.splitlines() if not re.search(r"[A-Za-z]:\\\\?Users|scratchpad|AppData", l)]
    t = "\n".join(lines)
    return re.sub(r"[（(]?[A-Za-z]:\\[^\s，。；）)|]*[）)]?", "", t)


def size(n):
    return f"{n/1024/1024:.1f} MB" if n > 1024 * 1024 else f"{n/1024:.0f} KB"


def summary_page(st, files):
    pre = "../"
    fl = "".join(f'<li><a href="{pre}{u}">{E(l)}</a> <span class="note" style="display:inline">· {size(n)}</span></li>' for l, u, n in files)
    fl += "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{E(l)}</a></li>' for l, u in st.get("links", []))
    fl += "".join(f'<li><a href="{st["slug"]}-{i+1}.html">{E(l)}</a></li>' for i, (l, _) in enumerate(st.get("md", [])))
    fnd = "".join(f"<li>{x}</li>" for x in st.get("findings", []))
    mth = "".join(f"<li>{E(x)}</li>" for x in st.get("method", []))
    body = f"""
<header class="hero"><div class="eyebrow">理论研究 · {dict(CATS)[st['cat']]} · {st['date']}</div>
<h1>{E(st['title'])}</h1>
<p class="answer"><span class="pill {PILL[st['verdict']]}" style="font-size:13px;vertical-align:2px">{st['verdict']}</span> {E(st['concl'])}</p>
<div class="meta">{''.join(f'<span>{E(t)}</span>' for t in st['tags'])}{f'<span>{E(st["period"])}</span>' if st.get('period') else ''}</div></header>
{f'<section><div class="sec-head"><div class="no">01</div><h2>主要发现</h2></div><ol class="findings">{fnd}</ol></section>' if fnd else ''}
{f'<section><div class="sec-head"><div class="no">02</div><h2>口径</h2></div><ul class="findings">{mth}</ul></section>' if mth else ''}
{f'<section><div class="sec-head"><div class="no">03</div><h2>完整报告与数据</h2></div><ul class="findings">{fl}</ul></section>' if fl else ''}
"""
    return page(st["title"] + " · 理论研究", body, 1, st["concl"], back=f"../index.html#{st['cat']}")


def md_page(st, i, label, src):
    t = clean_md(open(src, encoding="utf-8").read())
    h = markdown.markdown(t, extensions=["tables", "fenced_code", "sane_lists"])
    h = h.replace("<table>", '<div class="panel scroll"><table>').replace("</table>", "</table></div>")
    body = f"""<article class="md">{h}</article>
<style>.md{{display:grid;gap:12px;min-width:0}} .md h1{{font-size:30px}} .md h2{{margin-top:18px}} .md p,.md li{{color:var(--ink-2);max-width:60em}}
.md td,.md th{{white-space:normal;text-align:left;min-width:4em}} .md code{{font-family:var(--f-mono);font-size:13px;background:var(--chip);padding:0 4px;border-radius:4px}}</style>"""
    return page(f"{label} · {st['title']}", body, 1, back=f"{st['slug']}.html")


def load_spec(slug):
    f = os.path.join(ROOT, "specs", slug.replace("-", "_") + ".py")
    if not os.path.exists(f):
        return None
    import sys; sys.path.insert(0, os.path.dirname(f)) if os.path.dirname(f) not in sys.path else None
    sp = importlib.util.spec_from_file_location("spec_" + slug.replace("-", "_"), f)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m.spec()


def card(st):
    href = st.get("report") or f"reports/{st['slug']}.html"
    return f"""<a class="card" href="{href}">
<div class="tags"><span class="pill {PILL[st['verdict']]}">{st['verdict']}</span>{''.join(f'<span>{E(t)}</span>' for t in st['tags'][:4])}</div>
<h3>{E(st["title"])}</h3><p class="concl">{E(st.get("short") or st["concl"])}</p>
<div class="ft"><span class="num">{st['date']}</span><span>阅读 →</span></div></a>"""


def main():
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    meta = []
    for st in STUDIES:
        files = copy_files(st)
        if not st.get("report"):
            S = load_spec(st["slug"])
            if S:
                open(os.path.join(ROOT, "reports", st["slug"] + "-v1.html"), "w", encoding="utf-8").write(summary_page(st, files))
                S.setdefault("history", [("第1版（摘要页）", st["slug"] + "-v1.html")])
                if files or st.get("links") or st.get("md"):
                    S["files"] = "".join(f'<li><a href="../{u}">{E(l)}</a> <span class="note" style="display:inline">· {size(n)}</span></li>' for l, u, n in files) +                         "".join(f'<li><a href="{u}" target="_blank" rel="noopener">{E(l)}</a></li>' for l, u in st.get("links", [])) +                         "".join(f'<li><a href="{st["slug"]}-{i+1}.html">{E(l)}</a></li>' for i, (l, _) in enumerate(st.get("md", [])))
                b, hist, tail = report_lib.render(st, S, dict(CATS)[st["cat"]])
                tail = tail + f'<script src="../assets/report.js?v={VER}"></script>'
                open(os.path.join(ROOT, "reports", st["slug"] + ".html"), "w", encoding="utf-8").write(
                    page(st["title"] + " · 理论研究", b, 1, st.get("short", ""), back=f"../index.html#{st['cat']}", hist=hist, tail=tail))
            else:
                open(os.path.join(ROOT, "reports", st["slug"] + ".html"), "w", encoding="utf-8").write(summary_page(st, files))
        for i, (label, src) in enumerate(st.get("md", [])):
            open(os.path.join(ROOT, "reports", f"{st['slug']}-{i+1}.html"), "w", encoding="utf-8").write(md_page(st, i, label, src))
        meta.append({k: st[k] for k in ["slug", "cat", "date", "verdict", "title", "concl", "tags"] if k in st} | {"short": st.get("short", "")} |
                    {"url": st.get("report") or f"reports/{st['slug']}.html"})
    groups = ""
    for c, name in CATS:
        items = sorted(sorted([s for s in STUDIES if s["cat"] == c], key=lambda s: s["date"], reverse=True), key=lambda s: s.get("order", 999))  # 有 order 的按指定顺序，其余按日期
        groups += f'<section id="{c}"><div class="group-h"><h2>{name}</h2><small>{len(items)} 项</small></div><div class="cards">{"".join(card(s) for s in items)}</div></section>'
    latest = max(s["date"] for s in STUDIES)
    cnt = {v: sum(1 for s in STUDIES if s["verdict"] == v) for v in PILL}
    body = f"""<header class="intro"><h1>理论研究</h1>
<p class="lede">把市场上常听到的说法——「央行放水后要跌」「大跌后会反弹」「金叉买入」「越跌越买」——用 A 股历史数据逐一检验。主结论看 2023 年以来，更早的数据只作参考。</p>
<div class="legend"><span class="num">{len(STUDIES)} 项研究</span>{''.join(f'<span><span class="pill {PILL[v]}">{v}</span> {n}</span>' for v, n in cnt.items() if n)}<span>最近更新 <span class="num">{latest}</span></span></div></header>
{groups}
<script>/* 卡片标签只占一行：放不下的从后往前隐藏，末尾补省略号 */
function fitTags(){{document.querySelectorAll('.card .tags').forEach(function(t){{var m=t.querySelector('.more');if(m)m.remove();var c=[].slice.call(t.children);c.forEach(function(x){{x.style.display=''}});if(t.scrollWidth<=t.clientWidth)return;m=document.createElement('span');m.className='more';m.textContent='…';t.appendChild(m);for(var i=c.length-1;i>0&&t.scrollWidth>t.clientWidth;i--)c[i].style.display='none';}});}}
fitTags();addEventListener('resize',fitTags);if(document.fonts)document.fonts.ready.then(fitTags);</script>"""
    open(os.path.join(ROOT, "index.html"), "w", encoding="utf-8").write(page("理论研究", body, 0, "用 A 股历史数据检验常见市场说法"))
    json.dump({"updated": latest, "items": sorted(meta, key=lambda s: s["date"], reverse=True)},
              open(os.path.join(ROOT, "studies.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("built", len(STUDIES))


if __name__ == "__main__":
    main()
