import pandas as pd
from _x import pc, pp, table

D = "D:/A股数据_指标_扩展/"
SRC = "来源：A 股技术指标数据表（5529 只股票 + 上证指数，2025-11 ~ 2026-07）"
VAL = pd.Timestamp("2026-03-01")


def spec():
    x = pd.read_pickle(D + "_idx.pkl").set_index("date")
    b = pd.read_pickle(D + "_breadth2.pkl")
    x["j"] = 3 * x.kdj_k - 2 * x.kdj_d
    x["nxt"] = (x.close.shift(-1) / x.close - 1) * 100
    x = x.join(b[["big_dn_r"]])
    x["os"] = (x.kdj_k < 20) | (x.rsi < 38) | (x.j < 0)
    x["dc"] = (x.kdj_k < x.kdj_d) & (x.kdj_k.shift() >= x.kdj_d.shift()) & (x.kdj_k > 60)
    y = x.dropna(subset=["nxt"])
    base = (y.nxt > 0).mean() * 100
    v = y.index >= VAL

    def acc(m, up=True):
        s = y[m]; h = (s.nxt > 0) if up else (s.nxt < 0); vv = s.index >= VAL
        return dict(n=len(s), hit=int(h.sum()), vn=int(vv.sum()), vhit=int(h[vv].sum()))
    OS, DC, OB = acc(y.os), acc(y.dc, False), acc(y.os & (y.big_dn_r > 0.1))

    ds = [d.strftime("%Y-%m-%d") for d in x.index]
    mk = []
    for d, r in y[y.os].iterrows():
        up = r.nxt > 0
        mk.append(dict(x=d.strftime("%Y-%m-%d"), color="var(--up)" if up else "var(--down)",
                       html=f'<div class="r"><span>超卖信号</span><b>K {r.kdj_k:.1f} · RSI {r.rsi:.1f} · J {r.j:.1f}</b></div>'
                            f'<div class="r"><span>次日上证</span><b>{r.nxt:+.2f}%</b></div><div class="r"><span>大跌股占比</span><b>{r.big_dn_r*100:.1f}%</b></div>'))
    core = dict(h="超卖信号出现后，第二天的涨跌", blocks=[("chart", "core", dict(
        type="line", title="上证指数收盘（圆点 = 超卖信号日：红 = 次日涨，绿 = 次日跌）", unit="num", d=2,
        x=ds, series=[dict(name="上证指数", values=[round(c, 2) for c in x.close])], markers=mk))],
        src=f"数据：2025-11-03 至 2026-07-13 上证指数日线；超卖 = KDJ 的 K<20、RSI<38 或 J<0 任一满足。{SRC}")

    kpis = [
        dict(k="全覆盖预测 · 最好的模型", v="53.8%", s="滚动 Logistic；抛硬币 50%", cls=""),
        dict(k="超卖信号 · 验证段准确率", v=f"{OS['vhit']/OS['vn']*100:.1f}%", s=f"{OS['vhit']}/{OS['vn']} 次预测次日上涨正确", cls="up"),
        dict(k="超卖信号 · 全期准确率", v=f"{OS['hit']/OS['n']*100:.1f}%", s=f"{OS['hit']}/{OS['n']} 次；平时次日上涨 {base:.1f}%"),
        dict(k="超卖 + 大跌股占比 >10%", v=f"{OB['vhit']}/{OB['vn']}", s="验证段全部正确", cls="up"),
        dict(k="高位死叉 · 预测次日跌", v=f"{DC['hit']}/{DC['n']}", s="全期；样本很少"),
    ]
    qs = [("q1", "每天都预测，能比抛硬币准吗？", "先回答最直接的问题：全覆盖预测的准确率。"),
          ("q2", "哪些特定信号出现时预测得准？", "全覆盖不行，再找只在特定情况下出手的信号。"),
          ("q3", "加入市场宽度指标能提高准确率吗？", "检验个股层面的涨跌家数、大跌股占比等能否补充指数指标。"),
          ("q4", "信号在什么时候会失效？", "明确使用边界。")]
    method = [("样本", "2025-11-03 至 2026-07-13，上证指数及全 A 5529 只股票日线，共约 168 个交易日。"),
              ("训练/验证", "训练段 2025-11 ~ 2026-02 用来挑指标和阈值；验证段 2026-03 ~ 2026-07 只用来检验，不再调参数。"),
              ("预测方式", "收盘后用当天及以前的数据，预测下一交易日上证指数收盘涨跌。"),
              ("模型", "单指标中位数切分；滚动 Logistic 回归、GBDT；42 个特征（指数指标 + 16 个市场宽度指标）的滚动机器学习。"),
              ("对照", f"同期次日上涨的比例 {base:.1f}%；随机猜 50%。")]

    s1 = dict(id="q1", blocks=[("chart", "m1", dict(
        type="bar", title="全覆盖预测准确率（虚线 = 抛硬币 50%）", unit="pct", d=1, labels=True, bw=60,
        cats=["滚动 Logistic", "GBDT", "42 特征 ML（最好一组）"],
        series=[dict(name="验证段准确率", values=[53.8, 47.3, 52.7])],
        extra=[[{"说明": "滚动训练、每天都预测"}, {"说明": "滚动训练、每天都预测"}, {"各组范围": "50.5%~52.7%"}]],
        baseLine=50, baseLabel="抛硬币 50%"))],
        key="<b>每天都预测做不到。</b>各种模型的准确率都在 47%~54%；单个指标按中位数切分也只有 50%~60%，和抛硬币差不多；单个指标在训练段有效的，换到验证段就不灵。",
        src=f"数据：验证段 2026-03 ~ 2026-07 每天的预测与实际涨跌；单指标为多个指标的中位数。{SRC}")
    s2 = dict(id="q2", blocks=[("chart", "m2", dict(
        type="bar", title="选择性信号的准确率", unit="pct", d=1, labels=True, bw=40,
        cats=["超卖 → 次日涨", "高位死叉 → 次日跌", "超卖 + 大跌股>10%"],
        series=[dict(name="训练+验证全期", values=[OS['hit']/OS['n']*100, DC['hit']/DC['n']*100, OB['hit']/OB['n']*100], color="#8B8F96"),
                dict(name="验证段", values=[OS['vhit']/OS['vn']*100, DC['vhit']/DC['vn']*100, OB['vhit']/OB['vn']*100], color="#0072B2")],
        extra=[[{"命中": f"{a['hit']}/{a['n']}"} for a in (OS, DC, OB)], [{"命中": f"{a['vhit']}/{a['vn']}"} for a in (OS, DC, OB)]],
        baseLine=round(base, 1), baseLabel=f"平时次日上涨 {base:.1f}%"))],
        key=f"<b>只在超卖时出手，准确率明显提高。</b>超卖信号验证段 {OS['vhit']}/{OS['vn']}、全期 {OS['hit']}/{OS['n']}；高位死叉（KDJ 死叉且 K&gt;60）预测次日跌 {DC['hit']}/{DC['n']}，但次数太少。",
        src=f"数据：同期全部信号日。高位死叉 = 当天 K 下穿 D 且 K&gt;60。{SRC}")
    s3 = dict(id="q3", blocks=[("table", table(
        ["做法", "验证段准确率", "说明"],
        [["42 特征滚动 ML（含 16 个宽度指标）", "50.5%~52.7%", "全覆盖仍是抛硬币"],
         ["高置信度过滤后的 ML", "无提升", "置信度高的日子并不更准"],
         ["超卖 + 当日大跌股占比 &gt;10%", f"{OB['vhit']}/{OB['vn']}", "宽度用来确认恐慌程度"],
         ["超卖 + 上涨股成交占比 &lt;35%", "7/9", "同上"],
         ["超卖 或 个股中位跌幅 &gt;2.5%", "10/14", "扩大覆盖后准确率下降到 71%"]], right=(1,),
        hot={(2, 1): "hot", (3, 1): "hot"}))],
        key="<b>宽度指标单独没用，和超卖信号组合才有用。</b>它的作用是确认「恐慌够不够深」，不是独立预测。",
        src=f"数据：16 个市场宽度指标（RSI/K/MACD/均线下行比例、跌破 5 日线比例、大跌股占比、上涨股成交占比等），由全 A 个股日线计算。{SRC}")
    s4 = dict(id="q4", blocks=[("table", table(
        ["日期", "超卖信号", "次日上证", "情形"],
        [["2026-03-19", "K 23.0 · RSI 36.6", pc(-1.2), "连续瀑布下跌，第一天超卖"],
         ["2026-03-20", "K 15.6 · RSI 31.9", pc(-3.6), "继续下跌，再次超卖"],
         ["2026-03-23", "K 12.2 · RSI 22.7", pc(1.8), "大跌股占比 62%，恐慌见底后反弹"]], right=(2,)))],
        key="<b>连续瀑布式下跌时，超卖信号会连续出错</b>；超买看跌信号在偏强的行情里全部失效。样本只有 17 次，结论需要更长数据验证。",
        src=f"数据：2026-03 超卖信号日。{SRC}")
    return dict(
        concl=["收盘后<mark>每天都预测第二天涨跌做不到</mark>，任何指标和模型都和抛硬币差不多。",
               "只有<mark>超卖时（KDJ、RSI 很低）预测第二天上涨比较准</mark>。",
               "全市场<mark>大跌股很多时，超卖信号更可靠</mark>；连续暴跌时会连错。"],
        core=core, kpis=kpis, kpi_src=f"数据：2025-11 至 2026-07；验证段 = 2026-03 起。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4])
