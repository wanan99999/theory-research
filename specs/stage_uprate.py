from _x import rows, r1, pc, pp, table

NEW = r"D:\上涨概率报告\新区间\A股上涨概率报告_新区间_2026.xlsx"
OLD = r"D:\上涨概率报告\A股四阶段上涨概率报告_2026.xlsx"
SRC = "来源：新浪财经个股日 K 线（前复权）"
C5 = ["①启动前期(金叉日)", "②启动初期(金叉后5日)", "③启动中期(上行通道)", "④暴涨期(3日涨幅>15%)", "⑤放量(量≥前日5倍)"]
LAB = ["均线金叉当天", "金叉后第 5 天仍多头", "上行通道", "3 日涨超 15%", "放量 5 倍"]
BASE = "（对照）全市场所有股票"
PER = ["上行期", "下行期", "震荡期"]


def load(f):
    d = {}
    for r in rows(f, "汇总明细"):
        d[(r["周期"], r["条件"], r["指标"])] = r
    import openpyxl
    ws = openpyxl.load_workbook(f, read_only=True, data_only=True)["上涨概率汇总"]
    base = {}
    for v in ws.iter_rows(values_only=True):
        if v[0] == BASE:
            base = {("上行期", "次日"): v[1], ("上行期", "3日后"): v[2], ("下行期", "次日"): v[3], ("下行期", "3日后"): v[4],
                    ("震荡期", "次日"): v[5], ("震荡期", "3日后"): v[6], ("加权平均(按天)", "次日"): v[7], ("加权平均(按天)", "3日后"): v[8]}
    return d, base


def spec():
    d, base = load(NEW)
    od, obase = load(OLD)
    P = lambda per, c, k, D=d: D[(per, c, k)]["上涨概率_日均"] * 100
    W = "加权平均(按天)"

    core = dict(h="五种信号出现后，次日上涨概率比全市场高还是低", blocks=[("chart", "core", dict(
        type="bar", title="次日上涨概率 − 全市场同期（百分点，正 = 比全市场更容易涨）", unit="ret", d=1, cats=LAB,
        series=[dict(name=p, color=c, values=[r1(P(p, k, "次日") - base[(p, "次日")] * 100) for k in C5])
                for p, c in zip(PER, ["#D03B3B", "#1F8A5B", "#8B8F96"])],
        valueLabel="比全市场高/低（百分点）",
        extra=[[{"信号股次日上涨": f"{P(p,k,'次日'):.1f}%", "全市场": f"{base[(p,'次日')]*100:.1f}%", "样本": f"{d[(p,k,'次日')]['总样本数']:,} 个"} for k in C5] for p in PER]))],
        src=f"数据：沪深 A 股 5223 只（剔除北交所和新股），上行期 2026-03-30 ~ 05-13、下行期 06-23 ~ 07-30、震荡期 01-12 ~ 03-13；每天全市场重筛，上涨概率按天平均。{SRC}")

    kpis = [dict(k=f"{LAB[i]} · 次日上涨", v=f"{P(W, k, '次日'):.1f}%", s=f"全市场 {base[(W,'次日')]*100:.1f}%",
                 cls="down" if P(W, k, "次日") < base[(W, "次日")] * 100 - 0.5 else "") for i, k in enumerate(C5)]

    qs = [("q1", "信号出现后，第二天更容易涨吗？", "最直接的检验：五种信号的次日上涨概率和全市场比。"),
          ("q2", "拿 3 天呢？", "次日可能有噪声，再看 3 天后的结果。"),
          ("q3", "只看刚进入上行通道、或叠加长期均线向上，会更好吗？", "排除「上行通道持续太久已到末端」这种解释。"),
          ("q4", "换一组行情区间，结论还成立吗？", "检验结论是否只是某段行情的偶然。"),
          ("q5", "连续出现只算一次、做显著性检验，还一样吗？", "同一只股票连续几天满足信号会被重复计数。")]
    method = [("样本", "沪深 A 股 5223 只，剔除北交所和区间前 1 个月内上市的新股；停牌样本剔除。"),
              ("行情区间", "上行期 2026-03-30 ~ 05-13，下行期 06-23 ~ 07-30，震荡期 01-12 ~ 03-13。"),
              ("五种信号", "① 5 日线上穿 10 日线当天；② 金叉后第 5 个交易日仍 5 日线在上；③ 收盘 &gt; 5 日线 &gt; 10 日线 &gt; 20 日线；④ 3 个交易日累计涨超 15%；⑤ 成交量 ≥ 前一天 5 倍。"),
              ("统计方法", "每个交易日对全市场独立重筛，连续满足的每天都算一个样本；先算每天的上涨概率，再按天平均。稳健性另算「连续满足只算第一天」。"),
              ("显著性", "每天的信号股上涨概率减全市场，对这些差值做 t 检验，p &lt; 0.05 视为显著。"),
              ("对照", "同一区间全市场所有股票的上涨概率。")]

    def step_chart(cid, k, title):
        return ("chart", cid, dict(
            type="bar", title=title, unit="prob", d=1, cats=PER,
            series=[dict(name=LAB[i], values=[r1(P(p, c, k)) for p in PER]) for i, c in enumerate(C5)] +
                   [dict(name="全市场", color="#8B8F96", values=[r1(base[(p, k)] * 100) for p in PER])],
            extra=[[{"样本": f"{d[(p,c,k)]['总样本数']:,} 个", "平均涨幅": f"{d[(p,c,k)]['平均涨幅']*100:+.2f}%"} for p in PER] for c in C5]))
    s1 = dict(id="q1", blocks=[step_chart("q1", "次日", "次日上涨概率（灰色 = 全市场）")],
              key=f"<b>基本都不比全市场更容易涨。</b>三段行情加权后，五种信号次日上涨 {min(P(W,k,'次日') for k in C5):.1f}%~{max(P(W,k,'次日') for k in C5):.1f}%，全市场 {base[(W,'次日')]*100:.1f}%；只有「金叉后第 5 天仍多头」略高约 1 个百分点，放量 5 倍最差。",
              src=f"数据：同上三段行情。{SRC}")
    s2 = dict(id="q2", blocks=[step_chart("q2", "3日后", "3 天后上涨概率（灰色 = 全市场）")],
              key=f"<b>拿 3 天也一样。</b>只有「金叉后第 5 天仍多头」在上行期 {P('上行期',C5[1],'3日后'):.1f}%、下行期 {P('下行期',C5[1],'3日后'):.1f}% 略高于全市场；下行期里暴涨股 3 天后上涨只有 {P('下行期',C5[3],'3日后'):.1f}%。",
              src=f"数据：同上三段行情，3 天后 = 第 4 个交易日收盘相对信号日。{SRC}")
    A, B = "③A对照:刚步入上行通道(首日)", "③B对照:上行通道+MA20>MA60"
    s3 = dict(id="q3", blocks=[("table", table(
        ["行情", "上行通道", "刚进入（首日）", "叠加 20 日线 &gt; 60 日线", "全市场"],
        [[p, pp(P(p, C5[2], "次日")), pp(P(p, A, "次日")), pp(P(p, B, "次日")), pp(base[(p, "次日")] * 100)] for p in PER] +
        [["三段加权", pp(P(W, C5[2], "次日")), pp(P(W, A, "次日")), pp(P(W, B, "次日")), pp(base[(W, "次日")] * 100)]],
        right=(1, 2, 3, 4)))],
        key="<b>换成刚进入通道或叠加长期向上，也没有优势。</b>叠加 20 日线在 60 日线上方后反而更低。",
        src=f"数据：次日上涨概率。{SRC}")
    s4 = dict(id="q4", blocks=[("chart", "q4", dict(
        type="bar", title="三段加权的次日上涨概率 − 全市场（百分点）：两组行情区间", unit="ret", d=1, cats=LAB,
        series=[dict(name="区间一（2026-03~07）", values=[r1(P(W, k, "次日") - base[(W, "次日")] * 100) for k in C5]),
                dict(name="区间二（2026-07~09）", values=[r1(P(W, k, "次日", od) - obase[(W, "次日")] * 100) for k in C5])],
        valueLabel="比全市场高/低（百分点）"))],
        key="<b>换一组区间，结论不变。</b>两组区间里只有「金叉后第 5 天仍多头」都略高 1~2 个百分点，其余都不高于全市场。",
        src=f"数据：区间二为上行期 2026-08-03 ~ 08-18、下行期 07-02 ~ 07-30、震荡期 08-18 ~ 09-28。{SRC}")
    import json
    RB = json.load(open(r"D:\上涨概率报告\新区间\_robust.json", encoding="utf-8"))
    def rb(c, h, k):
        o = RB[f"{c}|{h}"][k]
        return [f"{o['diff']:+.1f}".replace("-0.0", "0.0").replace("+0.0", "0.0"), f"{o['p']:.3f}"]
    s5 = dict(id="q5", blocks=[("table", table(
        ["信号", "次日 · 每天都算", "p 值", "次日 · 只算第一天", "p 值", "3 天后 · 每天都算", "p 值", "3 天后 · 只算第一天", "p 值"],
        [[LAB[i]] + rb(c, "次日", "all") + rb(c, "次日", "first") + rb(c, "3日后", "all") + rb(c, "3日后", "first") for i, c in enumerate(C5)],
        right=tuple(range(1, 9)),
        hot={(i, j): "hot" for i, c in enumerate(C5) for j, (h, k) in zip((2, 4, 6, 8), [("次日", "all"), ("次日", "first"), ("3日后", "all"), ("3日后", "first")]) if RB[f"{c}|{h}"][k]["p"] < 0.05}))],
        key=f"<b>只算第一天、做显著性检验后，结论不变。</b>没有一种信号显著高于全市场；3 日涨超 15% 和放量 5 倍之后 3 天上涨概率显著更低（只算第一天：{RB[C5[3]+'|3日后']['first']['diff']:+.1f}、{RB[C5[4]+'|3日后']['first']['diff']:+.1f} 个百分点）。",
        src=f"数据：同上三段行情；数值 = 信号股上涨概率 − 全市场（百分点）；只算第一天 = 连续满足同一信号时只取第一天；p 值 = 每天的差值做 t 检验。{SRC}")
    return dict(
        concl=["均线金叉、上行通道、3 日暴涨、放量之后，<mark>个股并不比全市场更容易涨</mark>。",
               "<mark>放量 5 倍和下跌行情里的暴涨股最差</mark>，之后更容易跌。",
               "换成刚进入上行通道、拿 3 天、换一组行情区间，<mark>结论都不变</mark>。"],
        core=core, kpis=kpis, kpi_src=f"数据：三段行情按天加权的次日上涨概率。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5], history=[("第2版（未去重、无显著性检验）", "stage-uprate-old1.html"), ("第1版（摘要页）", "stage-uprate-v1.html")])
