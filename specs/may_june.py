from _season import R, N, COL, BASE, SRC, ASOF, MS, MD, f, mon, other_avg, month_chart, day_table, boot_row, BOOT_HEAD, pc, pp, table


def spec():
    mj = R["mayjun"]
    sh5, sh6, sh7 = mon("main", 5, "sh000001"), mon("main", 6, "sh000001"), mon("main", 7, "sh000001")
    cy7, kc7 = mon("main", 7, "sz399006"), mon("main", 7, "sh000680")
    d56 = MD["main"]["5-6月"]

    core = dict(h="2023 年以来每个月的平均涨跌", blocks=[month_chart("main", "core", "平均月涨跌：5 月、6 月不是最弱的月份，7 月也没有反弹")],
                key=f"<b>五月、六月不弱，七月不强。</b>上证 5 月平均 {f(sh5['mean'])}、6 月 {f(sh6['mean'])}，和其余月份差不多；创业板指、科创综指 6 月反而偏涨；7 月创业板指平均 {f(cy7['mean'])}、科创综指 {f(kc7['mean'])}，没有「翻身」。",
                src=f"数据：2023-01 至 2026-11 每月月末收盘相对上月月末的涨跌，每个月份 4 年（12 月 3 年）；悬停看上涨年数、中位数。{SRC}")

    kpis = [
        dict(k="5 月 · 上证平均月涨跌", v=f(sh5["mean"]), s=f"4 年里 {sh5['up']} 年上涨；其余月份平均 {f(other_avg('main', 'sh000001', (5,)))}"),
        dict(k="6 月 · 上证平均月涨跌", v=f(sh6["mean"]), s=f"4 年里 {sh6['up']} 年上涨；创业板指 {f(mon('main', 6, 'sz399006')['mean'])}"),
        dict(k="5~6 月 · 每天上证平均", v=f(d56["sh000001"]["mean"], 3), s=f"其余月份 {f(d56['sh000001']['b_mean'], 3)}，没有差别（p = {d56['sh000001']['p']:.2f}）"),
        dict(k="5~6 月合计 · 上证", v=f(mj["main"]["sh000001"]["mean"]), s=f"任意同长度窗口 {f(mj['main']['sh000001']['b_mean'])}（p = {mj['main']['sh000001']['p']:.2f}）"),
        dict(k="7 月 · 创业板指平均月涨跌", v=f(cy7["mean"]), s=f"4 年里 {cy7['up']} 年上涨，没有翻身", cls="down" if cy7["mean"] < 0 else ""),
    ]

    qs = [("q1", "五月、六月真的比其他月份差吗？", "核心问题：按交易日比较 5、6 月和其余月份，避免只看 4 个年份的月度数字。"),
          ("q2", "5~6 月两个月合起来看呢？", "说法讲的是「从五月跌到六月」，看两个月的累计涨跌是不是比任意同样长的时间差。"),
          ("q3", "七月会「翻身」吗？六月跌了之后七月呢？", "检验说法的后半句。"),
          ("q4", "每一年的情况？", "看有没有被个别年份带偏。"),
          ("q5", "2015~2022 年有没有这个规律？", "早年数据作参考，看规律是否只是近几年才消失。")]

    method = [("样本", f"主结论：2023-01 至 2026-11（12 月只有 3 年）；参考：2015~2022 年。三大指数 = 上证指数、创业板指、科创综指（2020 年起用回溯数据）。"),
              ("月涨跌", "当月最后一个交易日收盘相对上月最后一个交易日收盘。"),
              ("按交易日比较", "某个月的每个交易日涨跌 vs 其余月份的每个交易日；上涨家数占比 = 上涨 ÷（上涨 + 下跌），全 A 股、2021-11 起。2024-09-24 至 10-14 政策冲击期不算进「其余月份」。"),
              ("两个月合计", "4 月最后一个交易日收盘到 6 月最后一个交易日收盘；对照 = 同一时期任意同样长度（约 40 个交易日）的窗口，不含政策冲击期。"),
              ("显著性", "按交易日比较用秩和检验；窗口比较从任意窗口里随机抽同样个数 4000 次，看抽到同等或更极端结果的概率（p 值），p &lt; 0.05 视为显著。")]

    s1 = dict(id="q1", blocks=[("table", day_table("main", [5, 6, 7, 2]))],
              key=f"<b>5 月、6 月每天的涨跌和其余月份没有差别。</b>上证 5 月日均 {f(MD['main']['5']['sh000001']['mean'], 3)}（p = {MD['main']['5']['sh000001']['p']:.2f}）、6 月 {f(MD['main']['6']['sh000001']['mean'], 3)}（p = {MD['main']['6']['sh000001']['p']:.2f}），上涨家数占比 {MD['main']['5']['breadth']['ratio']:.0f}%、{MD['main']['6']['breadth']['ratio']:.0f}%，平时约 {MD['main']['5']['breadth']['b_ratio']:.0f}%。全年只有 2 月的上涨家数明显多于平时。",
              src=f"数据：2023-01 至 2026-11 每个交易日；对照 = 其余月份的交易日（不含 2024-09-24 至 10-14）。{SRC}")

    s2 = dict(id="q2", blocks=[("table", table(BOOT_HEAD, [boot_row("5~6 月 · 2023 起", mj["main"]), boot_row("5~6 月 · 2015~2022", mj["ref"])], right=tuple(range(1, 10))))],
              key=f"<b>两个月合起来也不弱。</b>2023 年以来 5~6 月上证累计平均 {f(mj['main']['sh000001']['mean'])}，创业板指 {f(mj['main']['sz399006']['mean'])}、科创综指 {f(mj['main']['sh000680']['mean'])}，都在任意同长度窗口的正常范围内。",
              src=f"数据：4 月末收盘至 6 月末收盘，2023~2026 年 4 次、2015~2022 年 8 次（科创综指 2020 年起）。{SRC}")

    sv = R["seven"]
    rows7 = [[str(x["y"])] + [pc(x[f"jun_{c}"]) for c in N] + [pc(x[f"jul_{c}"]) for c in N] for x in sv]
    jd = [x for x in sv if x["jun_sh000001"] is not None and x["jun_sh000001"] < 0]
    jd_up = sum(1 for x in jd if x["jul_sh000001"] > 0)
    s3 = dict(id="q3", blocks=[("table", table(["年份"] + [f"6 月 {N[c]}" for c in N] + [f"7 月 {N[c]}" for c in N], rows7, right=tuple(range(1, 7))))],
              key=f"<b>七月没有翻身。</b>2023 年以来 7 月上证平均 {f(sh7['mean'])}、创业板指 {f(cy7['mean'])}、科创综指 {f(kc7['mean'])}；2015 年以来 6 月上证下跌的 {len(jd)} 年里，7 月只有 {jd_up} 年上涨。",
              src=f"数据：2015~2026 年 6 月、7 月月涨跌。{SRC}")

    ys = sorted({k[:4] for k in R["monthly"]})
    rowsy = [[y] + [pc(R["monthly"].get(f"{y}-{m:02d}", {}).get(c)) for m in (5, 6, 7) for c in ("sh000001", "sz399006")] for y in ys if f"{y}-07" in R["monthly"]]
    s4 = dict(id="q4", blocks=[("table", table(["年份", "5 月上证", "5 月创业板", "6 月上证", "6 月创业板", "7 月上证", "7 月创业板"], rowsy, right=tuple(range(1, 7))))],
              key=f"<b>每年方向都不一样。</b>2023 年以来 5 月上证 4 年里 {sh5['up']} 年涨，6 月 {sh6['up']} 年涨，7 月 {sh7['up']} 年涨；没有固定的「五月跌、六月更跌、七月涨」。",
              src=f"数据：2015~2026 年每年 5~7 月月涨跌。{SRC}")

    s5 = dict(id="q5", blocks=[month_chart("ref", "q5", "2015~2022 年平均月涨跌（参考）"), ("table", day_table("ref", [5, 6, 7]))],
              key=f"<b>早年也不成立。</b>2015~2022 年上证 5 月平均 {f(mon('ref', 5, 'sh000001')['mean'])}、6 月 {f(mon('ref', 6, 'sh000001')['mean'])}、7 月 {f(mon('ref', 7, 'sh000001')['mean'])}；5 月上涨家数占比反而高于平时。",
              src=f"数据：2015-01 至 2022-12（科创综指 2020 年起）。{SRC}")

    return dict(
        concl=["<mark>五月、六月并不比其他月份差</mark>，「五穷六绝」不成立。",
               "<mark>七月也没有「翻身」</mark>，六月跌了之后七月照样可能继续跌。",
               "每年 5~7 月的涨跌方向都不一样，<mark>没有固定的季节规律</mark>；2015~2022 年同样如此。",
               "全年各月里只有<mark>二月</mark>的上涨家数明显多于平时（见「春季躁动」研究）。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 2026-11。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5], history=[])
