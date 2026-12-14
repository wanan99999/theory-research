from _season import R, N, COL, BASE, SRC, ASOF, f, boot_row, BOOT_HEAD, pc, pp, table

SEG = ["会前10天", "会期", "会后10天"]
LAB = {"会前10天": "开幕前 10 个交易日", "会期": "会期", "会后10天": "闭幕后 10 个交易日", "会前10天到会后10天": "开幕前 10 天到闭幕后 10 天"}


def spec():
    L, rows = R["lh"], R["lh_list"]
    m = {s: L[s]["main"] for s in L}
    mainy = [r for r in rows if r["y"] >= 2023]
    post_dn = sum(1 for r in mainy if r["会后10天|sh000001"] < 0)
    pre_up = sum(1 for r in mainy if r["会前10天|sh000001"] > 0)
    bb = R["base_breadth"]

    series = [dict(name=N[c], color=COL[c], values=[m[s][c]["mean"] for s in SEG]) for c in N]
    extra = [[{"上涨年数比例": f"{m[s][c]['up']}%", "任意同长度窗口": f(m[s][c]["b_mean"]), "p 值": m[s][c]["p"]} for s in SEG] for c in N]
    core = dict(h="2023 年以来两会前、会期、会后的平均累计涨跌", blocks=[("chart", "core", dict(type="bar", title="会前略涨、会期平平、会后偏弱（4 次平均）", unit="ret", d=2,
                                                                                       cats=[LAB[s] for s in SEG], series=series, extra=extra, valueLabel="平均累计涨跌"))],
                key=f"<b>没有稳定的两会行情。</b>开幕前 10 天上证平均 {f(m['会前10天']['sh000001']['mean'])}，但 4 年里只有 {pre_up} 年上涨；会期 {f(m['会期']['sh000001']['mean'])}；闭幕后 10 天 {f(m['会后10天']['sh000001']['mean'])}，4 年都跌。都不显著。",
                src=f"数据：2023~2026 年 4 次两会；会期 = 全国政协开幕至全国人大闭幕；悬停看任意同长度窗口和 p 值。{SRC}")

    kpis = [
        dict(k="开幕前 10 天 · 上证平均", v=f(m["会前10天"]["sh000001"]["mean"]), s=f"4 年里 {pre_up} 年上涨（p = {m['会前10天']['sh000001']['p']:.2f}）"),
        dict(k="会期 · 上证平均", v=f(m["会期"]["sh000001"]["mean"]), s=f"任意同长度窗口 {f(m['会期']['sh000001']['b_mean'])}（p = {m['会期']['sh000001']['p']:.2f}）"),
        dict(k="闭幕后 10 天 · 上证平均", v=f(m["会后10天"]["sh000001"]["mean"]), s=f"4 年里 {post_dn} 年下跌，不显著（p = {m['会后10天']['sh000001']['p']:.2f}）", cls="down"),
        dict(k="闭幕后 10 天 · 上涨家数占比", v=f"{m['会后10天']['breadth']:.0f}%", s=f"平时 {bb:.0f}%"),
        dict(k="开幕前 10 天到闭幕后 10 天 · 上证", v=f(m["会前10天到会后10天"]["sh000001"]["mean"]), s=f"任意同长度窗口 {f(m['会前10天到会后10天']['sh000001']['b_mean'])}，没有差别"),
    ]

    qs = [("q1", "两会前、会期、会后分别涨不涨？", "核心问题：常见说法是「会前涨、会中回落、会后反弹」，分三段检验。"),
          ("q2", "每一年的情况？", "只有 4 次，看结果是不是被个别年份带偏。"),
          ("q3", "上涨家数有没有变化？", "指数之外，看大多数股票的表现。"),
          ("q4", "2015~2022 年有没有两会行情？", "早年数据作参考，样本多一些。")]

    method = [("样本", "主结论：2023~2026 年 4 次两会；参考：2015~2022 年 8 次（2020 年因疫情推迟到 5 月）。三大指数 = 上证指数、创业板指、科创综指（2020 年起用回溯数据）。"),
              ("会期", "全国政协开幕日 ~ 全国人大闭幕日；开幕前最后一个交易日收盘到闭幕当天（或之前最后一个交易日）收盘。"),
              ("会前 / 会后 10 天", "开幕前最后一个交易日往前 10 个交易日的累计涨跌；闭幕后 10 个交易日的累计涨跌。"),
              ("对照", "同一时期任意同样长度的窗口（不含 2024-09-24 至 10-14 政策冲击期）。上涨家数占比 = 上涨 ÷（上涨 + 下跌），全 A 股、2021-11 起，平时 = 2023 年以来全部交易日。"),
              ("显著性", "从任意窗口里随机抽同样个数 4000 次，看抽到同等或更极端平均值的概率（p 值），p &lt; 0.05 视为显著。")]

    s1 = dict(id="q1", blocks=[("table", table(BOOT_HEAD, [boot_row(LAB[s], m[s]) for s in SEG + ["会前10天到会后10天"]], right=tuple(range(1, 10))))],
              key=f"<b>三段都和平时没有显著差别。</b>会前略涨、会期平平；会后不是反弹而是偏弱，上证 {f(m['会后10天']['sh000001']['mean'])}、科创综指 {f(m['会后10天']['sh000680']['mean'])}。",
              src=f"数据：2023~2026 年 4 次两会。{SRC}")

    rowsy = [[str(r["y"]), f'{r["open"][5:]} ~ {r["close"][5:]}'] + [pc(r[f"{s}|{c}"]) for s in SEG for c in ("sh000001", "sz399006")] for r in rows]
    hot = {(i, 6): "cool" for i, r in enumerate(rows) if r["y"] >= 2023 and r["会后10天|sh000001"] < 0}
    s2 = dict(id="q2", blocks=[("table", table(["年份", "会期", "会前上证", "会前创业板", "会期上证", "会期创业板", "会后上证", "会后创业板"], rowsy, right=tuple(range(2, 8)), hot=hot))],
              key=f"<b>会前涨主要靠 2024 年。</b>2024 年开幕前 10 天上证 {f(mainy[1]['会前10天|sh000001'])}（春节后反弹），其余 3 年里 2 年下跌；会后 10 天 2023~2026 年上证全跌，2026 年 {f(mainy[3]['会后10天|sh000001'])}。",
              src=f"数据：2015~2026 年每年两会，会期为政协开幕 ~ 人大闭幕日期。{SRC}")

    rowsb = [[str(r["y"])] + [pp(r[f"{s}|br"]) if r[f"{s}|br"] is not None else "—" for s in SEG] for r in rows if r["y"] >= 2022]
    s3 = dict(id="q3", blocks=[("table", table(["年份"] + [LAB[s] for s in SEG], rowsb + [["平均（2023 起）"] + [pp(m[s]["breadth"]) for s in SEG], ["平时", pp(bb), pp(bb), pp(bb)]], right=(1, 2, 3)))],
              key=f"<b>会前上涨家数偏多，会后偏少，但每年差别很大。</b>2023 年以来开幕前 10 天上涨家数占比平均 {m['会前10天']['breadth']:.0f}%，闭幕后 10 天 {m['会后10天']['breadth']:.0f}%，平时 {bb:.0f}%。",
              src=f"数据：全 A 股每日上涨、下跌家数，2022~2026 年（2021-11 起才有数据）。{SRC}")

    r_ = {s: L[s]["ref"] for s in L}
    s4 = dict(id="q4", blocks=[("table", table(BOOT_HEAD, [boot_row(LAB[s], r_[s]) for s in SEG + ["会前10天到会后10天"]], right=tuple(range(1, 10))))],
              key=f"<b>早年会前偏涨更明显，但同样不显著。</b>2015~2022 年开幕前 10 天上证平均 {f(r_['会前10天']['sh000001']['mean'])}（p = {r_['会前10天']['sh000001']['p']:.2f}），8 年里 6 年上涨；会期、会后都没有规律。",
              src=f"数据：2015~2022 年 8 次两会（科创综指 2020 年起 3 次）。{SRC}")

    return dict(
        concl=["<mark>两会前后没有稳定的「两会行情」</mark>，各段涨跌都和平时没有显著差别。",
               "开幕前 10 天<mark>略偏涨</mark>，但 2023 年以来 4 年里只有 2 年上涨。",
               "<mark>会期内没有明显行情</mark>。",
               "闭幕后<mark>没有「会后反弹」</mark>，2023 年以来闭幕后 10 天上证反而年年下跌，只是次数太少、不够显著。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023~2026 年 4 次两会；平时 / 对照 = 同期任意同长度窗口。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4], history=[])
