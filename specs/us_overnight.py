import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\us-overnight\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
COL = {"sh000001": "#D03B3B", "sz399006": "#0072B2", "sh000680": "#E69F00"}
SRC = "来源：腾讯财经（标普 500、纳斯达克综合指数、A 股指数日线）；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
M, F = R["periods"]["main"], R["periods"]["ref"]
R2 = json.load(open(r"D:\theory-research\research\us-overnight\results2.json", encoding="utf-8"))
STG = [("上升", "上升期"), ("震荡", "震荡期"), ("下行", "下行期")]
REGN = {r["k"]: r for r in R2["regimes"]}


def g2(stage, cond, c):
    return (R2["grp"][stage] if stage in R2["grp"] else R2["by"][stage])[cond][c]


def pr(x):
    return "—" if x is None else f"{x:.0f}%"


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
        dict(k="上升期 · 美股跌超 1% 后低开翻红", v=f"{g2('上升', 'd1', 'sh000001')['red']:.0f}%", s=f"上证；震荡期 {g2('震荡', 'd1', 'sh000001')['red']:.0f}%、下行期 {g2('下行', 'd1', 'sh000001')['red']:.0f}%", cls="up"),
        dict(k="2023 年以来 · 美股跌超 1% 的次数", v=f"{d1['n']} 次", s=f"其中跌超 2% {d2['n']} 次；约每 6 个交易日一次"),
    ]

    qs = [("q1", "美股隔夜跌超 1% 后，A 股第二天是不是更弱？", "核心问题：和其他日子比收盘涨跌、上涨概率、上涨家数。"),
          ("q2", "美股跌得越多，A 股跟得越多吗？美股大涨时呢？", "看是不是一种稳定的同向联动，而不只是大跌时才有。"),
          ("q3", "A 股是弱在开盘还是盘中？", "决定提示什么时候有用：开盘前已知，低开后要不要追跌。"),
          ("q7", "不同行情阶段（上升 / 震荡 / 下行）里，开盘跟跌、盘中走势、翻红概率有什么不同？", "同样低开，后面怎么走决定了要不要低开买、要不要等。"),
          ("q8", "每个阶段内部一致吗？", "两个震荡期、两个上升期分别看，排除只是某一段的偶然。"),
          ("q9", "美股跌超 2% 时，各阶段呢？", "大跌时开盘跌得更多，看盘中能不能收回。"),
          ("q10", "美股大涨时，各阶段的高开能守住吗？", "对照：同向联动在每个阶段是否都成立。"),
          ("q11", "2024-10 以来每一次的明细", "按阶段核对每一次。"),
          ("q4", "之后几天会涨回来吗？", "看影响是一天还是会延续。"),
          ("q5", "每年都这样吗？2015~2022 年呢？", "看规律是否稳定，早年数据作参考。"),
          ("q6", "哪些情况没有区别？", "用标普还是纳指判断、A 股自己在涨势还是跌势。")]

    method = [("样本", f"主结论：2023-01 至 {R['asof']}，{M['days']} 个 A 股交易日；参考：2015~2022 年 {F['days']} 个。三大指数 = 上证指数、创业板指、科创综指（2020 年起用回溯数据）。2024-09-24 至 10-14 政策冲击期不计入。"),
              ("隔夜美股", "某个 A 股交易日对应的美股涨跌 = 上一个 A 股交易日（含）到当天之前所有美股交易日的累计涨跌。美股收盘在北京时间凌晨 4~5 点，A 股开盘前已经知道。遇到 A 股放假，假期里的美股涨跌累计算到节后第一天。"),
              ("美股大跌", "标普 500 或纳斯达克综合指数任一个隔夜跌超 1%（或 2%）。两个指数大跌时几乎同时发生，纳指跌得更多。"),
              ("A 股表现", "开盘跳空 = 开盘价相对前一天收盘；收盘涨跌 = 收盘相对前一天收盘；盘中 = 收盘相对开盘。上涨家数占比 = 上涨 ÷（上涨 + 下跌），全 A 股、2021-11 起。"),
              ("行情阶段", "按指定划分：震荡期① 2024.10.11~2025.4.7、上升期① 2025.4.8~11.13、震荡期② 2025.11.14~2026.3.23、上升期② 2026.3.24~5.13、下行期 2026.5.14 至今；2025.4.7 关税暴跌日算震荡期①。同类阶段合并统计；2023-01~2024-09 作参考。"),
              ("盘中指标", "盘中 = 收盘相对开盘；翻红 = 低开（开盘低于前收）后收盘高于前收；翻绿 = 高开后收盘低于前收；回到昨收 = 低开后当天最高价达到前收。"),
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
              key="<b>都一样会跟跌。</b>用标普还是纳指判断结果几乎相同；按上证是否在 20 日线上方这种短期强弱划分，收盘都偏弱，跌势里科创综指跟得更多。起作用的是更长的行情阶段（见 5.4）。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，美股跌超 1% 的 A 股交易日，对照为同一情况下的其他日子。{SRC}")

    # ---------- 分行情阶段 ----------
    def stage_label(k):
        r = REGN[k]; return f"{r['name']}（{r['start'][2:].replace('-', '.')}~{r['end'][2:].replace('-', '.')}）"

    rows7, hot7 = [], {}
    for sk, sn in STG + [("pre", "此前 2023.1~2024.9")]:
        for c in N:
            s = g2(sk, "d1", c); fl = g2(sk, "flat", c)
            lab = sn if sk != "pre" else "此前（参考）"
            rows7.append([f"{lab} · {N[c]}", str(s["n"]), pc(s["gap"]), pc(s["intra"]), pr(s["intra_up"]), pc(s["ret"]), pr(s["up"]), pr(s["red"]), pr(fl["red"]), pr(s["fill_d"])])
            i = len(rows7) - 1
            if sk == "上升":
                hot7[(i, 3)] = hot7[(i, 7)] = "hot"
    head7 = ["阶段 · 指数", "次数", "开盘跳空", "盘中", "盘中上涨概率", "收盘", "收盘上涨概率", "低开后翻红", "平静日低开后翻红", "低开后回到昨收"]
    ch7 = dict(type="bar", title="美股跌超 1% 后，A 股低开后翻红的概率：上升期七成，震荡期、下行期三成", unit="prob", d=0, valueLabel="低开后收盘翻红",
               cats=[sn for _, sn in STG] + ["此前（参考）"],
               series=[dict(name=N[c], color=COL[c], values=[g2(sk, "d1", c)["red"] for sk, _ in STG + [("pre", "")]]) for c in N],
               extra=[[{"低开次数": g2(sk, "d1", c)["n_gd"], "平静日低开后翻红": pr(g2(sk, "flat", c)["red"]), "开盘跳空": f(g2(sk, "d1", c)["gap"]), "盘中": f(g2(sk, "d1", c)["intra"])}
                       for sk, _ in STG + [("pre", "")]] for c in N])
    bt = R2["between"]
    up, sw, dn = (g2(s, "d1", "sh000001") for s in ("上升", "震荡", "下行"))
    s7 = dict(id="q7", blocks=[("chart", "q7", ch7), ("table", table(head7, rows7, right=tuple(range(1, 10)), hot=hot7))],
              key=f"<b>开盘跟跌各阶段都一样，盘中走势完全不同。</b>上证低开幅度上升期 {f(up['gap'])}、震荡期 {f(sw['gap'])}、下行期 {f(dn['gap'])}，没有差别（p ≥ {min(bt['sh000001']['上升_震荡']['gap'], bt['sh000001']['下行_震荡']['gap']):.2f}）；"
                  f"但上升期开盘后平均拉回 {f(up['intra'])}、低开后 {up['red']:.0f}% 收盘翻红，比平静日的低开还容易翻红；震荡期、下行期盘中基本不动，翻红只有 {sw['red']:.0f}%、{dn['red']:.0f}%，收盘保持下跌。上升期和其他两个阶段的盘中差别显著（上证 p = {bt['sh000001']['上升_震荡']['intra']:.3f}）。",
              src=f"数据：2024-10-11 至 {R2['asof']}，按指定的行情阶段（上升期 = 2025.4.8~11.13、2026.3.24~5.13；震荡期 = 2024.10.11~2025.4.7、2025.11.14~2026.3.23；下行期 = 2026.5.14 起），「此前」= 2023-01 至 2024-09；翻红 = 开盘低于前收、收盘高于前收；平静日 = 美股没有涨跌超 1% 的日子。{SRC}")

    rows8 = []
    for k in ["r1", "r2", "r3", "r4", "r5"]:
        r = [stage_label(k)]
        for c in ("sh000001", "sz399006"):
            s = R2["by"][k]["d1"][c]
            r += [str(s["n"]), pc(s["gap"]), pc(s["intra"]), pc(s["ret"]), pr(s["red"])]
        rows8.append(r)
    s8 = dict(id="q8", blocks=[("table", table(["阶段"] + sum([[f"{N[c][:2]} 次数", f"{N[c][:2]}开盘", f"{N[c][:2]}盘中", f"{N[c][:2]}收盘", f"{N[c][:2]}翻红"] for c in ("sh000001", "sz399006")], []), rows8, right=tuple(range(1, 11))))],
              key=f"<b>两个震荡期、两个上升期各自一致。</b>震荡期①②上证收盘 {f(R2['by']['r1']['d1']['sh000001']['ret'])}、{f(R2['by']['r3']['d1']['sh000001']['ret'])}；上升期①盘中 {f(R2['by']['r2']['d1']['sh000001']['intra'])}、收盘转涨，上升期②只遇到 {R2['by']['r4']['d1']['sh000001']['n']} 次，两次都翻红。下行期最像震荡期，创业板指、科创综指开盘后最多再跌 {f(g2('下行', 'd1', 'sz399006')['lo'])}、{f(g2('下行', 'd1', 'sh000680')['lo'])}，波动最大。",
              src=f"数据：同上，按每个阶段分别统计美股跌超 1% 的 A 股交易日。{SRC}")

    rows9 = []
    for sk, sn in STG:
        r = [sn, str(g2(sk, "d2", "sh000001")["n"])]
        for c in N:
            s = g2(sk, "d2", c); r += [pc(s["gap"]), pc(s["intra"]), pc(s["ret"]), pr(s["red"])]
        rows9.append(r)
    u2 = g2("上升", "d2", "sh000001"); z2 = g2("震荡", "d2", "sh000001")
    s9 = dict(id="q9", blocks=[("table", table(["阶段", "次数"] + sum([[f"{N[c][:2]}开盘", f"{N[c][:2]}盘中", f"{N[c][:2]}收盘", f"{N[c][:2]}翻红"] for c in N], []), rows9, right=tuple(range(1, 14))))],
              key=f"<b>美股跌超 2% 时差别更大。</b>上升期 {u2['n']} 次上证全部低开、平均 {f(u2['gap'])}，但盘中拉回 {f(u2['intra'])}，{u2['red']:.0f}% 翻红；震荡期 {z2['n']} 次盘中继续跌 {f(z2['intra'])}，收盘 {f(z2['ret'])}、只有 {z2['red']:.0f}% 翻红。下行期在中间：盘中能拉回一部分，收盘仍跌。",
              src=f"数据：同上，美股（标普或纳指）隔夜跌超 2%。{SRC}")

    rows10 = []
    for sk, sn in STG + [("pre", "此前（参考）")]:
        r = [sn, str(g2(sk, "u1", "sh000001")["n"])]
        for c in N:
            s = g2(sk, "u1", c); r += [pc(s["gap"]), pc(s["intra"]), pc(s["ret"]), pr(s["green"])]
        rows10.append(r)
    du = g2("下行", "u1", "sz399006"); uu = g2("上升", "u1", "sh000001")
    s10 = dict(id="q10", blocks=[("table", table(["阶段", "次数"] + sum([[f"{N[c][:2]}开盘", f"{N[c][:2]}盘中", f"{N[c][:2]}收盘", f"{N[c][:2]}高开后翻绿"] for c in N], []), rows10, right=tuple(range(1, 14))))],
              key=f"<b>美股大涨在上升期、震荡期有用，下行期没用。</b>上升期美股涨超 1% 后上证收盘 {f(uu['ret'])}、高开后只有 {uu['green']:.0f}% 翻绿；下行期上证几乎不高开（{f(g2('下行', 'u1', 'sh000001')['gap'])}），创业板指高开 {f(du['gap'])} 后盘中回落 {f(du['intra'])}，收盘 {f(du['ret'])}，高开低走。",
              src=f"数据：同上，美股（标普或纳指）隔夜涨超 1% 且没有跌超 1%；翻绿 = 开盘高于前收、收盘低于前收。{SRC}")

    lst2 = [[e["d"], e["reg"], f(e["spx"]), f(e["ndx"])] + sum([[pc(e[c][0]), pc(e[c][1]), pc(e[c][2])] for c in N], []) for e in R2["list"]]
    s11 = dict(id="q11", blocks=[("table", table(["A 股日期", "阶段", "标普", "纳指"] + sum([[f"{N[c][:2]}开盘", f"{N[c][:2]}盘中", f"{N[c][:2]}收盘"] for c in N], []), lst2, right=tuple(range(2, 13))))],
               key=f"<b>共 {len(lst2)} 天。</b>可按阶段对照每一次的开盘、盘中、收盘。",
               src=f"数据：2024-10-11 至 {R2['asof']} 美股（标普或纳指）隔夜跌超 1% 的 A 股交易日；盘中 = 收盘相对开盘。{SRC}")

    return dict(
        concl=["美股隔夜大跌（标普或纳指跌超 1%）后，<mark>A 股第二天明显跟跌</mark>，三大指数都偏弱、跌多涨少。",
               "<mark>开盘跟跌在任何行情阶段都差不多</mark>，之后怎么走取决于阶段。",
               "<mark>上升期</mark>低开后盘中大多拉回，<mark>七成收盘翻红</mark>；<mark>震荡期、下行期</mark>低开后只有三成翻红，<mark>收盘保持下跌</mark>。",
               "美股跌得越多 A 股跟得越多；美股大涨时 A 股偏涨，但<mark>下行期高开容易回落</mark>。",
               "影响<mark>只有一天</mark>；2023 年以来每年都成立，2015~2022 年同样成立。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof'][:7]}；分阶段数据 2024-10-11 至 {R2['asof']}。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s7, s8, s9, s10, s11, s4, s5, s6], history=[("第1版（未分行情阶段）", "us-overnight-old1.html")])
