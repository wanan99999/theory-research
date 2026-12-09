from _x import rows, r1, pc, pp, table

GAP = r"D:\上证跳空低开反弹验证_20241012-20261012.xlsx"
DROP = r"D:\上证大跌后反弹验证_20241012-20261012.xlsx"
SRC = "来源：新浪财经上证指数日线"
BASE_UP = 55.9  # 同期全部交易日次日上涨概率


def spec():
    g = [r for r in rows(GAP, "汇总") if r["档位"] != "综合"]
    gall = [r for r in rows(GAP, "汇总") if r["档位"] == "综合"][0]
    d = [r for r in rows(DROP, "汇总") if r["c0"] != "综合"]
    gl = [r["档位"].split(".", 1)[1].replace("<", "小于 ").replace(">", "大于 ") for r in g]
    dl = [r["c0"] for r in d]
    nd = sum(r["n"] for r in d)

    core = dict(h="大跌后第二天的上涨概率", blocks=[("chart", "core", dict(
        type="bar", title="上证指数大跌后，次日上涨概率（虚线 = 平时）", unit="prob", d=1, labels=True, bw=70,
        cats=dl, sub=[f"{r['n']} 次" for r in d],
        series=[dict(name="次日上涨概率", values=[r1(r["p"]) for r in d], colors=["#8B8F96", "#0072B2", "#0072B2"])],
        baseLine=BASE_UP, baseLabel=f"平时 {BASE_UP}%",
        extra=[[{"样本": f"{r['n']} 次", "当天平均跌幅": f"{r['day']:.2f}%", "次日平均涨跌": f"{r['mean']:+.2f}%"} for r in d]]))],
        src=f"数据：2024-10-14 至 2026-10-12 上证指数收盘跌幅 ≥1% 的 {nd} 个交易日，看下一交易日收盘涨跌；平时 = 同期全部交易日的次日上涨比例。{SRC}")

    kpis = [
        dict(k="跌 1~2% · 次日上涨概率", v=f"{d[0]['p']:.1f}%", s=f"平时 {BASE_UP}%，{d[0]['n']} 次", cls="down"),
        dict(k="跌 2~3% · 次日上涨概率", v=f"{d[1]['p']:.0f}%", s=f"{d[1]['n']} 次，次日平均 {d[1]['mean']:+.2f}%", cls="up"),
        dict(k="跌超 3% · 次日上涨概率", v=f"{d[2]['p']:.0f}%", s=f"{d[2]['n']} 次，次日平均 {d[2]['mean']:+.2f}%", cls="up"),
        dict(k="缺口小于 0.25% · 当天回补", v=f"{g[0]['当日回补']/g[0]['样本数']*100:.0f}%", s=f"{g[0]['样本数']} 次"),
        dict(k="缺口大于 0.75% · 当天翻红", v=f"{g[3]['收盘翻红概率']:.1f}%", s=f"{g[3]['样本数']} 次，回补平均 {g[3]['回补平均天数']} 天", cls="down"),
    ]

    qs = [("q1", "跳空低开当天能补回缺口、收盘翻红吗？", "先看低开当天：缺口大小不同，当天的走势是否不同。"),
          ("q2", "当天没补上的缺口，要多久才补回？", "判断低开后值不值得等回补。"),
          ("q3", "大跌后第二天会反弹吗？", "核心问题：按当天跌幅分档，和平时的次日上涨概率比。"),
          ("q4", "反弹或继续跌，幅度有多大？", "只看概率不够，再看次日涨、跌时的平均幅度。")]

    method = [("样本", "上证指数日线，2024-10-14 至 2026-10-12，约 480 个交易日。"),
              ("跳空低开", "开盘价低于前一天最低价；缺口 = 开盘价 ÷ 前一天最低价 − 1，按 0.25%、0.5%、0.75% 分四档。"),
              ("回补", "之后第一次出现最高价 ≥ 前一天最低价的交易日；当天回补记 0 天。"),
              ("大跌", "收盘跌幅 ≥ 1%，按 1~2%、2~3%、3% 以上分三档。"),
              ("对照", f"同期全部交易日的次日上涨比例 {BASE_UP}%。")]

    s1 = dict(id="q1", blocks=[("chart", "g1", dict(
        type="bar", title="跳空低开当天的表现（按缺口大小）", unit="prob", d=1, cats=gl, sub=[f"{r['样本数']} 次" for r in g],
        series=[dict(name="当天回补缺口", values=[r1(r["当日回补"] / r["样本数"] * 100) for r in g]),
                dict(name="收盘高于开盘", values=[r1(r["收盘高于开盘概率"]) for r in g]),
                dict(name="收盘翻红", values=[r1(r["收盘翻红概率"]) for r in g])],
        extra=[[{"平均缺口": f"{r['平均缺口']:.2f}%", "当天平均涨跌": f"{r['当日平均涨跌']:+.2f}%"} for r in g]] * 3))],
        key=f"<b>缺口越大，当天越难翻红。</b>缺口小于 0.25% 时 {g[0]['当日回补']}/{g[0]['样本数']} 次当天就补回、翻红 {g[0]['收盘翻红概率']:.0f}%；大于 0.75% 时只有 {g[3]['当日回补']}/{g[3]['样本数']} 次当天补回、翻红 {g[3]['收盘翻红概率']:.1f}%。",
        src=f"数据：同期 {gall['样本数']} 次跳空低开。{SRC}")

    s2 = dict(id="q2", blocks=[("chart", "g2", dict(
        type="bar", title="缺口回补所需交易日（按缺口大小）", unit="num", d=2, cats=gl, sub=[f"{r['样本数']} 次" for r in g],
        series=[dict(name="平均天数", values=[r1(r["回补平均天数"], 2) for r in g]), dict(name="中位天数", values=[r1(r["回补中位天数"], 1) for r in g])],
        extra=[[{"5 日内回补率": f"{r['五日内回补率']:.0f}%", "最长": f"{r['回补最长']} 天", "至今未补": f"{r['未回补']} 次"} for r in g]] * 2))],
        key=f"<b>0.75% 以内的缺口基本当天或几天内补上</b>（5 日内回补率 80% 以上）；大于 0.75% 的平均要 {g[3]['回补平均天数']} 个交易日，5 日内只补回一半。",
        src=f"数据：同期 {gall['样本数']} 次跳空低开，回补按最高价口径。{SRC}")

    s3 = dict(id="q3", blocks=[("table", table(
        ["当天跌幅", "次数", "当天平均", "次日上涨概率", "次日高开概率", "次日平均涨跌", "次日中位涨跌"],
        [[r["c0"], r["n"], pc(r["day"]), pp(r["p"]), pp(r["hop"]), pc(r["mean"]), pc(r["med"])] for r in d],
        right=(1, 2, 3, 4, 5, 6), hot={(0, 3): "cool", (1, 3): "hot", (2, 3): "hot"}))],
        key=f"<b>普通大跌后不反弹，恐慌大跌后才反弹。</b>跌 1~2% 的 {d[0]['n']} 次里次日上涨只有 {d[0]['p']:.1f}%，低于平时 {BASE_UP}%；跌超 2% 的 {d[1]['n']+d[2]['n']} 次里次日上涨 {(d[1]['up']+d[2]['up'])/(d[1]['n']+d[2]['n'])*100:.0f}%。跌超 3% 只有 {d[2]['n']} 次，样本很少。",
        src=f"数据：同期 {nd} 个大跌日；红底 = 明显高于平时，绿底 = 低于平时。{SRC}")

    s4 = dict(id="q4", blocks=[("chart", "d4", dict(
        type="bar", title="次日上涨时平均涨幅 / 下跌时平均跌幅", unit="ret", d=2, cats=dl,
        series=[dict(name="上涨时平均", color="var(--up)", values=[r1(r["upm"], 2) for r in d]),
                dict(name="下跌时平均", color="var(--down)", values=[r1(r["dnm"], 2) for r in d])],
        extra=[[{"最大涨幅": f"{r['mx']:+.2f}%"} for r in d], [{"最大跌幅": f"{r['mn']:+.2f}%"} for r in d]]))],
        key=f"<b>跌 1~2% 后次日跌时平均 {d[0]['dnm']:.2f}%、涨时 {d[0]['upm']:+.2f}%</b>，涨跌幅度差不多，但下跌次数更多；跌超 3% 后次日即使下跌也只跌 {abs(d[2]['dnm']):.2f}%。",
        src=f"数据：同期 {nd} 个大跌日的次日收盘涨跌。{SRC}")

    return dict(
        concl=["跳空低开缺口小时<mark>多数当天就补回</mark>，<mark>缺口越大当天越难翻红</mark>。",
               "普通大跌（跌 1~2%）后<mark>第二天没有反弹优势</mark>，比平时还弱，不适合抄底。",
               "只有<mark>跌超 2% 的恐慌大跌</mark>后，第二天才明显容易反弹。"],
        core=core, kpis=kpis, kpi_src=f"数据：2024-10-14 至 2026-10-12 上证指数日线。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4])
