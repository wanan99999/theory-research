from _season import R, N, COL, BASE, SRC, ASOF, MS, MD, f, mon, other_avg, month_chart, day_table, boot_row, BOOT_HEAD, pc, pp, table


def spec():
    q1, sf = R["q1"], R["sf"]
    feb = {c: mon("main", 2, c) for c in N}
    fb = MD["main"]["2"]
    a10 = sf["节后10天"]["main"]["sh000001"]

    cats = ["1 月", "2 月", "3 月", "其余月份平均"]
    series = [dict(name=N[c], color=COL[c], values=[mon("main", m, c)["mean"] for m in (1, 2, 3)] + [other_avg("main", c, (1, 2, 3))]) for c in N]
    extra = [[{"上涨年数": f"{mon('main', m, c)['up']}/{mon('main', m, c)['n']}"} for m in (1, 2, 3)] + [{}] for c in N]
    core = dict(h="2023 年以来 1~3 月的平均月涨跌", blocks=[("chart", "core", dict(type="bar", title="平均月涨跌：只有 2 月明显上涨，1 月、3 月不强", unit="ret", d=2,
                                                                                         cats=cats, series=series, extra=extra, valueLabel="平均月涨跌"))],
                key=f"<b>只有二月强。</b>2 月上证平均 {f(feb['sh000001']['mean'])}（4 年全涨），创业板指 {f(feb['sz399006']['mean'])}、科创综指 {f(feb['sh000680']['mean'])}；1 月、3 月三大指数平均都是跌的。",
                src=f"数据：2023~2026 年每年 1~3 月月涨跌，其余月份 = 4~12 月各月平均的平均；悬停看上涨年数。{SRC}")

    kpis = [
        dict(k="2 月 · 上证平均月涨跌", v=f(feb["sh000001"]["mean"]), s=f"4 年全部上涨；其余月份平均 {f(other_avg('main', 'sh000001', (2,)))}", cls="up"),
        dict(k="2 月 · 上涨家数占比", v=f"{fb['breadth']['ratio']:.0f}%", s=f"其余月份 {fb['breadth']['b_ratio']:.0f}%（p = {fb['breadth']['p']:.3f}）", cls="up"),
        dict(k="2 月 · 科创综指平均月涨跌", v=f(feb["sh000680"]["mean"]), s=f"4 年里 {feb['sh000680']['up']} 年上涨"),
        dict(k="1~3 月合计 · 上证", v=f(q1["main"]["sh000001"]["mean"]), s=f"任意同长度窗口 {f(q1['main']['sh000001']['b_mean'])}，没有差别（p = {q1['main']['sh000001']['p']:.2f}）"),
        dict(k="春节后 10 个交易日 · 上证", v=f(a10["mean"]), s=f"4 年里 {round(a10['up'] * a10['k'] / 100)} 年上涨；任意 10 天 {f(a10['b_mean'])}（p = {a10['p']:.2f}）"),
    ]

    qs = [("q1", "1 月、2 月、3 月分别强不强？", "核心问题：「春季躁动」指 1~3 月，先看每个月各自和其余月份比。"),
          ("q2", "1~3 月合起来是不是比其他时间强？", "说法讲的是一整段行情，看三个月累计涨跌。"),
          ("q3", "强势和春节有关吗？", "2 月通常有春节，看春节前、后各 10 天、20 天的累计涨跌。"),
          ("q4", "每一年都这样吗？", "看规律是否稳定。"),
          ("q5", "2015~2022 年有没有这个规律？", "早年数据作参考。")]

    method = [("样本", "主结论：2023~2026 年；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2020 年起用回溯数据）。"),
              ("月涨跌", "当月最后一个交易日收盘相对上月最后一个交易日收盘。"),
              ("按交易日比较", "某个月的每个交易日涨跌 vs 其余月份的每个交易日；上涨家数占比 = 上涨 ÷（上涨 + 下跌），全 A 股、2021-11 起。2024-09-24 至 10-14 政策冲击期不算进「其余月份」。"),
              ("春节前后", "节前 N 天 = 春节休市前第 N 个交易日收盘到休市前最后一个交易日收盘；节后 N 天 = 休市前最后一个交易日收盘到节后第 N 个交易日收盘。"),
              ("显著性", "按交易日比较用秩和检验；窗口比较从同期任意同样长度的窗口里随机抽同样个数 4000 次，看抽到同等或更极端结果的概率（p 值），p &lt; 0.05 视为显著。")]

    s1 = dict(id="q1", blocks=[("table", day_table("main", [1, 2, 3]))],
              key=f"<b>2 月上涨家数明显多于平时，1 月、3 月没有。</b>2 月上涨家数占比 {fb['breadth']['ratio']:.0f}%，其余月份 {fb['breadth']['b_ratio']:.0f}%（p = {fb['breadth']['p']:.3f}）；科创综指 2 月日均 {f(fb['sh000680']['mean'], 3)}（p = {fb['sh000680']['p']:.3f}），接近显著。",
              src=f"数据：2023-01 至 2026-11 每个交易日；对照 = 其余月份的交易日（不含 2024-09-24 至 10-14）。{SRC}")

    s2 = dict(id="q2", blocks=[("table", table(BOOT_HEAD, [boot_row("1~3 月 · 2023 起", q1["main"]), boot_row("1~3 月 · 2015~2022", q1["ref"])], right=tuple(range(1, 10))))],
              key=f"<b>三个月合起来不强。</b>2023 年以来 1~3 月上证累计平均 {f(q1['main']['sh000001']['mean'])}、创业板指 {f(q1['main']['sz399006']['mean'])}，和任意同长度窗口没有差别：2 月的涨幅被 1 月、3 月抵消。",
              src=f"数据：上年 12 月末收盘至 3 月末收盘，2023~2026 年 4 次、2015~2022 年 8 次（科创综指 2020 年起）。{SRC}")

    rows3 = [boot_row(f"{lab} · 2023 起", sf[lab]["main"]) for lab in ("节前20天", "节前10天", "节后10天", "节后20天")] + \
            [boot_row(f"{lab} · 2015~2022", sf[lab]["ref"]) for lab in ("节前10天", "节后10天")]
    s3 = dict(id="q3", blocks=[("table", table(BOOT_HEAD, rows3, right=tuple(range(1, 10))))],
              key=f"<b>强势主要在春节之后。</b>节后 10 个交易日上证平均 {f(a10['mean'])}、科创综指 {f(sf['节后10天']['main']['sh000680']['mean'])}，4 年里 3 年上涨；节前 10 天、20 天和平时差不多。次数少，都不够显著（p 最低 {a10['p']:.2f}）。",
              src=f"数据：2023~2026 年 4 个春节（2015~2022 年 8 个作参考），春节休市前最后一个交易日：{'、'.join(a for a, _ in R['sf_dates'][-4:])}。{SRC}")

    ys = [str(y) for y in range(2015, 2027)]
    rowsy = [[y] + [pc(R["monthly"].get(f"{y}-{m:02d}", {}).get(c)) for m in (1, 2, 3) for c in ("sh000001", "sz399006")] for y in ys]
    s4 = dict(id="q4", blocks=[("table", table(["年份", "1 月上证", "1 月创业板", "2 月上证", "2 月创业板", "3 月上证", "3 月创业板"], rowsy, right=tuple(range(1, 7))))],
              key=f"<b>2 月最稳定。</b>2015 年以来 12 年，2 月上证 {sum(1 for y in ys if (R['monthly'].get(y + '-02', {}).get('sh000001') or 0) > 0)} 年上涨；1 月只有 {sum(1 for y in ys if (R['monthly'].get(y + '-01', {}).get('sh000001') or 0) > 0)} 年、3 月 {sum(1 for y in ys if (R['monthly'].get(y + '-03', {}).get('sh000001') or 0) > 0)} 年。",
              src=f"数据：2015~2026 年每年 1~3 月月涨跌。{SRC}")

    s5 = dict(id="q5", blocks=[("table", day_table("ref", [1, 2, 3]))],
              key=f"<b>早年也是 2 月最强。</b>2015~2022 年 2 月上证日均 {f(MD['ref']['2']['sh000001']['mean'], 3)}（p = {MD['ref']['2']['sh000001']['p']:.2f}）、创业板指 {f(MD['ref']['2']['sz399006']['mean'], 3)}（p = {MD['ref']['2']['sz399006']['p']:.2f}）；1 月偏弱，3 月一般。",
              src=f"数据：2015-01 至 2022-12（科创综指 2020 年起，上涨家数 2021-11 起）。{SRC}")

    return dict(
        concl=["「春季躁动」<mark>只体现在二月</mark>：二月三大指数普遍上涨，<mark>上涨家数明显多于平时</mark>。",
               "<mark>一月、三月并不强</mark>，1~3 月合起来和其他时间差不多。",
               "二月的强势<mark>主要在春节之后</mark>，节前没有提前上涨。",
               "2015~2022 年也是<mark>二月最强</mark>，规律比较稳定。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 2026-11。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5], history=[])
