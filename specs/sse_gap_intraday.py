import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\sse-gap\results.json", encoding="utf-8"))
SRC = "来源：腾讯财经上证指数日线（开盘、最高、最低、收盘）"
T = ["跳空高开", "高开", "低开", "跳空低开"]
TC = {"跳空高开": "#D03B3B", "高开": "#E8908F", "低开": "#7FBF9F", "跳空低开": "#1E8A5A"}
G = ["上升期", "震荡期", "下行期", "此前（参考）"]
M, F = R["main"], R["ref"]
A = M["all"]


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def pr(x):
    return "—" if x is None else f"{x:.0f}%"


def walk(k, o):
    """按盘中涨跌幅给出「高走 / 低走」描述"""
    return f"{'高开' if '高' in k else '低开'}{'高走' if o['intra'] > 0 else '低走'}"


def spec():
    t = M["types"]
    rg = R["reg"]
    up, dn = rg["上升期"]["types"], rg["下行期"]["types"]

    core = dict(h="2023 年以来，四种开盘之后上证的盘中涨跌幅（收盘相对开盘）",
                blocks=[("chart", "core", dict(type="bar", title="不管怎么开盘，盘中平均涨跌幅都在 0 附近", unit="ret", d=2, cats=T, valueLabel="盘中平均涨跌幅",
                                               series=[dict(name="盘中涨跌幅", color="#0072B2", values=[t[k]["intra"] for k in T])],
                                               baseLine=A["intra"], baseLabel=f"全部交易日 {f(A['intra'])}",
                                               extra=[[{"次数": t[k]["n"], "高走概率": pr(t[k]["intra_up"]), "盘中涨超 0.5%": pr(t[k]["big_up"]), "盘中跌超 0.5%": pr(t[k]["big_dn"])} for k in T]]))],
                key=f"<b>开盘方向不决定盘中方向。</b>四种开盘之后盘中平均涨跌幅在 {f(min(t[k]['intra'] for k in T))}~{f(max(t[k]['intra'] for k in T))} 之间，和全部交易日的 {f(A['intra'])} 没有差别（p 值都在 0.6 以上），高走、低走大约各占一半。",
                src=f"数据：2023-01 至 {R['asof']} 共 {A['n']} 个交易日（不含 2024-09-24 至 10-14 政策冲击期）；盘中涨跌幅 = 收盘相对开盘，高走 = 盘中涨跌幅 &gt; 0；悬停看次数和概率。{SRC}")

    kpis = [
        dict(k="跳空高开 · 盘中平均", v=f(t["跳空高开"]["intra"]), s=f"高走 {pr(t['跳空高开']['intra_up'])}；全部交易日 {f(A['intra'])}"),
        dict(k="跳空低开 · 盘中平均", v=f(t["跳空低开"]["intra"]), s=f"高走 {pr(t['跳空低开']['intra_up'])}；涨超 0.5% {pr(t['跳空低开']['big_up'])}、跌超 0.5% {pr(t['跳空低开']['big_dn'])}"),
        dict(k="上升期 · 跳空低开后盘中", v=f(up["跳空低开"]["intra"]), s=f"{up['跳空低开']['n']} 次，{pr(up['跳空低开']['intra_up'])} 高走，没有一次跌超 0.5%", cls="up"),
        dict(k="上升期 · 跳空高开后盘中", v=f(up["跳空高开"]["intra"]), s=f"{up['跳空高开']['n']} 次，{pr(up['跳空高开']['intra_up'])} 高走", cls="up"),
        dict(k="下行期 · 跳空低开后盘中", v=f(dn["跳空低开"]["intra"]), s=f"{dn['跳空低开']['n']} 次，{pr(dn['跳空低开']['intra_dn'])} 低走（p = {R['reg_p']['跳空低开|下行期'][0]:.3f}）", cls="down"),
        dict(k="下行期 · 跳空高开后盘中", v=f(dn["跳空高开"]["intra"]), s=f"{dn['跳空高开']['n']} 次，{pr(dn['跳空高开']['intra_dn'])} 低走；次数少（p = {R['reg_p']['跳空高开|下行期'][0]:.2f}）", cls="down"),
    ]

    qs = [("q1", "四种开盘之后，盘中涨跌幅怎么样？", "核心问题：「高开低走、低开高走」是否成立。"),
          ("q2", "盘中大涨、大跌的概率有区别吗？", "平均值可能掩盖两头，看盘中涨超 / 跌超 0.5% 的比例。"),
          ("q3", "开得越高 / 越低，盘中越容易反向吗？", "按开盘幅度分档。"),
          ("q4", "不同行情阶段（上升 / 震荡 / 下行）有区别吗？", "同一套阶段划分，看条件下是否出现高开低走、低开高走。"),
          ("q5", "跳空缺口多久回补？", "「缺口必补」：当天、5 天、20 天内回补的概率。"),
          ("q6", "2015~2022 年呢？", "早年数据作参考。"),
          ("q7", "哪些情况没有区别？", "跳空和同幅度普通高开低开、开盘后的第二天。")]

    method = [("样本", f"主结论：2023-01 至 {R['asof']}，{A['n']} 个交易日（不含 2024-09-24 至 10-14 政策冲击期）；参考：2015~2022 年 {F['all']['n']} 个。"),
              ("开盘分类", "跳空高开 = 开盘高于前一天最高价；高开 = 开盘高于前收、不高于前一天最高价；低开 = 开盘低于前收、不低于前一天最低价；跳空低开 = 开盘低于前一天最低价。开盘等于前收的极少（2023 年来 1 天），不单列。"),
              ("盘中走势", "盘中涨跌幅 = 收盘相对开盘。高走 = 盘中涨跌幅 &gt; 0，低走 = &lt; 0；高开低走、低开高走都按盘中涨跌幅判断，和收盘是否高于前收无关。"),
              ("缺口回补", "跳空高开后最低价碰到前一天最高价、跳空低开后最高价碰到前一天最低价。"),
              ("行情阶段", "上升期 = 2025.4.8~11.13、2026.3.24~5.13；震荡期 = 2024.10.11~2025.4.7、2025.11.14~2026.3.23；下行期 = 2026.5.14 至今；此前 = 2023.1~2024.9。"),
              ("显著性", "秩和检验比较盘中涨跌幅，p &lt; 0.05 视为显著。")]

    head1 = ["开盘", "次数（占比）", "平均开盘", "盘中平均", "盘中中位数", "高走概率", "低走概率", "p 值"]
    rows1 = [[k, f"{t[k]['n']}（{pr(t[k]['share'])}）", f(t[k]["gap"]), pc(t[k]["intra"]), f(t[k]["intra_med"]), pr(t[k]["intra_up"]), pr(t[k]["intra_dn"]), f"{t[k]['p_intra']:.2f}"] for k in T]
    rows1.append(["全部交易日", str(A["n"]), f(A["gap"]), pc(A["intra"]), f(A["intra_med"]), pr(A["intra_up"]), pr(A["intra_dn"]), ""])
    s1 = dict(id="q1", blocks=[("table", table(head1, rows1, right=tuple(range(1, 8))))],
              key=f"<b>没有高开低走、低开高走。</b>跳空高开后盘中平均 {f(t['跳空高开']['intra'])}、高开后 {f(t['高开']['intra'])}、低开后 {f(t['低开']['intra'])}、跳空低开后 {f(t['跳空低开']['intra'])}，全都和普通日子一样，高走概率都在 50%~56%。",
              src=f"数据：2023-01 至 {R['asof']}；p 值为该类开盘的盘中涨跌幅对比其他交易日。{SRC}")

    rows2 = [[k, pr(t[k]["big_up"]), pr(t[k]["big_dn"]), f(t[k]["q25"]), f(t[k]["q75"]), f(t[k]["hi"]), f(t[k]["lo"])] for k in T]
    rows2.append(["全部交易日", pr(A["big_up"]), pr(A["big_dn"]), f(A["q25"]), f(A["q75"]), f(A["hi"]), f(A["lo"])])
    s2 = dict(id="q2", blocks=[("table", table(["开盘", "盘中涨超 0.5%", "盘中跌超 0.5%", "盘中涨跌幅 · 下四分位", "上四分位", "开盘后最多再涨", "开盘后最多再跌"], rows2, right=tuple(range(1, 7))))],
              key=f"<b>跳空低开后波动更大，但两头对称。</b>跳空低开后盘中涨超 0.5% 的占 {pr(t['跳空低开']['big_up'])}、跌超 0.5% 的占 {pr(t['跳空低开']['big_dn'])}，都比平时多，方向不偏；其他三种开盘和平时差不多。",
              src=f"数据：2023-01 至 {R['asof']}；四分位 = 把盘中涨跌幅从小到大排，第 25%、75% 位置的值；开盘后最多再涨/再跌 = 当天最高/最低价相对开盘。{SRC}")

    B = R["bucket"]["main"]
    s3 = dict(id="q3", blocks=[("chart", "q3", dict(type="bar", title="开盘幅度分档：只有高开 1% 以上盘中明显低走（次数很少）", unit="ret", d=2, cats=B["labels"], valueLabel="盘中平均涨跌幅",
                                                    series=[dict(name="盘中涨跌幅", color="#0072B2", values=[r["intra"] for r in B["rows"]])],
                                                    extra=[[{"次数": r["n"], "高走概率": pr(r["intra_up"])} for r in B["rows"]]]))],
              key=f"<b>开盘幅度和盘中方向关系很弱。</b>低开 1% 以上盘中平均 {f(B['rows'][0]['intra'])}，高开 0.5%~1% {f(B['rows'][-2]['intra'])}；只有高开 1% 以上盘中平均 {f(B['rows'][-1]['intra'])}、高走 {pr(B['rows'][-1]['intra_up'])}，但只有 {B['rows'][-1]['n']} 次。",
              src=f"数据：2023-01 至 {R['asof']}，按开盘相对前收的涨跌分 8 档；悬停看次数和高走概率。{SRC}")

    rows4, hot4 = [], {}
    for g in G:
        for k in T:
            o = rg[g]["types"][k]; p = R["reg_p"][k + "|" + g]
            rows4.append([f"{g} · {k}", str(o["n"]), pc(o["intra"]), pr(o["intra_up"]), pr(o["big_up"]), pr(o["big_dn"]), walk(k, o) if p[0] is not None and p[0] < 0.1 else "—", "—" if p[0] is None else f"{p[0]:.3f}"])
            if p[0] is not None and p[0] < 0.05:
                hot4[(len(rows4) - 1, 2)] = "hot"
    ch4 = dict(type="bar", title="各阶段四种开盘的盘中涨跌幅：上升期跳空低开高走，下行期跳空开盘都低走", unit="ret", d=2, cats=G, valueLabel="盘中平均涨跌幅",
               series=[dict(name=k, color=TC[k], values=[rg[g]["types"][k]["intra"] for g in G]) for k in T],
               extra=[[{"次数": rg[g]["types"][k]["n"], "高走概率": pr(rg[g]["types"][k]["intra_up"])} for g in G] for k in T])
    s4 = dict(id="q4", blocks=[("chart", "q4", ch4), ("table", table(["阶段 · 开盘", "次数", "盘中平均", "高走概率", "涨超 0.5%", "跌超 0.5%", "走势", "p 值（vs 其他阶段同类）"], rows4, right=tuple(range(1, 8)), hot=hot4))],
              key=f"<b>只有跳空开盘在不同阶段走势不同。</b>上升期跳空低开后盘中平均 {f(up['跳空低开']['intra'])}、{pr(up['跳空低开']['intra_up'])} 高走，是明显的低开高走（p = {R['reg_p']['跳空低开|上升期'][0]:.3f}），跳空高开后也继续高走 {f(up['跳空高开']['intra'])}；"
                  f"下行期跳空低开后盘中 {f(dn['跳空低开']['intra'])}、{pr(dn['跳空低开']['intra_dn'])} 低走（p = {R['reg_p']['跳空低开|下行期'][0]:.3f}），跳空高开后盘中 {f(dn['跳空高开']['intra'])}、{pr(dn['跳空高开']['intra_dn'])} 低走（{dn['跳空高开']['n']} 次，p = {R['reg_p']['跳空高开|下行期'][0]:.2f}）。震荡期和普通高开、低开在各阶段都没有显著差别。",
              src=f"数据：2023-01 至 {R['asof']}，按指定行情阶段分组；p 值为该阶段该类开盘的盘中涨跌幅对比其他阶段同类开盘（秩和检验），p &lt; 0.1 时在「走势」列写出方向。{SRC}")

    rows5 = [[k, pr(t[k]["back"]), pr(t[k]["fillgap"]), pr(t[k]["fill5"]), pr(t[k]["fill20"])] for k in T]
    s5 = dict(id="q5", blocks=[("table", table(["开盘", "当天回到昨收", "跳空缺口当天回补", "5 天内回补", "20 天内回补"], rows5, right=(1, 2, 3, 4)))],
              key=f"<b>小缺口大多当天就补。</b>跳空高开当天回补缺口 {pr(t['跳空高开']['fillgap'])}、跳空低开 {pr(t['跳空低开']['fillgap'])}，20 天内约九成回补。上证跳空缺口通常很小，回补不代表盘中反向。",
              src=f"数据：2023-01 至 {R['asof']}，N 天内回补含当天；回到昨收 = 高开后最低价、低开后最高价碰到前收。{SRC}")

    ft = F["types"]
    rows6 = [[k, str(ft[k]["n"]), pc(ft[k]["intra"]), pr(ft[k]["intra_up"]), pr(ft[k]["big_up"]), pr(ft[k]["big_dn"]), f"{ft[k]['p_intra']:.2f}"] for k in T]
    s6 = dict(id="q6", blocks=[("table", table(["开盘", "次数", "盘中平均", "高走概率", "涨超 0.5%", "跌超 0.5%", "p 值"], rows6, right=tuple(range(1, 7))))],
              key=f"<b>早年也一样。</b>2015~2022 年四种开盘后盘中平均都在 {f(min(ft[k]['intra'] for k in T))}~{f(max(ft[k]['intra'] for k in T))}，跳空低开略偏高走（p = {ft['跳空低开']['p_intra']:.2f}），不显著。",
              src=f"数据：2015-01 至 2022-12。{SRC}")

    ss = R["same_size"]
    rows7 = [["高开 0.2%~1%：跳空 vs 普通", f"{ss['up']['gap']['n']} / {ss['up']['plain']['n']}", f"{f(ss['up']['gap']['intra'])} / {f(ss['up']['plain']['intra'])}", f"{ss['up']['p']:.2f}"],
             ["低开 0.2%~1%：跳空 vs 普通", f"{ss['dn']['gap']['n']} / {ss['dn']['plain']['n']}", f"{f(ss['dn']['gap']['intra'])} / {f(ss['dn']['plain']['intra'])}", f"{ss['dn']['p']:.2f}"]] + \
            [[f"{k} · 第二天", str(t[k]["n"]), f"{f(t[k]['nxt'])}（其他日子约 {f(A['nxt'])}）", f"{t[k]['p_nxt']:.2f}"] for k in T]
    s7 = dict(id="q7", blocks=[("table", table(["情况", "次数", "盘中涨跌幅 / 第二天平均", "p 值"], rows7, right=(1, 2, 3)))],
              key="<b>跳不跳空、第二天都没有区别。</b>同样幅度的开盘，跳空和不跳空盘中走势一样；四种开盘之后的第二天也和平时差不多（高开后第二天略偏涨，2015~2022 年没有，不稳定）。",
              src=f"数据：2023-01 至 {R['asof']}。{SRC}")

    return dict(
        concl=["上证<mark>开盘方向不决定盘中方向</mark>：高开、低开、跳空之后，盘中涨跌幅都和平时一样，<mark>没有「高开低走、低开高走」</mark>。",
               "跳空低开后<mark>盘中波动更大</mark>，但大涨、大跌的概率差不多，方向不偏。",
               "只有<mark>跳空开盘</mark>和行情阶段有关：<mark>上升期跳空低开后明显高走</mark>；<mark>下行期跳空低开、跳空高开后都偏低走</mark>。",
               "跳空缺口<mark>多数当天就回补</mark>，但回补不代表盘中反向。",
               "2015~2022 年同样没有规律。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof']}；盘中涨跌幅 = 收盘相对开盘。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7], history=[("第1版（含翻红翻绿口径）", "sse-gap-intraday-old1.html")])
