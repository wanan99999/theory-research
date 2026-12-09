# cls_results.json → 报告新版开头（结论 + 财联社复核 + 行情状态 + 因素），由 report.py 引用
import json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(HERE, "cls_results.json"), encoding="utf-8"))
E = html.escape
ORD = ["sh000016", "sh000300", "sh000001", "sz399006", "sh000688"]
SH = {"sh000016": "上证50", "sh000300": "沪深300", "sh000001": "沪指", "sz399006": "创业板指", "sh000688": "科创50"}
PER = ["2024-10~2025-05", "2025-06~2026-08", "2026-09 至今"]


def n(x, d=2, sign=True):
    if x is None:
        return "—"
    cls = "up" if x > 0 else ("down" if x < 0 else "")
    return f'<span class="num {cls}">{x:+.{d}f}%</span>' if sign else f'<span class="num">{x:.0f}%</span>'


def cell(s, key="big"):
    """事件 vs 普通日子：大跌概率 + 平均涨跌"""
    if not s:
        return "<td>—</td>"
    d = s["big"] - s["base_big"]
    hot = (d >= 10 and s["mean"] < s["base_mean"]) or s["mean"] - s["base_mean"] <= -0.7
    cool = d <= -5 and s["mean"] >= s["base_mean"]
    cls = "hot" if hot else ("cool" if cool else "")
    return (f'<td class="{cls}">大跌 <span class="num">{s["big"]:.0f}%</span> <span style="color:var(--ink-3)">/ {s["base_big"]:.0f}%</span>'
            f'<br>平均 {n(s["mean"])} <span style="color:var(--ink-3);font-size:12px">/ {s["base_mean"]:+.2f}%</span></td>')


rec = C["period"]["main"]["2026-09 至今"]; mid = C["period"]["main"]["2025-06~2026-08"]
rs = C["recent_split"]
cy, sh, kc, sz = rec["sz399006"], rec["sh000001"], rec["sh000688"], rec["sh000016"]

# ---------- 分时期表 ----------
per_rows = ""
for p in PER:
    s0 = C["period"]["main"][p]["sh000001"]
    per_rows += f"<tr><td><b>{p}</b><br><span style='font-size:12px;color:var(--ink-3)'>{s0['n']} 次</span></td>" + "".join(cell(C["period"]["main"][p][c]) for c in ORD) + "</tr>"

# ---------- 行情状态表 ----------
st_rows = ""
for st, desc in [("上行", "收盘在 60 日均线上方且均线向上"), ("震荡", "其余情况"), ("下行", "收盘在 60 日均线下方且均线向下")]:
    st_rows += f"<tr><td><b>{st}期</b><br><span style='font-size:12px;color:var(--ink-3)'>{desc}</span></td>" + "".join(cell(C["state"][c][st]) for c in ORD) + "</tr>"
mix = C["state_mix"]["sz399006"]
mix_txt = "；".join(f"{p}：上行 {mix[p].get('上行',0)*100:.0f}% / 震荡 {mix[p].get('震荡',0)*100:.0f}% / 下行 {mix[p].get('下行',0)*100:.0f}%" for p in PER)

# ---------- 近期：公告次日 vs 其他日子 ----------
split_rows = "".join(
    f"<tr><td><b>{SH[c]}</b></td><td>{n(rs[c]['公告次日']['mean'])}</td><td class='num'>{rs[c]['公告次日']['big']:.0f}%</td>"
    f"<td>{n(rs[c]['其他日子']['mean'])}</td><td class='num'>{rs[c]['其他日子']['big']:.0f}%</td>"
    f"<td class='num'>{rs[c]['公告次日']['p_low']:.3f}</td></tr>" for c in ORD)

# ---------- 因素表 ----------
def frow(title, grp, c="sz399006", note=""):
    out = ""
    for lab, s in C[grp][c].items():
        if not s:
            continue
        out += (f"<tr><td>{E(title)}</td><td>{E(lab)}</td><td class='num'>{s['n']}</td><td>{n(s['mean'])}</td>"
                f"<td class='num'>{s['down']:.0f}%</td><td class='num'>{s['big']:.0f}% <span style='color:var(--ink-3)'>/ {s['base_big']:.0f}%</span></td></tr>")
    return out


fac = (frow("行情状态", "state") + frow("加量还是缩量续做", "net") + frow("期限", "tenor") + frow("金额", "amt")
       + frow("公告前 5 天走势", "pre5") + frow("近期波动大小", "vol") + frow("星期", "weekday"))

# ---------- 事件时间线（创业板次日涨跌，静态 SVG） ----------
ev = C["events"]
W, H, L, T = 900, 260, 40, 20
bw = (W - L - 10) / len(ev)
mx = max(abs(e.get("sz399006") or 0) for e in ev) or 1
mx = max(mx, 5)
y0 = T + H / 2
col = {"上行": "var(--ink-3)", "震荡": "var(--ink-3)", "下行": "var(--accent)"}
bars = ""
for i, e in enumerate(ev):
    v = e.get("sz399006")
    if v is None:
        continue
    h = (H / 2 - 10) * abs(v) / mx
    x = L + i * bw + 1
    y = y0 - h if v > 0 else y0
    fill = "var(--up)" if v > 0 else "var(--down)"
    op = "1" if e.get("st_cy") == "下行" else "0.45"
    bars += (f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(bw-2,2):.1f}" height="{max(h,1):.1f}" rx="2" fill="{fill}" opacity="{op}">'
             f'<title>{e["ts"]} 公告 → {e["day"]} 反应\n{E(e["head"])}\n创业板 {v:+.2f}% · 沪指 {(e.get("sh000001") or 0):+.2f}% · 状态：{e.get("st_cy")}</title></rect>')
grid = "".join(f'<line x1="{L}" x2="{W-10}" y1="{y0 - (H/2-10)*g/mx:.1f}" y2="{y0 - (H/2-10)*g/mx:.1f}" class="gridline"/>'
               f'<text x="{L-6}" y="{y0 - (H/2-10)*g/mx + 4:.1f}" text-anchor="end" class="mono">{g:+d}%</text>' for g in [-6, -3, 3, 6] if abs(g) <= mx)
# 时期分界
marks = ""
for lab, d in [("2025-06", "2025-06"), ("2026-09", "2026-09")]:
    i = next(k for k, e in enumerate(ev) if e["day"] >= d)
    x = L + i * bw
    marks += f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{T}" y2="{T+H}" stroke="var(--ink-3)" stroke-dasharray="4 4"/><text x="{x+4:.1f}" y="{T+12}" class="mono">{lab} 起</text>'
svg = (f'<svg class="ch" viewBox="0 0 {W} {H+T+20}" role="img" aria-label="每次盘后宣布逆回购后创业板次日涨跌">{grid}'
       f'<line x1="{L}" x2="{W-10}" y1="{y0}" y2="{y0}" class="axis"/>{bars}{marks}'
       f'<text x="{L}" y="{T+H+16}" class="mono">{ev[0]["day"][:7]}</text><text x="{W-10}" y="{T+H+16}" text-anchor="end" class="mono">{ev[-1]["day"]}</text></svg>')

# ---------- 明细 ----------
det = "".join(
    f"<tr><td class='num'>{e['ts']}</td><td class='num'>{e['day']}</td><td class='wrap-cell'>{E(e['head'][:46])}</td>"
    f"<td class='num'>{'' if e['net'] is None else f'{e[chr(110)+chr(101)+chr(116)]:+,.0f}'}</td>"
    f"<td><span class='pill {'bad' if e.get('st_cy')=='下行' else 'neu'}'>{e.get('st_cy') or '—'}</span></td>"
    + "".join(f"<td>{n(e.get(c))}</td>" for c in ["sh000016", "sh000001", "sz399006", "sh000688"]) + "</tr>"
    for e in reversed(ev))

NEW_HEAD = f"""
<header class="hero">
  <div class="eyebrow">理论研究 · 货币政策事件 · 第 2 版（财联社新闻复核）· 数据到 {C['asof']}</div>
  <h1>央行宣布逆回购后，A 股会大跌吗？</h1>
  <p class="answer">结论：<b>要看行情——下跌趋势里会，涨势和震荡里不会。</b>
  2026 年 9 月起大盘进入下跌趋势，收盘后宣布逆回购的 {cy['n']} 次里，第二天创业板平均跌 {cy['mean']:.2f}%、{round(cy['big']*cy['n']/100)} 次跌超 1%，
  科创50 平均跌 {kc['mean']:.2f}%，沪指平均跌 {sh['mean']:.2f}%，都明显比这段时间的其他日子差。
  但 2025-06 到 2026-08 的 {mid['sz399006']['n']} 次（大多处在上涨期）完全没有这个规律，第二天创业板平均反而涨 {mid['sz399006']['mean']:.2f}%。
  大盘股（上证50）几乎不受影响：常小跌，但这 {sz['n']} 次一次也没跌超 1%。</p>
  <div class="meta"><span>财联社 {C['counts']['cls_items']:,} 条逆回购快讯（2024-09 起）</span><span>盘后宣布 {C['counts']['main']} 次</span><span>大跌 = 单日跌幅 ≥ 1%</span><span>近期样本只有 {cy['n']} 次，属于「值得警惕」而非铁律</span></div>
</header>

<div class="kpis">
  <div class="kpi"><div class="k">下跌期 · 次日创业板</div><div class="v">{cy['mean']:+.2f}%</div><div class="s">大跌 {cy['big']:.0f}%（同期其他日子 {rs['sz399006']['其他日子']['big']:.0f}%）</div></div>
  <div class="kpi"><div class="k">下跌期 · 次日科创50</div><div class="v">{kc['mean']:+.2f}%</div><div class="s">大跌 {kc['big']:.0f}%（其他日子 {rs['sh000688']['其他日子']['big']:.0f}%）</div></div>
  <div class="kpi"><div class="k">下跌期 · 次日沪指</div><div class="v">{sh['mean']:+.2f}%</div><div class="s">其他日子 {rs['sh000001']['其他日子']['mean']:+.2f}% · 随机检验 p={sh['p_low']:.3f}</div></div>
  <div class="kpi"><div class="k">上涨/震荡期 · 次日创业板</div><div class="v">{mid['sz399006']['mean']:+.2f}%</div><div class="s">{mid['sz399006']['n']} 次 · 大跌 {mid['sz399006']['big']:.0f}%（平时 {mid['sz399006']['base_big']:.0f}%）</div></div>
</div>

<section>
  <div class="sec-head"><div class="no">00 · 为什么改结论</div><h2>第 1 版把所有时期混在一起算，掩盖了最近 3 个月的变化</h2>
  <p>第 1 版用 2023 年以来全部样本，平均下来「和平时差不多」，所以判定不成立。但把每一次事件按时间排开看，问题很清楚：
  早期的事件大多发生在上涨期，第二天常常涨；2026 年 9 月以后全部发生在下跌期，第二天几乎都跌。一涨一跌平均掉了。
  这次改用财联社快讯（含精确发布时间）重新整理了 2024-09 以来所有「收盘后宣布买断式/7 天逆回购」的消息，按时期和行情状态拆开看。</p></div>
  <div class="panel">
    <div class="scroll">{svg}</div>
    <p class="note">每根柱 = 一次收盘后宣布逆回购，柱高 = 创业板指第二天涨跌。<b>深色</b> = 当时创业板处在下跌趋势；浅色 = 上涨或震荡。把鼠标放在柱子上可看原文标题。</p>
  </div>
</section>

<section>
  <div class="sec-head"><div class="no">01 · 分时期</div><h2>以前不灵，最近 3 个月才灵</h2>
  <p>格子里：<b>事件后大跌概率 / 同期全部交易日大跌概率</b>，下行是事件后平均涨跌 / 同期平均。红底 = 明显更差，绿底 = 反而更好。</p></div>
  <div class="panel scroll"><table style="min-width:900px">
    <thead><tr><th>时期</th>{''.join(f'<th>{SH[c]}</th>' for c in ORD)}</tr></thead>
    <tbody>{per_rows}</tbody></table></div>
  <div class="keybox"><p><b>读法：</b>2024-10 到 2025-05 只有月底的「月度结果」公告，看不出规律；2025-06 到 2026-08 共 {mid['sh000001']['n']} 次，第二天五个指数平均都是涨的，大跌概率比平时还低；
  2026-09 以后 {cy['n']} 次，创业板、科创50、沪指、沪深300 都明显变差。所以「以前有效吗」——<b>以前无效，甚至略偏利好</b>。</p></div>
</section>

<section>
  <div class="sec-head"><div class="no">02 · 行情状态</div><h2>关键因素是行情处在下跌趋势</h2>
  <p>按反应日前一天的状态分：<b>上行</b> = 收盘在 60 日均线上方且均线比 20 天前高；<b>下行</b> = 收盘在 60 日均线下方且均线比 20 天前低；其余算<b>震荡</b>。每个指数用自己的状态，对比的是「同一状态下的全部交易日」。</p></div>
  <div class="panel scroll"><table style="min-width:900px">
    <thead><tr><th>状态</th>{''.join(f'<th>{SH[c]}</th>' for c in ORD)}</tr></thead>
    <tbody>{st_rows}</tbody></table></div>
  <p class="note">创业板各时期的状态占比 —— {mix_txt}。2026-09 以后创业板每天都处在下行状态。</p>
  <div class="keybox"><p><b>要点：</b>下行期里，公告后第二天创业板平均 {C['state']['sz399006']['下行']['mean']:+.2f}%（下行期普通日子 {C['state']['sz399006']['下行']['base_mean']:+.2f}%），大跌 {C['state']['sz399006']['下行']['big']:.0f}%（普通日子 {C['state']['sz399006']['下行']['base_big']:.0f}%）；
  沪指平均 {C['state']['sh000001']['下行']['mean']:+.2f}%（普通日子 {C['state']['sh000001']['下行']['base_mean']:+.2f}%）。上行期和震荡期几乎没有区别。<br>
  震荡期样本只有 9–13 次，结论最弱。</p></div>
</section>

<section>
  <div class="sec-head"><div class="no">03 · 不只是「熊市本来就天天跌」</div><h2>同样在最近 3 个月里，公告次日明显比其他日子差</h2>
  <p>最近 3 个月是下跌行情，会不会只是因为「哪天都在跌」？把 2026-09 以后的交易日分成「公告次日」和「其他日子」直接比：</p></div>
  <div class="panel scroll"><table style="min-width:680px">
    <thead><tr><th>指数</th><th>公告次日 平均</th><th>公告次日 大跌</th><th>其他日子 平均</th><th>其他日子 大跌</th><th>随机检验 p</th></tr></thead>
    <tbody>{split_rows}</tbody></table></div>
  <p class="note">p 值 = 从这段时间所有交易日里随机抽同样天数 4000 次，平均跌幅不小于公告次日的比例；越小越不像巧合。沪指 p&lt;0.01，创业板、上证50、沪深300 约 0.05，科创50 约 0.1。</p>
</section>

<section>
  <div class="sec-head"><div class="no">04 · 其他因素</div><h2>还和什么有关：加量续做、6 个月期限略有关；金额、星期无关</h2>
  <p>以下都以<b>创业板指</b>为例（{C['counts']['main']} 次全部盘后事件，2024-10 起），最后一列是「事件后大跌概率 / 对应普通日子」。</p></div>
  <div class="panel scroll"><table style="min-width:720px">
    <thead><tr><th>因素</th><th>分组</th><th>次数</th><th>次日平均</th><th>下跌占比</th><th>大跌概率</th></tr></thead>
    <tbody>{fac}</tbody></table></div>
  <div class="keybox"><p><b>能看出的倾向：</b><br>
  ① <b>行情状态</b>最关键（见 02）。<br>
  ② <b>加量续做</b>（当月宣布的量大于同期限到期量，即净投放）时更弱：创业板次日平均 {C['net']['sz399006']['加量（净投放>0）']['mean']:+.2f}%，缩量/等量时 {C['net']['sz399006']['缩量或等量（净投放≤0）']['mean']:+.2f}%。一种解释是：市场把「央行加量」读成「资金面/经济压力更大」，在下跌期更容易被当作坏消息。<br>
  ③ <b>6 个月期</b>那次（每月中旬，约 15 日前后）沪指下跌占比 {C['tenor']['sh000001']['6个月']['down']:.0f}%，比 3 个月期（月初）更弱；但样本只有 10 次左右。<br>
  ④ 金额大小、周一还是其他日子、公告前 5 天涨还是跌、近期波动大小：都看不出稳定差别。</p></div>
</section>

<section>
  <div class="sec-head"><div class="no">05 · 怎么用</div><h2>一条可执行的提示规则</h2></div>
  <div class="keybox"><p>
  <b>条件：</b>17:00 左右央行（财联社快讯）宣布「X 月 X 日开展 XXXX 亿元买断式逆回购 / 7 天期逆回购」，<b>且</b>创业板指收盘在 60 日均线下方、60 日均线比 20 天前低。<br>
  <b>提示：</b>第二天创业板、科创50 大跌风险偏高（最近 8 次里 6 次跌超 1%），沪指偏弱；上证50 影响很小。<br>
  <b>不满足条件（上涨或震荡期）：</b>这条消息可以忽略，历史上第二天反而偏涨。<br>
  <b>注意：</b>下跌期样本只有 {cy['n']} 次、统计上处在「接近显著」的边缘；规律成立的时间还很短，一旦行情转强（站回 60 日均线），需要重新验证。原因只是推测，不是定论。</p></div>
</section>

<section>
  <div class="sec-head"><div class="no">06 · 明细</div><h2>2024-10 以来全部「收盘后宣布逆回购」及次日涨跌</h2>
  <p>时间为北京时间（财联社网页在美国西部时区会显示成当天凌晨 1 点左右，对应北京 17 点）。净投放 = 当次买断式操作量 − 当月同期限到期量（亿元），月度结果类公告不计算。</p></div>
  <details class="panel"><summary>展开 {len(ev)} 条</summary><div class="scroll"><table style="min-width:980px">
    <thead><tr><th>发布时间</th><th>反应日</th><th>标题</th><th>净投放</th><th>创业板状态</th><th>上证50</th><th>沪指</th><th>创业板指</th><th>科创50</th></tr></thead>
    <tbody>{det}</tbody></table></div></details>
</section>

<section>
  <div class="sec-head"><div class="no">附 · 第 1 版</div><h2>以下为第 1 版内容（人民银行官网口径，2023 年起全时期合并）</h2>
  <p>保留作参考：它说明「从长期平均看」逆回购消息本身不是利空，但没有区分行情状态。第 1 版原页面：<a href="reverse-repo-v1.html">reverse-repo-v1.html</a>。</p></div>
</section>
"""
