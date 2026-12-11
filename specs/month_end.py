import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\calendar-effects\results_month.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
SRC = "来源：腾讯财经指数日线；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
BASE, LAST, FIRST = "#8B8F96", "#D55E00", "#0072B2"
KINDS = ["普通月末", "季末（3、9 月）", "半年末、年末（6、12 月）"]


def f(x, d=2):
    return f"{x:+.{d}f}%"


def idx_table(o, lab):
    rows, hot = [], {}
    for i, c in enumerate(N):
        a = o["idx"][c]
        rows.append([N[c], a["n"], pc(a["mean"]), pc(a["b_mean"]), pp(a["up"], 0), pp(a["b_up"], 0), pp(a["big"], 0), pp(a["b_big"], 0), f'{a["p"]:.3f}'])
        if a["p"] < 0.05:
            hot[(i, 8)] = "hot"
        if a["up"] > a["b_up"] + 8:
            hot[(i, 4)] = "hot"
    return table(["指数", "次数", f"{lab}平均", "平时平均", f"{lab}上涨概率", "平时上涨概率", f"{lab}大跌概率", "平时大跌概率", "p 值"], rows, right=tuple(range(1, 9)), hot=hot)


def br_table(rows_):
    return table(["", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "个股涨跌中位数", "p 值"],
                 [[lab, b["n"], f'<span class="num">{b["up"]}</span>', f'<span class="num">{b["down"]}</span>', pp(b["ratio"]), pp(b["weak"], 0), pc(b["med"]), p] for lab, b, p in rows_],
                 right=(1, 2, 3, 4, 5, 6, 7))


def spec():
    La, Fi, K, win, bd, cm, Y = R["last"]["main"], R["first"]["main"], R["kind"], R["window"], R["base_day"], R["cum"], R["year"]
    asof = R["asof"]; nl = La["idx"]["sh000001"]["n"]
    OFF = ["-5", "-4", "-3", "-2", "-1", "1", "2", "3", "4", "5"]
    lab = lambda o: {"-1": "月末最后一天", "1": "月初第一天"}.get(o, f"月末前第 {-int(o) - 1} 天" if int(o) < 0 else f"月初第 {o} 天")
    col = lambda o: LAST if o == "-1" else (FIRST if o == "1" else BASE)

    core = dict(h="月末、月初前后 10 个交易日的上涨家数占比", blocks=[("chart", "core", dict(
        type="bar", title="月末最后一天、月初第一天上涨家数最多（虚线 = 平时）", unit="pct", d=1, labels=True, cats=[lab(o) for o in OFF],
        series=[dict(name="上涨家数占比", values=[win[o]["ratio"] for o in OFF], colors=[col(o) for o in OFF])],
        baseLine=bd["ratio"], baseLabel=f"平时 {bd['ratio']:.1f}%",
        extra=[[{"上证平均": f(win[o]["sh000001"]), "上证上涨概率": f"{win[o]['sh000001_up']:.0f}%", "创业板指平均": f(win[o]["sz399006"]), "次数": win[o]["n"]} for o in OFF]]))],
        key=f"<b>月末不弱，月末最后一天和月初第一天反而偏强。</b>上涨家数占比分别 {La['breadth']['ev']['ratio']:.0f}%、{Fi['breadth']['ev']['ratio']:.0f}%，平时 {La['breadth']['base']['ratio']:.0f}%；月初第 2~4 天回落到平时附近或以下。",
        src=f"数据：2023-01 至 {asof} 共 {nl} 个月末，月末最后 5 个交易日和下月前 5 个交易日；悬停看指数涨跌。{SRC}")

    fsh, lsh = Fi["idx"]["sh000001"], La["idx"]["sh000001"]
    kpis = [
        dict(k="月初第一天 · 上证上涨概率", v=f"{fsh['up']:.0f}%", s=f"平时 {fsh['b_up']:.0f}%，平均 {f(fsh['mean'])}（p = {fsh['p']:.3f}）", cls="up"),
        dict(k="月初第一天 · 上涨家数占比", v=f"{Fi['breadth']['ev']['ratio']:.0f}%", s=f"平时 {Fi['breadth']['base']['ratio']:.0f}%（p = {Fi['breadth']['p']:.3f}）", cls="up"),
        dict(k="月末最后一天 · 上证上涨概率", v=f"{lsh['up']:.0f}%", s=f"平时 {lsh['b_up']:.0f}%，平均 {f(lsh['mean'])}"),
        dict(k="月末最后一天 · 上涨家数占比", v=f"{La['breadth']['ev']['ratio']:.0f}%", s=f"平时 {La['breadth']['base']['ratio']:.0f}%（p = {La['breadth']['p']:.3f}）", cls="up"),
        dict(k="季末（3、9 月）后月初第一天 · 上证", v=f(K[KINDS[1]]["first"]["idx"]["sh000001"]["mean"]), s=f"上涨概率 {K[KINDS[1]]['first']['idx']['sh000001']['up']:.0f}%，{K[KINDS[1]]['first']['idx']['sh000001']['n']} 次，不显著（p = {K[KINDS[1]]['first']['idx']['sh000001']['p']:.2f}）"),
        dict(k="2015~2022 年 · 月初第一天上证上涨概率", v=f"{R['first']['ref']['idx']['sh000001']['up']:.0f}%", s=f"平时 {R['first']['ref']['idx']['sh000001']['b_up']:.0f}%（p = {R['first']['ref']['idx']['sh000001']['p']:.3f}）", cls="up"),
    ]

    qs = [("q1", "月末最后一天，三大指数和涨跌家数是不是偏弱？", "核心问题：月末资金面紧张是否压低股市。"),
          ("q2", "季末、半年末、年末是不是更弱？", "银行考核在季末、半年末、年末最严，如果资金面是原因，这些月末应该更弱。"),
          ("q3", "月初第一天怎样？", "月末资金回流后，月初是否反弹；这是月末效应的另一面。"),
          ("q4", "月末月初前后几天的走势怎样？", "看强弱集中在哪几天，月末一周、月初一周整体有没有规律。"),
          ("q5", "每一年都一样吗？", "看规律是否稳定；2015~2022 年作参考。")]

    method = [("样本", f"主结论：2023-01 至 {asof}，{nl} 个月末；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2025 年 1 月正式发布，2020 年起用回溯数据）。"),
              ("月末最后一天 / 月初第一天", "每月最后一个交易日 / 每月第一个交易日。"),
              ("月末分类", "普通月末 = 1、2、4、5、7、8、10、11 月；季末 = 3、9 月；半年末、年末 = 6、12 月。"),
              ("上涨 / 下跌家数", "全部 A 股当天前复权涨跌 > 0 记上涨、< 0 记下跌；上涨家数占比 = 上涨 ÷（上涨 + 下跌）。家数从 2021-11 开始，只含现在仍上市的股票。"),
              ("对照", "平时 = 同时期所有不是月末最后一天、月初第一天的交易日。大跌 = 当天跌超 1%。"),
              ("节假日重叠", "4 月底、9 月底的月末常是节前最后一天，单独剔除后再检验一次。"),
              ("不含 2024-09-24 至 10-14", "这段时间稳市场政策集中出台（2024-09-30 上证 +8.06%、10-08 +4.59%），其中的月末、月初（2024-09-30、2024-10-08）不计入样本，这段交易日也不算进「平时」。"),
              ("显著性", "Mann-Whitney 检验，p < 0.05 视为显著，红底标出。")]

    ex = R["excl"]["非节前月末"]
    s1 = dict(id="q1", blocks=[("table", idx_table(La, "月末")),
                               ("table", br_table([("平时", La["breadth"]["base"], "—"), ("月末最后一天", La["breadth"]["ev"], f'{La["breadth"]["p"]:.3f}'),
                                                   ("月末最后一天（剔除节前）", ex["breadth"]["ev"], f'{ex["breadth"]["p"]:.3f}')]))],
              key=f"<b>月末最后一天不弱，涨的股票反而更多。</b>上证平均 {f(lsh['mean'])}、上涨概率 {lsh['up']:.0f}%（平时 {lsh['b_up']:.0f}%）；上涨家数占比 {La['breadth']['ev']['ratio']:.0f}%（p = {La['breadth']['p']:.3f}）。剔除同时是节前最后一天的月末后仍是 {ex['breadth']['ev']['ratio']:.0f}%（p = {ex['breadth']['p']:.3f}）。",
              src=f"数据：2023-01 至 {asof}，{nl} 个月末最后一天 vs 其余交易日。{SRC}")

    def kv(part, c):
        return [K[k][part]["idx"][c]["mean"] for k in KINDS]
    s2 = dict(id="q2", blocks=[("chart", "c2", dict(
        type="bar", title="不同月末的最后一天：三大指数平均涨跌", unit="ret", d=2, labels=True, cats=KINDS,
        series=[dict(name=N[c], values=kv("last", c)) for c in N],
        extra=[[{"上涨概率": f"{K[k]['last']['idx'][c]['up']:.0f}%", "次数": K[k]["last"]["idx"][c]["n"]} for k in KINDS] for c in N])),
        ("table", br_table([("平时", La["breadth"]["base"], "—")] + [(k + " · 最后一天", K[k]["last"]["breadth"]["ev"], f'{K[k]["last"]["breadth"]["p"]:.3f}') for k in KINDS]))],
        key=f"<b>季末、半年末、年末并不更弱。</b>3、9 月末最后一天上证平均 {f(K[KINDS[1]]['last']['idx']['sh000001']['mean'])}，6、12 月末 {f(K[KINDS[2]]['last']['idx']['sh000001']['mean'])}、上涨概率 {K[KINDS[2]]['last']['idx']['sh000001']['up']:.0f}%，都高于普通月末 {f(K[KINDS[0]]['last']['idx']['sh000001']['mean'])}。资金面紧张的说法在指数上看不到。",
        src=f"数据：2023-01 至 {asof}；季末 {K[KINDS[1]]['last']['idx']['sh000001']['n']} 次、半年末和年末 {K[KINDS[2]]['last']['idx']['sh000001']['n']} 次，次数少，只看方向。{SRC}")

    s3 = dict(id="q3", blocks=[("table", idx_table(Fi, "月初")),
                               ("chart", "c3", dict(type="bar", title="不同月末之后的月初第一天：三大指数平均涨跌", unit="ret", d=2, labels=True, cats=KINDS,
                                                    series=[dict(name=N[c], values=kv("first", c)) for c in N],
                                                    extra=[[{"上涨概率": f"{K[k]['first']['idx'][c]['up']:.0f}%", "次数": K[k]["first"]["idx"][c]["n"]} for k in KINDS] for c in N])),
                               ("table", br_table([("平时", Fi["breadth"]["base"], "—"), ("月初第一天", Fi["breadth"]["ev"], f'{Fi["breadth"]["p"]:.3f}')] +
                                                  [(k + "之后", K[k]["first"]["breadth"]["ev"], f'{K[k]["first"]["breadth"]["p"]:.3f}') for k in KINDS]))],
              key=f"<b>月初第一天上证明显偏涨，这是最稳的发现。</b>上证上涨概率 {fsh['up']:.0f}%（平时 {fsh['b_up']:.0f}%，p = {fsh['p']:.3f}），大跌概率只有 {fsh['big']:.0f}%；上涨家数占比 {Fi['breadth']['ev']['ratio']:.0f}%（p = {Fi['breadth']['p']:.3f}）。创业板指（{Fi['idx']['sz399006']['up']:.0f}%，p = {Fi['idx']['sz399006']['p']:.2f}）、科创综指（{Fi['idx']['sh000680']['up']:.0f}%，p = {Fi['idx']['sh000680']['p']:.2f}）和平时差不多。3、9 月季末之后上证平均最高（{f(K[KINDS[1]]['first']['idx']['sh000001']['mean'])}），但只有 {K[KINDS[1]]['first']['idx']['sh000001']['n']} 次，不显著。",
              src=f"数据：2023-01 至 {asof}，{fsh['n']} 个月初第一天 vs 其余交易日。{SRC}")

    s4 = dict(id="q4", blocks=[("chart", "c4", dict(
        type="bar", title="月末前后 10 个交易日，三大指数平均涨跌", unit="ret", d=2, cats=[lab(o) for o in OFF],
        series=[dict(name=N[c], values=[win[o][c] for o in OFF]) for c in N], extra=[[{"上涨概率": f"{win[o][c + '_up']:.0f}%"} for o in OFF] for c in N])),
        ("table", table(["", "上证累计", "上证上涨概率", "创业板指累计", "任意 5 天（上证 / 创业板）", "p 值（上证）"],
                        [[k, pc(cm[k]["sh000001"]["mean"]), pp(cm[k]["sh000001"]["up"], 0), pc(cm[k]["sz399006"]["mean"]),
                          f'{f(cm[k]["sh000001"]["b_mean"])} / {f(cm[k]["sz399006"]["b_mean"])}', f'{cm[k]["sh000001"]["p"]:.3f}'] for k in ["月末5天", "月初5天"]], right=(1, 2, 3, 4, 5)))],
        key=f"<b>强势只在月末最后一天和月初第一天。</b>月初第 2 天创业板指平均 {f(win['2']['sz399006'])}、第 4 天 {f(win['4']['sz399006'])}，上涨家数占比回到 {win['3']['ratio']:.0f}% 左右。月末 5 天、月初 5 天累计都和任意 5 天没有显著差别。",
        src=f"数据：2023-01 至 {asof}，{nl} 个月末前后各 5 个交易日。{SRC}")

    ys = [str(y) for y in range(2015, 2027)]
    s5 = dict(id="q5", blocks=[("chart", "c5", dict(
        type="bar", title="每年月末最后一天、月初第一天的上证平均涨跌", unit="ret", d=2, cats=ys,
        series=[dict(name="月末最后一天", color=LAST, values=[Y[y]["last"] for y in ys]), dict(name="月初第一天", color=FIRST, values=[Y[y]["first"] for y in ys]),
                dict(name="平时", color=BASE, values=[Y[y]["base"] for y in ys])],
        extra=[[{"上涨概率": f"{Y[y]['last_up']}%"} for y in ys], [{"上涨概率": f"{Y[y]['first_up']}%"} for y in ys], [{} for y in ys]])),
        ("table", table(["年份", "月末上证", "月末上涨", "月初上证", "月初上涨", "平时上证", "月末家数占比", "月初家数占比"],
                        [[y + ("（参考）" if int(y) < 2023 else ""), pc(Y[y]["last"]), pp(Y[y]["last_up"], 0), pc(Y[y]["first"]), pp(Y[y]["first_up"], 0), pc(Y[y]["base"]),
                          pp(Y[y]["last_r"]) if Y[y]["last_r"] else "—", pp(Y[y]["first_r"]) if Y[y]["first_r"] else "—"] for y in ys], right=tuple(range(1, 8)),
                        hot={(i, 3): "hot" for i, y in enumerate(ys) if Y[y]["first"] > Y[y]["base"] + 0.2}))],
        key=f"<b>月初第一天偏涨很稳定。</b>2019 年以来每年月初第一天上证平均都高于平时；2015~2022 年月初第一天上证上涨概率 {R['first']['ref']['idx']['sh000001']['up']:.0f}%（p = {R['first']['ref']['idx']['sh000001']['p']:.3f}），同样显著。月末最后一天各年方向不一。",
        src=f"数据：2015-01 至 {asof}，每年 12 个月末；家数从 2021-11 起。红底 = 月初第一天比当年平时高 0.2 个百分点以上。{SRC}")

    exr = table(["检验过的因素", "结果", "结论"], [
        ["季末资金紧张", "季末、半年末、年末最后一天都不比普通月末差", "不成立"],
        ["月末和节前重叠", f"剔除节前月末后，月末最后一天上涨家数占比仍 {ex['breadth']['ev']['ratio']:.0f}%", "月末偏强不是节日带来的"],
        ["月末一周、月初一周整体", f"月末 5 天上证累计 {f(cm['月末5天']['sh000001']['mean'])}、月初 5 天 {f(cm['月初5天']['sh000001']['mean'])}，都不显著", "没有规律"],
    ])
    s6 = dict(id="ex", q="排除的因素", blocks=[("table", exr)], src=f"数据：2023-01 至 {asof}。{SRC}")

    return dict(
        concl=["<mark>月末、季末资金紧张导致股市下跌</mark>的说法<mark>不成立</mark>：月末最后一天不弱，季末、年末也不更弱。",
               "<mark>月初第一个交易日上证指数明显偏涨</mark>，上涨的股票更多，<mark>2015 年以来一直如此</mark>；创业板指、科创综指没有这个规律。",
               "月末最后一天也<mark>略偏强</mark>，涨的股票比平时多。",
               "强势只在月末<mark>最后一天</mark>和月初<mark>第一天</mark>，月初第二天起回到平时。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {asof}（最后一项为 2015~2022 年）；平时 = 同期其余交易日。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6], history=[("第2版（窗口图平时含月末月初）", "month-end-old2.html"), ("第1版（含 2024 年 9·24 行情）", "month-end-old1.html")])
