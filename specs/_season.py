# 季节性三份报告共用：读结果、格式化
import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\seasonal\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
COL = {"sh000001": "#D03B3B", "sz399006": "#0072B2", "sh000680": "#E69F00"}
BASE = "#8B8F96"
SRC = "来源：腾讯财经指数日线；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
ASOF = R["asof"]
MS = R["month_stat"]
MD = R["month_day"]


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def mon(per, m, c):
    return MS[per][str(m)][c]


def other_avg(per, c, months):
    """其余月份的平均月涨跌"""
    xs = [MS[per][str(m)][c]["mean"] for m in range(1, 13) if m not in months and MS[per][str(m)][c]["mean"] is not None]
    return round(sum(xs) / len(xs), 2) if xs else None


def month_chart(per, cid, title, hi=()):
    cats = [f"{m} 月" for m in range(1, 13)]
    series = [dict(name=N[c], color=COL[c], values=[mon(per, m, c)["mean"] for m in range(1, 13)]) for c in N]
    extra = [[{"上涨年数": f"{mon(per, m, c)['up']}/{mon(per, m, c)['n']}", "中位数": f(mon(per, m, c)["med"])} for m in range(1, 13)] for c in N]
    return ("chart", cid, dict(type="bar", title=title, unit="ret", d=2, cats=cats, series=series, extra=extra, valueLabel="平均月涨跌"))


def day_table(per, months, labels=None):
    """按交易日：某月每天 vs 其余月份每天"""
    rows, hot = [], {}
    for i, m in enumerate(months):
        o = MD[per][str(m)]
        lab = (labels or {}).get(m, f"{m} 月")
        r = [lab]
        for j, c in enumerate(N):
            a = o[c]
            r += [pc(a["mean"], 3) if a else "—", f'{a["p"]:.3f}' if a else "—"]
            if a and a["p"] < 0.05:
                hot[(i, 2 + 2 * j)] = "hot"
        b = o["breadth"]
        r += [pp(b["ratio"]) if b else "—", f'{b["p"]:.3f}' if b else "—"]
        if b and b["p"] < 0.05:
            hot[(i, 8)] = "hot"
        rows.append(r)
    head = ["月份"] + sum([[f"{N[c]} 日均", "p 值"] for c in N], []) + ["上涨家数占比", "p 值"]
    return table(head, rows, right=tuple(range(1, 9)), hot=hot)


def boot_row(lab, o):
    """一组窗口检验 → 表格行：上证 / 创业板 / 科创 平均（上涨年数）+ p"""
    r = [lab]
    for c in N:
        a = o.get(c)
        r += ([f'{pc(a["mean"])} <span class="note" style="display:inline">（{a["up"]}% 年份上涨）</span>', f'{a["b_mean"]:+.2f}%', f'{a["p"]:.2f}'] if a else ["—", "—", "—"])
    return r


BOOT_HEAD = ["窗口"] + sum([[f"{N[c]} 平均", "任意同长度窗口", "p 值"] for c in N], [])
