import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\announce\results_zj.json", encoding="utf-8"))
X = json.load(open(r"D:\theory-research\research\announce\results_zj2.json", encoding="utf-8"))
SRC = "来源：巨潮资讯网公告全文检索（减持预披露）、东方财富数据中心（股东减持明细）；个股日线为新浪财经（前复权），流通市值 = 收盘价 × 流通股本"
BASE, UP, DOWN = "#8B8F96", "#D55E00", "#009E73"


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def g(o, m, k="mean"):
    return None if not o or not o.get(m) else o[m][k]


def hc(o, m):
    return "hot" if o[m]["mean"] > o[m]["base"] else "cool"


def sig(o, m):
    return bool(o and o.get(m) and o[m]["p"] < 0.05)


HEAD = ["", "次数", "公告当天", "之后 20 天", "从公告前算 20 天", "从公告前算 60 天", "同类股票平时 60 天", "60 天跑赢概率 / 平时", "p 值"]


def row(lab, o):
    return [lab, f'{o["n"]}', pc(g(o, "d0")), pc(g(o, "p20")), pc(g(o, "n20")), pc(g(o, "n60")), pc(g(o, "n60", "base")),
            "—" if not o.get("n60") else f'{o["n60"]["up"]:.0f}% <span class="lbl">/ {o["n60"]["bup"]:.0f}%</span>', "—" if not o.get("n60") else f'{o["n60"]["p"]:.3f}']


def rows(items):
    rr, h = [], {}
    for i, (lab, o) in enumerate(items):
        rr.append(row(lab, o))
        for j, m in [(3, "p20"), (4, "n20"), (5, "n60")]:
            if sig(o, m): h[(i, j)] = hc(o, m)
    return table(HEAD, rr, right=tuple(range(1, 9)), hot=h)


def spec():
    asof, A = R["asof"], X["all"]
    PF = X["prof"]
    core_items = [("全部减持预披露", A)] + [(o["g"], o) for o in PF] + [("ST 股", X["st"]), ("股价 > 50 元 · 2023~2024 年", X["hp_23"]), ("股价 > 50 元 · 2025 年以来", X["hp_25"])]
    core = dict(h=f"2023 年以来 {R['n']:,} 次减持预披露：从公告前一天收盘算起，60 天后跑赢同类股票了吗", blocks=[
        ("chart", "core", dict(type="bar", title="从公告前一天收盘算起 60 天的超额涨跌：减持预披露 vs 同类股票平时", unit="ret", d=2, labels=True,
                               cats=["全部", "小微盘高换手涨停", "小微盘已大涨", "微盘低换手", "小微盘低价", "微盘深度回撤", "ST 股", "高价股 23~24 年", "高价股 25 年起"],
                               series=[dict(name="减持预披露后", values=[g(o, "n60") for _, o in core_items], colors=[UP if (g(o, "n60") or 0) > (g(o, "n60", "base") or 0) else DOWN for _, o in core_items]),
                                       dict(name="同类股票平时", color=BASE, values=[g(o, "n60", "base") for _, o in core_items])],
                               extra=[[{"分组": lab, "次数": o["n"], "公告当天": f(g(o, "d0")), "之后 20 天": f(g(o, "p20")), "p 值": g(o, "n60", "p")} for lab, o in core_items],
                                      [{"跑赢概率": f'{g(o, "n60", "bup"):.0f}%'} for _, o in core_items]])),
        ("table", rows(core_items))],
        key=f"<b>减持预告后整体是跌，不是涨。</b>公告当天平均 {f(A['d0']['mean'])}，只有 {A['d0']['up']:.0f}% 的股票跑赢（平时 {A['d0']['bup']:.0f}%）；从公告前算起 60 天仍 {f(A['n60']['mean'])}。"
            f"<b>带「庄股」特征的几类股票都没有被拉升</b>，小微盘高换手近期涨停的 60 天 {f(PF[0]['n60']['mean'])}，比同类平时（{f(PF[0]['n60']['base'])}）还差。"
            f"<b>唯一公告后反而涨的是 2025 年以来的高价股</b>：60 天 {f(X['hp_25']['n60']['mean'])}（同类平时 {f(X['hp_25']['n60']['base'])}，p = {X['hp_25']['n60']['p']:.4f}），2023~2024 年同类股票是 {f(X['hp_23']['n60']['mean'])}。",
        src=f"数据：2023-01 至 {asof}，沪深 A 股减持预披露（同一只股票 60 天内只算第一次）；超额涨跌 = 个股涨跌 − 同市值组平均；「从公告前算」= 公告前一天收盘到之后 N 天的超额涨跌（含公告当天）；同类股票平时 = 同样特征的所有股票任意一天之后 N 天的超额涨跌；红底 / 绿底 = 显著好于 / 差于同类平时（p < 0.05）。{SRC}")

    pg = R["pump"]
    sd = {o["g"] == "True": o for o in R["sold"]}
    kpis = [
        dict(k="公告当天 · 跑赢同类股票的概率", v=f"{A['d0']['up']:.0f}%", s=f"平时 {A['d0']['bup']:.0f}%；平均 {f(A['d0']['mean'])}", cls="down"),
        dict(k="从公告前算 · 60 天超额涨跌", v=f(A["n60"]["mean"]), s=f"跑赢概率 {A['n60']['up']:.0f}%（平时 {A['n60']['bup']:.0f}%，p = {A['n60']['p']:.3f}）", cls="down"),
        dict(k="小微盘 + 高换手 + 近期涨停 · 60 天", v=f(PF[0]["n60"]["mean"]), s=f"同类平时 {f(PF[0]['n60']['base'])}；没有被拉升", cls="down"),
        dict(k="股价 > 50 元 · 2025 年以来 · 60 天", v=f(X["hp_25"]["n60"]["mean"]), s=f"同类平时 {f(X['hp_25']['n60']['base'])}（p = {X['hp_25']['n60']['p']:.4f}）；2023~2024 年 {f(X['hp_23']['n60']['mean'])}", cls="up"),
        dict(k="60 天内出现大幅拉升的概率", v=f"{pg['ev']:.0f}%", s=f"平时 {pg['base']:.0f}%；拉升 = 累计超额涨幅一度超过 30%"),
        dict(k="之后真减持了 · 公告后 60 天", v=f(sd[True]["p60"]["mean"]), s=f"没减持的 {f(sd[False]['p60']['mean'])}；股东多是看到上涨才卖", cls="up"),
    ]

    qs = [("q1", "减持预告后，股价整体是涨还是跌？", "核心问题：说法认为「发预告后反而会涨」，先看全部样本。"),
          ("q2", "带「庄股」特征的股票，减持预告后会被拉升吗？", "说法针对的是庄家控盘的股票；用小微盘、高换手、近期涨停、已大涨、低价、ST 等特征近似。"),
          ("q3", "按单个特征分：哪类股票减持预告后表现更好？", "不局限于市值，逐个检查板块、换手、涨停、股价、波动、事前涨跌、回撤，找出例外。"),
          ("q4", "例外：2025 年以来的高价股为什么公告后反而涨？", "检查这个例外是否稳定（分年份、分板块），判断是庄家拉升还是行情造成的。"),
          ("q5", "谁减持，有区别吗？", "说法提到「联合实控人」，看控股股东 / 实控人减持和其他股东减持是否不同。"),
          ("q6", "公告当天不跌反涨的，之后会继续涨吗？", "如果有人配合拉升，当天不跌的股票之后应该继续涨。"),
          ("q7", "公告后出现大幅拉升的概率高吗？", "拉升不一定体现在平均数上，看「一度大涨」的比例。"),
          ("q8", "后来真的减持了的股票，走势有什么不同？", "说法认为是先拉升再卖出；看真正卖出和没卖出的股票。"),
          ("ex", "排除的因素", "两两组合扫描、行情状态、年份。")]

    method = [("样本", f"2023-01 至 {asof}，沪深 A 股减持预披露公告 {R['n']:,} 次（标题含「减持」且含「计划 / 预披露 / 拟」，剔除进展、结果、届满、终止等；同一只股票 60 天内只算第一次）。"),
              ("公告当天", "公告发布日当天或之后的第一个交易日；创业板公告在巨潮上的日期比股价反应早一天，取公告日和下一个交易日两天合计。"),
              ("超额涨跌", "个股涨跌 − 同市值组（大盘 ≥ 300 亿、中盘 100~300 亿、小盘 30~100 亿、微盘 < 30 亿流通市值）所有股票当天平均涨跌；多天直接相加。"),
              ("之后 N 天", "从公告当天收盘算起之后 N 个交易日的超额涨跌（公告当天收盘买入）。"),
              ("从公告前算 N 天", "从公告前一天收盘算起，含公告当天在内的超额涨跌，用来检验「发预告后反而会涨」。"),
              ("同类股票平时", "2023 年以来所有股票、所有交易日（抽样 150 万个）中，特征相同（同一分组）的股票之后 N 天的超额涨跌。扣掉「这类股票本来就涨 / 跌」的影响。"),
              ("特征", "均用公告前一天的数据：板块；换手率 = 前 20 天日均成交额 ÷ 流通市值；涨停次数 = 前 20 天收盘涨幅 ≥ 9.5%（创业板、科创板 ≥ 19.5%）的天数；股价 = 不复权收盘价；波动 = 前 20 天日涨跌的标准差；事前走势 = 前 20 / 60 天超额涨跌；回撤 = 离 250 日最高价的跌幅；ST 按公告时的简称。"),
              ("减持人", "按公告标题里的身份：控股股东 / 实控人、董监高（董事、监事、高管）、其他股东（5% 以上股东、投资机构等）。"),
              ("大幅拉升", "公告后 60 天内，累计超额涨幅最高点超过 30%。"),
              ("之后真减持", "公告后 180 天内东方财富有该股票的股东开始减持（按减持开始日）；公告标题没有股东名字，只能按股票匹配，不一定是发预告的那位股东；离数据截止不满 180 天的公告不参与这项比较。"),
              ("剔除", "新股上市前 20 个交易日、单日涨跌超 ±21% 的异常数据；股票池为目前仍在交易的股票。"),
              ("显著性", "事件组与同类平时比较用 Welch t 检验；p < 0.05 视为显著。两两组合扫描用 Bonferroni 校正（p 值 × 检验次数）。")]

    P = X["path"]; xs = [f"第{d}天" if d else "公告当天" for d in range(-10, 61)]
    a = A
    s1 = dict(id="q1", blocks=[
        ("chart", "c1", dict(type="line", title="减持预披露前后的累计超额涨跌（公告前一天收盘 = 0）", unit="ret", x=xs,
                             series=[dict(name="全部减持预披露", color="#0072B2", values=P["全部减持预披露"])])),
        ("table", table(["", "公告当天", "之后 5 天", "之后 20 天", "之后 60 天", "从公告前算 20 天", "从公告前算 60 天"],
                        [["平均超额涨跌", pc(a["d0"]["mean"]), pc(R["all"]["p5"]["mean"]), pc(a["p20"]["mean"]), pc(a["p60"]["mean"]), pc(a["n20"]["mean"]), pc(a["n60"]["mean"])],
                         ["跑赢概率", pp(a["d0"]["up"], 0), pp(R["all"]["p5"]["up"], 0), pp(a["p20"]["up"], 0), pp(a["p60"]["up"], 0), pp(a["n20"]["up"], 0), pp(a["n60"]["up"], 0)],
                         ["平时跑赢概率", pp(a["d0"]["bup"], 0), pp(R["all"]["p5"]["bup"], 0), pp(a["p20"]["bup"], 0), pp(a["p60"]["bup"], 0), pp(a["n20"]["bup"], 0), pp(a["n60"]["bup"], 0)],
                         ["p 值", f'{a["d0"]["p"]:.3f}', f'{R["all"]["p5"]["p"]:.3f}', f'{a["p20"]["p"]:.3f}', f'{a["p60"]["p"]:.3f}', f'{a["n20"]["p"]:.3f}', f'{a["n60"]["p"]:.3f}']],
                        right=(1, 2, 3, 4, 5, 6), hot={(0, 1): "cool", (0, 3): "hot", (0, 4): "hot", (0, 5): "cool", (0, 6): "cool"}))],
        key=f"<b>公告当天大跌，之后涨回一部分，但 60 天后仍低于公告前。</b>当天 {f(a['d0']['mean'])}、跑赢概率 {a['d0']['up']:.0f}%（平时 {a['d0']['bup']:.0f}%）；之后 60 天涨回 {f(a['p60']['mean'])}；从公告前算 60 天 {f(a['n60']['mean'])}，跑赢概率 {a['n60']['up']:.0f}%（平时 {a['n60']['bup']:.0f}%）。",
        src=f"数据：2023-01 至 {asof}，{R['n']:,} 次减持预披露；悬停看每天的累计超额涨跌；平时 = 所有股票任意一天的同口径数据。{SRC}")

    s2 = dict(id="q2", blocks=[
        ("chart", "c2", dict(type="bar", title="带「庄股」特征的股票：从公告前算 60 天的超额涨跌 vs 同类平时", unit="ret", d=2, labels=True,
                             cats=[o["g"].split("（")[0] for o in PF] + ["ST 股"],
                             series=[dict(name="减持预披露后", values=[o["n60"]["mean"] for o in PF + [X["st"]]], color=DOWN),
                                     dict(name="同类股票平时", color=BASE, values=[o["n60"]["base"] for o in PF + [X["st"]]])],
                             extra=[[{"次数": o["n"], "公告当天": f(o["d0"]["mean"]), "之后 20 天": f(o["p20"]["mean"]), "p 值": o["n60"]["p"]} for o in PF + [X["st"]]], [{} for _ in PF + [X["st"]]]])),
        ("table", rows([(o["g"], o) for o in PF] + [("ST 股", X["st"])]))],
        key=f"<b>没有一类「庄股」在减持预告后跑赢同类股票。</b>小微盘 + 高换手 + 近期涨停：当天 {f(PF[0]['d0']['mean'])}，60 天 {f(PF[0]['n60']['mean'])}（同类平时 {f(PF[0]['n60']['base'])}）；微盘低换手、微盘深度回撤反而显著更差（{f(PF[2]['n60']['mean'])}、{f(PF[4]['n60']['mean'])}）。小微盘已大涨的，之后 20 天比同类少跌（{f(PF[1]['p20']['mean'])} vs {f(PF[1]['p20']['base'])}），但算上公告当天的下跌，和同类一样。",
        src=f"数据：2023-01 至 {asof}；同类平时 = 同样满足该组合条件的所有股票任意一天；ST 股的同类平时用全部股票。{SRC}")

    DIMS = ["bk", "board", "turn", "lu", "price", "vol", "pre60", "dd"]
    items, cats, ev, bs, ex = [], [], [], [], []
    for d in DIMS:
        for o in R["dims"][d]:
            items.append((f'{R["dn"][d]} · {o["g"]}', o)); cats.append(o["g"]); ev.append(g(o, "n60")); bs.append(g(o, "n60", "base"))
            ex.append({"分组": R["dn"][d], "次数": o["n"], "公告当天": f(g(o, "d0")), "之后 20 天": f(g(o, "p20")), "p 值": g(o, "n60", "p")})
    s3 = dict(id="q3", blocks=[
        ("chart", "c3", dict(type="bar", title="按单个特征分组：从公告前算 60 天的超额涨跌 vs 同类平时", unit="ret", d=1, labels=False, cats=cats, bw=12,
                             series=[dict(name="减持预披露后", values=ev, colors=[UP if (e or 0) > (b or 0) else DOWN for e, b in zip(ev, bs)]), dict(name="同类股票平时", color=BASE, values=bs)],
                             extra=[ex, [{} for _ in ex]])),
        ("table", rows(items))],
        key=f"<b>公告后表现好于同类的，只有高价股和科创板，不是庄股。</b>股价 > 50 元：60 天 {f(R['dims']['price'][4]['n60']['mean'])}（同类 {f(R['dims']['price'][4]['n60']['base'])}）；科创板 {f(R['dims']['board'][2]['n60']['mean'])}（同类 {f(R['dims']['board'][2]['n60']['base'])}）。"
            f"主板、低换手、深度回撤的股票更差（主板 {f(R['dims']['board'][0]['n60']['mean'])}，同类 {f(R['dims']['board'][0]['n60']['base'])}）。前 20 天有 2 次以上涨停的，60 天 {f(R['dims']['lu'][2]['n60']['mean'])}。",
        src=f"数据：2023-01 至 {asof}；每个分组都和同样特征的普通股票比；图中红色 = 好于同类，绿色 = 差于同类；悬停看次数和 p 值。{SRC}")

    HY, HB = X["hp_yr"], X["hp_bd"]
    s4 = dict(id="q4", blocks=[
        ("chart", "c4", dict(type="line", title="股价 > 50 元的股票：减持预披露前后的累计超额涨跌", unit="ret", x=xs,
                             series=[dict(name="2025 年以来", color=UP, values=P["股价 > 50 元 · 2025 年以来"]), dict(name="2023~2024 年", color="#0072B2", values=P["股价 > 50 元 · 2023~2024 年"]),
                                     dict(name="全部减持预披露", color=BASE, values=P["全部减持预披露"])])),
        ("table", rows([(f"{o['g']} 年", o) for o in HY] + [(f"2025 年以来 · {o['g']}", o) for o in HB] + [("股价 ≤ 50 元 · 2025 年以来", X["lo_25"])])),
        ("table", rows([(f"科创板 · {o['g']} 年", o) for o in X["kc_yr"]]))],
        key=f"<b>只在 2025 年以来成立，三个板块都有，2023~2024 年不成立。</b>高价股 2025 年 60 天 {f(HY[2]['n60']['mean'])}、2026 年 {f(HY[3]['n60']['mean'])}；2023 年 {f(HY[0]['n60']['mean'])}、2024 年 {f(HY[1]['n60']['mean'])}。同期 50 元以下的股票仍是 {f(X['lo_25']['n60']['mean'])}。"
            f"高价股公告当天照样大跌（{f(X['hp_25']['d0']['mean'])}），涨在之后几十天，和 2025 年以来高价科技股的整体行情一致，不像是为配合减持临时拉升。",
        src=f"数据：2023-01 至 {asof}；股价按公告前一天不复权收盘价；同类平时 = 同期同样股价区间（同板块）的所有股票。2026 年 60 天样本不含最近 3 个月的公告。{SRC}")

    W = R["who"]; WL = {"大股东": "控股股东 / 实控人", "董监高": "董事、监事、高管", "其他股东": "其他股东（5% 以上股东、投资机构等）"}
    s5 = dict(id="q5", blocks=[
        ("table", rows([(WL[o["g"]], o) for o in W]))],
        key=f"<b>控股股东减持，当天跌得最多，之后涨回也最多，60 天和平时差不多。</b>控股股东当天 {f(W[0]['d0']['mean'])}、之后 60 天 {f(W[0]['p60']['mean'])}、从公告前算 {f(W[0]['n60']['mean'])}（p = {W[0]['n60']['p']:.2f}）；其他股东从公告前算 {f(W[2]['n60']['mean'])}，显著跑输。",
        src=f"数据：2023-01 至 {asof}；同类平时用全部股票；按公告标题身份分类，同时有控股股东和董监高的归入控股股东。{SRC}")

    RC = R["react"]
    s6 = dict(id="q6", blocks=[
        ("chart", "c6", dict(type="bar", title="按公告当天的反应分组：之后 20 天、60 天的超额涨跌", unit="ret", d=2, labels=True, cats=[o["g"] for o in RC],
                             series=[dict(name="之后 20 天", color="#0072B2", values=[o["p20"]["mean"] for o in RC]), dict(name="之后 60 天", color="#E69F00", values=[o["p60"]["mean"] for o in RC])],
                             extra=[[{"次数": o["n"], "当天": f(o["d0"]["mean"]), "p 值": o["p20"]["p"]} for o in RC], [{"p 值": o["p60"]["p"]} for o in RC]])),
        ("table", rows([(o["g"], o) for o in RC]))],
        key=f"<b>当天不跌反涨的占 {RC[2]['n'] / R['n'] * 100:.0f}%，之后没有继续明显上涨。</b>之后 20 天 {f(RC[2]['p20']['mean'])}（p = {RC[2]['p20']['p']:.2f}）、60 天 {f(RC[2]['p60']['mean'])}；反而是当天跌超 3% 的之后涨回更多（20 天 {f(RC[0]['p20']['mean'])}），但从公告前算 60 天仍 {f(RC[0]['n60']['mean'])}。",
        src=f"数据：2023-01 至 {asof}；当天 = 公告当天的超额涨跌；平时用全部股票。{SRC}")

    PB = R["pump_g"]
    s7 = dict(id="q7", blocks=[
        ("chart", "c7", dict(type="bar", title="公告后 60 天内一度累计跑赢超过 30% 的比例（灰 = 同类平时）", unit="pct", d=0, labels=True,
                             cats=["全部"] + [o["g"] for o in PB["bk"]] + [o["g"] for o in PB["board"]],
                             series=[dict(name="减持预披露后", color=UP, values=[pg["ev"]] + [o["ev"] for o in PB["bk"]] + [o["ev"] for o in PB["board"]]),
                                     dict(name="同类股票平时", color=BASE, values=[pg["base"]] + [o["base"] for o in PB["bk"]] + [o["base"] for o in PB["board"]])]))],
        key=f"<b>大幅拉升略多于平时，但多出来的在大盘、中盘股，不在微盘股。</b>全部 {pg['ev']:.0f}% vs 平时 {pg['base']:.0f}%；大盘股 {PB['bk'][0]['ev']:.0f}% vs {PB['bk'][0]['base']:.0f}%、中盘股 {PB['bk'][1]['ev']:.0f}% vs {PB['bk'][1]['base']:.0f}%；微盘股 {PB['bk'][3]['ev']:.0f}% vs {PB['bk'][3]['base']:.0f}%，和平时一样。这主要是公告后波动变大、先跌后涨的结果。",
        src=f"数据：2023-01 至 {asof}；拉升 = 公告当天之后 60 个交易日内，累计超额涨跌的最高点超过 30%；平时 = 同市值组（同板块）所有股票任意一天之后 60 天的同口径比例。{SRC}")

    s8 = dict(id="q8", blocks=[
        ("table", rows([("之后 180 天内真的减持了", sd[True]), ("之后 180 天内没有减持记录", sd[False])]))],
        key=f"<b>真的卖出的，多是公告后股价走强的；没卖的，多是股价走弱的。</b>真减持的之后 60 天 {f(sd[True]['p60']['mean'])}，没减持的 {f(sd[False]['p60']['mean'])}。这是股东「涨了才卖、跌了就不卖」的结果（减持价格、减持规则也限制低价卖出），而且只有事后才知道，不能用来提前判断，也不能证明有人配合拉升。",
        src=f"数据：2023-01 至 {asof}，只含公告后已满 180 天的预告；是否减持按公告后 180 天内东方财富股东减持明细的开始日判断，按股票匹配；平时用全部股票。{SRC}")

    sp = R["scan_pos"]; ok = [o for o in sp if o["bonf"] < 0.05]
    Y = R["yr"]
    exr = table(["检验过的因素", "结果", "结论"], [
        [f"两两特征组合（{R['scan_n']} 组）", "校正多重检验后显著好于同类的只有：" + "；".join(f"{o['d1']}「{o['v1']}」+ {o['d2']}「{o['v2']}」" for o in ok), "全部是高价股 / 科创板、近期没有涨停的股票，没有任何带庄股特征的组合"],
        ["行情状态", " / ".join(f"{o['g']} 60 天 {f(o['n60']['mean'])}" for o in R["dims"]["st"]), "两种行情都低于公告前"],
        ["年份（全部股票）", "、".join(f"{y} 年 {f(Y[y]['n60']['mean'])}" for y in Y), "2023~2024 年明显跌，2025 年以来跌完能涨回，主要来自高价股"],
    ])
    s9 = dict(id="ex", blocks=[("table", exr)], src=f"数据：2023-01 至 {asof}；格子内为从公告前算 60 天的超额涨跌。{SRC}")

    return dict(
        concl=["整体<mark>不成立</mark>：减持预告发出后，<mark>四分之三的股票当天跑输</mark>，从公告前算起 60 天后仍跑输同类股票，不是「发了预告反而涨」。",
               "<mark>带「庄股」特征的股票</mark>（小微盘、高换手、近期涨停、已经大涨、低价、筹码集中、ST）<mark>都没有被拉升</mark>，有的比同类更弱。",
               "唯一的例外是 <mark>2025 年以来股价 50 元以上的高价股</mark>：当天照样跌，之后几十天明显跑赢，三个板块都有；<mark>2023~2024 年不成立</mark>，更像高价科技股的行情，而不是庄家配合拉升。",
               "控股股东减持当天跌得最多、之后涨回也最多；<mark>当天不跌反涨的，之后没有继续上涨</mark>。",
               "<mark>后来真的卖出的股票，多是公告后走强的</mark>——股东涨了才卖，只有事后才知道，不能用来提前判断。"],
        core=core, kpis=kpis,
        kpi_src=f"数据：2023-01 至 {asof}，{R['n']:,} 次减持预披露；超额涨跌相对同市值组平均；平时 = 同类股票任意一天的同口径数据。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7, s8, s9], history=[("第1版（真减持含未满 180 天、按结果公告日）", "reduce-pump-old1.html")])
