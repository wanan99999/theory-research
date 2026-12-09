# results.json → reports/reverse-repo.html（可视化报告，样式用站点 assets/site.css）
import json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
R = json.load(open(os.path.join(HERE, "results.json"), encoding="utf-8"))
E = html.escape
IDX = R["meta"]["idx"]
ORDER = ["sh000016", "sh000300", "sh000001", "sz399006", "sh000688"]
SHORT = {"sh000016": "上证50", "sh000300": "沪深300", "sh000001": "沪指", "sz399006": "创业板指", "sh000688": "科创50"}


def verdict(s):
    if not s:
        return "neu", "—"
    d = s["big"] - s["base_big"]
    if s["p_big"] < 0.05 and d > 0:
        return "bad", "明显更容易大跌"
    if s["p_big"] < 0.15 and d >= 3:
        return "warn", "略偏弱·不显著"
    if d <= -3:
        return "good", "大跌反而更少"
    return "neu", "和平时差不多"


def pc(x, sign=True):
    if x is None:
        return "—"
    cls = "up" if x > 0 else ("down" if x < 0 else "")
    return f'<span class="num {cls}">{x:+.2f}%</span>' if sign else f'<span class="num">{x:.1f}%</span>'


def heat_cell(s):
    if not s:
        return "<td>—</td>"
    d = s["big"] - s["base_big"]
    cls = "hot" if (d >= 3 and s["p_big"] < 0.15) else ("cool" if d <= -3 else "")
    return (f'<td class="{cls}"><span class="num">{s["big"]:.0f}%</span> <span class="num" style="color:var(--ink-3)">/ {s["base_big"]:.0f}%</span>'
            f'<br><span class="pill {verdict(s)[0]}">{verdict(s)[1]}</span></td>')


pre = R["pre_announce"]
nd = pre["next_day"]
daily = R["daily"]["main"]
ref = R["daily"]["ref"]

# ---------- 速查表 ----------
rows = [
    ("盘后 17:00 「逆回购招标预告」", "次日全天", nd, f"{pre['events']} 次（{pre['span'][:7]} 起）"),
    ("盘后 17:00 预告 · 金额≥1万亿", "次日全天", pre["by_amt"]["ge1w"], f"{pre['by_amt']['ge1w']['sh000001']['n']} 次"),
    ("盘后所有公开市场公告", "次日全天", R["after_all"]["next_day"], f"{R['after_all']['events']} 次（2023 起）"),
    ("盘前 9:20 当日大额净投放（前10%）", "当天全天", {c: daily[c]["net_top10"] for c in ORDER}, f"{daily['sh000001']['net_top10']['n']} 天（净投放 ≥ {daily['sh000001']['q_hi']} 亿）"),
    ("盘前 9:20 当日大额净回笼（后10%）", "当天全天", {c: daily[c]["net_bottom10"] for c in ORDER}, f"{daily['sh000001']['net_bottom10']['n']} 天（净回笼 ≥ {-daily['sh000001']['q_lo']} 亿）"),
    ("盘前 9:20 当日投放总量最大（前10%）", "当天全天", {c: daily[c]["gross_top10"] for c in ORDER}, f"{daily['sh000001']['gross_top10']['n']} 天"),
]
quick = "".join(
    f"<tr><td><b>{E(a)}</b><br><span style='color:var(--ink-3);font-size:12px'>{E(n)} · 看{E(w)}</span></td>"
    + "".join(heat_cell(t.get(c)) for c in ORDER) + "</tr>" for a, w, t, n in rows)

# ---------- 37 次预告明细 ----------
lst = sorted(pre["list"], key=lambda r: r["ts"], reverse=True)
detail = "".join(
    f"<tr><td class='num'>{r['ts'][:16]}</td><td class='num'>{r['day']}</td><td class='num'>{int(r['amt']):,}</td>"
    + "".join(f"<td>{pc(r.get(c))}</td>" for c in ["sh000016", "sh000001", "sz399006", "sh000688"]) + "</tr>" for r in lst)

# ---------- 政策公告 ----------
pol = sorted(R["policy"], key=lambda r: r["ts"])
seen = set(); polrows = ""
for r in pol:
    key = (r["ts"][:16], r["body"][:20])
    if key in seen:
        continue
    seen.add(key)
    win = {"盘前": "当天全天", "盘中": "当天全天（盘中发布）", "盘后": "次日全天"}[r["seg"]]
    polrows += (f"<tr><td class='num'>{r['ts'][:16]}</td><td><span class='pill neu'>{r['seg']}</span><br><span style='font-size:12px;color:var(--ink-3)'>{win}</span></td>"
                f"<td class='wrap-cell'>{E(r['body'][:70])}…</td>"
                + "".join(f"<td>{pc(r.get(c))}</td>" for c in ORDER) + "</tr>")
intr = "".join(f"<li><b>{r['ts'][:16]}</b> 发布后到收盘：" + "，".join(f"{SHORT[c]} {r[c]:+.2f}%" for c in ORDER if r.get(c) is not None) + "</li>"
               for r in R["intraday"])

data_js = json.dumps({
    "order": ORDER, "short": SHORT,
    "pre": {k: pre[k] for k in ["next_day", "next_gap", "next_oc", "next_3d"]},
    "dec": R["deciles"], "daily": daily,
}, ensure_ascii=False)

kp = nd
body = f"""
<header class="hero">
  <div class="eyebrow">理论研究 · 货币政策事件 · {R['meta']['asof']} 数据</div>
  <h1>央行宣布逆回购后，A 股会大跌吗？</h1>
  <p class="answer">结论：<b>不会。</b>央行收盘后预告逆回购，第二天五个指数出现大跌（跌 1% 以上）的概率都和平常差不多，大盘股甚至更少；
  每天早上 9:20 公布大额净投放的那天，大盘股和沪指也没有变化，只有<b>创业板、科创50 略偏弱，但统计上不显著</b>，不能当规律用。</p>
  <div class="meta"><span>人民银行官网公告 {R['daily_meta']['notices']:,} 天 + 专项公告 140 余条</span><span>主结论 2023 年起</span><span>2016–2022 作参考</span><span>大跌 = 单日跌幅 ≥ 1%</span></div>
</header>

<div class="kpis">
  <div class="kpi"><div class="k">盘后逆回购预告</div><div class="v">{pre['events']} 次</div><div class="s">2025-06 起，基本都在 17:00 发布</div></div>
  <div class="kpi"><div class="k">次日 上证50 大跌概率</div><div class="v">{kp['sh000016']['big']:.1f}%</div><div class="s">平时 {kp['sh000016']['base_big']:.1f}% · 反而更低</div></div>
  <div class="kpi"><div class="k">次日 沪指 大跌概率</div><div class="v">{kp['sh000001']['big']:.1f}%</div><div class="s">平时 {kp['sh000001']['base_big']:.1f}% · 差别不显著</div></div>
  <div class="kpi"><div class="k">次日 创业板 / 科创50</div><div class="v">{kp['sz399006']['big']:.0f}% / {kp['sh000688']['big']:.0f}%</div><div class="s">平时 {kp['sz399006']['base_big']:.0f}% / {kp['sh000688']['base_big']:.0f}% · 本来就常大跌</div></div>
</div>

<section>
  <div class="sec-head"><div class="no">速查表</div><h2>不同时间发布的逆回购消息，对应哪天、哪个指数要小心</h2>
  <p>格子里是「事件后大跌概率 / 同期普通日子大跌概率」。红底 = 事件后大跌明显多一些；绿底 = 反而更少。统计显著性用随机抽同样天数 5000 次的方法检验。</p></div>
  <div class="panel scroll"><table style="min-width:900px">
    <thead><tr><th>消息类型（发布时间）</th>{''.join(f'<th>{SHORT[c]}</th>' for c in ORDER)}</tr></thead>
    <tbody>{quick}</tbody></table></div>
  <p class="note">上证50 代表大盘股；沪指 = 上证指数；科创50 2020 年起才有数据。</p>
</section>

<section>
  <div class="sec-head"><div class="no">01 · 口径</div><h2>先分清消息是什么时候出来的</h2>
  <p>同一条「央行开展逆回购」的新闻，发布时间不同，能影响的是不同的交易时段。本研究按人民银行官网每条公告的<b>精确发布时间</b>分三类：</p></div>
  <div class="panel scroll"><table style="min-width:720px">
    <thead><tr><th>发布时点</th><th>典型消息</th><th>看哪段涨跌</th><th>样本</th></tr></thead>
    <tbody>
      <tr><td><span class="pill neu">盘前</span> 9:00–9:30</td><td class="wrap-cell">每天的「公开市场业务交易公告」（2016 年后多在 9:10–9:20 发布）；降息等政策公告常在 8:00 发布</td><td>当天：昨收→今收，另拆开盘缺口 / 开盘→收盘</td><td class="num">{R['daily_meta']['notices']:,} 天</td></tr>
      <tr><td><span class="pill neu">盘中</span> 9:30–15:00</td><td class="wrap-cell">少数政策公告（如 2026-06-17 10:53、2026-10-20 10:00）；2015 年的日常公告约 9:45 发布</td><td>发布前一根 60 分钟 K 线收盘 → 当天收盘</td><td class="num">3 条</td></tr>
      <tr><td><span class="pill neu">盘后</span> 15:00 以后</td><td class="wrap-cell">「逆回购招标公告」（预告第二天做多少买断式/7天逆回购，17:00 左右）、买断式逆回购月度结果、多数政策公告</td><td>下一交易日：昨收→今收，另看开盘缺口、3 日累计</td><td class="num">{R['after_all']['events']} 次</td></tr>
    </tbody></table></div>
</section>

<section>
  <div class="sec-head"><div class="no">02 · 盘后预告</div><h2>收盘后预告逆回购，第二天并没有更容易大跌</h2></div>
  <div class="keybox"><p><b>要点：</b>{pre['events']} 次预告后的第二天，大跌概率和平时的差距都在 ±7 个百分点以内，随机检验 p 值全部大于 0.2。
  第二天开盘平均略低开（沪指 {pre['next_gap']['sh000001']['mean']:+.2f}%，平时 {pre['next_gap']['sh000001']['base_mean']:+.2f}%），但盘中基本收回。</p></div>
  <div class="panel" style="display:grid;gap:12px">
    <div class="toolbar"><div class="seg" id="segPre" role="group" aria-label="看哪段涨跌">
      <button aria-pressed="true" data-k="next_day">次日全天</button><button aria-pressed="false" data-k="next_gap">次日开盘缺口</button>
      <button aria-pressed="false" data-k="next_oc">次日开盘→收盘</button><button aria-pressed="false" data-k="next_3d">3 日累计</button></div>
      <div class="legend"><span><i class="sw" style="background:var(--accent)"></i>预告后</span><span><i class="sw" style="background:var(--base)"></i>同期普通日子</span></div></div>
    <div class="scroll"><svg class="ch" id="chPre" viewBox="0 0 900 300" role="img" aria-label="预告后与平时大跌概率对比"></svg></div>
    <div class="scroll"><table id="tbPre" style="min-width:760px"></table></div>
  </div>
  <ol class="findings">
    <li><b>大盘股最稳：</b>上证50 次日大跌只有 {nd['sh000016']['big']:.1f}%，比平时 {nd['sh000016']['base_big']:.1f}% 还低。</li>
    <li><b>金额大小没关系：</b>预告金额 ≥ 1 万亿的 {pre['by_amt']['ge1w']['sh000001']['n']} 次，第二天沪指大跌 {pre['by_amt']['ge1w']['sh000001']['big']:.0f}%，小于 1 万亿的 {pre['by_amt']['lt1w']['sh000001']['big']:.0f}%，都接近平时。</li>
    <li><b>创业板、科创50 的大跌概率本来就高</b>（同期平时约 {nd['sz399006']['base_big']:.0f}% 和 {nd['sh000688']['base_big']:.0f}% 的交易日跌超 1%），预告后创业板多 {nd['sz399006']['big']-nd['sz399006']['base_big']:.1f} 个百分点、科创50 反而少 {nd['sh000688']['base_big']-nd['sh000688']['big']:.1f} 个，属于正常波动。</li>
  </ol>
  <details class="panel"><summary style="cursor:pointer">展开 {pre['events']} 次预告逐条明细（次日涨跌幅）</summary>
    <div class="scroll" style="margin-top:10px"><table style="min-width:640px"><thead><tr><th>公告时间</th><th>反应日</th><th>金额(亿)</th><th>上证50</th><th>沪指</th><th>创业板指</th><th>科创50</th></tr></thead><tbody>{detail}</tbody></table></div></details>
</section>

<section>
  <div class="sec-head"><div class="no">03 · 每日 9:20 公告</div><h2>早上公布的投放量大小，和当天涨跌几乎没有关系</h2>
  <p>把 2023 年以来每天的净投放（当天逆回购 − 当天到期）从大到小分成 10 组，看每组当天的大跌概率。</p></div>
  <div class="keybox"><p><b>要点：</b>净投放与当天涨跌的相关系数只有 {R['corr']['sh000001']['same']:+.2f}（沪指），几乎为零。最大一组（净投放 ≥ {daily['sh000001']['q_hi']} 亿）当天：
  上证50、沪指大跌概率与平时一样；创业板 {daily['sz399006']['net_top10']['big']:.0f}%（平时 {daily['sz399006']['net_top10']['base_big']:.0f}%）、科创50 {daily['sh000688']['net_top10']['big']:.0f}%（平时 {daily['sh000688']['net_top10']['base_big']:.0f}%）略高，p≈{daily['sz399006']['net_top10']['p_big']:.2f}/{daily['sh000688']['net_top10']['p_big']:.2f}，不够显著。</p></div>
  <div class="panel" style="display:grid;gap:12px">
    <div class="toolbar"><div class="seg" id="segDec" role="group" aria-label="选择指数">{''.join(f'<button aria-pressed="{str(c=="sh000001").lower()}" data-k="{c}">{SHORT[c]}</button>' for c in ORDER)}</div>
      <div class="legend"><span><i class="sw" style="background:var(--accent)"></i>该组当天大跌概率</span><span><i class="sw" style="background:var(--base);height:2px"></i>全部日子平均</span></div></div>
    <div class="scroll"><svg class="ch" id="chDec" viewBox="0 0 900 300" role="img" aria-label="净投放十分组与大跌概率"></svg></div>
  </div>
  <ol class="findings">
    <li><b>大额净回笼（央行收钱）那天反而偏涨：</b>沪指上涨概率 {daily['sh000001']['net_bottom10']['up']:.0f}%，平均 {daily['sh000001']['net_bottom10']['mean']:+.2f}%——这些日子 68% 落在每月上旬，是月末投放集中到期、资金宽松的时候。</li>
    <li><b>大额净投放 47% 落在每月最后一周</b>（普通日子只占 24%），其余多在月中缴税期——这些日子本身资金面偏紧、成长股偏弱，所以创业板/科创略差更可能是「月末/税期」这个时点造成的，而不是「逆回购」本身。</li>
    <li><b>2016–2022 参考期</b>同样没有规律：大额净投放日沪指大跌 {ref['sh000001']['net_top10']['big']:.0f}%（平时 {ref['sh000001']['net_top10']['base_big']:.0f}%），创业板 {ref['sz399006']['net_top10']['big']:.0f}%（平时 {ref['sz399006']['net_top10']['base_big']:.0f}%）。</li>
  </ol>
</section>

<section>
  <div class="sec-head"><div class="no">04 · 政策类公告</div><h2>降息、新工具这类公告，影响取决于内容，不是「逆回购」三个字</h2>
  <p>公开市场政策公告逐条列出（降低逆回购利率、启用买断式逆回购、增加隔夜逆回购等），按发布时点对应当天或次日涨跌。</p></div>
  <div class="panel scroll"><table style="min-width:1000px"><thead><tr><th>发布时间</th><th>时点</th><th>内容</th>{''.join(f'<th>{SHORT[c]}</th>' for c in ORDER)}</tr></thead><tbody>{polrows}</tbody></table></div>
  <ul class="findings">{intr}</ul>
  <ol class="findings">
    <li><b>降息类利好在盘前发布时当天多数上涨：</b>2024-09-27 逆回购利率 1.7%→1.5%，创业板 +10%；2025-05-07 9:25 宣布降至 1.4%，各指数高开 1.2%~1.9%，但盘中回落（开盘→收盘 −0.4%~−1.4%）——「利好高开低走」比「逆回购大跌」更常见。</li>
    <li><b>唯一明显的大跌</b>是 2024-10-10 创设互换便利当天创业板 −2.9%、科创50 −4.4%，那是 10 月 8 日暴涨后的回落期，跟公告本身关系不大。</li>
  </ol>
</section>

<section>
  <div class="sec-head"><div class="no">05 · 结论与使用建议</div><h2>怎么用这个结论</h2></div>
  <ol class="findings">
    <li><b>不要因为看到「央行宣布逆回购」就卖出。</b>无论盘前、盘中还是盘后发布，第二天/当天的大跌概率都没有显著提高。</li>
    <li><b>大盘股（上证50、沪深300）最不受影响</b>；创业板、科创50 本来就有约四分之一的交易日跌超 1%，在大额净投放日略偏弱，可当作「轻微提示」，不能当信号。</li>
    <li><b>真正要关注的是内容：</b>降息/新工具这类公告当天波动大，常见的是高开后回落。</li>
    <li>后续提醒日历（任务 6）中，逆回购事件建议只作为「信息提示」，不单独提高风险等级。</li>
  </ol>
  <p class="note">数据与方法：人民银行官网「公开市场业务交易公告」{R['daily_meta']['first']} 至 {R['daily_meta']['last']}（{R['daily_meta']['notices']:,} 个交易日，读取每条公告页面的发布时间）、「公开市场逆回购招标公告」「公开市场业务公告」全部条目；指数日线来自新浪，盘中发布用新浪 60 分钟 K 线（2024-11 起）。
  净投放 = 当天逆回购操作量 − 按期限推算的当天到期量（不含 MLF、买断式到期，非交易日到期顺延）。基准 = 同一时间段全部交易日。p 值 = 从同期普通日子随机抽同样天数 5000 次，大跌概率 ≥ 实际值的比例（越小越说明不是巧合）。
  局限：盘后预告只有 37 次、政策公告 20 余条，样本小；大额投放与月末/税期等时点重叠，无法完全分离。2015–2017 年日常公告约 9:45 发布（已开盘），参考期按当天全天计算。本研究不构成投资建议。</p>
</section>
<div class="tip" id="tip"></div>
"""

js = r"""
const D = __DATA__;
const tip = document.getElementById('tip');
function showTip(e, h){ tip.innerHTML = h; tip.style.display='block'; const x=Math.min(e.clientX+14, innerWidth-200); tip.style.left=x+'px'; tip.style.top=(e.clientY+14)+'px'; }
function hideTip(){ tip.style.display='none'; }
const NS='http://www.w3.org/2000/svg';
function el(t,a,p){ const n=document.createElementNS(NS,t); for(const k in a) n.setAttribute(k,a[k]); if(p) p.appendChild(n); return n; }
function txt(p,x,y,s,cls,anchor){ const t=el('text',{x,y,'text-anchor':anchor||'middle',class:cls||''},p); t.textContent=s; return t; }
function bar(p,x,y,w,h,fill){ // 4px 圆角只在数据端
  const r=Math.min(4,w/2,h); const d=`M${x},${y+h} V${y+r} Q${x},${y} ${x+r},${y} H${x+w-r} Q${x+w},${y} ${x+w},${y+r} V${y+h} Z`;
  return el('path',{d,fill},p); }
function yAxis(svg,L,T,W,H,max){ const step=max>40?10:5; for(let v=0;v<=max;v+=step){ const y=T+H-H*v/max; el('line',{x1:L,x2:L+W,y1:y,y2:y,class:'gridline'},svg); txt(svg,L-6,y+4,v+'%','mono','end'); } }

function drawPre(k){
  const svg=document.getElementById('chPre'); svg.innerHTML=''; const L=46,T=16,W=840,H=230;
  const S=D.pre[k]; const max=Math.max(10,...D.order.map(c=>Math.max(S[c].big,S[c].base_big)))*1.15; const mx=Math.ceil(max/10)*10;
  yAxis(svg,L,T,W,H,mx); el('line',{x1:L,x2:L+W,y1:T+H,y2:T+H,class:'axis'},svg);
  const gw=W/D.order.length, bw=Math.min(46,gw/3.2);
  D.order.forEach((c,i)=>{ const s=S[c]; const cx=L+gw*i+gw/2;
    [[s.big,'var(--accent)','预告后',-1],[s.base_big,'var(--base)','平时',1]].forEach(([v,f,nm,o])=>{
      const h=H*v/mx, x=cx+(o<0?-bw-1:1); const b=bar(svg,x,T+H-h,bw,h,f);
      txt(svg,x+bw/2,T+H-h-5,v.toFixed(1)+'%','mono lbl');
      const hit=el('rect',{x:x-4,y:T,width:bw+8,height:H,fill:'transparent'},svg);
      hit.addEventListener('mousemove',e=>showTip(e,`<div class="t">${D.short[c]} · ${nm}</div><div class="r"><span>大跌(≤-1%)概率</span><b>${v.toFixed(1)}%</b></div><div class="r"><span>平均涨跌</span><b>${(o<0?s.mean:s.base_mean).toFixed(2)}%</b></div><div class="r"><span>样本</span><b>${o<0?s.n+' 次':'同期全部'}</b></div>`));
      hit.addEventListener('mouseleave',hideTip); });
    txt(svg,cx,T+H+18,D.short[c],'strong'); });
  const tb=document.getElementById('tbPre');
  const f=(v,sg)=>{ if(v==null) return '—'; const c=v>0?'up':(v<0?'down':''); return `<span class="num ${sg?c:''}">${sg&&v>0?'+':''}${v.toFixed(sg?2:1)}%</span>`; };
  tb.innerHTML='<thead><tr><th>指数</th><th>样本</th><th>平均涨跌</th><th>平时平均</th><th>上涨概率</th><th>平时上涨</th><th>大跌概率</th><th>平时大跌</th><th>跌超2%</th><th>平时跌超2%</th><th>最差一次</th><th>p 值</th></tr></thead><tbody>'+
   D.order.map(c=>{const s=S[c]; return `<tr><td>${D.short[c]}</td><td class="num">${s.n}</td><td>${f(s.mean,1)}</td><td>${f(s.base_mean,1)}</td><td>${f(s.up)}</td><td>${f(s.base_up)}</td><td>${f(s.big)}</td><td>${f(s.base_big)}</td><td>${f(s.big2)}</td><td>${f(s.base_big2)}</td><td>${f(s.worst,1)}</td><td class="num">${s.p_big.toFixed(2)}</td></tr>`}).join('')+'</tbody>';
}
function drawDec(c){
  const svg=document.getElementById('chDec'); svg.innerHTML=''; const L=46,T=16,W=840,H=220;
  const rows=D.dec[c]; const base=D.daily[c].any_op ? D.daily[c].net_top10.base_big : 0;
  const mx=Math.ceil(Math.max(base,...rows.map(r=>r.big))*1.2/10)*10;
  yAxis(svg,L,T,W,H,mx); el('line',{x1:L,x2:L+W,y1:T+H,y2:T+H,class:'axis'},svg);
  const gw=W/rows.length, bw=Math.min(44,gw*0.6);
  rows.forEach((r,i)=>{ const x=L+gw*i+(gw-bw)/2, h=H*r.big/mx; bar(svg,x,T+H-h,bw,h,'var(--accent)');
    txt(svg,x+bw/2,T+H-h-5,r.big.toFixed(0)+'%','mono lbl');
    txt(svg,x+bw/2,T+H+16,(i==0?'回笼最多':i==9?'投放最多':'第'+(i+1)+'组'),i==0||i==9?'strong':'');
    const fmt=v=>(v>0?'+':'')+Math.round(v);
    txt(svg,x+bw/2,T+H+30,fmt(r.net_lo)+'~'+fmt(r.net_hi),'mono');
    const hit=el('rect',{x:L+gw*i,y:T,width:gw,height:H,fill:'transparent'},svg);
    hit.addEventListener('mousemove',e=>showTip(e,`<div class="t">${D.short[c]} · 净投放 ${fmt(r.net_lo)} ~ ${fmt(r.net_hi)} 亿</div><div class="r"><span>当天大跌概率</span><b>${r.big.toFixed(1)}%</b></div><div class="r"><span>上涨概率</span><b>${r.up.toFixed(1)}%</b></div><div class="r"><span>平均涨跌</span><b>${r.mean.toFixed(2)}%</b></div><div class="r"><span>天数</span><b>${r.n}</b></div>`));
    hit.addEventListener('mouseleave',hideTip); });
  const y=T+H-H*base/mx; el('line',{x1:L,x2:L+W,y1:y,y2:y,stroke:'var(--base)','stroke-width':2,'stroke-dasharray':'5 4'},svg);
  txt(svg,L+4,y-6,'平均 '+base.toFixed(1)+'%','mono lbl','start');
  txt(svg,L+W/2,T+H+46,'当天净投放（亿元，负数 = 净回笼）','');
}
function seg(id,fn){ const g=document.getElementById(id); g.addEventListener('click',e=>{ const b=e.target.closest('button'); if(!b) return; g.querySelectorAll('button').forEach(x=>x.setAttribute('aria-pressed',x===b)); fn(b.dataset.k); }); }
seg('segPre',drawPre); seg('segDec',drawDec); drawPre('next_day'); drawDec('sh000001');
""".replace("__DATA__", data_js)

page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>央行宣布逆回购后，A 股会大跌吗？ · 理论研究</title>
<meta name="description" content="按公告发布时点（盘前/盘中/盘后）区分，检验央行逆回购消息后上证50、沪深300、沪指、创业板指、科创50 是否更容易大跌。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700&family=Noto+Sans+SC:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="../assets/site.css?v=1">
<style>.hero .eyebrow{{letter-spacing:.08em}} svg#chDec{{margin-bottom:28px}} svg.ch{{min-width:620px}} details summary{{color:var(--ink-2)}}</style>
</head><body>
<header class="top"><div class="bar"><a class="brand" href="../index.html">理论研究</a><nav><a href="../index.html">全部研究</a></nav></div></header>
<main class="wrap">{body}</main>
<footer class="foot"><div class="wrap-f">数据截至 {R['meta']['asof']} · 仅供研究参考，不构成投资建议</div></footer>
<script>{js}</script>
</body></html>"""
os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
open(os.path.join(ROOT, "reports", "reverse-repo.html"), "w", encoding="utf-8").write(page)
print("ok", len(page))
