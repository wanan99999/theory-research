# 按《研究报告操作手册》渲染研究报告：结论 → 核心证据 → 关键数据 → 研究内容 → 研究方法 → 研究过程
# 每份报告的内容写在 specs/<slug>.py 的 spec() 里，build.py 调用 render()
import html, json

E = html.escape
PILL = {"成立": "good", "部分成立": "warn", "不成立": "bad"}


def pc(x, d=2, ref=None):
    """带符号百分比，红涨绿跌；x 已是百分数"""
    if x is None:
        return "—"
    c = "up" if x > 0 else ("down" if x < 0 else "")
    return f'<span class="num {c}">{x:+.{d}f}%</span>'


def pp(x, d=1):
    return "—" if x is None else f'<span class="num">{x:.{d}f}%</span>'


def table(head, rows, right=(), hot=None):
    """head: 列名；rows: 每行 list（已格式化的 html 字符串）；right: 右对齐列号；hot: {(行,列): 'hot'|'cool'}"""
    hot = hot or {}
    th = "".join(f'<th{" class=r" if i in right else ""}>{h}</th>' for i, h in enumerate(head))
    tb = ""
    for ri, r in enumerate(rows):
        tds = ""
        for i, c in enumerate(r):
            cls = " ".join(x for x in ["r" if i in right else "", hot.get((ri, i), "")] if x)
            tds += f'<td{f" class=\"{cls}\"" if cls else ""}>{c}</td>'
        tb += f"<tr>{tds}</tr>"
    return f"<table><thead><tr>{th}</tr></thead><tbody>{tb}</tbody></table>"


def _blocks(blocks, charts):
    out = ""
    for b in blocks:
        kind = b[0]
        if kind == "chart":
            _, cid, spec = b
            charts[cid] = spec
            out += f'<div class="panel scroll"><svg class="ch" data-chart="{cid}"></svg></div>'
        elif kind == "table":
            out += f'<div class="panel scroll">{b[1]}</div>'
        elif kind == "kpis":
            out += _kpis(b[1])
        else:
            out += b[1]
    return out


def _kpis(ks):
    return '<div class="kpis">' + "".join(
        f'<div class="kpi"><div class="k">{k["k"]}</div><div class="v {k.get("cls", "")}">{k["v"]}</div><div class="s">{k.get("s", "")}</div></div>'
        for k in ks) + "</div>"


def render(st, S, cat_name):
    """返回 (body_html, extra_head, extra_tail)"""
    charts = {}
    concl = "".join(f"<li>{c}</li>" for c in S["concl"])
    core = S["core"]
    body = f"""
<header class="hero rp v-{PILL[st['verdict']]}">
<div class="eyebrow">理论研究 · {cat_name} · {st['date']}</div>
<h1>{E(st['title'])}</h1>
<div class="verdict"><span class="pill {PILL[st['verdict']]}">结论 · {st['verdict']}</span></div>
<ul class="concl-list">{concl}</ul>
</header>

<section><div class="sec-head"><div class="no">01</div><h2>{core['h']}</h2></div>
{_blocks(core['blocks'], charts)}
{f'<div class="keybox"><p>{core["key"]}</p></div>' if core.get('key') else ''}
<p class="src">{core['src']}</p>
</section>

<section><div class="sec-head"><div class="no">02</div><h2>关键数据</h2></div>
{_kpis(S['kpis'])}
<p class="src">{S['kpi_src']}</p>
</section>

<section><div class="sec-head"><div class="no">03</div><h2>研究内容</h2></div>
<ol class="qs">{''.join(f'<li><a href="#{i}"><b>{E(q)}</b></a><span>{E(w)}</span></li>' for i, q, w in S['qs'])}</ol>
</section>

<section><div class="sec-head"><div class="no">04</div><h2>研究方法</h2></div>
<div class="panel"><dl class="method">{''.join(f'<dt>{E(a)}</dt><dd>{b}</dd>' for a, b in S['method'])}</dl></div>
</section>

<section><div class="sec-head"><div class="no">05</div><h2>研究过程</h2></div>
"""
    qn = {i: q for i, q, _ in S["qs"]}
    for k, step in enumerate(S["steps"]):
        body += f'<h3 class="q" id="{step["id"]}">5.{k+1} {E(qn.get(step["id"], step.get("q", "")))}</h3>'
        body += _blocks(step["blocks"], charts)
        if step.get("key"):
            body += f'<div class="keybox"><p>{step["key"]}</p></div>'
        body += f'<p class="src">{step["src"]}</p>'
    body += "</section>"
    if S.get("files"):
        body += f'<section><div class="sec-head"><div class="no">06</div><h2>原始数据与报告</h2></div><ul class="findings">{S["files"]}</ul></section>'
    hist = " · ".join(f'<a href="{u}">{E(l)}</a>' for l, u in S.get("history", []))
    tail = f'<script>window.CHARTS={json.dumps(charts, ensure_ascii=False)}</script>'
    return body, hist, tail
