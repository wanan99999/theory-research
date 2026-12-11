import json
import pandas as pd
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\calendar-effects\results_holiday.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
SRC = "来源：腾讯财经指数日线；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
BASE, LONG, SHORT = "#8B8F96", "#0072B2", "#D55E00"
LK, SK = "长假（春节、国庆）", "短假"


def f(x, d=2):
    return f"{x:+.{d}f}%"


def idx_table(o, lab):
    rows, hot = [], {}
    for i, c in enumerate(N):
        a = o["idx"][c]
        rows.append([N[c], a["n"], pc(a["mean"]), pc(a["b_mean"]), pp(a["up"], 0), pp(a["b_up"], 0), pp(a["big"], 0), pp(a["b_big"], 0), f'{a["p"]:.3f}'])
        if a["p"] < 0.05:
            hot[(i, 8)] = "hot"
        if a["up"] < a["b_up"] - 10:
            hot[(i, 4)] = "cool"
        if a["up"] > a["b_up"] + 10:
            hot[(i, 4)] = "hot"
    return table(["指数", "次数", f"{lab}平均", "平时平均", f"{lab}上涨概率", "平时上涨概率", f"{lab}大跌概率", "平时大跌概率", "p 值"], rows, right=tuple(range(1, 9)), hot=hot)


def br_row(lab, b):
    return [lab, b["n"], f'<span class="num">{b["up"]}</span>', f'<span class="num">{b["down"]}</span>', pp(b["ratio"]), pp(b["weak"], 0), pc(b["med"])]


def spec():
    P, Q, by, bd, win = R["pre"]["main"], R["post"]["main"], R["by"], R["base_day"], R["window"]
    L, S = by[LK], by[SK]
    LA = pd.DataFrame(R["list"]); L_ = LA[~LA.excl].copy(); L_["long"] = L_.name.isin(["春节", "国庆"])
    med = {k: g[["pre_sh000001", "pre_sz399006", "post_sh000001", "post_sz399006", "pre_r", "post_r"]].median() for k, g in L_.groupby("long")}
    sp = S["pre"]; scy = sp["idx"]["sz399006"]; ssh = sp["idx"]["sh000001"]
    n_sdown = int((L_[~L_.long].pre_sz399006 < 0).sum()); n_s = int((~L_.long).sum())
    asof = R["asof"]; n_h = len(L_)

    g = [("平时", None, bd["ratio"], bd["sh000001"], bd["sz399006"]),
         ("短假 · 节前最后一天", S["pre"], None, None, None), ("短假 · 节后第一天", S["post"], None, None, None),
         ("长假 · 节前最后一天", L["pre"], None, None, None), ("长假 · 节后第一天", L["post"], None, None, None)]
    vals, ext, cols = [], [], []
    for lab, o, r, a, b in g:
        if o is None:
            vals.append(r); ext.append({"上证平均": f(a), "创业板指平均": f(b)}); cols.append(BASE)
        else:
            vals.append(o["breadth"]["ev"]["ratio"]); cols.append(SHORT if lab.startswith("短") else LONG)
            ext.append({"上证平均": f(o["idx"]["sh000001"]["mean"]), "上证上涨概率": f"{o['idx']['sh000001']['up']:.0f}%",
                        "创业板指平均": f(o["idx"]["sz399006"]["mean"]), "创业板指上涨概率": f"{o['idx']['sz399006']['up']:.0f}%", "次数": o["breadth"]["ev"]["n"]})
    core = dict(h="节前最后一天、节后第一天的上涨家数占比", blocks=[("chart", "core", dict(
        type="bar", title="上涨家数占比：短假节前偏低，长假前后和平时差别不大（虚线 = 平时）", unit="pct", d=1, labels=True, bw=56,
        cats=[x[0] for x in g], series=[dict(name="上涨家数占比", values=vals, colors=cols)], baseLine=bd["ratio"], baseLabel=f"平时 {bd['ratio']:.1f}%", extra=[ext]))],
        key=f"<b>短假节前最弱，长假前后没有明显规律。</b>短假节前最后一天上涨家数占比 {sp['breadth']['ev']['ratio']:.0f}%，创业板指 {n_s} 次里 {n_sdown} 次下跌；长假节前、节后上涨家数占比 {L['pre']['breadth']['ev']['ratio']:.0f}%、{L['post']['breadth']['ev']['ratio']:.0f}%，略高于平时但不显著（p = {L['pre']['breadth']['p']:.2f}、{L['post']['breadth']['p']:.2f}）。",
        src=f"数据：2023-01 至 {asof} 共 {n_h} 个节假日（长假 = 春节、国庆，{int(L_.long.sum())} 次；短假 = 元旦、清明、劳动节、端午、中秋，{n_s} 次），不含 2024 年国庆，对比同期其余交易日；悬停看指数涨跌。{SRC}")

    kpis = [
        dict(k="短假节前最后一天 · 创业板指上涨概率", v=f"{scy['up']:.0f}%", s=f"平时 {scy['b_up']:.0f}%，平均 {f(scy['mean'])}（p = {scy['p']:.3f}）", cls="down"),
        dict(k="短假节前最后一天 · 上涨家数占比", v=f"{sp['breadth']['ev']['ratio']:.0f}%", s=f"平时 {sp['breadth']['base']['ratio']:.0f}%，{sp['breadth']['ev']['weak']:.0f}% 的日子跌多涨少", cls="down"),
        dict(k="长假节前最后一天 · 上证平均", v=f(L['pre']['idx']['sh000001']['mean']), s=f"上涨概率 {L['pre']['idx']['sh000001']['up']:.0f}%，只有 {L['pre']['idx']['sh000001']['n']} 次，不显著（p = {L['pre']['idx']['sh000001']['p']:.2f}）"),
        dict(k="长假节后第一天 · 上涨家数占比", v=f"{L['post']['breadth']['ev']['ratio']:.0f}%", s=f"平时 {L['post']['breadth']['base']['ratio']:.0f}%，不显著（p = {L['post']['breadth']['p']:.2f}）"),
        dict(k="全部节后第一天 · 上证上涨概率", v=f"{Q['idx']['sh000001']['up']:.0f}%", s=f"平时 {Q['idx']['sh000001']['b_up']:.0f}%，平均只 {f(Q['idx']['sh000001']['mean'])}，不显著"),
    ]

    qs = [("q1", "节前最后一天，三大指数和涨跌家数是不是偏弱？", "核心问题：「持币过节」是否真的让节前最后一天下跌。"),
          ("q2", "长假和短假有区别吗？", "春节、国庆休市 7~10 天，其他节日 3~5 天，持币的动机不同，可能是结果差异的原因。"),
          ("q3", "节后第一天有没有「红包行情」？", "检验另一半说法：资金节后回流，第一天是否偏涨。"),
          ("q4", "节前节后几天的走势怎样？", "确认影响集中在节前最后一天，还是整个节前一周。"),
          ("q5", "每个节日、每一年都一样吗？", "看规律是否稳定，有没有被个别年份带偏；2015~2022 年作参考。")]

    method = [("样本", f"主结论：2023-01 至 {asof}，{n_h} 个节假日；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2025 年 1 月正式发布，2020 年起用回溯数据）。"),
              ("节假日", "两个相邻交易日之间有工作日休市，就算一个节假日；按休市日期归为春节、国庆、劳动节、元旦、清明、端午、中秋。"),
              ("长假 / 短假", "长假 = 春节、国庆（休市 7 天以上）；短假 = 其余节日（含劳动节）。"),
              ("不含 2024 年国庆", "2024-09-24 起稳市场政策集中出台（国庆前最后一天上证 +8.06%、节后第一天 +4.59%），这次国庆不计入样本；2024-09-24 至 10-14 的交易日也不算进「平时」。"),
              ("节前最后一天 / 节后第一天", "休市前最后一个交易日 / 休市后第一个交易日。"),
              ("上涨 / 下跌家数", "全部 A 股当天前复权涨跌 > 0 记上涨、< 0 记下跌；上涨家数占比 = 上涨 ÷（上涨 + 下跌）。家数从 2021-11 开始，只含现在仍上市的股票。"),
              ("对照", "平时 = 同时期所有不是节前最后一天、节后第一天的交易日。大跌 = 当天跌超 1%。"),
              ("显著性", "Mann-Whitney 检验，p < 0.05 视为显著，红底标出。长假只有 7 次，结论以方向为主。")]

    s1 = dict(id="q1", blocks=[("table", idx_table(P, "节前")),
                               ("table", table(["", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "个股涨跌中位数"],
                                               [br_row("平时", P["breadth"]["base"]), br_row("节前最后一天", P["breadth"]["ev"])], right=(1, 2, 3, 4, 5, 6)))],
              key=f"<b>全部节日放在一起，节前最后一天创业板指明显偏弱。</b>创业板指上涨概率 {P['idx']['sz399006']['up']:.0f}%（平时 {P['idx']['sz399006']['b_up']:.0f}%），大跌概率 {P['idx']['sz399006']['big']:.0f}%（平时 {P['idx']['sz399006']['b_big']:.0f}%），p = {P['idx']['sz399006']['p']:.3f}；上证平均 {f(P['idx']['sh000001']['mean'])}、科创综指 {f(P['idx']['sh000680']['mean'])}，都不显著。上涨家数占比 {P['breadth']['ev']['ratio']:.0f}%，略低于平时。",
              src=f"数据：2023-01 至 {asof}，{P['idx']['sh000001']['n']} 个节前最后一天 vs 其余交易日。{SRC}")

    def lv(o, k):
        return [o["idx"][c][k] for c in N]
    s2 = dict(id="q2", blocks=[("chart", "c2", dict(
        type="bar", title="节前最后一天三大指数平均涨跌：长假 vs 短假", unit="ret", d=2, labels=True, cats=list(N.values()),
        series=[dict(name="平时", color=BASE, values=lv(S["pre"], "b_mean")), dict(name="短假节前", color=SHORT, values=lv(S["pre"], "mean")),
                dict(name="长假节前", color=LONG, values=lv(L["pre"], "mean"))],
        extra=[[{"上涨概率": f"{S['pre']['idx'][c]['b_up']:.0f}%"} for c in N], [{"上涨概率": f"{S['pre']['idx'][c]['up']:.0f}%", "p 值": S['pre']['idx'][c]['p']} for c in N],
               [{"上涨概率": f"{L['pre']['idx'][c]['up']:.0f}%", "p 值": L['pre']['idx'][c]['p']} for c in N]])),
        ("table", idx_table(S["pre"], "短假节前")), ("table", idx_table(L["pre"], "长假节前")),
        ("table", table(["", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "个股涨跌中位数"],
                        [br_row("平时", S["pre"]["breadth"]["base"]), br_row("短假节前最后一天", S["pre"]["breadth"]["ev"]), br_row("长假节前最后一天", L["pre"]["breadth"]["ev"])], right=(1, 2, 3, 4, 5, 6),
                        hot={(1, 4): "cool", (2, 4): "hot"}))],
        key=f"<b>持币过节只出现在短假前。</b>短假节前最后一天创业板指上涨概率 {scy['up']:.0f}%（p = {scy['p']:.3f}）、上证 {ssh['up']:.0f}%（p = {ssh['p']:.3f}），科创综指 {S['pre']['idx']['sh000680']['up']:.0f}%（p = {S['pre']['idx']['sh000680']['p']:.3f}）不明显，上涨家数占比 {sp['breadth']['ev']['ratio']:.0f}%。长假节前不弱：上证平均 {f(L['pre']['idx']['sh000001']['mean'])}、创业板指 {f(L['pre']['idx']['sz399006']['mean'])}，都不显著。",
        src=f"数据：2023-01 至 {asof}，短假 {n_s} 次、长假 {int(L_.long.sum())} 次。{SRC}")

    X = R["post_x0407"]
    s3 = dict(id="q3", blocks=[("table", idx_table(Q, "节后")), ("table", idx_table(L["post"], "长假节后")),
                               ("table", table(["", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "个股涨跌中位数"],
                                               [br_row("平时", Q["breadth"]["base"]), br_row("全部节后第一天", Q["breadth"]["ev"]), br_row("全部节后第一天（不含 2025 清明节后）", X["breadth"]["ev"]), br_row("长假节后第一天", L["post"]["breadth"]["ev"]), br_row("短假节后第一天", S["post"]["breadth"]["ev"])],
                                               right=(1, 2, 3, 4, 5, 6)))],
              key=f"<b>节后第一天没有红包行情。</b>全部节后第一天上证上涨概率 {Q['idx']['sh000001']['up']:.0f}%（平时 {Q['idx']['sh000001']['b_up']:.0f}%），但平均 {f(Q['idx']['sh000001']['mean'])}，创业板指平均 {f(Q['idx']['sz399006']['mean'])}；长假节后上涨家数占比 {L['post']['breadth']['ev']['ratio']:.0f}%（p = {L['post']['breadth']['p']:.2f}），也不显著。短假节后和平时一样。去掉 2025 年清明节后第一天（关税冲击，上证 -7.34%）：上证平均 {f(X['idx']['sh000001']['mean'])}、上涨概率 {X['idx']['sh000001']['up']:.0f}%（p = {X['idx']['sh000001']['p']:.2f}），创业板指平均 {f(X['idx']['sz399006']['mean'])}，结论不变。",
              src=f"数据：2023-01 至 {asof}，{Q['idx']['sh000001']['n']} 个节后第一天。{SRC}")

    OFF = ["-5", "-4", "-3", "-2", "-1", "1", "2", "3", "4", "5"]
    lab = lambda o: f"节前第 {-int(o)} 天" if int(o) < 0 else f"节后第 {o} 天"
    cm = R["cum"]
    s4 = dict(id="q4", blocks=[("chart", "c4", dict(
        type="bar", title="节前 5 天、节后 5 天的上涨家数占比（虚线 = 平时）", unit="pct", d=1, labels=True, cats=[lab(o).replace("节前第 1 天", "节前最后一天").replace("节后第 1 天", "节后第一天") for o in OFF],
        series=[dict(name="上涨家数占比", values=[win[o]["ratio"] for o in OFF], colors=[SHORT if o == "-1" else (LONG if o == "1" else BASE) for o in OFF])],
        baseLine=bd["ratio"], baseLabel=f"平时 {bd['ratio']:.1f}%",
        extra=[[{"上证平均": f(win[o]["sh000001"]), "创业板指平均": f(win[o]["sz399006"]), "上证上涨概率": f"{win[o]['sh000001_up']:.0f}%"} for o in OFF]])),
        ("table", table(["", "上证累计", "上证上涨概率", "创业板指累计", "任意 5 天（上证 / 创业板）", "p 值（上证）"],
                        [[k, pc(cm[k]["sh000001"]["mean"]), pp(cm[k]["sh000001"]["up"], 0), pc(cm[k]["sz399006"]["mean"]),
                          f'{f(cm[k]["sh000001"]["b_mean"])} / {f(cm[k]["sz399006"]["b_mean"])}', f'{cm[k]["sh000001"]["p"]:.3f}'] for k in ["节前5天", "节后5天"]], right=(1, 2, 3, 4, 5)))],
        key=f"<b>弱势只在节前最后一天，前面几天并不弱。</b>节前第 2 天上涨家数占比 {win['-2']['ratio']:.0f}%，最后一天降到 {win['-1']['ratio']:.0f}%；节后第 2 天回到 {win['2']['ratio']:.0f}%。节前 5 天、节后 5 天的累计涨跌都和任意 5 天没有显著差别。",
        src=f"数据：2023-01 至 {asof}，{n_h} 个节假日前后各 5 个交易日。{SRC}")

    nm = ["春节", "国庆", "劳动节", "元旦", "清明", "端午", "中秋"]
    hrows = [[n, by[n]["n"], pc(by[n]["pre"]), pc(by[n]["pre_cy"]), pc(by[n]["pre_kc"]), pp(by[n]["pre_r"]), pc(by[n]["post"]), pc(by[n]["post_cy"]), pc(by[n]["post_kc"]), pp(by[n]["post_r"])] for n in nm]
    ys = [str(y) for y in range(2015, 2027)]; yy = R["year"]
    ev_rows = [[e["name"] + ("（不计入）" if e["excl"] else ""), f'<span class="num">{e["pre"]}</span>', pc(e["pre_sh000001"]), pc(e["pre_sz399006"]), pp(e["pre_r"]) if e["pre_r"] is not None else "—",
                f'<span class="num">{e["post"]}</span>', pc(e["post_sh000001"]), pc(e["post_sz399006"]), pp(e["post_r"]) if e["post_r"] is not None else "—"] for e in R["list"]]
    s5 = dict(id="q5", blocks=[("table", table(["节日", "次数", "节前上证", "节前创业板指", "节前科创综指", "节前上涨家数占比", "节后上证", "节后创业板指", "节后科创综指", "节后上涨家数占比"], hrows, right=tuple(range(1, 10)))),
                               ("chart", "c5", dict(type="bar", title="每年节前最后一天、节后第一天的上证平均涨跌", unit="ret", d=2, cats=ys,
                                                    series=[dict(name="节前最后一天", color=SHORT, values=[yy[y]["pre"] for y in ys]), dict(name="节后第一天", color=LONG, values=[yy[y]["post"] for y in ys]),
                                                            dict(name="平时", color=BASE, values=[yy[y]["base"] for y in ys])],
                                                    extra=[[{"上涨概率": f"{yy[y]['pre_up']}%", "次数": yy[y]["n"]} for y in ys], [{"上涨概率": f"{yy[y]['post_up']}%"} for y in ys], [{} for y in ys]])),
                               ("table", table(["节日", "节前最后一天", "上证", "创业板指", "上涨家数占比", "节后第一天", "上证", "创业板指", "上涨家数占比"], ev_rows, right=(2, 3, 4, 6, 7, 8)))],
              key=f"<b>清明、端午、中秋节前稳定偏弱；劳动节节后 4 次全涨。</b>清明、端午、中秋节前上涨家数占比都在 40% 以下；国庆节前节后都很平（不含 2024 年，{by['国庆']['n']} 次）；各年份方向不一，2015~2022 年节前最后一天上证上涨概率 {R['pre']['ref']['idx']['sh000001']['up']:.0f}%，并不偏弱。每个节日只有 2~4 次，只作参考。",
              src=f"数据：节日分表和明细为 2023-01 至 {asof}（分表、按年不含 2024 年国庆，明细里标出）；按年为 2015 年起。{SRC}")

    ex = table(["检验过的因素", "结果", "结论"], [
        ["节前一周提前离场", f"节前 5 天上证累计 {f(cm['节前5天']['sh000001']['mean'])}，p = {cm['节前5天']['sh000001']['p']:.2f}", "不弱，和任意 5 天没有差别"],
        ["节后一周红包行情", f"节后 5 天上证累计 {f(cm['节后5天']['sh000001']['mean'])}，p = {cm['节后5天']['sh000001']['p']:.2f}", "和任意 5 天没有差别"],
        ["2015~2022 年", f"节前最后一天上证平均 {f(R['pre']['ref']['idx']['sh000001']['mean'])}、上涨 {R['pre']['ref']['idx']['sh000001']['up']:.0f}%", "早年节前反而偏涨，短假节前偏弱是近几年的现象"],
    ])
    s6 = dict(id="ex", q="排除的因素", blocks=[("table", ex)], src=f"数据：2023-01 至 {asof}（2015~2022 年一行除外）。{SRC}")

    return dict(
        concl=["<mark>短假</mark>（元旦、清明、劳动节、端午、中秋）<mark>节前最后一天创业板指明显偏弱</mark>，上证指数也偏弱，<mark>跌多涨少</mark>；科创综指不明显。",
               "<mark>长假（春节、国庆）前后没有明显规律</mark>。",
               "<mark>「红包行情」不成立</mark>：节后第一天和平时差不多。",
               "影响只在节前<mark>最后一天</mark>，节前一周、节后一周整体没有规律。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {asof}；平时 = 同期其余交易日。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6], history=[("第2版（平时含节前节后日）", "holiday-effect-old2.html"), ("第1版（含 2024 年国庆）", "holiday-effect-old1.html")])
