import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\us-overnight\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
COL = {"sh000001": "#D03B3B", "sz399006": "#0072B2", "sh000680": "#E69F00"}
SRC = "来源：腾讯财经（标普 500、纳斯达克综合指数、A 股指数日线）；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
M, F = R["periods"]["main"], R["periods"]["ref"]


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def pv(p):
    return "&lt;0.001" if p < 0.001 else f"{p:.3f}"


def rowset(lab, b, key):
    """一个条件 → 表格行：三大指数 当天 vs 平时 + p"""
    r, hot = [lab], []
    for j, c in enumerate(N):
        a = b[key][c]
        if not a:
            r += ["—", "—", "—"]; continue
        r += [f'{pc(a["mean"])} <span class="note" style="display:inline">（涨 {a["up"]:.0f}%）</span>', f'{a["b_mean"]:+.2f}%', pv(a["p"])]
        if a["p"] < 0.05:
            hot.append(1 + 3 * j)
    return r, hot


def cmp_table(items, key):
    rows, hot = [], {}
    for i, (lab, b) in enumerate(items):
        r, h = rowset(lab, b, key)
        rows.append(r)
        for j in h:
            hot[(i, j)] = "hot"
    head = ["条件"] + sum([[f"{N[c]}", "其他日子", "p 值"] for c in N], [])
    return table(head, rows, right=tuple(range(1, 10)), hot=hot)


def spec():
    d1, d2, u1 = M["drop1"], M["drop2"], M["up1"]
    bk = M["bucket"]
    b1 = d1["breadth"]

    core = dict(h="2023 年以来，按隔夜纳指涨跌分档看 A 股第二天收盘涨跌",
                blocks=[("chart", "core", dict(type="bar", title="美股跌得越多，A 股第二天跌得越多；美股大涨，A 股也偏涨", unit="ret", d=2,
                                               cats=bk["labels"], valueLabel="平均收盘涨跌",
                                               series=[dict(name=N[c], color=COL[c], values=bk[c]["ret"]) for c in N],
                                               extra=[[{"次数": n, "开盘跳空": f(g), "上涨概率": f"{u:.0f}%"} for n, g, u in zip(bk["n"], bk[c]["gap"], bk[c]["up"])] for c in N]))],
                key=f"<b>明显同向。</b>纳指隔夜跌超 2% 后，A 股第二天上证平均 {f(bk['sh000001']['ret'][0])}、创业板指 {f(bk['sz399006']['ret'][0])}；纳指涨超 2% 后上证 {f(bk['sh000001']['ret'][-1])}、上涨概率 {bk['sh000001']['up'][-1]:.0f}%。",
                src=f"数据：2023-01 至 {R['asof'][:7]} 共 {M['days']} 个 A 股交易日（不含 2024-09-24 至 10-14 政策冲击期）；隔夜纳指 = 上一个 A 股交易日到当天之间美股的累计涨跌；悬停看次数、开盘跳空、上涨概率。{SRC}")

    kpis = [
        dict(k="美股跌超 1% 后 · 上证收盘", v=f(d1["ret"]["sh000001"]["mean"]), s=f"其他日子 {f(d1['ret']['sh000001']['b_mean'])}；上涨概率 {d1['ret']['sh000001']['up']:.0f}% vs {d1['ret']['sh000001']['b_up']:.0f}%", cls="down"),
        dict(k="美股跌超 1% 后 · 创业板指收盘", v=f(d1["ret"]["sz399006"]["mean"]), s=f"其他日子 {f(d1['ret']['sz399006']['b_mean'])}", cls="down"),
        dict(k="美股跌超 1% 后 · 上涨家数占比", v=f"{b1['ratio']:.0f}%", s=f"其他日子 {b1['b_ratio']:.0f}%；{b1['weak']:.0f}% 的日子跌多涨少", cls="down"),
        dict(k="美股跌超 2% 后 · 创业板指开盘", v=f(d2["gap"]["sz399006"]["mean"]), s=f"收盘 {f(d2['ret']['sz399006']['mean'])}；其他日子开盘 {f(d2['gap']['sz399006']['b_mean'])}", cls="down"),
        dict(k="2023 年以来 · 美股跌超 1% 的次数", v=f"{d1['n']} 次", s=f"其中跌超 2% {d2['n']} 次；约每 6 个交易日一次"),
    ]

    qs = [("q1", "美股隔夜跌超 1% 后，A 股第二天是不是更弱？", "核心问题：和其他日子比收盘涨跌、上涨概率、上涨家数。"),
          ("q2", "美股跌得越多，A 股跟得越多吗？美股大涨时呢？", "看是不是一种稳定的同向联动，而不只是大跌时才有。"),
          ("q3", "A 股是弱在开盘还是盘中？", "决定提示什么时候有用：开盘前已知，低开后要不要追跌。"),
          ("q4", "之后几天会涨回来吗？", "看影响是一天还是会延续。"),
          ("q5", "每年都这样吗？2015~2022 年呢？", "看规律是否稳定，早年数据作参考。"),
          ("q6", "哪些情况没有区别？", "用标普还是纳指判断、A 股自己在涨势还是跌势。")]

    method = [("样本", f"主结论：2023-01 至 {R['asof']}，{M['days']} 个 A 股交易日；参考：2015~2022 年 {F['days']} 个。三大指数 = 上证指数、创业板指、科创综指（2020 年起用回溯数据）。2024-09-24 至 10-14 政策冲击期不计入。"),
              ("隔夜美股", "某个 A 股交易日对应的美股涨跌 = 上一个 A 股交易日（含）到当天之前所有美股交易日的累计涨跌。美股收盘在北京时间凌晨 4~5 点，A 股开盘前已经知道。遇到 A 股放假，假期里的美股涨跌累计算到节后第一天。"),
              ("美股大跌", "标普 500 或纳斯达克综合指数任一个隔夜跌超 1%（或 2%）。两个指数大跌时几乎同时发生，纳指跌得更多。"),
              ("A 股表现", "开盘跳空 = 开盘价相对前一天收盘；收盘涨跌 = 收盘相对前一天收盘；盘中 = 收盘相对开盘。上涨家数占比 = 上涨 ÷（上涨 + 下跌），全 A 股、2021-11 起。"),
              ("对照", "其他日子 = 同一时期美股没有跌超 1% 的交易日。"),
              ("显著性", "秩和检验，p &lt; 0.05 视为显著（表中标色）。")]

    s1 = dict(id="q1", blocks=[("table", cmp_table([("美股跌超 1%", d1), ("美股跌超 2%", d2), ("美股跌 1%~2%", M["drop1_only"])], "ret"))],
              key=f"<b>三大指数都明显偏弱。</b>美股跌超 1% 后，上证平均 {f(d1['ret']['sh000001']['mean'])}（其他日子 {f(d1['ret']['sh000001']['b_mean'])}）、创业板指 {f(d1['ret']['sz399006']['mean'])}、科创综指 {f(d1['ret']['sh000680']['mean'])}；上涨家数占比 {b1['ratio']:.0f}%（其他日子 {b1['b_ratio']:.0f}%，p = {b1['p']:.3f}）。跌 1%~2% 的普通大跌也显著。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，A 股收盘涨跌，括号里是上涨概率。{SRC}")

    s2 = dict(id="q2", blocks=[("chart", "q2", dict(type="bar", title="A 股第二天开盘跳空：随美股涨跌同向变化", unit="ret", d=2, cats=bk["labels"], valueLabel="平均开盘跳空",
                                                    series=[dict(name=N[c], color=COL[c], values=bk[c]["gap"]) for c in N],
                                                    extra=[[{"次数": n} for n in bk["n"]] for c in N])),
                               ("table", cmp_table([("美股涨超 1%（对照）", u1)], "ret"))],
              key=f"<b>是双向的同步联动。</b>纳指隔夜涨跌和 A 股开盘跳空的相关系数约 {M['corr']['sh000001']['gap']:.2f}，分档一路单调；美股涨超 1% 后上证收盘 {f(u1['ret']['sh000001']['mean'])}、上涨概率 {u1['ret']['sh000001']['up']:.0f}%，也显著好于其他日子。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，按隔夜纳指涨跌分 8 档。{SRC}")

    rows3, hot3 = [], {}
    for i, (lab, b) in enumerate([("美股跌超 1%", d1), ("美股跌超 2%", d2)]):
        for k, kl in [("gap", "开盘跳空"), ("intra", "盘中（开盘→收盘）"), ("ret", "收盘涨跌")]:
            r, h = rowset(f"{lab} · {kl}", b, k)
            rows3.append(r)
            for j in h:
                hot3[(len(rows3) - 1, j)] = "hot"
    lst = [[e["d"], f(e["spx"]), f(e["ndx"])] + sum([[pc(e[c][0]), pc(e[c][1])] for c in N], []) for e in R["list"]]
    s3 = dict(id="q3", blocks=[("table", table(["条件"] + sum([[f"{N[c]}", "其他日子", "p 值"] for c in N], []), rows3, right=tuple(range(1, 10)), hot=hot3)),
                               ("table", table(["A 股日期", "标普", "纳指"] + sum([[f"{N[c][:2]}开盘", f"{N[c][:2]}收盘"] for c in N], []), lst, right=tuple(range(1, 9))))],
              key=f"<b>跌在开盘。</b>美股跌超 1% 后上证低开 {f(d1['gap']['sh000001']['mean'])}、创业板指低开 {f(d1['gap']['sz399006']['mean'])}；开盘之后的走势和其他日子没有差别（上证盘中 {f(d1['intra']['sh000001']['mean'])}，p = {d1['intra']['sh000001']['p']:.2f}），收盘基本保持低开的跌幅。美股跌超 2% 时科创综指盘中会收回一部分（盘中 {f(d2['intra']['sh000680']['mean'])}，p = {d2['intra']['sh000680']['p']:.3f}）。",
              src=f"数据：上表 2023-01 至 {R['asof'][:7]}；下表为美股（标普或纳指）隔夜跌超 2% 的 {len(R['list'])} 个 A 股交易日明细。{SRC}")

    s4 = dict(id="q4", blocks=[("table", cmp_table([("美股跌超 1%", d1), ("美股跌超 2%", d2)], "next3"))],
              key=f"<b>影响只有一天。</b>跟跌之后的 3 个交易日，上证平均 {f(d1['next3']['sh000001']['mean'])}（其他日子 {f(d1['next3']['sh000001']['b_mean'])}），没有继续跌，也没有明显涨回来；美股跌超 2% 后略偏涨（上证 {f(d2['next3']['sh000001']['mean'])}），不显著。",
              src=f"数据：从跟跌当天收盘到之后第 3 个交易日收盘。{SRC}")

    yr = M["years"]
    rows5 = [[str(y), str(yr[str(y)]["n"])] + sum([[f(yr[str(y)][c][0]), f(yr[str(y)][c][1])] for c in N], []) for y in sorted(int(k) for k in yr)]
    rows5 += [["2015~2022", str(F["drop1"]["n"])] + sum([[f(F["drop1"]["ret"][c]["mean"]), f(F["drop1"]["ret"][c]["b_mean"])] if F["drop1"]["ret"][c] else ["—", "—"] for c in N], [])]
    s5 = dict(id="q5", blocks=[("table", table(["年份", "美股跌超 1% 次数"] + sum([[f"{N[c][:2]}跟跌日", f"{N[c][:2]}其他日子"] for c in N], []), rows5, right=tuple(range(1, 8))))],
              key=f"<b>年年都成立，2026 年最明显；早年更强。</b>2023~2026 年每一年三大指数跟跌日都弱于其他日子；2015~2022 年美股跌超 1% 后上证平均 {f(F['drop1']['ret']['sh000001']['mean'])}、低开 {f(F['drop1']['gap']['sh000001']['mean'])}，同样显著（p &lt; 0.001）。",
              src=f"数据：2015-01 至 {R['asof'][:7]}，A 股收盘涨跌平均（科创综指 2020 年起）。{SRC}")

    st = M["state"]
    rows6 = [["用标普 500 判断（跌超 1%）"] + sum([[f(M["spx1"]["ret"][c]["mean"]), pv(M["spx1"]["ret"][c]["p"])] for c in N], []),
             ["用纳指判断（跌超 1%）"] + sum([[f(M["ndx1"]["ret"][c]["mean"]), pv(M["ndx1"]["ret"][c]["p"])] for c in N], []),
             ["上证在 20 日线上方时"] + sum([[f(st["above"]["ret"][c]["mean"]), pv(st["above"]["ret"][c]["p"])] for c in N], []),
             ["上证在 20 日线下方时"] + sum([[f(st["below"]["ret"][c]["mean"]), pv(st["below"]["ret"][c]["p"])] for c in N], [])]
    s6 = dict(id="q6", blocks=[("table", table(["情况"] + sum([[f"{N[c]} 跟跌日", "p 值"] for c in N], []), rows6, right=tuple(range(1, 7))))],
              key="<b>都一样会跟跌。</b>用标普还是纳指判断结果几乎相同；A 股自己在涨势（20 日线上方）还是跌势里，美股大跌后都偏弱，跌势里科创综指跟得更多。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，美股跌超 1% 的 A 股交易日，对照为同一情况下的其他日子。{SRC}")

    return dict(
        concl=["美股隔夜大跌（标普或纳指跌超 1%）后，<mark>A 股第二天明显跟跌</mark>，三大指数都偏弱、跌多涨少。",
               "跟跌<mark>主要在开盘</mark>：低开之后盘中和平时差不多，收盘基本保持低开的跌幅。",
               "<mark>美股跌得越多，A 股跟得越多</mark>；美股大涨时 A 股也偏涨，是双向联动。",
               "影响<mark>只有一天</mark>，之后几天不再偏弱。",
               "2023 年以来<mark>每年都成立</mark>，2015~2022 年同样成立。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof'][:7]}。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6], history=[])
