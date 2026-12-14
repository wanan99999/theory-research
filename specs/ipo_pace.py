import json
from _x import pc, pp, table  # noqa

R = json.load(open(r"D:\theory-research\research\ipo-pace\results.json", encoding="utf-8"))
N = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
COL = {"sh000001": "#D03B3B", "sz399006": "#0072B2", "sh000680": "#E69F00"}
SRC = "来源：东方财富数据中心（新股申购与发行）、腾讯财经指数日线；上涨/下跌家数由全 A 股日线（新浪，前复权）计算"
M, F = R["periods"]["main"], R["periods"]["ref"]
G = ["低", "中", "高"]


def f(x, d=2):
    return "—" if x is None else f"{x:+.{d}f}%"


def terc_table(t, lab):
    rows = []
    for g in G:
        o = t["groups"][g]
        rows.append([f"{lab[g]}（{o['n']} 周）", f"{o['avg_amt']:.0f} 亿"] + [pc(o["same"][c][0]) for c in N] + [pc(o["next"][c][0]) for c in N])
    rows.append(["多 vs 少 · p 值", ""] + [f"{t['hi_vs_lo']['same'][c]['p']:.2f}" for c in N] + [f"{t['hi_vs_lo']['next'][c]['p']:.2f}" for c in N])
    head = ["分组", "周均募资"] + [f"当周 {N[c]}" for c in N] + [f"下一周 {N[c]}" for c in N]
    return table(head, rows, right=tuple(range(1, 8)))


def spec():
    a, acc = M["amt"], M["acc"]
    lo, hi = a["groups"]["低"], a["groups"]["高"]
    bg = R["back_groups"]
    cy = M["board"]["cy"]
    LAB = {"低": "募资少的周", "中": "中等", "高": "募资多的周"}
    LABA = {"低": "发行放慢", "中": "持平", "高": "发行提速"}

    core = dict(h="2023 年以来，按每周新股募资额分三组看下一周指数涨跌",
                blocks=[("chart", "core", dict(type="bar", title="新股募资多的一周之后，大盘并没有更弱", unit="ret", d=2,
                                               cats=[f"{LAB[g]}（周均 {a['groups'][g]['avg_amt']:.0f} 亿）" for g in G], valueLabel="下一周平均涨跌",
                                               series=[dict(name=N[c], color=COL[c], values=[a["groups"][g]["next"][c][0] for g in G]) for c in N],
                                               extra=[[{"周数": a["groups"][g]["n"], "上涨概率": f"{a['groups'][g]['next'][c][1]:.0f}%", "当周涨跌": f(a["groups"][g]["same"][c][0])} for g in G] for c in N]))],
                key=f"<b>没有压制。</b>募资多的周（周均 {hi['avg_amt']:.0f} 亿）之后一周上证平均 {f(hi['next']['sh000001'][0])}，募资少的周之后 {f(lo['next']['sh000001'][0])}，差别不显著（p = {a['hi_vs_lo']['next']['sh000001']['p']:.2f}）；三组没有「发得越多跌得越多」的规律。",
                src=f"数据：2023-01 至 {R['asof'][:7]} 共 {M['weeks']} 周、沪深两市 {M['ipo_n']} 只新股，按申购日归周、按周募资额三等分；悬停看上涨概率和当周涨跌。{SRC}")

    kpis = [
        dict(k="募资多的周 · 下一周上证", v=f(hi["next"]["sh000001"][0]), s=f"募资少的周 {f(lo['next']['sh000001'][0])}（p = {a['hi_vs_lo']['next']['sh000001']['p']:.2f}）"),
        dict(k="募资多的周 · 当周上证", v=f(hi["same"]["sh000001"][0]), s=f"募资少的周 {f(lo['same']['sh000001'][0])}（p = {a['hi_vs_lo']['same']['sh000001']['p']:.2f}），不显著"),
        dict(k="发行提速的周 · 下一周上证", v=f(acc["groups"]["高"]["next"]["sh000001"][0]), s=f"发行放慢的周 {f(acc['groups']['低']['next']['sh000001'][0])}"),
        dict(k="大盘 3 个月跌超 10% 后 · 月均新股募资", v=f"{bg['跌超10%']['amt']:.0f} 亿", s=f"涨 3%~10% 后 {bg['涨3~10%']['amt']:.0f} 亿：先跌后放慢"),
        dict(k="创业板新股多的周 · 下一周创业板指", v=f(cy["next"]["mean"]), s=f"其他周 {f(cy['next']['b_mean'])}（p = {cy['next']['p']:.3f}）；2015~2022 年没有", cls="down"),
    ]

    qs = [("q1", "新股募资多的一周，当周和下一周大盘更弱吗？", "核心问题：直接比较发行多和发行少的周。"),
          ("q2", "IPO 提速（比过去半年明显加快）时呢？", "说法讲的是「提速」，看相对变化而不只是绝对数量。"),
          ("q3", "分板块看：创业板、科创板新股多，对应指数更弱吗？", "新股多集中在某个板块时，压力可能只落在那个板块。"),
          ("q4", "单只大新股（募资 30 亿以上）那一周呢？", "大新股一次抽走的资金多，单独看。"),
          ("q5", "反过来：是不是行情决定了发行节奏？", "如果大盘跌了监管就放慢发行，「发行多」和「行情好」会混在一起。"),
          ("q6", "2015~2022 年呢？", "新股发行最多的几年，作参考。")]

    method = [("样本", f"主结论：2023-01 至 {R['asof']}，{M['weeks']} 周、沪深两市 {M['ipo_n']} 只新股、募资 {M['ipo_amt']:.0f} 亿；参考：2015~2022 年 {F['weeks']} 周、{F['ipo_n']} 只。不含北交所。"),
              ("发行时间", "按网上申购日归到当周（周五收盘为一周结束）。募资额 = 实际募资总额，缺失时用发行股数 × 发行价。"),
              ("分组", "募资额：同一时期所有周按募资额三等分。提速：最近 4 周募资额 ÷ 之前 26 周的平均（折成 4 周），同样三等分；数值 &gt; 1 表示比过去半年快。"),
              ("指数涨跌", "当周 = 本周五收盘相对上周五收盘；下一周 = 再往后一周。上涨家数占比按周内每天平均。"),
              ("反向检验", "过去 3 个月上证涨跌（截至上月末）分 5 组，看本月新股募资额。"),
              ("显著性", "秩和检验，p &lt; 0.05 视为显著。")]

    s1 = dict(id="q1", blocks=[("table", terc_table(a, LAB))],
              key=f"<b>当周略弱但不显著，下一周没有差别。</b>募资多的周当周上证 {f(hi['same']['sh000001'][0])}、科创综指 {f(hi['same']['sh000680'][0])}，比募资少的周差，但 p 值都在 0.15 以上；下一周三组差不多。周募资额和下一周涨跌的相关系数只有 {M['corr']['sh000001']['next']:+.2f}。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，按周募资额三等分（分界 {a['q'][0]:.0f} 亿、{a['q'][1]:.0f} 亿）。{SRC}")

    s2 = dict(id="q2", blocks=[("table", terc_table(acc, LABA))],
              key=f"<b>提速也没有影响。</b>发行提速的周（近 4 周募资是过去半年平均的 {acc['groups']['高']['avg']:.1f} 倍）之后一周上证 {f(acc['groups']['高']['next']['sh000001'][0])}，发行放慢的周之后 {f(acc['groups']['低']['next']['sh000001'][0])}，三大指数都没有显著差别。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，按「最近 4 周 ÷ 过去 26 周平均」三等分。{SRC}")

    bd = M["board"]
    cyy = R["cy_years"]
    rows3 = [["科创板新股多 → 科创综指", f"{bd['kc']['thr']:.0f} 亿", f(bd["kc"]["same"]["mean"]), f(bd["kc"]["same"]["b_mean"]), f"{bd['kc']['same']['p']:.2f}", f(bd["kc"]["next"]["mean"]), f(bd["kc"]["next"]["b_mean"]), f"{bd['kc']['next']['p']:.2f}"],
             ["创业板新股多 → 创业板指", f"{bd['cy']['thr']:.0f} 亿", f(bd["cy"]["same"]["mean"]), f(bd["cy"]["same"]["b_mean"]), f"{bd['cy']['same']['p']:.2f}", f(bd["cy"]["next"]["mean"]), f(bd["cy"]["next"]["b_mean"]), f"{bd['cy']['next']['p']:.3f}"]]
    rowsy = [[y, f"{v['n']} 周", f(v["hi"]), f(v["rest"])] for y, v in cyy.items()]
    s3 = dict(id="q3", blocks=[("table", table(["板块", "「多」的门槛（周募资）", "当周", "其他周", "p 值", "下一周", "其他周", "p 值"], rows3, right=tuple(range(1, 8)), hot={(1, 7): "hot"})),
                               ("table", table(["年份", "创业板新股多的周", "下一周创业板指", "其他周"], rowsy, right=(1, 2, 3)))],
              key=f"<b>只有创业板有迹象，但不稳。</b>创业板新股募资多的周，下一周创业板指 {f(cy['next']['mean'])}、其他周 {f(cy['next']['b_mean'])}（p = {cy['next']['p']:.3f}）；但这些周有一大半在 2023 年，去掉年份差异后 p = {R['cy_demean_p']:.2f}，2015~2022 年也没有（p = {F['board']['cy']['next']['p']:.2f}）。科创板没有。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，某板块当周新股募资高于该板块有发行的周的中位数记为「多」。{SRC}")

    bgw = M["big"]
    s4 = dict(id="q4", blocks=[("table", table(["", "周数"] + [f"当周 {N[c]}" for c in N] + [f"下一周 {N[c]}" for c in N],
                                               [["有 30 亿以上新股的周", str(bgw["n"])] + [pc(bgw["same"][c]["mean"]) for c in N] + [pc(bgw["next"][c]["mean"]) for c in N],
                                                ["其他周", ""] + [pc(bgw["same"][c]["b_mean"]) for c in N] + [pc(bgw["next"][c]["b_mean"]) for c in N]], right=tuple(range(1, 8))))],
              key=f"<b>大新股也不压制。</b>有 30 亿以上新股申购的 {bgw['n']} 周，当周上证 {f(bgw['same']['sh000001']['mean'])}、下一周 {f(bgw['next']['sh000001']['mean'])}，和其他周没有差别。",
              src=f"数据：2023-01 至 {R['asof'][:7]}，按单只新股实际募资额。{SRC}")

    order = ["跌超10%", "跌3~10%", "±3%内", "涨3~10%", "涨超10%"]
    yl = R["yearly"]
    s5 = dict(id="q5", blocks=[("chart", "q5", dict(type="bar", title="大盘跌了之后，新股发行明显放慢", unit="num", d=0, valueLabel="当月新股募资（亿元）",
                                                    cats=[f"过去 3 个月{o.replace('跌', '跌').replace('涨', '涨')}" for o in order],
                                                    series=[dict(name="月均新股募资", color="#0072B2", values=[bg[o]["amt"] for o in order])],
                                                    extra=[[{"月数": bg[o]["n"], "月均新股只数": bg[o]["cnt"]} for o in order]])),
                               ("table", table(["年份"] + [str(y) for y in yl], [["新股只数"] + [str(v["n"]) for v in yl.values()], ["募资（亿）"] + [f"{v['amt']:.0f}" for v in yl.values()]], right=tuple(range(1, 13))))],
              key=f"<b>是行情影响发行，不是发行影响行情。</b>上证过去 3 个月跌超 10% 后，当月新股募资平均 {bg['跌超10%']['amt']:.0f} 亿；涨 3%~10% 后 {bg['涨3~10%']['amt']:.0f} 亿。2023 年下半年收紧发行后，2024 年新股只有 {yl['2024']['n']} 只、募资 {yl['2024']['amt']:.0f} 亿，是 2021 年的十分之一。",
              src=f"数据：2015-01 至 {R['asof'][:7]} 共 {sum(v['n'] for v in bg.values())} 个月，沪深两市按申购月份统计，悬停看月数。{SRC}")

    fa = F["amt"]
    s6 = dict(id="q6", blocks=[("table", terc_table(fa, LAB))],
              key=f"<b>早年也没有。</b>2015~2022 年募资多的周之后一周上证 {f(fa['groups']['高']['next']['sh000001'][0])}、募资少的周之后 {f(fa['groups']['低']['next']['sh000001'][0])}（p = {fa['hi_vs_lo']['next']['sh000001']['p']:.2f}），创业板指、科创综指同样不显著。",
              src=f"数据：2015-01 至 2022-12 共 {F['weeks']} 周、{F['ipo_n']} 只新股（科创综指 2020 年起）。{SRC}")

    return dict(
        concl=["新股募资多的一周，<mark>当周和下一周大盘都没有明显变弱</mark>。",
               "<mark>IPO 提速</mark>（比过去半年明显加快）、单只大新股发行，<mark>也不压制大盘</mark>。",
               "反过来，<mark>大盘跌了之后新股发得少</mark>：发行节奏跟着行情走。",
               "只有<mark>创业板</mark>有一点迹象：创业板新股多的周之后创业板指偏弱，但只在 2023 年明显，<mark>不稳定</mark>。",
               "2015~2022 年同样没有这个规律。"],
        core=core, kpis=kpis, kpi_src=f"数据：2023-01 至 {R['asof'][:7]}，沪深两市新股。{SRC}",
        qs=qs, method=method, steps=[s1, s2, s3, s4, s5, s6], history=[])
