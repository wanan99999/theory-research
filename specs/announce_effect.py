import json
from _x import pc, pp, table

R = json.load(open(r"D:\theory-research\research\announce\results.json", encoding="utf-8"))
B = R["buckets"]
BL = ["大盘股（≥300 亿）", "中盘股（100~300 亿）", "小盘股（30~100 亿）", "微盘股（<30 亿）"]
COL = ["#0072B2", "#E69F00", "#CC79A7", "#009E73"]
T3 = ["增持计划", "回购预案", "减持计划"]
TN = {"增持计划": "增持计划公告", "回购预案": "回购方案公告", "减持计划": "减持预披露公告", "增持结果": "增持结果公告", "减持结果": "减持结果公告"}
SRC = "来源：巨潮资讯网公告全文检索（增持 / 减持 / 回购方案 / 提议回购）、东方财富数据中心（股东增减持明细、股票回购）；个股日线为新浪财经（前复权），流通市值 = 收盘价 × 流通股本"


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def g(b, m, k="mean"):
    return None if not b or not b.get(m) else b[m][k]


def ptxt(b, m):
    return "—" if not b or not b.get(m) else f'{b[m]["p"]:.3f}'


def hot_p(b, m):
    return bool(b and b.get(m) and b[m]["p"] < 0.05)


def hc(b, m):
    return "hot" if b[m]["mean"] > 0 else "cool"


def bk_rows(t, blocks, labels):
    """一行：次数、当天、当天上涨概率/平时、开盘跳空、之后5天、之后20天、20天跑赢概率/平时、p"""
    rows, hot = [], {}
    for i, (lab, b) in enumerate(zip(labels, blocks)):
        base = R["base"][i] if i < 4 else None
        rows.append([lab, f'{b["d0"]["n"]}', pc(g(b, "d0")),
                     pp(g(b, "d0", "up"), 0) + (f' <span class="lbl">/ {base["d0"]["up"]:.0f}%</span>' if base else ""),
                     pc(g(b, "gap")), pc(g(b, "p5")), pc(g(b, "p20")),
                     pp(g(b, "p20", "up"), 0) + (f' <span class="lbl">/ {base["p20"]["up"]:.0f}%</span>' if base else ""),
                     ptxt(b, "p20")])
        if hot_p(b, "d0"): hot[(i, 2)] = hc(b, "d0")
        if hot_p(b, "p5"): hot[(i, 5)] = hc(b, "p5")
        if hot_p(b, "p20"): hot[(i, 6)] = hc(b, "p20")
    return rows, hot


HEAD = ["", "次数", "公告当天", "当天跑赢概率 / 平时", "其中开盘跳空", "之后 5 天", "之后 20 天", "20 天跑赢概率 / 平时", "20 天 p 值"]
RIGHT = tuple(range(1, 9))


def spec():
    asof = R["asof"]; A, K = R["all"], R["bk"]
    n3 = sum(R["n"][t] for t in T3)

    # 核心：三类公告当天超额涨跌，按市值分组
    core_rows, core_hot = [], {}
    for t in T3:
        r, h = bk_rows(t, K[t], [f"{TN[t]} · {b}" for b in B])
        o = len(core_rows); core_rows += r; core_hot.update({(i + o, j): v for (i, j), v in h.items()})
    core = dict(h=f"2023 年以来 {n3:,} 次增持、回购、减持公告：公告当天和之后 20 天跑赢同类股票多少", blocks=[
        ("chart", "core", dict(type="bar", title="公告当天的超额涨跌（相对同市值组平均），按市值分组", unit="ret", d=2, labels=True, cats=[TN[t] for t in T3],
                               series=[dict(name=B[k], color=COL[k], values=[K[t][k]["d0"]["mean"] for t in T3]) for k in range(4)],
                               extra=[[{"次数": K[t][k]["d0"]["n"], "当天跑赢概率": f'{K[t][k]["d0"]["up"]:.0f}%', "其中开盘跳空": f(K[t][k]["gap"]["mean"]),
                                        "之后 20 天": f(K[t][k]["p20"]["mean"])} for t in T3] for k in range(4)])),
        ("table", table(HEAD, core_rows, right=RIGHT, hot=core_hot))],
        key=f"<b>增持、回购当天跑赢约 1.3%，减持预披露当天跑输约 1.7%，八九成在开盘跳空里反映完。</b>减持预披露：大中小盘股 {f(K['减持计划'][2]['d0']['mean'])} ~ {f(K['减持计划'][1]['d0']['mean'])}、微盘股只有 {f(K['减持计划'][3]['d0']['mean'])}；回购：大盘股 {f(K['回购预案'][0]['d0']['mean'])}，小盘股 {f(K['回购预案'][2]['d0']['mean'])}。之后 20 天还能继续跑赢的，只有<b>回购的中盘、小盘、微盘股</b>（中盘 {f(K['回购预案'][1]['p20']['mean'])}、小盘 {f(K['回购预案'][2]['p20']['mean'])}、微盘 {f(K['回购预案'][3]['p20']['mean'])}）和<b>微盘股的增持</b>（{f(K['增持计划'][3]['p20']['mean'])}）；减持预披露后大中小盘股会涨回一部分。",
        src=f"数据：2023-01 至 {asof}，沪深 A 股；公告当天 = 公告发布后的第一个交易日（创业板为公告日和下一个交易日两天合计）；超额涨跌 = 个股涨跌 − 同市值组所有股票当天平均涨跌；之后 5 / 20 天从公告当天收盘算起；跑赢概率的「平时」= 同市值组所有股票任意一天的同口径概率；红底 / 绿底 = 显著跑赢 / 跑输（p < 0.05）。{SRC}")

    zp, hp, jp = A["增持计划"], A["回购预案"], A["减持计划"]
    kpis = [
        dict(k="增持计划 · 公告当天", v=f(zp["d0"]["mean"]), s=f"跑赢概率 {zp['d0']['up']:.0f}%，其中开盘跳空 {f(zp['gap']['mean'])}", cls="up"),
        dict(k="回购方案 · 公告当天", v=f(hp["d0"]["mean"]), s=f"跑赢概率 {hp['d0']['up']:.0f}%，其中开盘跳空 {f(hp['gap']['mean'])}", cls="up"),
        dict(k="减持预披露 · 公告当天", v=f(jp["d0"]["mean"]), s=f"跑赢概率 {jp['d0']['up']:.0f}%，其中开盘跳空 {f(jp['gap']['mean'])}", cls="down"),
        dict(k="回购 · 小盘股 · 之后 20 天", v=f(K["回购预案"][2]["p20"]["mean"]), s=f"跑赢概率 {K['回购预案'][2]['p20']['up']:.0f}%（平时 {R['base'][2]['p20']['up']:.0f}%，p = {K['回购预案'][2]['p20']['p']:.3f}）", cls="up"),
        dict(k="增持 / 回购前 20 天已跌超 10% · 之后 20 天", v=f"{R['pre']['增持计划']['前20日跌超10%']['p20']['mean']:+.1f}% / {R['pre']['回购预案']['前20日跌超10%']['p20']['mean']:+.1f}%",
             s=f"跑赢概率 {R['pre']['增持计划']['前20日跌超10%']['p20']['up']:.0f}% / {R['pre']['回购预案']['前20日跌超10%']['p20']['up']:.0f}%", cls="up"),
        dict(k="减持预披露 · 小盘股 · 之后 60 天", v=f(K["减持计划"][2]["p60"]["mean"]), s=f"当天 {f(K['减持计划'][2]['d0']['mean'])}，跌完涨回一部分（p = {K['减持计划'][2]['p60']['p']:.3f}）；微盘股 {f(K['减持计划'][3]['p60']['mean'])}", cls="up"),
    ]

    qs = [("q1", "公告当天股价怎么反应？大盘股、小票有区别吗？", "核心问题：三类公告是利好还是利空、幅度多大、不同市值是否不同。"),
          ("q2", "反应在开盘跳空还是盘中？", "公告大多在收盘后或开盘前发布；分清跳空和盘中，才知道看到公告后再买 / 卖还来不来得及。"),
          ("q3", "公告之后 5 天、20 天、60 天：继续涨跌还是回吐？", "看当天的反应是不够（会延续）还是过头（会修复），决定公告后能不能跟。"),
          ("q4", "公告前股价已经大跌或大涨，结果一样吗？", "增持、回购常在下跌后出现，减持常在上涨后出现；看事前走势是否改变效果。"),
          ("q5", "谁增持、谁减持，有区别吗？", "控股股东、董监高（董事、监事、高管）、其他股东（含投资机构）的动机不同。"),
          ("q6", "回购规模大小有影响吗？", "回购占总股本的比例越大，是否反应越大。"),
          ("q7", "增减持完成后的结果公告还有影响吗？", "很多增减持是事后才披露，看这类公告是否还有信息量。"),
          ("ex", "排除的因素", "检验过但没有改变结论的因素。")]

    method = [("样本", f"2023-01 至 {asof}，沪深 A 股（不含北交所）。增持计划 {R['n']['增持计划']:,} 次、回购方案 {R['n']['回购预案']:,} 次、减持预披露 {R['n']['减持计划']:,} 次；增持结果 {R['n']['增持结果']:,} 次、减持结果 {R['n']['减持结果']:,} 次。"),
              ("公告分类", "增持计划：标题含「增持」且含「计划 / 拟」，不含进展、结果、完成、届满、终止等；减持预披露：标题含「减持」且含「计划 / 预披露 / 拟」，同样剔除进展和结果类；回购方案：标题含「回购…方案 / 预案」或「提议回购」，剔除进展、注销、调整、H 股等。同一只股票同类公告 60 天内只算第一次。结果公告取东方财富股东增减持明细（买卖完成后披露）。"),
              ("公告当天", "公告发布日当天或之后的第一个交易日（公告大多在前一晚或当天开盘前发布）。创业板公告在巨潮上的日期比股价反应早一天，统一取公告日和下一个交易日两天合计，之后 N 天从第二天收盘算起。当天停牌的剔除。"),
              ("市值分组", "按公告前一天的流通市值：大盘股 ≥ 300 亿、中盘股 100~300 亿、小盘股 30~100 亿、微盘股 < 30 亿。"),
              ("超额涨跌", "个股当天涨跌 − 同一市值组所有股票当天的平均涨跌（等权）；多天的超额涨跌直接相加。这样大盘涨跌、大小盘风格都被扣掉。"),
              ("之后 N 天", "从公告当天收盘算起，之后 N 个交易日的超额涨跌之和，相当于公告当天收盘买入、持有 N 天；离数据截止不满 N 个交易日的公告不计入。"),
              ("跑赢概率", "超额涨跌 > 0 的比例。「平时」= 2023 年以来同市值组所有股票、所有交易日的同口径比例（普通股票的超额收益分布偏右，跑赢概率本来就低于 50%）。"),
              ("公告前走势", "公告前 20 个交易日的超额涨跌之和。"),
              ("回购规模", "计划回购数量占总股本比例（上下限取中间），按三等分分组。"),
              ("行情状态", "公告前一天上证指数在 60 日均线上方、且均线比 20 天前高 = 上涨趋势，其余 = 非上涨趋势。"),
              ("剔除", "新股上市前 20 个交易日、单日涨跌超 ±21% 的异常数据。股票池为目前仍在交易的股票（已退市的不在内）。"),
              ("显著性", "单组用 t 检验（超额涨跌是否不等于 0），组间用 Mann-Whitney 检验；p < 0.05 视为显著，红底 = 显著跑赢、绿底 = 显著跑输。")]

    # q1：表 = 各类 × 市值（已在核心）→ 这里放跑赢概率对比和大盘 vs 微盘差异
    bp = R["bk_p"]
    s1 = dict(id="q1", blocks=[
        ("chart", "c1", dict(type="bar", title="公告当天跑赢同市值组的概率（虚线 = 平时）", unit="pct", d=0, labels=True, cats=[TN[t] for t in T3],
                             series=[dict(name=B[k], color=COL[k], values=[K[t][k]["d0"]["up"] for t in T3]) for k in range(4)],
                             baseLine=sum(R["base"][k]["d0"]["up"] for k in range(4)) / 4, baseLabel="平时约 45%",
                             extra=[[{"平均超额": f(K[t][k]["d0"]["mean"]), "中位数": f(K[t][k]["d0"]["med"]), "次数": K[t][k]["d0"]["n"]} for t in T3] for k in range(4)])),
        ("table", table(["", "大盘股", "中盘股", "小盘股", "微盘股", "大盘 vs 微盘 p 值"],
                        [[TN[t]] + [pc(K[t][k]["d0"]["mean"]) for k in range(4)] + [f'{bp[t]["d0"]:.3f}'] for t in T3],
                        right=(1, 2, 3, 4, 5), hot={(2, 5): "hot"}))],
        key=f"<b>减持预披露对大中小盘股打击都很大，微盘股最小；回购对大盘股作用最小；增持各组差别不显著。</b>减持预披露当天跑赢概率只有 {K['减持计划'][1]['d0']['up']:.0f}% ~ {K['减持计划'][3]['d0']['up']:.0f}%，大盘与微盘差异显著（p < 0.001）。增持、回购当天跑赢概率 {K['回购预案'][0]['d0']['up']:.0f}% ~ {K['增持计划'][0]['d0']['up']:.0f}%。",
        src=f"数据：2023-01 至 {asof}；平时 = 同市值组所有股票任意一天跑赢组平均的概率（{' / '.join(f'{R['base'][k]['d0']['up']:.0f}%' for k in range(4))}）。{SRC}")

    s2 = dict(id="q2", blocks=[
        ("chart", "c2", dict(type="bar", title="公告当天超额涨跌拆分：开盘跳空 vs 盘中", unit="ret", d=2, labels=True,
                             cats=[f"{TN[t][:4]} · {b[:2]}" for t in T3 for b in B],
                             series=[dict(name="开盘跳空", color="#56B4E9", values=[K[t][k]["gap"]["mean"] for t in T3 for k in range(4)]),
                                     dict(name="盘中（开盘 → 收盘）", color="#0072B2", values=[round(K[t][k]["d0"]["mean"] - K[t][k]["gap"]["mean"], 3) for t in T3 for k in range(4)])],
                             extra=[[{"公告当天合计": f(K[t][k]["d0"]["mean"])} for t in T3 for k in range(4)], [{"次数": K[t][k]["d0"]["n"]} for t in T3 for k in range(4)]]))],
        key=f"<b>八九成的反应在开盘跳空里完成，盘中只剩一点点。</b>增持计划开盘跳空 {f(zp['gap']['mean'])}、全天 {f(zp['d0']['mean'])}；回购 {f(hp['gap']['mean'])} / {f(hp['d0']['mean'])}；减持预披露 {f(jp['gap']['mean'])} / {f(jp['d0']['mean'])}。看到公告后开盘再买，基本吃不到当天的利好；开盘卖出也躲不过减持的跳空。",
        src=f"数据：2023-01 至 {asof}；开盘跳空 = 前一天收盘到当天开盘的超额涨跌（同市值组平均跳空作基准），盘中 = 当天合计 − 开盘跳空。{SRC}")

    P = R["path"]
    xs = [f"第{d}天" if d else "公告当天" for d in range(-10, 61)]

    def pchart(cid, t):
        return ("chart", cid, dict(type="line", title=f"{TN[t]}：公告前 10 天到之后 60 天的累计超额涨跌（公告前一天收盘 = 0）", unit="ret", x=xs,
                                   series=[dict(name=B[k], color=COL[k], values=P[t][k]) for k in range(4)]))

    def prow(t):
        r, h = [], {}
        for k in range(4):
            b = K[t][k]
            r.append([B[k], pc(g(b, "pre10")), pc(g(b, "d0")), pc(g(b, "p5")), ptxt(b, "p5"), pc(g(b, "p20")), ptxt(b, "p20"), pc(g(b, "p60")), ptxt(b, "p60")])
            for j, m in [(3, "p5"), (5, "p20"), (7, "p60")]:
                if hot_p(b, m): h[(k, j)] = hc(b, m)
        return table(["", "公告前 10 天", "公告当天", "之后 5 天", "p 值", "之后 20 天", "p 值", "之后 60 天", "p 值"], r, right=tuple(range(1, 9)), hot=h)

    s3 = dict(id="q3", blocks=[pchart("c3a", "增持计划"), ("table", prow("增持计划")), pchart("c3b", "回购预案"), ("table", prow("回购预案")),
                               pchart("c3c", "减持计划"), ("table", prow("减持计划"))],
        key=f"<b>回购：中小微盘股公告后继续跑赢，大盘股没有后续。</b>回购后 20 天：中盘 {f(K['回购预案'][1]['p20']['mean'])}、小盘 {f(K['回购预案'][2]['p20']['mean'])}、微盘 {f(K['回购预案'][3]['p20']['mean'])}，大盘 {f(K['回购预案'][0]['p20']['mean'])}（不显著）。"
            f"<b>增持：只有微盘股继续跑赢</b>（之后 5 天 {f(K['增持计划'][3]['p5']['mean'])}、20 天 {f(K['增持计划'][3]['p20']['mean'])}），其余组 20 天内基本不动，大盘股 60 天后才显出 {f(K['增持计划'][0]['p60']['mean'])}。"
            f"<b>减持预披露：大中小盘股跌完后涨回一部分</b>（之后 60 天 大盘 {f(K['减持计划'][0]['p60']['mean'])}、中盘 {f(K['减持计划'][1]['p60']['mean'])}、小盘 {f(K['减持计划'][2]['p60']['mean'])}），但仍低于公告前；<b>微盘股不修复</b>（60 天 {f(K['减持计划'][3]['p60']['mean'])}）。增持、回购前 10 天股价普遍已经跑输 2%~5%，减持前大盘股已跑赢 4%。",
        src=f"数据：2023-01 至 {asof}；悬停看每一天的累计超额涨跌；60 天的样本不含最近 3 个月的公告。{SRC}")

    PR = R["pre"]; PK = ["前20日跌超10%", "前20日-10%~+10%", "前20日涨超10%"]; PL = ["公告前 20 天跑输超 10%", "公告前 20 天 ±10% 以内", "公告前 20 天跑赢超 10%"]
    pre_rows, pre_hot = [], {}
    for t in T3:
        for j, pk in enumerate(PK):
            b = PR[t][pk]; i = len(pre_rows)
            pre_rows.append([f"{TN[t]} · {PL[j]}", f'{b["d0"]["n"]}', pc(g(b, "d0")), pc(g(b, "p5")), pc(g(b, "p20")), pp(g(b, "p20", "up"), 0), ptxt(b, "p20")])
            if hot_p(b, "p20"): pre_hot[(i, 4)] = hc(b, "p20")
    s4 = dict(id="q4", blocks=[
        ("chart", "c4", dict(type="bar", title="公告后 20 天的超额涨跌：按公告前 20 天走势", unit="ret", d=2, labels=True, cats=[TN[t] for t in T3],
                             series=[dict(name=PL[j], color=["#009E73", "#8B8F96", "#D55E00"][j], values=[PR[t][pk]["p20"]["mean"] for t in T3]) for j, pk in enumerate(PK)],
                             extra=[[{"次数": PR[t][pk]["p20"]["n"], "跑赢概率": f'{PR[t][pk]["p20"]["up"]:.0f}%', "p 值": PR[t][pk]["p20"]["p"], "公告当天": f(PR[t][pk]["d0"]["mean"])} for t in T3] for pk in PK])),
        ("table", table(["", "次数", "公告当天", "之后 5 天", "之后 20 天", "20 天跑赢概率", "p 值"], pre_rows, right=(1, 2, 3, 4, 5, 6), hot=pre_hot))],
        key=f"<b>先跌了一大截再宣布增持、回购，之后表现最好。</b>公告前 20 天跑输超 10% 的：增持之后 20 天 {f(PR['增持计划'][PK[0]]['p20']['mean'])}、跑赢概率 {PR['增持计划'][PK[0]]['p20']['up']:.0f}%；回购 {f(PR['回购预案'][PK[0]]['p20']['mean'])}、跑赢概率 {PR['回购预案'][PK[0]]['p20']['up']:.0f}%（平时约 44%）。公告前已经大涨的增持，之后 20 天反而 {f(PR['增持计划'][PK[2]]['p20']['mean'])}。<b>大涨后的减持预披露当天跌得更多</b>（{f(PR['减持计划'][PK[2]]['d0']['mean'])}）。",
        src=f"数据：2023-01 至 {asof}；公告前 20 天走势 = 公告当天之前 20 个交易日的超额涨跌之和。{SRC}")

    W = R["who"]; WN = ["大股东", "董监高", "其他股东"]; WL = {"大股东": "控股股东 / 实控人", "董监高": "董事、监事、高管", "其他股东": "其他股东（5% 以上股东、投资机构等）"}
    w_rows, w_hot = [], {}
    for t in ["增持计划", "减持计划"]:
        for w in WN:
            b = W[t][w][4]; i = len(w_rows)
            w_rows.append([f"{TN[t]} · {WL[w]}", f'{b["d0"]["n"]}', pc(g(b, "d0")), pp(g(b, "d0", "up"), 0)] + [pc(g(W[t][w][k], "d0")) for k in range(4)] + [pc(g(b, "p20")), ptxt(b, "p20")])
            if hot_p(b, "p20"): w_hot[(i, 8)] = hc(b, "p20")
    s5 = dict(id="q5", blocks=[
        ("chart", "c5", dict(type="bar", title="之后 20 天的超额涨跌：按增持 / 减持的人", unit="ret", d=2, labels=True, cats=[TN[t] for t in ["增持计划", "减持计划"]],
                             series=[dict(name=WL[w].split("（")[0], color=["#0072B2", "#E69F00", "#8B8F96"][j], values=[W[t][w][4]["p20"]["mean"] for t in ["增持计划", "减持计划"]]) for j, w in enumerate(WN)],
                             extra=[[{"次数": W[t][w][4]["p20"]["n"], "公告当天": f(W[t][w][4]["d0"]["mean"]), "p 值": W[t][w][4]["p20"]["p"]} for t in ["增持计划", "减持计划"]] for w in WN])),
        ("table", table(["", "次数", "公告当天", "当天跑赢概率", "大盘股当天", "中盘股当天", "小盘股当天", "微盘股当天", "之后 20 天", "p 值"], w_rows, right=tuple(range(1, 10)), hot=w_hot))],
        key=f"<b>董监高自己增持，后续最好；控股股东增持，当天涨、之后不延续。</b>董监高增持之后 20 天 {f(W['增持计划']['董监高'][4]['p20']['mean'])}（p < 0.001），控股股东增持 {f(W['增持计划']['大股东'][4]['p20']['mean'])}（p = {W['增持计划']['大股东'][4]['p20']['p']:.2f}）。<b>控股股东减持大盘、中盘股，当天跌得最多</b>（{f(W['减持计划']['大股东'][0]['d0']['mean'])}、{f(W['减持计划']['大股东'][1]['d0']['mean'])}），董监高减持影响最小（{f(W['减持计划']['董监高'][4]['d0']['mean'])}）。",
        src=f"数据：2023-01 至 {asof}；按公告标题里的身份分类，同时有控股股东和董监高的归入控股股东。{SRC}")

    SZ = R["size"]["回购预案"]; cut = SZ["cut"]
    SL = [f"小（≤{cut[0]:.2f}%）", f"中（{cut[0]:.2f}%~{cut[1]:.2f}%）", f"大（>{cut[1]:.2f}%）"]
    s6 = dict(id="q6", blocks=[
        ("chart", "c6", dict(type="bar", title="回购方案：按计划回购占总股本比例", unit="ret", d=2, labels=True, cats=SL,
                             series=[dict(name="公告当天", color="#0072B2", values=[x["d0"]["mean"] for x in SZ["g"]]), dict(name="之后 20 天", color="#E69F00", values=[x["p20"]["mean"] for x in SZ["g"]])],
                             extra=[[{"次数": x["d0"]["n"], "跑赢概率": f'{x["d0"]["up"]:.0f}%', "p 值": x["d0"]["p"]} for x in SZ["g"]], [{"跑赢概率": f'{x["p20"]["up"]:.0f}%', "p 值": x["p20"]["p"]} for x in SZ["g"]]])),
        ("table", table(["回购比例", "次数", "公告当天", "当天跑赢概率", "之后 5 天", "之后 20 天", "p 值"],
                        [[SL[i], f'{x["d0"]["n"]}', pc(g(x, "d0")), pp(g(x, "d0", "up"), 0), pc(g(x, "p5")), pc(g(x, "p20")), ptxt(x, "p20")] for i, x in enumerate(SZ["g"])], right=(1, 2, 3, 4, 5, 6)))],
        key=f"<b>回购比例越大，当天反应越大；之后 20 天差不多。</b>比例最小的三分之一当天只有 {f(SZ['g'][0]['d0']['mean'])}，最大的三分之一 {f(SZ['g'][2]['d0']['mean'])}；之后 20 天三组都在 {f(min(x['p20']['mean'] for x in SZ['g']))} ~ {f(max(x['p20']['mean'] for x in SZ['g']))}。",
        src=f"数据：2023-01 至 {asof}，能匹配到回购数量的 {sum(x['d0']['n'] for x in SZ['g'])} 次回购方案；回购比例 = 计划回购数量上下限的中间值 ÷ 公告前一天总股本。{SRC}")

    rr, rh = [], {}
    for i, t in enumerate(["增持结果", "减持结果"]):
        for k in range(4):
            b = K[t][k]; j = len(rr)
            rr.append([f"{TN[t]} · {B[k]}", f'{b["d0"]["n"]}', pc(g(b, "d0")), pp(g(b, "d0", "up"), 0), pc(g(b, "p5")), pc(g(b, "p20")), ptxt(b, "p20")])
            if hot_p(b, "p20"): rh[(j, 5)] = hc(b, "p20")
    s7 = dict(id="q7", blocks=[
        ("chart", "c7", dict(type="bar", title="公告当天超额涨跌：计划公告 vs 结果公告", unit="ret", d=2, labels=True, cats=B,
                             series=[dict(name="增持计划", color="#D55E00", values=[K["增持计划"][k]["d0"]["mean"] for k in range(4)]),
                                     dict(name="增持结果", color="#F4A582", values=[K["增持结果"][k]["d0"]["mean"] for k in range(4)]),
                                     dict(name="减持预披露", color="#009E73", values=[K["减持计划"][k]["d0"]["mean"] for k in range(4)]),
                                     dict(name="减持结果", color="#8FD1B6", values=[K["减持结果"][k]["d0"]["mean"] for k in range(4)])])),
        ("table", table(["", "次数", "公告当天", "当天跑赢概率", "之后 5 天", "之后 20 天", "p 值"], rr, right=(1, 2, 3, 4, 5, 6), hot=rh))],
        key=f"<b>结果公告基本没有信息量。</b>增持结果公告当天 {f(A['增持结果']['d0']['mean'])}，不到计划公告的一半；减持结果公告当天 {f(A['减持结果']['d0']['mean'])}，之后 20 天也没有方向。减持结果公告前几天股价往往偏强（股东趁上涨卖出）。",
        src=f"数据：2023-01 至 {asof}；结果公告取东方财富股东增减持明细，同一只股票同一天的多条记录合并为一次。{SRC}")

    ST, Y = R["state"], R["yr"]
    exr = table(["检验过的因素", "结果", "结论"], [
        ["行情状态（上证上涨趋势 / 非上涨趋势）", " / ".join(f"{TN[t][:4]} 当天 {f(ST[t]['上涨趋势'][4]['d0']['mean'])} vs {f(ST[t]['非上涨趋势'][4]['d0']['mean'])}" for t in T3), "方向和幅度都差不多"],
        ["年份", " / ".join(f"{TN[t][:4]} 当天 " + "、".join(f"{y[2:]}年 {f(Y[t][y]['d0']['mean'], 1)}" for y in Y[t]) for t in T3), "每年方向一致，当天效果稳定"],
        ["增持计划之后 20 天按年份", "、".join(f"{y} 年 {f(Y['增持计划'][y]['p20']['mean'])}" for y in Y["增持计划"]), "后续延续时有时无，不稳定"],
    ])
    s8 = dict(id="ex", blocks=[("table", exr)], src=f"数据：2023-01 至 {asof}；格子内为超额涨跌平均。{SRC}")

    return dict(
        concl=["公告当天：<mark>增持计划、回购方案是利好，减持预披露是利空</mark>，而且<mark>几乎都在开盘跳空里反映完</mark>，看到公告再追或再跑基本来不及。",
               "按市值分：<mark>减持预披露对大中小盘股打击都很大，微盘股最小</mark>；<mark>回购对大盘股作用最小</mark>；增持对各类股票差不多。",
               "公告之后：<mark>中小盘、微盘股的回购</mark>和<mark>微盘股的增持</mark>还会继续跑赢一段时间；大盘股的增持、回购没有后续。<mark>大中小盘股减持跌完会涨回一部分，微盘股减持后不修复</mark>。",
               "<mark>先大跌、再宣布增持或回购</mark>的，之后表现最好；<mark>董监高自己掏钱增持</mark>比控股股东增持后续更好。",
               "增减持完成后才披露的<mark>结果公告基本没有影响</mark>；行情好坏、年份不同，当天的反应都差不多。"],
        core=core, kpis=kpis,
        kpi_src=f"数据：2023-01 至 {asof}，沪深 A 股；超额涨跌相对同市值组平均；平时 = 同市值组任意一天的同口径概率。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7, s8], history=[("第2版（含未走完的窗口）", "announce-effect-old2.html"), ("第1版", "announce-effect-old1.html")])
