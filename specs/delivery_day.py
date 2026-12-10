import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\delivery-day\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
SRC = "来源：腾讯财经指数日线；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
EV, BASE, WD, T1C = "#0072B2", "#8B8F96", "#B8BCC2", "#D55E00"


def f(x, d=2):
    return f"{x:+.{d}f}%"


def idx_table(blk, ev_name, wd_name):
    rows, hot = [], {}
    for i, c in enumerate(N):
        a, w = blk["idx"][c]["all"], blk["idx"][c]["wd"]
        rows.append([N[c], a["n"], pc(a["mean"]), pc(a["b_mean"]), pc(w["b_mean"]), pp(a["up"], 0), pp(a["b_up"], 0), pp(w["b_up"], 0),
                     pp(a["big"], 0), pp(a["b_big"], 0), f'{w["p"]:.3f}'])
        if w["p"] < 0.05:
            hot[(i, 10)] = "hot"
        if a["up"] < w["b_up"] - 8:
            hot[(i, 5)] = "cool"
        if a["big"] > a["b_big"] + 8:
            hot[(i, 8)] = "cool"
    return table(["指数", "次数", f"{ev_name}平均", "平时平均", f"{wd_name}平均", f"{ev_name}上涨概率", "平时上涨概率", f"{wd_name}上涨概率",
                  f"{ev_name}大跌概率", "平时大跌概率", f"p 值（对{wd_name}）"], rows, right=tuple(range(1, 11)), hot=hot)


def br_chart(blk, ev_name, wd_name, title):
    a, w = blk["breadth"]["all"], blk["breadth"]["wd"]
    g = [("平时", a["base"]), (wd_name, w["base"]), (ev_name, a["ev"])]
    return dict(type="bar", title=title, unit="num", d=0, labels=True, cats=[x[0] for x in g], sub=[f"{x[1]['n']} 天" for x in g],
                series=[dict(name="上涨家数", color="var(--up)", values=[x[1]["up"] for x in g]),
                        dict(name="下跌家数", color="var(--down)", values=[x[1]["down"] for x in g])],
                extra=[[{"上涨家数占比": f"{x[1]['ratio']:.1f}%", "跌多于涨的天数": f"{x[1]['weak']:.0f}%", "个股涨跌中位数": f"{x[1]['med']:+.2f}%"} for x in g]] * 2)


def br_table(blk, ev_name, wd_name):
    a, w = blk["breadth"]["all"], blk["breadth"]["wd"]
    rows = [[lab, x["n"], f'<span class="num">{x["up"]}</span>', f'<span class="num">{x["down"]}</span>', pp(x["ratio"]), pp(x["weak"], 0), pc(x["med"]), f'<span class="num">{x["lim_dn"]}</span>']
            for lab, x in [("平时", a["base"]), (wd_name, w["base"]), (ev_name, a["ev"])]]
    return table(["", "天数", "平均上涨家数", "平均下跌家数", "上涨家数占比", "跌多于涨的天数", "个股涨跌中位数", "跌停家数（中位）"], rows,
                 right=(1, 2, 3, 4, 5, 6, 7), hot={(2, 4): "cool"} if a["ev"]["ratio"] < a["base"]["ratio"] - 4 else {})


def spec():
    fm, f1, om, o1 = R["kinds"]["fut"]["main"], R["t1"]["fut"]["main"], R["kinds"]["opt"]["main"], R["t1"]["opt"]["main"]
    fr, f1r = R["kinds"]["fut"]["ref"], R["t1"]["fut"]["ref"]
    bd = R["base_day"]; win = R["window"]["fut"]; owin = R["window"]["opt"]
    sh0, sh1 = fm["idx"]["sh000001"], f1["idx"]["sh000001"]
    b1 = f1["breadth"]
    nfut = sh0["all"]["n"]; asof = R["asof"]
    OFF = [str(o) for o in range(-5, 6)]
    lab = lambda o: "交割日" if o == 0 else (f"前 {-o} 天" if o < 0 else f"后 {o} 天")

    core = dict(h="股指期货交割日前后的走势", blocks=[("chart", "core", dict(
        type="bar", title="股指期货交割日前后 5 个交易日，上证指数平均涨跌（虚线 = 平时）", unit="ret", d=2, labels=True,
        cats=[lab(int(o)) for o in OFF], sub=[f"上涨 {win[o]['sh000001_up']:.0f}%" for o in OFF],
        series=[dict(name="上证指数平均涨跌", values=[win[o]["sh000001"] for o in OFF],
                     colors=[T1C if o == "-1" else (EV if o == "0" else BASE) for o in OFF])],
        baseLine=bd["sh000001"], baseLabel=f"平时 {bd['sh000001']:+.2f}%",
        extra=[[{"上证上涨概率": f"{win[o]['sh000001_up']:.0f}%", "创业板指平均": f(win[o]["sz399006"]), "科创综指平均": f(win[o]["sh000680"]),
                 "上涨家数占比": f"{win[o]['ratio']:.1f}%", "次数": win[o]["n"]} for o in OFF]]))],
        key=f"<b>交割日前一天最弱，交割日当天次之，交割后转强。</b>前一天上证平均 {f(sh1['all']['mean'])}、上涨概率 {sh1['all']['up']:.0f}%；交割日当天 {f(sh0['all']['mean'])}、{sh0['all']['up']:.0f}%；平时 {f(bd['sh000001'])}、{bd['sh000001_up']:.0f}%。",
        src=f"数据：2023-01 至 {asof} 共 {nfut} 个股指期货交割日（每月第三个周五，遇休市顺延），前后各 5 个交易日的指数收盘涨跌；柱下方为上证上涨概率。{SRC}")

    kpis = [
        dict(k="交割前一天 · 上证上涨概率", v=f"{sh1['all']['up']:.0f}%", s=f"其他周四 {sh1['wd']['b_up']:.0f}%，平均 {f(sh1['all']['mean'])}", cls="down"),
        dict(k="交割前一天 · 上涨家数占比", v=f"{b1['all']['ev']['ratio']:.0f}%", s=f"平时 {b1['all']['base']['ratio']:.0f}%，{b1['all']['ev']['weak']:.0f}% 的日子跌多涨少", cls="down"),
        dict(k="交割日当天 · 上证大跌概率", v=f"{sh0['all']['big']:.0f}%", s=f"平时 {sh0['all']['b_big']:.0f}%，其他周五 {sh0['wd']['b_big']:.0f}%", cls="down"),
        dict(k="交割日当天 · 上证上涨概率", v=f"{sh0['all']['up']:.0f}%", s=f"平时 {sh0['all']['b_up']:.0f}%，其他周五 {sh0['wd']['b_up']:.0f}%"),
        dict(k="交割日当天 · 上涨家数占比", v=f"{fm['breadth']['all']['ev']['ratio']:.0f}%", s=f"平时 {fm['breadth']['all']['base']['ratio']:.0f}%，差别不显著"),
        dict(k="ETF 期权到期日 · 上证上涨概率", v=f"{om['idx']['sh000001']['all']['up']:.0f}%", s=f"平时 {om['idx']['sh000001']['all']['b_up']:.0f}%，没有影响"),
    ]

    qs = [("q1", "股指期货交割日当天，三大指数涨跌和平时有区别吗？", "核心问题：交割日当天指数是否更容易跌；同时和其他周五比，排除星期几的影响。"),
          ("q2", "交割日当天，上涨家数和下跌家数有区别吗？", "指数只代表权重股，家数看整个市场是不是普遍走弱。"),
          ("q3", "交割日前一天的市场情况怎样？", "交割前机构移仓、平仓可能提前发生，看前一天的指数和家数。"),
          ("q4", "交割前后几天的走势有什么规律？", "确认弱势集中在哪几天，交割之后是否回升。"),
          ("q5", "ETF 期权到期日有没有同样的现象？", "期权到期是另一类交割日（每月第四个周三），检验是否也有影响。"),
          ("q6", "这个现象是一直存在，还是近几年才有？", "按年拆开，并用 2015~2022 年作参考，判断规律是否稳定。")]

    method = [("样本", f"主结论：2023-01 至 {asof}；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2025 年 1 月正式发布，2020 年起用回溯数据）。"),
              ("股指期货交割日", "沪深300、上证50、中证500、中证1000 股指期货（以及中金所股指期权）的到期日：合约月份第三个周五，遇休市顺延到下一交易日。每月一次。"),
              ("ETF 期权到期日", "上交所、深交所 ETF 期权的到期日：合约月份第四个周三，遇休市顺延。每月一次。"),
              ("交割日前一天", "交割日之前的一个交易日（通常是周四）。"),
              ("上涨 / 下跌家数", "全部 A 股当天前复权涨跌 > 0 记上涨、< 0 记下跌，停牌不计；上涨家数占比 = 上涨 ÷（上涨 + 下跌）。家数数据从 2021-11 开始（用的是现有上市股票，不含已退市股票）。"),
              ("对照", "平时 = 同时期所有非交割日（以及非交割前一天）；同星期几 = 同时期其他周五（交割日）或其他周四（前一天）。"),
              ("大跌", "当天收盘跌幅 ≥ 1%。"),
              ("显著性", "Mann-Whitney 检验（比较两组涨跌分布），p 值 < 0.05 视为显著，红底标出。")]

    s1 = dict(id="q1", blocks=[("chart", "c1", dict(
        type="bar", title="股指期货交割日当天上涨概率（2023 起）", unit="prob", d=0, labels=True, cats=list(N.values()),
        series=[dict(name="平时", color=BASE, values=[fm["idx"][c]["all"]["b_up"] for c in N]),
                dict(name="其他周五", color=WD, values=[fm["idx"][c]["wd"]["b_up"] for c in N]),
                dict(name="交割日", color=EV, values=[fm["idx"][c]["all"]["up"] for c in N])],
        extra=[[{"平均涨跌": f(fm["idx"][c]["all"]["b_mean"]), "大跌概率": f"{fm['idx'][c]['all']['b_big']:.0f}%"} for c in N],
               [{"平均涨跌": f(fm["idx"][c]["wd"]["b_mean"]), "大跌概率": f"{fm['idx'][c]['wd']['b_big']:.0f}%"} for c in N],
               [{"平均涨跌": f(fm["idx"][c]["all"]["mean"]), "大跌概率": f"{fm['idx'][c]['all']['big']:.0f}%", "次数": fm["idx"][c]["all"]["n"]} for c in N]])),
        ("table", idx_table(fm, "交割日", "其他周五"))],
        key=f"<b>交割日当天偏弱，但和其他周五比差别不大。</b>三大指数平均都小跌（上证 {f(sh0['all']['mean'])}），上证上涨概率 {sh0['all']['up']:.0f}%、大跌概率 {sh0['all']['big']:.0f}%（平时 {sh0['all']['b_big']:.0f}%）；但周五本来就偏弱，和其他周五比 p 值都在 0.5 以上，不算显著。",
        src=f"数据：2023-01 至 {asof}，{nfut} 个交割日 vs 其余交易日；绿底 = 明显偏弱。{SRC}")

    s2 = dict(id="q2", blocks=[("chart", "c2", br_chart(fm, "交割日", "其他周五", "交割日当天平均上涨 / 下跌家数")), ("table", br_table(fm, "交割日", "其他周五"))],
              key=f"<b>交割日当天跌多涨少，但和平时差别不大。</b>上涨家数占比 {fm['breadth']['all']['ev']['ratio']:.1f}%，平时 {fm['breadth']['all']['base']['ratio']:.1f}%、其他周五 {fm['breadth']['wd']['base']['ratio']:.1f}%（p = {fm['breadth']['wd']['p']:.2f}）。",
              src=f"数据：2023-01 至 {asof}，全 A 股约 5000 只的每日涨跌家数。{SRC}")

    s3 = dict(id="q3", blocks=[("chart", "c3", dict(
        type="bar", title="交割日前一天上涨概率（2023 起）", unit="prob", d=0, labels=True, cats=list(N.values()) + ["上涨家数占比"],
        series=[dict(name="平时", color=BASE, values=[f1["idx"][c]["all"]["b_up"] for c in N] + [b1["all"]["base"]["ratio"]]),
                dict(name="其他周四", color=WD, values=[f1["idx"][c]["wd"]["b_up"] for c in N] + [b1["wd"]["base"]["ratio"]]),
                dict(name="交割前一天", color=T1C, values=[f1["idx"][c]["all"]["up"] for c in N] + [b1["all"]["ev"]["ratio"]])],
        extra=[[{"平均涨跌": f(f1["idx"][c]["all"]["b_mean"])} for c in N] + [{"平均上涨家数": b1["all"]["base"]["up"]}],
               [{"平均涨跌": f(f1["idx"][c]["wd"]["b_mean"])} for c in N] + [{"平均上涨家数": b1["wd"]["base"]["up"]}],
               [{"平均涨跌": f(f1["idx"][c]["all"]["mean"]), "大跌概率": f"{f1['idx'][c]['all']['big']:.0f}%", "p 值（对其他周四）": f"{f1['idx'][c]['wd']['p']:.3f}"} for c in N] +
               [{"平均上涨家数": b1["all"]["ev"]["up"], "平均下跌家数": b1["all"]["ev"]["down"], "p 值": f"{b1['wd']['p']:.3f}"}]])),
        ("table", idx_table(f1, "前一天", "其他周四")),
        ("chart", "c3b", br_chart(f1, "交割前一天", "其他周四", "交割日前一天平均上涨 / 下跌家数")),
        ("table", br_table(f1, "交割前一天", "其他周四"))],
        key=f"<b>交割日前一天是最弱的一天，而且显著。</b>上证平均 {f(sh1['all']['mean'])}、上涨概率 {sh1['all']['up']:.0f}%（其他周四 {f(sh1['wd']['b_mean'])}、{sh1['wd']['b_up']:.0f}%，p = {sh1['wd']['p']:.3f}）；创业板指平均 {f(f1['idx']['sz399006']['all']['mean'])}、上涨概率 {f1['idx']['sz399006']['all']['up']:.0f}%（p = {f1['idx']['sz399006']['wd']['p']:.3f}），方向一致但不够显著；科创综指不明显（p = {f1['idx']['sh000680']['wd']['p']:.3f}）。上涨家数占比只有 {b1['all']['ev']['ratio']:.0f}%，{b1['all']['ev']['weak']:.0f}% 的日子跌多涨少（平时 {b1['all']['base']['weak']:.0f}%）。",
        src=f"数据：2023-01 至 {asof}，{nfut} 个交割日前一天 vs 其余交易日 / 其他周四；红底 = p < 0.05。{SRC}")

    s4 = dict(id="q4", blocks=[("chart", "c4", dict(
        type="bar", title="交割日前后 5 天，三大指数平均涨跌", unit="ret", d=2, cats=[lab(int(o)) for o in OFF],
        series=[dict(name=N[c], values=[win[o][c] for o in OFF]) for c in N],
        extra=[[{"上涨概率": f"{win[o][c + '_up']:.0f}%"} for o in OFF] for c in N])),
        ("chart", "c4b", dict(type="bar", title="交割日前后 5 天，上涨家数占比（虚线 = 平时）", unit="pct", d=1, labels=True, cats=[lab(int(o)) for o in OFF],
                              series=[dict(name="上涨家数占比", values=[win[o]["ratio"] for o in OFF], colors=[T1C if o == "-1" else (EV if o == "0" else BASE) for o in OFF])],
                              baseLine=bd["ratio"], baseLabel=f"平时 {bd['ratio']:.1f}%"))],
        key=f"<b>弱势集中在交割前一天和当天，交割后第 2、3 天偏涨。</b>前一天上涨家数占比 {win['-1']['ratio']:.0f}%，是 11 天里最低；后 2 天上证平均 {f(win['2']['sh000001'])}。交割前一周整体累计略跌、交割后一周累计略涨，但都不显著。",
        src=f"数据：2023-01 至 {asof}，{nfut} 个交割日前后各 5 个交易日。{SRC}")

    oo, o1sh = om["idx"]["sh000001"], o1["idx"]["sh000001"]
    s5 = dict(id="q5", blocks=[("table", idx_table(om, "到期日", "其他周三")), ("table", idx_table(o1, "前一天", "同星期几")),
                               ("table", br_table(om, "到期日", "其他周三"))],
              key=f"<b>ETF 期权到期日没有影响。</b>当天上证平均 {f(oo['all']['mean'])}、上涨概率 {oo['all']['up']:.0f}%，和平时 {oo['all']['b_up']:.0f}% 几乎一样；上涨家数占比 {om['breadth']['all']['ev']['ratio']:.0f}%（平时 {om['breadth']['all']['base']['ratio']:.0f}%）。前一天也没有偏弱（上证 {f(o1sh['all']['mean'])}）。",
              src=f"数据：2023-01 至 {asof}，{oo['all']['n']} 个 ETF 期权到期日（每月第四个周三）。三张表依次为：到期日当天、到期日前一天的指数涨跌，到期日当天家数。{SRC}")

    by = R["byyear"]["fut"]; ys = [str(y) for y in range(2015, 2027)]
    yrows = [[y + ("（参考）" if int(y) < 2023 else ""), by[y]["n"], pc(by[y]["t1"]), pp(by[y]["t1_up"], 0), pc(by[y]["t0"]), pp(by[y]["t0_up"], 0), pc(by[y]["base"]), pp(by[y]["base_up"], 0),
              pp(by[y]["r1"]) if by[y]["r1"] else "—", pp(by[y]["r0"]) if by[y]["r0"] else "—", pp(by[y]["rb"]) if by[y]["rb"] else "—"] for y in ys]
    yhot = {}
    for i, y in enumerate(ys):
        if by[y]["t1"] < by[y]["base"] - 0.2: yhot[(i, 2)] = "cool"
        if by[y]["t0"] < by[y]["base"] - 0.2: yhot[(i, 4)] = "cool"
    s6 = dict(id="q6", blocks=[("chart", "c6", dict(
        type="bar", title="每年股指期货交割前一天、交割日的上证平均涨跌", unit="ret", d=2, cats=ys,
        series=[dict(name="交割前一天", color=T1C, values=[by[y]["t1"] for y in ys]), dict(name="交割日", color=EV, values=[by[y]["t0"] for y in ys]),
                dict(name="平时", color=BASE, values=[by[y]["base"] for y in ys])],
        extra=[[{"上涨概率": f"{by[y]['t1_up']}%"} for y in ys], [{"上涨概率": f"{by[y]['t0_up']}%"} for y in ys], [{"上涨概率": f"{by[y]['base_up']}%"} for y in ys]])),
        ("table", table(["年份", "次数", "前一天平均", "前一天上涨", "交割日平均", "交割日上涨", "平时平均", "平时上涨", "前一天家数占比", "交割日家数占比", "平时家数占比"],
                        yrows, right=tuple(range(1, 11)), hot=yhot))],
        key=f"<b>近几年才有，2015~2022 年没有。</b>2023、2025、2026 年交割前一天都明显偏弱，2024 年不明显；2015~2022 年交割前一天上证平均 {f(f1r['idx']['sh000001']['all']['mean'])}、交割日 {f(fr['idx']['sh000001']['all']['mean'])}，和平时没有差别。",
        src=f"数据：2015-01 至 {asof} 每年 12 个交割日；家数从 2021-11 起才有。绿底 = 比当年平时低 0.2 个百分点以上。{SRC}")

    q = R["quarter"]["fut"]
    ex = table(["检验过的因素", "结果", "结论"], [
        ["季月（3、6、9、12 月）交割 vs 非季月", f"季月交割日上证 {f(q['季月']['idx']['sh000001']['mean'])}（{q['季月']['idx']['sh000001']['n']} 次），非季月 {f(q['非季月']['idx']['sh000001']['mean'])}（{q['非季月']['idx']['sh000001']['n']} 次）", "季月并不更弱，持仓大小不是原因"],
        ["交割后反弹", f"交割后 5 天上证累计平均约 +0.47%，上涨 57%（平时 5 天约 +0.11%、52%）", "偏涨但不显著，不能作为买入依据"],
        ["ETF 期权到期日", f"当天、前一天指数和家数都和平时一样", "没有影响"],
    ])
    s7 = dict(id="ex", q="排除的因素", blocks=[("table", ex)], src=f"数据：2023-01 至 {asof}。{SRC}")

    return dict(
        concl=["股指期货交割日<mark>前一天上证指数明显偏弱</mark>，<mark>跌多涨少</mark>的家数也更多；创业板指方向一致但较弱，<mark>科创综指不明显</mark>。",
               "交割日<mark>当天也偏弱</mark>，上证更容易大跌，但和普通周五比差别不大。",
               "交割之后几天<mark>偏强</mark>，弱势<mark>不会延续</mark>。",
               "<mark>ETF 期权到期日没有影响</mark>，指数和涨跌家数都和平时一样。",
               "这个现象<mark>2023 年以后才出现</mark>，2015~2022 年没有。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {asof}；平时 = 同期其余交易日。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7], history=[])
