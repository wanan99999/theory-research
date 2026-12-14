import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\gap-up-2pct\results.json", encoding="utf-8"))
SRC_S = "来源：信号引擎全 A 股日线缓存（开高低收、复权因子）"
SRC_I = "来源：腾讯财经指数日线；科创综指早期为新浪历史"
NI = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
S, F = R["stocks"]["main"], R["stocks"]["ref"]
G = ["上升期", "震荡期", "下行期", "此前（参考）"]


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def pr(x):
    return "—" if x is None else f"{x:.0f}%"


def spec():
    g2, b0, A = S["ge2"], S["lt2up"], S["all"]
    BK = S["bucket"]
    D = R["by_day"]
    I = R["index"]
    cy, kc, sh = I["sz399006"]["2|main|ex"], I["sh000680"]["2|main|ex"], I["sh000001"]["2|main|ex"]

    core = dict(h="2023 年以来，个股按开盘幅度分档的盘中低走概率（收盘低于开盘）",
                blocks=[("chart", "core", dict(type="bar", title="高开越多，盘中越容易低走；高开 2% 以上约 56% 低走", unit="prob", d=0, cats=[b["lab"] for b in BK], valueLabel="盘中低走概率",
                                               series=[dict(name="盘中低走概率", color="#0072B2", values=[b["down"] for b in BK])],
                                               baseLine=A["down"], baseLabel=f"全部 {A['down']:.0f}%",
                                               extra=[[{"样本": f"{b['n']:,}", "盘中平均": f(b["intra"]), "盘中中位数": f(b["med"]), "收盘仍上涨": pr(b["ret_up"])} for b in BK]]))],
                key=f"<b>方向成立，但不是「大概率」。</b>个股高开 2% 以上，盘中低走 {pr(g2['down'])}，比高开 0~2% 的 {pr(b0['down'])} 多几个点；高开 5% 以上接近六成，盘中中位数 {f(BK[6]['med'])}。",
                src=f"数据：2023-01 至 {R['asof']}，沪深 A 股 {A['n']:,} 个股票日（剔除开盘即涨停、上市前 10 天、2024-09-24 至 10-14）；盘中 = 收盘相对开盘；悬停看样本、盘中平均和收盘仍上涨的比例。{SRC_S}")

    kpis = [
        dict(k="个股高开 ≥2% · 盘中低走", v=pr(g2["down"]), s=f"高开 0~2% 为 {pr(b0['down'])}；盘中平均 {f(g2['intra'])}", cls="down"),
        dict(k="个股高开 ≥2% · 收盘仍上涨", v=pr(g2["ret_up"]), s="低走多数只是回吐一部分涨幅", cls="up"),
        dict(k="按天看 · 高开股跑输", v=pr(D["worse_days"]), s=f"{D['days']} 天里，高开 ≥2% 的股票盘中比高开 0~2% 的差"),
        dict(k="创业板指高开 ≥2% · 低走", v=pr(cy["down"]), s=f"{cy['n']} 次，盘中平均 {f(cy['intra'])}；2015~2022 年只有 {pr(I['sz399006']['2|ref|ex']['down'])}", cls="down"),
        dict(k="科创综指高开 ≥2% · 低走", v=pr(kc["down"]), s=f"{kc['n']} 次，盘中平均 {f(kc['intra'])}", cls="down"),
        dict(k="上证高开 ≥2%", v=f"{sh['n']} 次", s="2023 年以来极少（不含 2024 年 9~10 月），无法判断"),
    ]

    qs = [("q1", "个股高开 2% 以上，盘中低走的概率有多大？", "核心问题：和小幅高开、和平时比。"),
          ("q2", "高开越多，越容易低走吗？", "按开盘幅度分档。"),
          ("q3", "低走之后，收盘还涨吗？", "低走 ≠ 收跌：看收盘相对前收。"),
          ("q4", "什么样的股票、什么样的大盘，高开后更容易低走？", "板块、前一天涨停、前 5 天涨幅、市值、大盘开盘。"),
          ("q5", "不同行情阶段有区别吗？", "上升 / 震荡 / 下行期。"),
          ("q6", "指数高开 2% 以上呢？", "上证指数、创业板指、科创综指。"),
          ("q7", "逐年和早年稳定吗？", "2022~2026 逐年，2021.11~2022 参考。")]

    method = [("样本", f"个股：沪深 A 股，2023-01 至 {R['asof']} 为主，2021-11~2022 为参考；剔除开盘即涨停（买不进）、上市前 10 个交易日、2024-09-24 至 10-14 政策冲击期。指数：2015 年起，主结论看 2023 年起。"),
              ("口径", "高开幅度 = 开盘相对前一天收盘（复权）；盘中低走 = 收盘低于开盘；盘中涨跌 = 收盘相对开盘；收盘仍上涨 = 收盘高于前一天收盘。"),
              ("对照", "高开 0~2% 的股票日；按天对照 = 每天把高开 ≥2% 的股票（当天至少 5 只）平均盘中涨跌，减去同一天高开 0~2% 的平均。"),
              ("显著性", "个股样本巨大、同一天的股票走势相关，因此用「按天对照」做检验（符号秩检验）；指数用二项检验（低走概率是否大于 50%）。"),
              ("行情阶段", "上升期 = 2025.4.8~11.13、2026.3.24~5.13；震荡期 = 2024.10.11~2025.4.7、2025.11.14~2026.3.23；下行期 = 2026.5.14 至今；此前 = 2023.1~2024.9。")]

    rows1 = [["高开 2% 以上", f"{g2['n']:,}", pc(g2["intra"]), f(g2["med"]), pr(g2["down"]), pr(g2["down2"])],
             ["高开 0~2%", f"{b0['n']:,}", pc(b0["intra"]), f(b0["med"]), pr(b0["down"]), pr(b0["down2"])],
             ["全部股票日", f"{A['n']:,}", pc(A["intra"]), f(A["med"]), pr(A["down"]), pr(A["down2"])]]
    s1 = dict(id="q1", blocks=[("table", table(["开盘", "样本", "盘中平均", "盘中中位数", "盘中低走概率", "盘中跌超 2%"], rows1, right=(1, 2, 3, 4, 5)))],
              key=f"<b>略偏低走，约五五开偏一点。</b>高开 2% 以上低走 {pr(g2['down'])}，盘中跌超 2% 的占 {pr(g2['down2'])}（平时 {pr(A['down2'])}）；按天对照，{D['days']} 天里有 {pr(D['worse_days'])} 的日子高开股盘中更差，平均差 {f(D['avg_diff'])}（p &lt; 0.001）。",
              src=f"数据：2023-01 至 {R['asof']}。{SRC_S}")

    rows2 = [[b["lab"], f"{b['n']:,}", pc(b["intra"]), f(b["med"]), pr(b["down"]), pr(b["down2"]), f(b["hio"])] for b in BK]
    s2 = dict(id="q2", blocks=[("chart", "q2", dict(type="bar", title="盘中中位数：高开越多，回落越多", unit="ret", d=2, cats=[b["lab"] for b in BK], valueLabel="盘中中位数",
                                                    series=[dict(name="盘中中位数", color="#0072B2", values=[b["med"] for b in BK])],
                                                    extra=[[{"盘中平均": f(b["intra"]), "低走概率": pr(b["down"])} for b in BK]])),
                               ("table", table(["开盘", "样本", "盘中平均", "盘中中位数", "低走概率", "盘中跌超 2%", "开盘后最多再涨"], rows2, right=tuple(range(1, 7))))],
              key=f"<b>高开幅度越大，回落越明显。</b>高开 2~3% 盘中中位数 {f(BK[4]['med'])}，3~5% {f(BK[5]['med'])}，5~7% {f(BK[6]['med'])}；低开 2% 以上反而盘中偏拉回（{f(BK[0]['intra'])}）。",
              src=f"数据：2023-01 至 {R['asof']}；中位数 = 一半股票日高于它、一半低于它，不受极端值影响；悬停看平均和低走概率。{SRC_S}")

    s3 = dict(id="q3", blocks=[("chart", "q3", dict(type="bar", title="高开越多，收盘仍上涨的比例越高", unit="prob", d=0, cats=[b["lab"] for b in BK if "高开" in b["lab"]], valueLabel="收盘仍上涨",
                                                    series=[dict(name="收盘仍上涨", color="#D03B3B", values=[b["ret_up"] for b in BK if "高开" in b["lab"]]),
                                                            dict(name="盘中低走", color="#1E8A5A", values=[b["down"] for b in BK if "高开" in b["lab"]])]))],
              key=f"<b>低走多数只是回吐。</b>高开 2% 以上的股票，收盘仍高于前一天的有 {pr(g2['ret_up'])}；高开越多，收盘守住涨幅的比例越高。",
              src=f"数据：2023-01 至 {R['asof']}；悬停看各档数值。{SRC_S}")

    C = S["cond"]
    rows4 = []
    for k, v in C.items():
        a, b = v["ge2"], v["base"]
        rows4.append([k, f"{a['n']:,}", pc(a["intra"]), pr(a["down"]), pr(b["down"]), f"{a['down'] - b['down']:+.0f} 个点"])
    s4 = dict(id="q4", blocks=[("table", table(["条件（高开 ≥2%）", "样本", "盘中平均", "盘中低走", "同条件高开 0~2% 低走", "差距"], rows4, right=(1, 2, 3, 4, 5)))],
              key=f"<b>大盘也一起高开时最容易低走。</b>大盘高开 0.5% 以上的日子，个股高开 2% 以上低走 {pr(C['大盘同时高开 0.5% 以上']['ge2']['down'])}，盘中平均 {f(C['大盘同时高开 0.5% 以上']['ge2']['intra'])}；前 5 天跌超 10% 的股票高开后反而不低走。前一天涨停、连涨的股票高开后低走概率并不更高，但跌起来更深。",
              src=f"数据：2023-01 至 {R['asof']}；流通市值按前一天收盘计算；大盘 = 上证指数开盘相对前收。{SRC_S}")

    st = R["stage"]
    rows5 = [[g, f"{st[g]['ge2']['n']:,}", pc(st[g]["ge2"]["intra"]), pr(st[g]["ge2"]["down"]), pr(st[g]["base"]["down"]), pr(st[g]["ge2"]["ret_up"])] for g in G]
    s5 = dict(id="q5", blocks=[("chart", "q5", dict(type="bar", title="高开 2% 以上的盘中低走概率：上升期不成立，震荡、下行期约六成", unit="prob", d=0, cats=G, valueLabel="盘中低走概率",
                                                    series=[dict(name="高开 ≥2%", color="#D03B3B", values=[st[g]["ge2"]["down"] for g in G]),
                                                            dict(name="高开 0~2%", color="#9AA4AE", values=[st[g]["base"]["down"] for g in G])],
                                                    extra=[[{"盘中平均": f(st[g]["ge2"]["intra"])} for g in G], [{"盘中平均": f(st[g]["base"]["intra"])} for g in G]])),
                               ("table", table(["阶段", "样本", "盘中平均", "盘中低走", "高开 0~2% 低走", "收盘仍上涨"], rows5, right=(1, 2, 3, 4, 5)))],
              key=f"<b>看行情：上升期高开 2% 以上反而继续走高。</b>上升期低走 {pr(st['上升期']['ge2']['down'])}、盘中平均 {f(st['上升期']['ge2']['intra'])}；震荡期 {pr(st['震荡期']['ge2']['down'])}、下行期 {pr(st['下行期']['ge2']['down'])}，盘中平均 {f(st['下行期']['ge2']['intra'])}。",
              src=f"数据：2023-01 至 {R['asof']}，按指定行情阶段分组。{SRC_S}")

    rows6 = []
    for c, nm in NI.items():
        o = I[c]
        for th in ("1", "1.5", "2", "3"):
            e, r = o[f"{th}|main|ex"], o[f"{th}|ref|ex"]
            rows6.append([f"{nm} · 高开 ≥{th}%", "—" if not e else str(e["n"]), "—" if not e else pc(e["intra"]), "—" if not e else pr(e["down"]),
                          "—" if not r else f"{r['n']} 次 / {pr(r['down'])}"])
        rows6.append([f"{nm} · 全部交易日", "", pc(o["base"]["intra"]), pr(o["base"]["down"]), ""])
    lst = [[e["d"], NI[c], f(e["gap"]), pc(e["intra"]), f(e["ret"])] for c in NI for e in I[c]["list"] if e["d"] >= "2023" and not e["shock"]]
    lst.sort(key=lambda x: x[0], reverse=True)
    s6 = dict(id="q6", blocks=[("chart", "q6", dict(type="bar", title="指数高开 2% 以上的盘中低走概率：2023 年后明显，早年不成立", unit="prob", d=0, cats=list(NI.values()), valueLabel="盘中低走概率",
                                                    series=[dict(name="2023 年以来", color="#D03B3B", values=[I[c]["2|main|ex"]["down"] for c in NI]),
                                                            dict(name="2015~2022", color="#9AA4AE", values=[I[c]["2|ref|ex"]["down"] for c in NI])],
                                                    extra=[[{"次数": I[c]["2|main|ex"]["n"], "盘中平均": f(I[c]["2|main|ex"]["intra"]), "p 值": I[c]["2|main|ex"]["p"]} for c in NI],
                                                           [{"次数": I[c]["2|ref|ex"]["n"], "盘中平均": f(I[c]["2|ref|ex"]["intra"]), "p 值": I[c]["2|ref|ex"]["p"]} for c in NI]])),
                               ("table", table(["指数 · 开盘", "2023 年来次数", "盘中平均", "盘中低走", "2015~2022（次数 / 低走）"], rows6, right=(1, 2, 3, 4))),
                               ("table", table(["日期", "指数", "开盘", "盘中", "收盘"], lst, right=(2, 3, 4)))],
              key=f"<b>指数 2023 年后基本成立，但次数少、早年不成立。</b>创业板指高开 2% 以上 {cy['n']} 次，{pr(cy['down'])} 低走、盘中平均 {f(cy['intra'])}（p = {cy['p']:.2f}）；科创综指 {pr(kc['down'])} 低走；上证只有 {sh['n']} 次。2015~2022 年创业板指同样情况只有 {pr(I['sz399006']['2|ref|ex']['down'])} 低走。",
              src=f"数据：2023-01 至 {R['asof']}（不含 2024-09-24 至 10-14），参考 2015~2022；p 值为低走概率大于 50% 的二项检验；悬停看次数和盘中平均。{SRC_I}")

    Y = R["years"]
    ys = [str(y) for y in Y]
    s7 = dict(id="q7", blocks=[("chart", "q7", dict(type="bar", title="个股高开 2% 以上的盘中低走概率：每年都高于小幅高开，近两年差距变小", unit="prob", d=0, cats=ys, valueLabel="盘中低走概率",
                                                    series=[dict(name="高开 ≥2%", color="#D03B3B", values=[Y[y]["ge2"]["down"] for y in Y]),
                                                            dict(name="高开 0~2%", color="#9AA4AE", values=[Y[y]["base"]["down"] for y in Y])],
                                                    extra=[[{"样本": f"{Y[y]['ge2']['n']:,}", "盘中平均": f(Y[y]["ge2"]["intra"])} for y in Y], [{"样本": f"{Y[y]['base']['n']:,}"} for y in Y]]))],
              key=f"<b>方向每年一致，力度在减弱。</b>2023 年高开 2% 以上低走 {pr(Y['2023']['ge2']['down'])}，2025 年 {pr(Y['2025']['ge2']['down'])}，2026 年 {pr(Y['2026']['ge2']['down'])}；2021.11~2022 年参考段 {pr(F['ge2']['down'])}。",
              src=f"数据：2022-01 至 {R['asof']}，2022 年为参考；悬停看样本和盘中平均。{SRC_S}")

    return dict(
        concl=["「高开超过 2% 大概率低走」<mark>方向对，但说不上大概率</mark>：个股高开 2% 以上，盘中低走只比小幅高开多几个点，<mark>接近五五开</mark>。",
               "<mark>高开越多，回落越明显</mark>；但多数只是回吐，<mark>收盘大多仍是上涨的</mark>。",
               "<mark>上升期不成立</mark>，高开后反而继续走高；<mark>震荡期、下行期和大盘一起高开时</mark>更容易低走。",
               "指数（创业板指、科创综指）高开 2% 以上，<mark>2023 年后多数低走</mark>，但次数少，2015~2022 年并不成立。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof']}。{SRC_S}；{SRC_I}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7], history=[])
