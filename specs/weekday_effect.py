import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\weekday\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
WD = ["周一", "周二", "周三", "周四", "周五"]
SRC = "来源：腾讯财经指数日线（科创综指 2020~2024 年用新浪回溯数据）；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
BASE, UP, DOWN, C3 = "#8B8F96", "#D55E00", "#009E73", ["#E69F00", "#CC79A7", "#6B4FBB"]


def f(x, d=2):
    return f"{x:+.{d}f}%"


def idx_table(o, lab="当天"):
    rows, hot = [], {}
    for i, w in enumerate(WD):
        r = [w]
        for j, c in enumerate(N):
            a = o[w]["idx"][c]
            r += [pc(a["mean"]), pp(a["up"], 0), f'{a["p"]:.3f}']
            if a["p"] < 0.05:
                hot[(i, 3 + 3 * j)] = "hot"
                hot[(i, 1 + 3 * j)] = "hot" if a["mean"] > a["b_mean"] else "cool"
        rows.append(r)
    head = ["星期"] + sum([[f"{N[c]}{lab}平均", "上涨概率", "p 值"] for c in N], [])
    return table(head, rows, right=tuple(range(1, 10)), hot=hot)


def spec():
    M, ex, gp, it, st, yy = R["main"], R["excl"], R["gap"], R["intra"], R["state"], R["year"]
    am = R["all_main"]; asof = R["asof"]
    mo, fr = M["周一"]["idx"]["sh000001"], M["周五"]["idx"]["sh000001"]
    mb, fb = M["周一"]["breadth"], M["周五"]["breadth"]
    up_mo, up_fr = st["上行"]["周一"]["sh000001"], st["上行"]["周五"]["sh000001"]
    n_days = sum(M[w]["idx"]["sh000001"]["n"] for w in WD)

    core = dict(h="周一到周五，上证指数的上涨概率", blocks=[("chart", "core", dict(
        type="bar", title="上证指数上涨概率：周一最高、周五最低（虚线 = 全部交易日）", unit="pct", d=0, labels=True, bw=56, cats=WD,
        series=[dict(name="上涨概率", values=[M[w]["idx"]["sh000001"]["up"] for w in WD],
                     colors=[UP if w == "周一" else (DOWN if w == "周五" else BASE) for w in WD])],
        baseLine=am["sh000001_up"], baseLabel=f"全部交易日 {am['sh000001_up']:.0f}%",
        extra=[[{"上证平均": f(M[w]["idx"]["sh000001"]["mean"]), "大跌概率": f"{M[w]['idx']['sh000001']['big']:.0f}%",
                 "p 值": M[w]["idx"]["sh000001"]["p"], "天数": M[w]["idx"]["sh000001"]["n"]} for w in WD]]))],
        key=f"<b>周一偏强、周五偏弱。</b>上证周一上涨概率 {mo['up']:.0f}%（其他日子 {mo['b_up']:.0f}%，p = {mo['p']:.3f}），周五 {fr['up']:.0f}%（其他日子 {fr['b_up']:.0f}%，p = {fr['p']:.3f}）；周二到周四和平时差不多。",
        src=f"数据：2023-01 至 {asof} 共 {n_days} 个交易日（不含 2024-09-24 至 10-14），每个星期几对比其余交易日；悬停看平均涨跌。{SRC}")

    kpis = [
        dict(k="周一 · 上证上涨概率", v=f"{mo['up']:.0f}%", s=f"其他日子 {mo['b_up']:.0f}%，平均 {f(mo['mean'])}（p = {mo['p']:.3f}）", cls="up"),
        dict(k="周一 · 上涨家数占比", v=f"{mb['ratio']:.0f}%", s=f"其他日子 {mb['b_ratio']:.0f}%（p = {mb['p']:.3f}）", cls="up"),
        dict(k="周五 · 上证上涨概率", v=f"{fr['up']:.0f}%", s=f"其他日子 {fr['b_up']:.0f}%，大跌概率 {fr['big']:.0f}%（平时 {fr['b_big']:.0f}%）", cls="down"),
        dict(k="上涨行情 · 周一上证", v=f(up_mo["mean"]), s=f"上涨概率 {up_mo['up']:.0f}%（p = {up_mo['p']:.3f}）", cls="up"),
        dict(k="上涨行情 · 周五上证", v=f(up_fr["mean"]), s=f"上涨概率 {up_fr['up']:.0f}%（p = {up_fr['p']:.3f}）", cls="down"),
    ]

    qs = [("q1", "周一到周五，三大指数和涨跌家数有没有差别？", "核心问题：确认哪一天偏强、哪一天偏弱，影响哪些指数。"),
          ("q2", "周一、周五的涨跌来自开盘跳空还是盘中？", "周末消息会体现在周一开盘；区分跳空和盘中，才知道强弱发生在什么时候。"),
          ("q3", "不同行情下有区别吗？", "看规律在上涨、震荡、下跌行情里是否都存在。"),
          ("q4", "每一年都一样吗？", "看规律是否稳定；2015~2022 年作参考。")]

    method = [("样本", f"主结论：2023-01 至 {asof}；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2025 年 1 月正式发布，2020 年起用回溯数据）。"),
              ("不含 2024-09-24 至 10-14", "这段时间稳市场政策集中出台，单日涨跌幅远超平常，不计入样本。"),
              ("对照", "某个星期几 vs 其余所有交易日。大跌 = 当天跌超 1%。"),
              ("跳空 / 盘中", "跳空 = 前一天收盘到当天开盘；盘中 = 当天开盘到收盘；两者合起来是全天涨跌。"),
              ("行情状态", "按前一天收盘时上证指数和 60 日均线判断：在均线上方且均线比 20 天前高 = 上涨行情；在均线下方且均线比 20 天前低 = 下跌行情；其余 = 震荡。"),
              ("上涨 / 下跌家数", "全部 A 股当天前复权涨跌 > 0 记上涨、< 0 记下跌；上涨家数占比 = 上涨 ÷（上涨 + 下跌）。家数从 2021-11 开始，只含现在仍上市的股票。"),
              ("显著性", "Mann-Whitney 检验，p < 0.05 视为显著，红底标出；五天整体差异用 Kruskal-Wallis 检验。")]

    def brow(w):
        b = M[w]["breadth"]
        return [w, b["n"], f'<span class="num">{b["up"]}</span>', f'<span class="num">{b["down"]}</span>', pp(b["ratio"]), pp(b["weak"], 0), f'{b["p"]:.3f}']
    s1 = dict(id="q1", blocks=[("chart", "c1", dict(
        type="bar", title="三大指数各星期几的平均涨跌", unit="ret", d=2, labels=False, cats=WD,
        series=[dict(name=N[c], color=C3[i], values=[M[w]["idx"][c]["mean"] for w in WD]) for i, c in enumerate(N)],
        extra=[[{"上涨概率": f"{M[w]['idx'][c]['up']:.0f}%", "p 值": M[w]["idx"][c]["p"]} for w in WD] for c in N])),
        ("table", idx_table(M)),
        ("table", table(["星期", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "p 值"], [brow(w) for w in WD],
                        right=(1, 2, 3, 4, 5, 6), hot={(0, 4): "hot", (0, 6): "hot"}))],
        key=f"<b>只有上证指数有星期效应。</b>上证五天整体差异 p = {R['kw']['sh000001']:.3f}；创业板指 p = {R['kw']['sz399006']:.2f}、科创综指 p = {R['kw']['sh000680']:.2f}，没有规律。周一上涨家数占比 {mb['ratio']:.0f}%，是五天里唯一明显高于平时的一天。",
        src=f"数据：2023-01 至 {asof}（不含 2024-09-24 至 10-14）。{SRC}")

    s2 = dict(id="q2", blocks=[("chart", "c2", dict(
        type="bar", title="上证指数各星期几的平均涨跌：跳空 vs 盘中", unit="ret", d=2, labels=True, cats=WD,
        series=[dict(name="跳空（昨收 → 今开）", color="#56B4E9", values=[gp[w]["idx"]["sh000001"]["mean"] for w in WD]),
                dict(name="盘中（今开 → 今收）", color="#0072B2", values=[it[w]["idx"]["sh000001"]["mean"] for w in WD])],
        extra=[[{"高开概率": f"{gp[w]['idx']['sh000001']['up']:.0f}%", "p 值": gp[w]["idx"]["sh000001"]["p"]} for w in WD],
               [{"盘中上涨概率": f"{it[w]['idx']['sh000001']['up']:.0f}%", "p 值": it[w]["idx"]["sh000001"]["p"]} for w in WD]])),
        ("table", table(["", "周一跳空", "周一盘中", "周五跳空", "周五盘中"],
                        [[N[c], f'{pc(gp["周一"]["idx"][c]["mean"])}（{gp["周一"]["idx"][c]["p"]:.2f}）', f'{pc(it["周一"]["idx"][c]["mean"])}（{it["周一"]["idx"][c]["p"]:.2f}）',
                          f'{pc(gp["周五"]["idx"][c]["mean"])}（{gp["周五"]["idx"][c]["p"]:.2f}）', f'{pc(it["周五"]["idx"][c]["mean"])}（{it["周五"]["idx"][c]["p"]:.2f}）'] for c in N],
                        right=(1, 2, 3, 4), hot={(0, 2): "hot"}))],
        key=f"<b>周一的强势在盘中。</b>上证周一跳空平均 {f(gp['周一']['idx']['sh000001']['mean'])}，和其他日子一样；盘中平均 {f(it['周一']['idx']['sh000001']['mean'])}、上涨概率 {it['周一']['idx']['sh000001']['up']:.0f}%（其他日子 {f(it['周一']['idx']['sh000001']['b_mean'])}、{it['周一']['idx']['sh000001']['b_up']:.0f}%，p = {it['周一']['idx']['sh000001']['p']:.3f}）。周五跳空、盘中都略弱，单看都不显著。",
        src=f"数据：2023-01 至 {asof}（不含 2024-09-24 至 10-14）；括号内为 p 值。{SRC}")

    SS = ["上行", "震荡", "下行"]; SL = {"上行": "上涨行情", "震荡": "震荡行情", "下行": "下跌行情"}
    hot3 = {}
    rows3 = []
    for i, s_ in enumerate(SS):
        r = [SL[s_], st[s_]["n"]]
        for j, w in enumerate(WD):
            a = st[s_][w]["sh000001"]
            r.append(f'{pc(a["mean"])} / {a["up"]:.0f}%')
            if a["p"] < 0.05:
                hot3[(i, 2 + j)] = "hot" if a["mean"] > a["b_mean"] else "cool"
        rows3.append(r)
    s3 = dict(id="q3", blocks=[("chart", "c3", dict(
        type="bar", title="上证指数各星期几的平均涨跌：按行情状态", unit="ret", d=2, labels=False, cats=WD,
        series=[dict(name=SL[s_], color=c, values=[st[s_][w]["sh000001"]["mean"] for w in WD]) for s_, c in zip(SS, [UP, BASE, DOWN])],
        extra=[[{"上涨概率": f"{st[s_][w]['sh000001']['up']:.0f}%", "p 值": st[s_][w]["sh000001"]["p"], "天数": st[s_][w]["sh000001"]["n"]} for w in WD] for s_ in SS])),
        ("table", table(["行情", "天数"] + [f"{w}（平均 / 上涨概率）" for w in WD], rows3, right=tuple(range(1, 7)), hot=hot3)),
        ("table", table(["上涨行情", "周一平均", "周一上涨概率", "p 值", "周五平均", "周五上涨概率", "p 值"],
                        [[N[c], pc(st["上行"]["周一"][c]["mean"]), pp(st["上行"]["周一"][c]["up"], 0), f'{st["上行"]["周一"][c]["p"]:.3f}',
                          pc(st["上行"]["周五"][c]["mean"]), pp(st["上行"]["周五"][c]["up"], 0), f'{st["上行"]["周五"][c]["p"]:.3f}'] for c in N],
                        right=(1, 2, 3, 4, 5, 6), hot={(0, 3): "hot", (1, 3): "hot", (2, 3): "hot", (0, 6): "hot", (1, 6): "hot"}))],
        key=f"<b>星期效应只在上涨行情里。</b>上涨行情里周一上证平均 {f(up_mo['mean'])}、上涨概率 {up_mo['up']:.0f}%，创业板指、科创综指周一也明显偏强；周五上证 {f(up_fr['mean'])}、上涨概率 {up_fr['up']:.0f}%，创业板指同样偏弱。震荡、下跌行情里五天没有差别。",
        src=f"数据：2023-01 至 {asof}（不含 2024-09-24 至 10-14），行情状态按前一天收盘判断；格子内为平均涨跌 / 上涨概率。{SRC}")

    ys = [str(y) for y in range(2015, 2027)]
    s4 = dict(id="q4", blocks=[("chart", "c4", dict(
        type="bar", title="每年周一、周五的上证平均涨跌", unit="ret", d=2, cats=ys,
        series=[dict(name="周一", color=UP, values=[yy[y]["周一"]["sh000001"] for y in ys]), dict(name="周五", color=DOWN, values=[yy[y]["周五"]["sh000001"] for y in ys])],
        extra=[[{"上涨概率": f"{yy[y]['周一']['up']}%"} for y in ys], [{"上涨概率": f"{yy[y]['周五']['up']}%"} for y in ys]])),
        ("table", table(["年份"] + WD, [[y + ("（参考）" if int(y) < 2023 else "")] + [pc(yy[y][w]["sh000001"]) for w in WD] for y in ys], right=(1, 2, 3, 4, 5))),
        ("table", idx_table(R["ref"]))],
        key=f"<b>周五偏弱每年都在，周一偏强大多数年份在。</b>2023~2026 年周五上证平均每年都是负的；周一 4 年里 3 年为正。2015~2022 年规律不同：周二最强（上证上涨概率 {R['ref']['周二']['idx']['sh000001']['up']:.0f}%，p = {R['ref']['周二']['idx']['sh000001']['p']:.3f}），周一也偏强（{R['ref']['周一']['idx']['sh000001']['up']:.0f}%，p = {R['ref']['周一']['idx']['sh000001']['p']:.3f}），周五不弱。",
        src=f"数据：按年为 2015 年起（2024 年不含 9-24 至 10-14）；第三张表为 2015~2022 年参考。{SRC}")

    th, th_x = M["周四"], ex["周四"]
    exr = table(["检验过的因素", "结果", "结论"], [
        ["节前最后一天、节后第一天", f"去掉后周一上证上涨概率 {ex['周一']['idx']['sh000001']['up']:.0f}%（p = {ex['周一']['idx']['sh000001']['p']:.3f}），周五 {ex['周五']['idx']['sh000001']['up']:.0f}%（p = {ex['周五']['idx']['sh000001']['p']:.3f}）", "结论不变"],
        ["「黑色星期四」", f"周四上证平均 {f(th['idx']['sh000001']['mean'])}、跌多涨少的天数 {th['breadth']['weak']:.0f}%；去掉股指期货交割日前一天后 {f(th_x['idx']['sh000001']['mean'])}、上涨概率 {th_x['idx']['sh000001']['up']:.0f}%", "周四本身不弱"],
        ["周一开盘跳空", f"周一上证跳空平均 {f(gp['周一']['idx']['sh000001']['mean'])}（p = {gp['周一']['idx']['sh000001']['p']:.2f}）", "和其他日子一样"],
        ["2024-09-24 至 10-14", f"计入后周一上证上涨概率 {R['shock_incl']['周一']['idx']['sh000001']['up']:.0f}%（p = {R['shock_incl']['周一']['idx']['sh000001']['p']:.3f}），周五 p = {R['shock_incl']['周五']['idx']['sh000001']['p']:.3f}", "结论不变"],
    ])
    s5 = dict(id="ex", q="排除的因素", blocks=[("table", exr)], src=f"数据：2023-01 至 {asof}；节假日前后 {R['excl_n']['hol']} 天、交割日前一天 {R['excl_n']['t1']} 天。{SRC}")

    return dict(
        concl=["<mark>上证指数周一偏强、周五偏弱</mark>，「黑色星期一」不成立；<mark>创业板指、科创综指没有星期效应</mark>。",
               "周一的强势发生在<mark>盘中</mark>，不在开盘跳空。",
               "星期效应<mark>只出现在上涨行情里</mark>，震荡、下跌行情里五天没有差别。",
               "<mark>周四本身不弱</mark>，偏弱的只是股指期货交割日前一天。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {asof}（不含 2024-09-24 至 10-14）；其他日子 = 其余交易日。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5], history=[])
