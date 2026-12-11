import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\fomc\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
SRC = "来源：美联储官网议息日程（federalreserve.gov）、FRED 联邦基金利率目标上限与标普 500；腾讯财经指数日线（科创综指 2020~2024 年用新浪回溯数据）；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
BASE, UP, DOWN, C3 = "#8B8F96", "#D55E00", "#009E73", ["#E69F00", "#CC79A7", "#6B4FBB"]
ST = lambda t, good=False: f'<span class="st"{" style=\"background:var(--good-bg);color:var(--good)\"" if good else ""}>{t}</span>'


def f(x, d=2):
    return f"{x:+.{d}f}%"


def irow(lab, o, keys=N):
    r = [lab]
    for c in keys:
        a = o[c]
        r += ["—", "—", "—"] if not a else [pc(a["mean"]), f'{pp(a["up"], 0)} <span class="lbl">/ {a["b_up"]:.0f}%</span>', f'{a["p"]:.3f}']
    return r


def ihot(rows_o):
    h = {}
    for i, o in enumerate(rows_o):
        for j, c in enumerate(N):
            a = o[c]
            if a and a["p"] < 0.05:
                h[(i, 3 + 3 * j)] = "hot"; h[(i, 2 + 3 * j)] = "cool" if a["mean"] < a["b_mean"] else "hot"
    return h


HEAD = ["", *sum([[f"{N[c]}平均", "上涨概率 / 平时", "p 值"] for c in N], [])]


def spec():
    M, asof = R["main"], R["asof"]
    sh, cy, kc, b = M["sh000001"], M["sz399006"], M["sh000680"], M["breadth"]
    ev = [e for e in R["events"] if e["cn"] >= "2023"]
    gi, it = R["gap"], R["intra"]
    nt, nti = R["no_t1"], R["no_t1_in"]
    pre = R["pre"]["sh000001"]

    lab = [e["cn"][2:7] for e in ev]
    core = dict(h="2023 年以来 32 次议息，结果公布后第一个 A 股交易日上证指数涨跌", blocks=[("chart", "core", dict(
        type="bar", title=f"上证指数次日涨跌：32 次里只有 {sum(e['sh000001'] > 0 for e in ev)} 次上涨", unit="ret", d=2, labels=False, cats=lab,
        series=[dict(name="上证指数次日涨跌", values=[e["sh000001"] for e in ev], colors=[UP if e["sh000001"] > 0 else DOWN for e in ev])],
        extra=[[{"美国公布日": e["us"], "决定": e["act"] + (f" {abs(e['bp'])}bp" if e["bp"] else ""), "美股当晚": f(e["spx"]) if e["spx"] is not None else "—",
                 "创业板指": f(e["sz399006"]), "科创综指": f(e["sh000680"]), "上涨家数占比": f"{e['ratio']:.0f}%" if e["ratio"] is not None else "—",
                 "交割日前一天": "是" if e["t1"] else "否"} for e in ev]])),
        ("table", table(["美国公布日", "A 股次日", "决定", "美股当晚", "上证指数", "创业板指", "科创综指", "上涨家数占比", "交割日前一天", "再下一日上证", "再下一日创业板"],
                        [[e["us"], e["cn"], ST(e["act"] + (f" {abs(e['bp'])}bp" if e["bp"] else "")), pc(e["spx"]), pc(e["sh000001"]), pc(e["sz399006"]), pc(e["sh000680"]),
                          pp(e["ratio"], 0), "是" if e["t1"] else "", pc(e["sh000001_2"]), pc(e["sz399006_2"])] for e in reversed(ev)], right=(3, 4, 5, 6, 7, 9, 10)))],
        key=f"<b>议息次日上证指数明显偏弱。</b>平均 {f(sh['mean'])}，上涨概率 {sh['up']:.0f}%（平时 {sh['b_up']:.0f}%，p = {sh['p']:.3f}）；创业板指上涨概率 {cy['up']:.0f}%（平时 {cy['b_up']:.0f}%）；上涨家数占比 {b['ratio']:.0f}%（平时 {b['b_ratio']:.0f}%）。",
        src=f"数据：2023-01 至 {asof} 共 {R['n_main']} 次美联储议息（美东 14:00 公布，北京时间次日凌晨 2~3 点），A 股次日 = 公布后第一个 A 股交易日；悬停看决定、美股当晚和其他指数。{SRC}")

    kpis = [
        dict(k="议息次日 · 上证上涨概率", v=f"{sh['up']:.0f}%", s=f"平时 {sh['b_up']:.0f}%，平均 {f(sh['mean'])}（p = {sh['p']:.3f}）", cls="down"),
        dict(k="议息次日 · 上证盘中上涨概率", v=f"{it['sh000001']['up']:.0f}%", s=f"平时 {it['sh000001']['b_up']:.0f}%（p = {it['sh000001']['p']:.3f}）；开盘跳空和平时一样", cls="down"),
        dict(k="不含交割日前一天 · 创业板盘中", v=f"{nti['sz399006']['up']:.0f}%", s=f"上涨概率，平时 {nti['sz399006']['b_up']:.0f}%，平均 {f(nti['sz399006']['mean'])}（p = {nti['sz399006']['p']:.3f}）", cls="down"),
        dict(k="议息次日 · 上涨家数占比", v=f"{b['ratio']:.0f}%", s=f"平时 {b['b_ratio']:.0f}%（p = {b['p']:.3f}）", cls="down"),
        dict(k="再下一日 · 上证平均波动", v=f"{R['d2']['sh000001']['absm']:.2f}%", s=f"平时 {R['d2']['sh000001']['b_absm']:.2f}%（p = {R['d2']['sh000001']['p_abs']:.3f}）；涨跌方向和平时一样"),
        dict(k="再下一日 · 上涨行情里上证", v=f"{R['d2_state']['上行']['sh000001']['up']:.0f}%", s=f"上涨概率，平时 {R['d2_state']['上行']['sh000001']['b_up']:.0f}%（p = {R['d2_state']['上行']['sh000001']['p']:.3f}）", cls="down"),
        dict(k="公布前一天 · 上证上涨概率", v=f"{pre['up']:.0f}%", s=f"平时 {pre['b_up']:.0f}%，平均 {f(pre['mean'])}（p = {pre['p']:.3f}）", cls="up"),
    ]

    qs = [("q1", "议息次日，三大指数和涨跌家数和平时有没有差别？", "核心问题：确认次日是否偏弱、影响哪些指数。"),
          ("q2", "弱在开盘跳空还是盘中？", "议息结果在 A 股开盘前就已公布；区分跳空和盘中，才知道市场是一开盘就反应，还是白天慢慢走弱。"),
          ("q3", "是不是周四、交割日前一天造成的？", "议息次日大多是周四，部分恰好是股指期货交割日前一天（已知偏弱的日子），需要排除。"),
          ("q4", "公布前一天、之后几天怎么样？", "看是「会前涨、会后跌」，还是弱势会持续。"),
          ("q7", "再下一个交易日（议息后第二个 A 股交易日）怎么样？", "看次日之后市场是继续走弱、反弹，还是恢复正常，以及受什么条件影响。"),
          ("q5", "和美联储的决定、美股当晚涨跌有关吗？", "看偏弱是不是由加息、降息或美股下跌带来的。"),
          ("q6", "不同行情、不同年份都一样吗？", "看规律是否稳定；2015~2022 年作参考。")]

    method = [("样本", f"主结论：2023-01 至 {asof} 共 {R['n_main']} 次议息；参考：2015~2022 年 {R['n_ref']} 次（含 2020 年 3 月两次紧急降息）。"),
              ("议息次日", "美联储在美东时间会议第二天 14:00 公布决定，北京时间已是次日凌晨；公布后第一个 A 股交易日为「议息次日」，第二个为「再下一日」，公布前最后一个 A 股交易日为「公布前一天」。"),
              ("波动", "当天涨跌幅的绝对值（不管涨跌，幅度有多大）；平均波动越大，行情越剧烈。"),
              ("不含 2024-09-24 至 10-14", "这段时间稳市场政策集中出台，单日涨跌幅远超平常，不计入样本（期间有 1 次议息次日）。"),
              ("对照", "议息次日 vs 其余所有交易日（平时）。大跌 = 当天跌超 1%。"),
              ("决定", "按 FRED 联邦基金利率目标上限在公布前后的变化分为加息、降息、不变；3、6、9、12 月的例会同时公布点阵图（官员利率预测）。"),
              ("美股当晚", "标普 500 在议息公布当天（美东）的收盘涨跌，A 股次日开盘前已知。"),
              ("跳空 / 盘中", "跳空 = 前一天收盘到当天开盘；盘中 = 当天开盘到收盘。"),
              ("行情状态", "按前一天收盘时上证指数和 60 日均线判断：在均线上方且均线比 20 天前高 = 上涨行情；在均线下方且均线比 20 天前低 = 下跌行情；其余 = 震荡。"),
              ("上涨 / 下跌家数", "全部 A 股当天前复权涨跌 > 0 记上涨、< 0 记下跌；上涨家数占比 = 上涨 ÷（上涨 + 下跌）。家数从 2021-11 开始。"),
              ("显著性", "Mann-Whitney 检验，p < 0.05 视为显著，红底标出。")]

    s1 = dict(id="q1", blocks=[("chart", "c1", dict(
        type="bar", title="议息次日 vs 平时：三大指数上涨概率", unit="pct", d=0, labels=True, cats=[N[c] for c in N],
        series=[dict(name="议息次日", color=DOWN, values=[M[c]["up"] for c in N]), dict(name="平时", color=BASE, values=[M[c]["b_up"] for c in N])],
        extra=[[{"平均涨跌": f(M[c]["mean"]), "大跌概率": f"{M[c]['big']:.0f}%", "p 值": M[c]["p"]} for c in N],
               [{"平均涨跌": f(M[c]["b_mean"]), "大跌概率": f"{M[c]['b_big']:.0f}%"} for c in N]])),
        ("table", table(HEAD, [irow("议息次日", M)], right=tuple(range(1, 10)), hot=ihot([M]))),
        ("table", table(["", "上涨家数占比", "平时", "跌多于涨的天数", "平时", "p 值"],
                        [["议息次日", pp(b["ratio"]), pp(b["b_ratio"]), pp(b["weak"], 0), pp(b["b_weak"], 0), f'{b["p"]:.3f}']], right=(1, 2, 3, 4, 5))),
        ("table", table(["", "议息次日平均波动", "平时", "p 值"], [[N[c], pp(M[c]["absm"], 2), pp(M[c]["b_absm"], 2), f'{M[c]["p_abs"]:.2f}'] for c in N], right=(1, 2, 3)))],
        key=f"<b>上证指数明显偏弱，创业板指方向一致，科创综指不明显。</b>上证上涨概率 {sh['up']:.0f}%（平时 {sh['b_up']:.0f}%，p = {sh['p']:.3f}），创业板指 {cy['up']:.0f}%（平时 {cy['b_up']:.0f}%，p = {cy['p']:.2f}）；跌多于涨的天数 {b['weak']:.0f}%（平时 {b['b_weak']:.0f}%）。涨跌幅度（波动）和平时一样，不是大起大落，而是小幅偏跌。",
        src=f"数据：2023-01 至 {asof}，议息次日 {R['n_main']} 天 vs 其余交易日（不含 2024-09-24 至 10-14）；平均波动 = 涨跌幅绝对值的平均。{SRC}")

    s2 = dict(id="q2", blocks=[("chart", "c2", dict(
        type="bar", title="议息次日的平均涨跌：开盘跳空 vs 盘中", unit="ret", d=2, labels=True, cats=[N[c] for c in N],
        series=[dict(name="跳空（昨收 → 今开）", color="#56B4E9", values=[gi[c]["mean"] for c in N]), dict(name="盘中（今开 → 今收）", color="#0072B2", values=[it[c]["mean"] for c in N])],
        extra=[[{"高开概率": f"{gi[c]['up']:.0f}%", "平时": f"{gi[c]['b_up']:.0f}%", "p 值": gi[c]["p"]} for c in N],
               [{"盘中上涨概率": f"{it[c]['up']:.0f}%", "平时": f"{it[c]['b_up']:.0f}%", "p 值": it[c]["p"]} for c in N]])),
        ("table", table(HEAD, [irow("开盘跳空", gi), irow("盘中", it)], right=tuple(range(1, 10)), hot=ihot([gi, it])))],
        key=f"<b>开盘正常，弱在盘中。</b>上证跳空平均 {f(gi['sh000001']['mean'])}，和平时一样；盘中平均 {f(it['sh000001']['mean'])}、上涨概率 {it['sh000001']['up']:.0f}%（平时 {it['sh000001']['b_up']:.0f}%，p = {it['sh000001']['p']:.3f}）；创业板指盘中上涨概率 {it['sz399006']['up']:.0f}%（p = {it['sz399006']['p']:.3f}）。",
        src=f"数据：2023-01 至 {asof}，议息次日 {R['n_main']} 天 vs 其余交易日；格子内为上涨（高开）概率 / 平时。{SRC}")

    th, ov = R["vs_thu"], R["t1_overlap"]
    s3 = dict(id="q3", blocks=[("table", table(HEAD, [irow(f"对比其他周四（议息次日是周四的 {R['n_thu']} 次）", th), irow(f"不含交割日前一天（剩 {nt['sh000001']['n']} 次）· 全天", nt),
                                                     irow("不含交割日前一天 · 盘中", nti)], right=tuple(range(1, 10)), hot=ihot([th, nt, nti])))],
        key=f"<b>不是周四或交割日前一天造成的。</b>和其他周四比，上证上涨概率 {th['sh000001']['up']:.0f}% vs {th['sh000001']['b_up']:.0f}%（p = {th['sh000001']['p']:.3f}）。{R['n_t1']} 次议息次日恰好是股指期货交割日前一天（上证平均 {f(ov['mean'])}）；去掉后全天偏弱仍在但不再显著（上证 p = {nt['sh000001']['p']:.3f}、创业板指 p = {nt['sz399006']['p']:.3f}），盘中偏弱依然显著：上证盘中上涨概率 {nti['sh000001']['up']:.0f}%（p = {nti['sh000001']['p']:.3f}），创业板指 {nti['sz399006']['up']:.0f}%（p = {nti['sz399006']['p']:.3f}）。",
        src=f"数据：2023-01 至 {asof}；交割日前一天 = 每月第三个周五（遇休市顺延）的前一个交易日；平时 = 同样不含交割日前一天的其余交易日。{SRC}")

    af, pr_ = R["after"], R["pre"]
    s4 = dict(id="q4", blocks=[("chart", "c4", dict(
        type="bar", title="上证指数：公布前一天、议息次日、之后几天的累计涨跌", unit="ret", d=2, labels=True,
        cats=["公布前一天", "次日", "次日起 2 天", "次日起 3 天", "次日起 5 天"],
        series=[dict(name="议息", values=[pr_["sh000001"]["mean"]] + [af[k]["mean"] for k in ["1", "2", "3", "5"]],
                     colors=[UP] + [DOWN if af[k]["mean"] < 0 else UP for k in ["1", "2", "3", "5"]]),
                dict(name="平时", color=BASE, values=[pr_["sh000001"]["b_mean"]] + [af[k]["b_mean"] for k in ["1", "2", "3", "5"]])],
        extra=[[{"上涨概率": f"{pr_['sh000001']['up']:.0f}%", "p 值": pr_["sh000001"]["p"]}] + [{"上涨概率": f"{af[k]['up']:.0f}%", "p 值": af[k]["p"]} for k in ["1", "2", "3", "5"]],
               [{"上涨概率": f"{pr_['sh000001']['b_up']:.0f}%"}] + [{"上涨概率": f"{af[k]['b_up']:.0f}%"} for k in ["1", "2", "3", "5"]]])),
        ("table", table(HEAD, [irow("公布前一天", R["pre"]), irow("公布前一天（2015~2022 参考）", R["pre_ref"])], right=tuple(range(1, 10)), hot=ihot([R["pre"], R["pre_ref"]])))],
        key=f"<b>会前偏涨、会后偏跌。</b>公布前一天上证平均 {f(pre['mean'])}、上涨概率 {pre['up']:.0f}%（平时 {pre['b_up']:.0f}%，p = {pre['p']:.3f}）；次日起 3 天累计 {f(af['3']['mean'])}（p = {af['3']['p']:.2f}），5 天累计 {f(af['5']['mean'])}，回到平常。2015~2022 年公布前一天没有偏涨。",
        src=f"数据：2023-01 至 {asof}；累计涨跌从公布前一天收盘算起；平时 = 同样天数、窗口里不含议息次日的其余交易日；公布前一天 = 美国公布当天（北京时间白天），A 股收盘时结果还未公布。{SRC}")


    SL = {"上行": "上涨行情", "震荡": "震荡行情", "下行": "下跌行情"}
    D2, D2g, D2i, D2r, D2x = R["d2"], R["d2_gap"], R["d2_in"], R["d2_ref"], R["d2_nodeliv"]
    d2s, d2p, d2a = R["d2_state"], R["d2_spx"], R["d2_after"]
    def vrow(lab, o):
        r = [lab]
        for c in N:
            a = o[c]; r += [pp(a["absm"], 2), pp(a["b_absm"], 2), f'{a["p_abs"]:.3f}', pp(a["big"], 0), pp(a["bigup"], 0)]
        return r
    def vhot(os_):
        h = {}
        for i, o in enumerate(os_):
            for j, c in enumerate(N):
                if o[c]["p_abs"] < 0.05:
                    h[(i, 1 + 5 * j)] = "hot"; h[(i, 3 + 5 * j)] = "hot"
        return h
    VH = [""] + sum([[f"{N[c]}平均波动", "平时", "p 值", "大跌概率", "大涨概率"] for c in N], [])
    s7b = dict(id="q7", blocks=[("chart", "c7", dict(
        type="bar", title="平均波动：议息次日 vs 再下一日 vs 平时", unit="pct", d=2, labels=True, cats=[N[c] for c in N],
        series=[dict(name="议息次日", color=DOWN, values=[M[c]["absm"] for c in N]), dict(name="再下一日", color="#0072B2", values=[D2[c]["absm"] for c in N]),
                dict(name="平时", color=BASE, values=[D2[c]["b_absm"] for c in N])],
        extra=[[{"平均涨跌": f(M[c]["mean"]), "上涨概率": f"{M[c]['up']:.0f}%"} for c in N], [{"平均涨跌": f(D2[c]["mean"]), "上涨概率": f"{D2[c]['up']:.0f}%", "大跌概率": f"{D2[c]['big']:.0f}%", "大涨概率": f"{D2[c]['bigup']:.0f}%", "p 值": D2[c]["p_abs"]} for c in N],
               [{"大跌概率": f"{D2[c]['b_big']:.0f}%", "大涨概率": f"{D2[c]['b_bigup']:.0f}%"} for c in N]])),
        ("table", table(HEAD, [irow("再下一日 · 全天", D2), irow("再下一日 · 开盘跳空", D2g), irow("再下一日 · 盘中", D2i), irow(f"2015~2022 参考（{D2r['sh000001']['n']} 次）", D2r)],
                        right=tuple(range(1, 10)), hot=ihot([D2, D2g, D2i, D2r]))),
        ("table", table(VH, [vrow(f"再下一日（{D2['sh000001']['n']} 次）", D2), vrow(f"不含交割日及前一天（{D2x['sh000001']['n']} 次）", D2x)], right=tuple(range(1, 16)), hot=vhot([D2, D2x]))),
        ("chart", "c7b", dict(
        type="bar", title="上证指数再下一日上涨概率：按行情状态、美股当晚涨跌（虚线 = 平时）", unit="pct", d=0, labels=True,
        cats=["上涨行情", "震荡行情", "下跌行情", "美股当晚涨", "美股当晚跌"],
        series=[dict(name="上涨概率", values=[d2s[s]["sh000001"]["up"] for s in SL] + [d2p[k]["sh000001"]["up"] for k in ["美股涨", "美股跌"]],
                     colors=[DOWN, UP, UP, DOWN, UP])],
        baseLine=D2["sh000001"]["b_up"], baseLabel=f"平时 {D2['sh000001']['b_up']:.0f}%",
        extra=[[{"平均": f(d2s[s]["sh000001"]["mean"]), "次数": d2s[s]["sh000001"]["n"], "p 值": d2s[s]["sh000001"]["p"]} for s in SL] + [{"平均": f(d2p[k]["sh000001"]["mean"]), "次数": d2p[k]["sh000001"]["n"], "p 值": d2p[k]["sh000001"]["p"]} for k in ["美股涨", "美股跌"]]])),
        ("table", table(HEAD, [irow(f"{SL[s]}（{d2s[s]['sh000001']['n']} 次）", d2s[s]) for s in SL] + [irow(f"美股当晚{k[2:]}（{d2p[k]['sh000001']['n']} 次）", d2p[k]) for k in ["美股涨", "美股跌"]]
                        + [irow(f"议息次日{k[2:]}了（{d2a[k]['sh000001']['n']} 次）", d2a[k]) for k in ["次日跌", "次日涨"]],
                        right=tuple(range(1, 10)), hot=ihot([d2s[s] for s in SL] + [d2p["美股涨"], d2p["美股跌"], d2a["次日跌"], d2a["次日涨"]])))],
        key=f"<b>再下一日不再偏弱，但波动变大，方向看行情。</b>上证平均 {f(D2['sh000001']['mean'])}、上涨概率 {D2['sh000001']['up']:.0f}%（平时 {D2['sh000001']['b_up']:.0f}%，p = {D2['sh000001']['p']:.2f}），涨跌家数和平时一样；平均波动 {D2['sh000001']['absm']:.2f}%（平时 {D2['sh000001']['b_absm']:.2f}%，p = {D2['sh000001']['p_abs']:.3f}），去掉交割日及前一天后更明显（p = {D2x['sh000001']['p_abs']:.3f}）。<b>上涨行情里继续偏弱</b>：上证上涨概率 {d2s['上行']['sh000001']['up']:.0f}%（p = {d2s['上行']['sh000001']['p']:.3f}）；下跌、震荡行情里偏涨但次数少。美股当晚跌的，再下一日创业板指反而偏涨（平均 {f(d2p['美股跌']['sz399006']['mean'])}，p = {d2p['美股跌']['sz399006']['p']:.3f}）。议息次日跌了，再下一日也没有明显反弹。",
        src=f"数据：2023-01 至 {asof}，再下一日 {D2['sh000001']['n']} 天（最近一次议息的再下一日还没到）vs 其余交易日；再下一日大多是周五（{R['d2_wd'].get('4', 0)} 次），其中 {R['d2_n_deliv']} 次是股指期货交割日；和其他周五比，上证上涨概率 {R['d2_vs_fri']['sh000001']['up']:.0f}% vs {R['d2_vs_fri']['sh000001']['b_up']:.0f}%（p = {R['d2_vs_fri']['sh000001']['p']:.2f}）。分组后次数少，单组 p 值仅作参考。{SRC}")
    ac, sp_, sep = R["act"], R["spx"], R["sep"]
    rows5 = [(f"加息（{ac['加息']['sh000001']['n']} 次）", ac["加息"]), (f"降息（{ac['降息']['sh000001']['n']} 次）", ac["降息"]), (f"不变（{ac['不变']['sh000001']['n']} 次）", ac["不变"]),
             (f"有点阵图（{sep['有点阵图']['sh000001']['n']} 次）", sep["有点阵图"]), (f"无点阵图（{sep['无点阵图']['sh000001']['n']} 次）", sep["无点阵图"]),
             (f"美股当晚涨（{sp_['美股涨']['sh000001']['n']} 次）", sp_["美股涨"]), (f"美股当晚跌（{sp_['美股跌']['sh000001']['n']} 次）", sp_["美股跌"])]
    s5 = dict(id="q5", blocks=[("chart", "c5", dict(
        type="bar", title="上证指数议息次日上涨概率：按决定、美股当晚涨跌（虚线 = 平时）", unit="pct", d=0, labels=True, cats=["加息", "降息", "不变", "美股涨", "美股跌"],
        series=[dict(name="上涨概率", values=[ac[a]["sh000001"]["up"] for a in ["加息", "降息", "不变"]] + [sp_[k]["sh000001"]["up"] for k in ["美股涨", "美股跌"]], color=DOWN)],
        baseLine=sh["b_up"], baseLabel=f"平时 {sh['b_up']:.0f}%",
        extra=[[{"平均": f(ac[a]["sh000001"]["mean"]), "次数": ac[a]["sh000001"]["n"]} for a in ["加息", "降息", "不变"]] + [{"平均": f(sp_[k]["sh000001"]["mean"]), "次数": sp_[k]["sh000001"]["n"]} for k in ["美股涨", "美股跌"]]])),
        ("table", table(HEAD, [irow(l, o) for l, o in rows5], right=tuple(range(1, 10)), hot=ihot([o for _, o in rows5])))],
        key=f"<b>不管加息、降息还是不变，不管美股当晚涨还是跌，次日都偏弱。</b>降息后上证上涨概率 {ac['降息']['sh000001']['up']:.0f}%、不变 {ac['不变']['sh000001']['up']:.0f}%；美股当晚上涨时上证次日也只有 {sp_['美股涨']['sh000001']['up']:.0f}% 上涨。平时美股涨跌和 A 股次日有一定同向（相关系数 {R['corr']['all']:.2f}），议息那晚几乎没有关系（{R['corr']['fomc']:.2f}）。",
        src=f"数据：2023-01 至 {asof}；分组后样本较少，单组 p 值仅作参考；相关系数用 2023 年以来 {R['corr']['n_all']} 个美股交易日。{SRC}")

    yy, sta = R["year"], R["state"]
    ys = [y for y in yy]
    s6 = dict(id="q6", blocks=[("chart", "c6", dict(
        type="bar", title="每年议息次日上证指数平均涨跌", unit="ret", d=2, labels=False, cats=ys,
        series=[dict(name="上证指数", values=[yy[y]["sh000001"] for y in ys], colors=[UP if yy[y]["sh000001"] > 0 else DOWN for y in ys])],
        extra=[[{"上涨概率": f"{yy[y]['up']}%", "次数": yy[y]["n"], "当年决定": yy[y]["acts"]} for y in ys]])),
        ("table", table(HEAD, [irow(f"{SL[s]}（{sta[s]['sh000001']['n']} 次）", sta[s]) for s in SL], right=tuple(range(1, 10)), hot=ihot([sta[s] for s in SL]))),
        ("table", table(HEAD, [irow(f"2015~2022 参考（{R['n_ref']} 次）", R["ref"]), irow("参考 · 美股当晚跌", R["spx_ref"]["美股跌"]), irow("参考 · 美股当晚涨", R["spx_ref"]["美股涨"])],
                        right=tuple(range(1, 10)), hot=ihot([R["ref"], R["spx_ref"]["美股跌"], R["spx_ref"]["美股涨"]])))],
        key=f"<b>大多数年份都偏弱，三种行情里都偏弱。</b>12 年里 {sum(yy[y]['sh000001'] < 0 for y in ys)} 年议息次日上证平均为负。2015~2022 年整体方向相同（平均 {f(R['ref']['sh000001']['mean'])}，p = {R['ref']['sh000001']['p']:.2f}）但不显著，那时次日跟着美股走：美股当晚跌，上证上涨概率只有 {R['spx_ref']['美股跌']['sh000001']['up']:.0f}%（p = {R['spx_ref']['美股跌']['sh000001']['p']:.3f}）。",
        src=f"数据：按年为 2015 年起（2024 年不含 9-24 至 10-14）；行情状态按议息次日前一天收盘判断；后两张表的「平时」为同期其余交易日。{SRC}")

    exr = table(["检验过的因素", "结果", "结论"], [
        ["加息、降息、不变", f"上证次日上涨概率 加息 {ac['加息']['sh000001']['up']:.0f}%、降息 {ac['降息']['sh000001']['up']:.0f}%、不变 {ac['不变']['sh000001']['up']:.0f}%", "都偏弱，和决定无关"],
        ["是否公布点阵图", f"有 {sep['有点阵图']['sh000001']['up']:.0f}%、无 {sep['无点阵图']['sh000001']['up']:.0f}%", "没有差别"],
        ["美股当晚涨跌", f"美股涨 {sp_['美股涨']['sh000001']['up']:.0f}%、美股跌 {sp_['美股跌']['sh000001']['up']:.0f}%；相关系数 {R['corr']['fomc']:.2f}", "无关"],
        ["行情状态", " / ".join(f"{SL[s]} {sta[s]['sh000001']['up']:.0f}%" for s in SL), "都偏弱"],
        ["波动是否变大", f"上证平均波动 {sh['absm']:.2f}% vs 平时 {sh['b_absm']:.2f}%（p = {sh['p_abs']:.2f}）", "不变大"],
        ["周四效应", f"对比其他周四 p = {th['sh000001']['p']:.3f}", "不是周四造成的"],
    ])
    s7 = dict(id="ex", q="排除的因素", blocks=[("table", exr)], src=f"数据：2023-01 至 {asof}；格子内为上证指数议息次日上涨概率（平时 {sh['b_up']:.0f}%）。{SRC}")

    return dict(
        concl=["美联储议息结果公布后的第一个 A 股交易日，<mark>上证指数明显偏弱、跌多涨少</mark>，创业板指方向一致，<mark>科创综指不明显</mark>。",
               "开盘正常，<mark>弱在盘中</mark>；去掉恰逢股指期货交割日前一天的情况，盘中偏弱依然存在。",
               "<mark>和加息、降息还是不变无关，和美股当晚涨跌也无关</mark>，三种行情里都偏弱。",
               "<mark>公布前一天上证反而偏涨</mark>；再下一个交易日<mark>不再偏弱、但波动变大</mark>，只有在上涨行情里继续偏弱。",
               "2015~2022 年方向相同但不显著，那时次日主要<mark>跟着美股当晚涨跌走</mark>。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {asof} 共 {R['n_main']} 次议息（不含 2024-09-24 至 10-14）；平时 = 其余交易日。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s7b, s5, s6, s7], history=[("第2版（之后几天的对照含议息日）", "fomc-nextday-old2.html"), ("第1版（只含议息次日）", "fomc-nextday-old1.html")])
