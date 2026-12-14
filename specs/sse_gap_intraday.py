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


def spec():
    t = M["types"]
    core = dict(h="2023 年以来，四种开盘之后上证的盘中涨跌（开盘到收盘）",
                blocks=[("chart", "core", dict(type="bar", title="不管怎么开盘，盘中平均涨跌都在 0 附近", unit="ret", d=2, cats=T, valueLabel="盘中平均涨跌",
                                               series=[dict(name="开盘→收盘", color="#0072B2", values=[t[k]["intra"] for k in T])],
                                               baseLine=A["intra"], baseLabel=f"全部交易日 {f(A['intra'])}",
                                               extra=[[{"次数": t[k]["n"], "占比": pr(t[k]["share"]), "盘中上涨概率": pr(t[k]["intra_up"]), "收盘涨跌": f(t[k]["ret"])} for k in T]]))],
                key=f"<b>开盘方向不决定盘中方向。</b>四种开盘之后盘中平均都在 {f(min(t[k]['intra'] for k in T))}~{f(max(t[k]['intra'] for k in T))} 之间，和全部交易日的 {f(A['intra'])} 没有差别（p 值都在 0.6 以上），盘中上涨概率都在五成左右。",
                src=f"数据：2023-01 至 {R['asof']} 共 {A['n']} 个交易日（不含 2024-09-24 至 10-14 政策冲击期）；悬停看次数、盘中上涨概率、收盘涨跌。{SRC}")

    kpis = [
        dict(k="高开 · 收盘上涨概率", v=pr(t["高开"]["up"]), s=f"跳空高开 {pr(t['跳空高开']['up'])}；高开后翻绿约三成", cls="up"),
        dict(k="低开 · 收盘翻红概率", v=pr(t["低开"]["red"]), s=f"跳空低开 {pr(t['跳空低开']['red'])}", cls="down"),
        dict(k="跳空缺口 · 当天回补", v=pr(t["跳空低开"]["fillgap"]), s=f"跳空低开；跳空高开 {pr(t['跳空高开']['fillgap'])}；20 天内九成回补"),
        dict(k="上升期 · 跳空低开后盘中", v=f(R["reg"]["上升期"]["types"]["跳空低开"]["intra"]), s=f"{R['reg']['上升期']['types']['跳空低开']['n']} 次，{pr(R['reg']['上升期']['types']['跳空低开']['red'])} 收盘翻红", cls="up"),
        dict(k="下行期 · 跳空低开后收盘翻红", v=pr(R["reg"]["下行期"]["types"]["跳空低开"]["red"]), s=f"{R['reg']['下行期']['types']['跳空低开']['n']} 次，盘中 {f(R['reg']['下行期']['types']['跳空低开']['intra'])}", cls="down"),
        dict(k="下行期 · 跳空高开后盘中", v=f(R["reg"]["下行期"]["types"]["跳空高开"]["intra"]), s=f"{R['reg']['下行期']['types']['跳空高开']['n']} 次，高开回落；次数少（p = {R['reg_p']['跳空高开|下行期'][1]:.2f}）", cls="down"),
    ]

    qs = [("q1", "四种开盘之后，盘中（开盘到收盘）怎么走？", "核心问题：「高开低走、低开高走」是否成立。"),
          ("q2", "收盘能守住开盘方向吗？高开翻绿、低开翻红的概率多大？", "盘中不反转，收盘涨跌就由开盘决定。"),
          ("q3", "盘中会回到昨收吗？跳空缺口多久回补？", "「缺口必补」：当天、5 天、20 天内回补的概率。"),
          ("q4", "开得越高 / 越低，盘中越容易反向吗？", "按开盘幅度分档，看大幅高开、低开是否更容易回落、拉回。"),
          ("q5", "不同行情阶段（上升 / 震荡 / 下行）有区别吗？", "用同一套阶段划分，看条件下是否出现「低开高走」「高开低走」。"),
          ("q6", "2015~2022 年呢？", "早年数据作参考。"),
          ("q7", "哪些情况没有区别？", "跳空和同幅度普通高开低开、开盘后的第二天。")]

    method = [("样本", f"主结论：2023-01 至 {R['asof']}，{A['n']} 个交易日（不含 2024-09-24 至 10-14 政策冲击期）；参考：2015~2022 年 {F['all']['n']} 个。"),
              ("开盘分类", "跳空高开 = 开盘高于前一天最高价；高开 = 开盘高于前收、不高于前一天最高价；低开 = 开盘低于前收、不低于前一天最低价；跳空低开 = 开盘低于前一天最低价。开盘等于前收的极少（2023 年来 1 天），不单列。"),
              ("盘中指标", "盘中 = 收盘相对开盘；高开翻绿 = 高开后收盘低于前收；低开翻红 = 低开后收盘高于前收；回到昨收 = 高开后最低价、低开后最高价碰到前收；缺口回补 = 跳空高开后最低价碰到前一天最高价、跳空低开后最高价碰到前一天最低价。"),
              ("行情阶段", "上升期 = 2025.4.8~11.13、2026.3.24~5.13；震荡期 = 2024.10.11~2025.4.7、2025.11.14~2026.3.23；下行期 = 2026.5.14 至今；此前 = 2023.1~2024.9。"),
              ("显著性", "秩和检验：某类开盘的盘中涨跌 vs 其他交易日，p &lt; 0.05 视为显著。")]

    head1 = ["开盘", "次数（占比）", "平均开盘", "盘中平均", "盘中中位数", "盘中上涨概率", "开盘后最高", "开盘后最低", "p 值"]
    rows1 = [[k, f"{t[k]['n']}（{pr(t[k]['share'])}）", f(t[k]["gap"]), pc(t[k]["intra"]), f(t[k]["intra_med"]), pr(t[k]["intra_up"]), f(t[k]["hi"]), f(t[k]["lo"]), f"{t[k]['p_intra']:.2f}"] for k in T]
    rows1.append(["全部交易日", str(A["n"]), f(A["gap"]), pc(A["intra"]), f(A["intra_med"]), pr(A["intra_up"]), f(A["hi"]), f(A["lo"]), ""])
    s1 = dict(id="q1", blocks=[("table", table(head1, rows1, right=tuple(range(1, 9))))],
              key=f"<b>没有「高开低走、低开高走」。</b>跳空高开后盘中平均 {f(t['跳空高开']['intra'])}、跳空低开后 {f(t['跳空低开']['intra'])}，和普通日子一样；开盘后平均最多再涨 {f(A['hi'])}、最多再跌 {f(A['lo'])}，上下空间对称。",
              src=f"数据：2023-01 至 {R['asof']}；开盘后最高/最低 = 当天最高/最低价相对开盘价。{SRC}")

    rows2 = [[k, f(t[k]["ret"]), pr(t[k]["up"]), pr(t[k]["flip"] if "高" in k else t[k]["red"]), f(t[k]["nxt"])] for k in T]
    s2 = dict(id="q2", blocks=[("chart", "q2", dict(type="bar", title="收盘上涨概率：高开七成收红，低开四成收红", unit="prob", d=0, cats=T, valueLabel="收盘上涨概率",
                                                    series=[dict(name="收盘上涨概率", color="#0072B2", values=[t[k]["up"] for k in T])], baseLine=A["up"], baseLabel=f"全部 {A['up']:.0f}%",
                                                    extra=[[{"收盘平均": f(t[k]["ret"]), "次数": t[k]["n"]} for k in T]])),
                               ("table", table(["开盘", "收盘平均", "收盘上涨概率", "高开翻绿 / 低开翻红", "第二天平均"], rows2, right=(1, 2, 3, 4)))],
              key=f"<b>收盘基本跟着开盘方向。</b>高开、跳空高开后收盘上涨 {pr(t['高开']['up'])}、{pr(t['跳空高开']['up'])}，翻绿约三成；低开、跳空低开后只有 {pr(t['低开']['red'])}、{pr(t['跳空低开']['red'])} 翻红。",
              src=f"数据：2023-01 至 {R['asof']}。{SRC}")

    rows3 = [[k, pr(t[k]["back"]), pr(t[k]["fillgap"]), pr(t[k]["fill5"]), pr(t[k]["fill20"])] for k in T]
    s3 = dict(id="q3", blocks=[("table", table(["开盘", "当天回到昨收", "跳空缺口当天回补", "5 天内回补", "20 天内回补"], rows3, right=(1, 2, 3, 4)))],
              key=f"<b>小缺口大多当天就补。</b>普通高开、低开八成会在盘中碰到昨收；跳空高开当天回补缺口 {pr(t['跳空高开']['fillgap'])}、跳空低开 {pr(t['跳空低开']['fillgap'])}，20 天内回补约九成。上证跳空缺口通常很小，「缺口必补」大体成立，但不代表方向反转。",
              src=f"数据：2023-01 至 {R['asof']}，N 天内回补含当天。{SRC}")

    B = R["bucket"]["main"]
    s4 = dict(id="q4", blocks=[("chart", "q4", dict(type="bar", title="开盘幅度分档：只有高开 1% 以上盘中明显回落（次数很少）", unit="ret", d=2, cats=B["labels"], valueLabel="盘中平均涨跌",
                                                    series=[dict(name="开盘→收盘", color="#0072B2", values=[r["intra"] for r in B["rows"]])],
                                                    extra=[[{"次数": r["n"], "盘中上涨概率": pr(r["intra_up"]), "收盘上涨概率": pr(r["up"]), "回到昨收": pr(r["back"])} for r in B["rows"]]]))],
              key=f"<b>开盘幅度和盘中方向关系很弱。</b>低开 1% 以上盘中平均 {f(B['rows'][0]['intra'])}，高开 1% 以上 {f(B['rows'][-1]['intra'])}（只有 {B['rows'][-1]['n']} 次）；开得越远，越不容易回到昨收，收盘越接近开盘方向。",
              src=f"数据：2023-01 至 {R['asof']}，按开盘相对前收的涨跌分 8 档；悬停看次数和概率。{SRC}")

    rg = R["reg"]
    rows5, hot5 = [], {}
    for g in G:
        for k in T:
            o = rg[g]["types"][k]; p = R["reg_p"][k + "|" + g]
            rows5.append([f"{g} · {k}", str(o["n"]), pc(o["intra"]), pr(o["intra_up"]), f(o["ret"]), pr(o["up"]), pr(o["flip"] if "高" in k else o["red"]), "—" if p[0] is None else f"{p[0]:.3f}"])
            if p[0] is not None and p[0] < 0.05:
                hot5[(len(rows5) - 1, 2)] = "hot"
    ch5 = dict(type="bar", title="各阶段四种开盘的盘中涨跌：上升期跳空低开大多拉回，下行期跳空开盘都走弱", unit="ret", d=2, cats=G, valueLabel="盘中平均涨跌",
               series=[dict(name=k, color=TC[k], values=[rg[g]["types"][k]["intra"] for g in G]) for k in T],
               extra=[[{"次数": rg[g]["types"][k]["n"], "收盘上涨概率": pr(rg[g]["types"][k]["up"])} for g in G] for k in T])
    up, dn = rg["上升期"]["types"], rg["下行期"]["types"]
    s5 = dict(id="q5", blocks=[("chart", "q5", ch5), ("table", table(["阶段 · 开盘", "次数", "盘中平均", "盘中上涨概率", "收盘平均", "收盘上涨概率", "高开翻绿 / 低开翻红", "p 值（vs 其他阶段同类）"], rows5, right=tuple(range(1, 8)), hot=hot5))],
              key=f"<b>只有跳空开盘在不同阶段表现不同。</b>上升期跳空低开后盘中平均 {f(up['跳空低开']['intra'])}、{pr(up['跳空低开']['red'])} 收盘翻红（p = {R['reg_p']['跳空低开|上升期'][0]:.3f}），跳空高开后也继续涨 {f(up['跳空高开']['intra'])}；"
                  f"下行期跳空低开后盘中 {f(dn['跳空低开']['intra'])}、只有 {pr(dn['跳空低开']['red'])} 翻红（p = {R['reg_p']['跳空低开|下行期'][0]:.3f}），跳空高开后盘中回落 {f(dn['跳空高开']['intra'])}（{dn['跳空高开']['n']} 次，p = {R['reg_p']['跳空高开|下行期'][0]:.2f}）。震荡期和普通高开、低开在各阶段都没有差别。",
              src=f"数据：2023-01 至 {R['asof']}，按指定行情阶段分组；p 值为该阶段该类开盘的盘中涨跌对比其他阶段同类开盘（秩和检验）。{SRC}")

    ft = F["types"]
    rows6 = [[k, str(ft[k]["n"]), pc(ft[k]["intra"]), pr(ft[k]["intra_up"]), pr(ft[k]["up"]), pr(ft[k]["flip"] if "高" in k else ft[k]["red"]), f"{ft[k]['p_intra']:.2f}"] for k in T]
    s6 = dict(id="q6", blocks=[("table", table(["开盘", "次数", "盘中平均", "盘中上涨概率", "收盘上涨概率", "高开翻绿 / 低开翻红", "p 值"], rows6, right=tuple(range(1, 7))))],
              key=f"<b>早年也一样。</b>2015~2022 年四种开盘后盘中平均都在 {f(min(ft[k]['intra'] for k in T))}~{f(max(ft[k]['intra'] for k in T))}，跳空低开略偏拉回（p = {ft['跳空低开']['p_intra']:.2f}），不显著。",
              src=f"数据：2015-01 至 2022-12。{SRC}")

    ss = R["same_size"]
    rows7 = [["高开 0.2%~1%：跳空 vs 普通", f"{ss['up']['gap']['n']} / {ss['up']['plain']['n']}", f"{f(ss['up']['gap']['intra'])} / {f(ss['up']['plain']['intra'])}", f"{ss['up']['p']:.2f}"],
             ["低开 0.2%~1%：跳空 vs 普通", f"{ss['dn']['gap']['n']} / {ss['dn']['plain']['n']}", f"{f(ss['dn']['gap']['intra'])} / {f(ss['dn']['plain']['intra'])}", f"{ss['dn']['p']:.2f}"]] + \
            [[f"{k} · 第二天", str(t[k]["n"]), f"{f(t[k]['nxt'])}（其他日子约 {f(A['nxt'])}）", f"{t[k]['p_nxt']:.2f}"] for k in T]
    s7 = dict(id="q7", blocks=[("table", table(["情况", "次数", "盘中 / 第二天平均", "p 值"], rows7, right=(1, 2, 3)))],
              key="<b>跳不跳空、第二天都没有区别。</b>同样幅度的开盘，跳空和不跳空盘中走势一样；四种开盘之后的第二天也和平时差不多（高开后第二天略偏涨，2015~2022 年没有，不稳定）。",
              src=f"数据：2023-01 至 {R['asof']}。{SRC}")

    return dict(
        concl=["上证<mark>开盘方向不决定盘中方向</mark>：高开、低开、跳空之后，盘中涨跌都和平时一样，<mark>没有「高开低走、低开高走」</mark>。",
               "所以<mark>收盘基本跟着开盘走</mark>：高开约七成收红，低开只有约四成翻红。",
               "跳空缺口<mark>多数当天就回补</mark>，20 天内约九成回补，但回补不代表反转。",
               "只有<mark>跳空开盘</mark>和行情阶段有关：<mark>上升期跳空低开后大多拉回</mark>，<mark>下行期跳空低开后继续走弱</mark>、跳空高开后容易回落。",
               "2015~2022 年同样没有规律。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof']}。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6, s7], history=[])
