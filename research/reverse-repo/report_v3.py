# 第3版报告：按《研究报告操作手册》重写。读 cls_results.json → reports/reverse-repo.html
# 旧版：reports/reverse-repo-v2.html（第2版）、reverse-repo-v1.html（第1版）
import json, os, html
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
C = json.load(open(os.path.join(HERE, "cls_results.json"), encoding="utf-8"))
E = html.escape
ORD = ["sh000016", "sh000300", "sh000001", "sz399006", "sh000688"]
SH = {"sh000016": "上证50", "sh000300": "沪深300", "sh000001": "沪指", "sz399006": "创业板指", "sh000688": "科创50"}
PER = ["2024-10~2025-05", "2025-06~2026-08", "2026-09 至今"]
rec = C["period"]["main"]["2026-09 至今"]; mid = C["period"]["main"]["2025-06~2026-08"]
rs = C["recent_split"]; stt = C["state"]
N = C["counts"]["main"]
SRC_EV = f"财联社电报（cls.cn）央行逆回购公告；新浪财经指数日线"


def pc(x, d=2):
    if x is None:
        return "—"
    c = "up" if x > 0 else ("down" if x < 0 else "")
    return f'<span class="num {c}">{x:+.{d}f}%</span>'


# ---------- 01 事件明细 ----------
rows = ""
for e in sorted(C["events"], key=lambda e: e["ts"], reverse=True):
    st = e.get("st_cy") or "—"
    net = "" if e["net"] is None else f"{e['net']:+,.0f}"
    recent = e["day"] >= "2026-09"
    rows += (f"<tr{' class=\"rc\"' if recent else ''}><td class='num'>{e['ts']}</td><td class='num'>{e['day']}</td>"
             f"<td class='wrap-cell'>{E(e['head'])}</td><td class='num r'>{net}</td>"
             f"<td><span class='st st-{st}'>{st}</span></td>" + "".join(f"<td class='r'>{pc(e[c])}</td>" for c in ORD) + "</tr>")
ev_table = f"""<div class="evbox"><table class="ev"><thead><tr><th>发布时间</th><th>反应日</th><th>标题</th><th class="r">净投放(亿)</th><th>创业板状态</th>{''.join(f'<th class="r">{SH[c]}</th>' for c in ORD)}</tr></thead><tbody>{rows}</tbody></table></div>"""

# ---------- 数据给前端 ----------
D = {
    "ord": ORD, "sh": SH, "per": PER,
    "period": {p: {c: C["period"]["main"][p][c] for c in ORD} for p in PER},
    "state": {s: {c: stt[c][s] for c in ORD} for s in ["上行", "震荡", "下行"]},
    "mix": C["state_mix"]["sz399006"],
    "split": {c: rs[c] for c in ORD},
    "px": C["recent_px"]["sz399006"],
    "ev": [{"day": e["day"], "r": e["sz399006"], "head": e["head"]} for e in C["events"] if e["day"] >= C["recent_px"]["sz399006"][0][0]],
    "fac": [[g, lab, C[g]["sz399006"][lab]] for g, labs in [("net", ["加量（净投放>0）", "缩量或等量（净投放≤0）"]), ("tenor", ["3个月", "6个月"])] for lab in labs],
}

kc, cy, sh = rec["sh000688"], rec["sz399006"], rec["sh000001"]
dn = stt["sz399006"]["下行"]

# ---------- 05-5 排除的因素 ----------
ex_rows = ""
for g, title in [("pre5", "公告前 5 日涨跌"), ("vol", "近期波动率"), ("amt", "操作金额"), ("weekday", "星期")]:
    for lab, s in C[g]["sz399006"].items():
        if s:
            ex_rows += (f"<tr><td>{title}</td><td>{E(lab)}</td><td class='num r'>{s['n']}</td><td class='r'>{pc(s['mean'])}</td>"
                        f"<td class='num r'>{s['big']:.0f}%</td><td class='num r' style='color:var(--ink-3)'>{s['base_big']:.0f}%</td></tr>")

body = f"""
<header class="hero">
<div class="eyebrow">理论研究 · 指数与大盘 · {C['asof']}</div>
<h1>央行宣布逆回购后，A 股会大跌吗？</h1>
<div class="verdict"><span class="pill neu">部分成立</span></div>
<ul class="concl-list">
<li><mark>下跌趋势里</mark>，央行收盘后宣布逆回购，<mark>第二天创业板、科创50 容易大跌</mark>，沪指也偏弱。</li>
<li><mark>上涨、震荡行情里没有这个规律</mark>，第二天反而偏涨。</li>
<li><mark>上证50 基本不受影响</mark>，越偏成长、小盘的指数反应越大。</li>
<li>净投放<mark>加量</mark>（新做的比到期的多）时更容易跌；操作金额大小、星期几没有影响。</li>
</ul>
</header>

<section><div class="sec-head"><div class="no">01</div><h2>每次公告后第二天的涨跌</h2></div>
<div class="panel" style="padding:0">{ev_table}</div>
<div class="legend"><span><span class="sw" style="background:var(--accent-bg);border:1px solid var(--accent)"></span>2026-09 以来（创业板处于下跌趋势）</span><span><span class="st st-下行">下行</span> <span class="st st-震荡">震荡</span> <span class="st st-上行">上行</span> 公告前一天创业板的行情状态</span></div>
<p class="src">数据：2024-10 至 {C['asof']} 共 {N} 次逆回购公告（买断式逆回购预告与月度结果、7 天期大额操作预告），反应日为公告后第一个交易日的收盘涨跌；净投放 = 当月新做金额 − 当月到期金额。来源：{SRC_EV}</p>
</section>

<section><div class="sec-head"><div class="no">02</div><h2>关键数据</h2></div>
<div class="kpis">
<div class="kpi"><div class="k">下跌趋势 · 次日创业板</div><div class="v down">{cy['mean']:+.2f}%</div><div class="s">大跌概率 {cy['big']:.0f}%，同期其他日子 {rs['sz399006']['其他日子']['big']:.0f}%</div></div>
<div class="kpi"><div class="k">下跌趋势 · 次日科创50</div><div class="v down">{kc['mean']:+.2f}%</div><div class="s">大跌概率 {kc['big']:.0f}%，同期其他日子 {rs['sh000688']['其他日子']['big']:.0f}%</div></div>
<div class="kpi"><div class="k">下跌趋势 · 次日沪指</div><div class="v down">{sh['mean']:+.2f}%</div><div class="s">同期其他日子 {rs['sh000001']['其他日子']['mean']:+.2f}%</div></div>
<div class="kpi"><div class="k">下跌趋势 · 次日上证50</div><div class="v">{rec['sh000016']['mean']:+.2f}%</div><div class="s">大跌概率 {rec['sh000016']['big']:.0f}%，与平时无差别</div></div>
<div class="kpi"><div class="k">上涨/震荡期 · 次日创业板</div><div class="v up">{mid['sz399006']['mean']:+.2f}%</div><div class="s">{mid['sz399006']['n']} 次，大跌概率 {mid['sz399006']['big']:.0f}%（平时 {mid['sz399006']['base_big']:.0f}%）</div></div>
</div>
<p class="src">「下跌趋势」= 2026-09 至今的 {cy['n']} 次公告；「其他日子」= 同一时期没有公告的交易日；大跌 = 当天跌超 1%。来源：{SRC_EV}</p>
</section>

<section><div class="sec-head"><div class="no">03</div><h2>研究内容</h2></div>
<ol class="qs">
<li><a href="#q1"><b>这个现象是否一直存在？</b></a><span>先确认现象：把公告按时期分开，看次日跌幅是不是只集中在最近。</span></li>
<li><a href="#q2"><b>和行情状态有没有关系？</b></a><span>解释时期差异：不同时期的行情不同，检验是否由上行/震荡/下行决定。</span></li>
<li><a href="#q3"><b>是公告的影响，还是下跌期本来就跌？</b></a><span>排除另一种解释：同一下跌期里，比较公告次日和其他交易日。</span></li>
<li><a href="#q4"><b>公告的哪些内容影响更大？</b></a><span>细化：净投放加量还是缩量、期限 3 个月还是 6 个月。</span></li>
<li><a href="#q5"><b>排除的因素</b></a><span>检验过但没有影响的条件，合并列出。</span></li>
</ol>
</section>

<section><div class="sec-head"><div class="no">04</div><h2>研究方法</h2></div>
<div class="panel"><dl class="method">
<dt>样本</dt><dd>财联社电报中央行发布的逆回购公告，2024-10 至 {C['asof']}，共 {N} 次（排除日常 7 天期操作和海外央行消息）。公告都在收盘后发布，看下一个交易日的反应。</dd>
<dt>观察指标</dt><dd>上证50、沪深300、沪指、创业板指、科创50 的次日收盘涨跌；大跌 = 跌超 1%。</dd>
<dt>对照基准</dt><dd>同一时期（或同一行情状态）里没有公告的交易日。</dd>
<dt>行情状态</dt><dd>按公告前一天判断：上行 = 收盘在 60 日均线上方且均线比 20 天前高；下行 = 收盘在 60 日均线下方且均线比 20 天前低；其余为震荡。</dd>
<dt>显著性</dt><dd>自助抽样 4000 次：从基准日子里随机抽同样天数，看抽到同等或更差结果的概率（p 值），p&lt;0.1 视为较可信。</dd>
</dl></div>
</section>

<section><div class="sec-head"><div class="no">05</div><h2>研究过程</h2></div>

<h3 class="q" id="q1">5.1 这个现象是否一直存在？</h3>
<div class="toolbar"><div class="seg" id="segP"><button data-k="mean" aria-pressed="true">平均涨跌</button><button data-k="big" aria-pressed="false">大跌概率</button></div><div class="legend" id="lgP"></div></div>
<div class="panel scroll"><svg class="ch" id="chP" viewBox="0 0 900 300"></svg></div>
<div class="keybox"><p><b>只有 2026-09 以来明显偏跌。</b>2025-06~2026-08 共 {mid['sz399006']['n']} 次，五个指数次日平均都是涨的；2024-10~2025-05 只有 {C['period']['main']['2024-10~2025-05']['sz399006']['n']} 次月度结果公告，和平时差别不大。</p></div>
<p class="src">数据：各时期公告次日收盘涨跌；灰色短线 = 同期全部交易日的平均。来源：{SRC_EV}</p>

<h3 class="q" id="q2">5.2 和行情状态有没有关系？</h3>
<div class="toolbar"><div class="legend" id="lgS"></div></div>
<div class="panel scroll"><svg class="ch" id="chS" viewBox="0 0 900 300"></svg></div>
<div class="panel scroll" style="margin-top:10px"><svg class="ch" id="chMix" viewBox="0 0 900 150"></svg></div>
<div class="keybox"><p><b>下行期公告后次日更容易大跌，上行期没有。</b>创业板在下行期次日大跌概率 {dn['big']:.0f}%（下行期平时 {dn['base_big']:.0f}%），平均 {dn['mean']:+.2f}%；上行期 {stt['sz399006']['上行']['mean']:+.2f}%。时期差异来自行情：2025-06~2026-08 有 {D['mix']['2025-06~2026-08']['上行']*100:.0f}% 的公告处在上行期，2026-09 以来 100% 在下行期。</p></div>
<p class="src">数据：{N} 次公告按公告前一天各指数自己的行情状态分组，次日跌超 1% 的比例；灰色短线 = 同一状态下全部交易日的大跌概率。下图为创业板在各时期公告时的状态构成。来源：{SRC_EV}</p>

<h3 class="q" id="q3">5.3 是公告的影响，还是下跌期本来就跌？</h3>
<div class="toolbar"><div class="legend"><span><span class="sw" style="background:var(--accent)"></span>公告次日</span><span><span class="sw" style="background:var(--base)"></span>同期其他日子</span></div></div>
<div class="panel scroll"><svg class="ch" id="chR" viewBox="0 0 900 280"></svg></div>
<div class="panel scroll" style="margin-top:10px"><svg class="ch" id="chPx" viewBox="0 0 900 260"></svg></div>
<div class="keybox"><p><b>公告次日明显比同期其他日子差。</b>2026-09 以来创业板公告次日平均 {rs['sz399006']['公告次日']['mean']:+.2f}%，其他日子 {rs['sz399006']['其他日子']['mean']:+.2f}%；沪指 {rs['sh000001']['公告次日']['mean']:+.2f}% 对 {rs['sh000001']['其他日子']['mean']:+.2f}%。上证50 只是小跌，没有大跌。</p></div>
<p class="src">数据：2026-09 至 {C['asof']}，{rs['sz399006']['公告次日']['n']} 个公告次日 vs {rs['sz399006']['其他日子']['n']} 个其他交易日；下图为创业板指收盘价，圆点为公告反应日（悬停看当天涨跌和公告）。来源：{SRC_EV}</p>

<h3 class="q" id="q4">5.4 公告的哪些内容影响更大？</h3>
<div class="panel scroll"><svg class="ch" id="chF" viewBox="0 0 900 260"></svg></div>
<div class="keybox"><p><b>加量续做时更弱。</b>净投放为正时创业板次日平均 {C['net']['sz399006']['加量（净投放>0）']['mean']:+.2f}%，缩量或等量时 {C['net']['sz399006']['缩量或等量（净投放≤0）']['mean']:+.2f}%；6 个月期限略弱于 3 个月，但样本少，差别不显著。</p></div>
<p class="src">数据：有明确金额和期限的买断式逆回购公告，创业板指次日涨跌；灰色虚线 = 全部交易日大跌概率。来源：{SRC_EV}</p>

<h3 class="q" id="q5">5.5 排除的因素</h3>
<div class="panel scroll"><table><thead><tr><th>条件</th><th>分组</th><th class="r">次数</th><th class="r">次日平均</th><th class="r">大跌概率</th><th class="r">平时大跌</th></tr></thead><tbody>{ex_rows}</tbody></table></div>
<p class="src">数据：{N} 次公告，创业板指次日涨跌；各组差异都不显著（p&gt;0.1）。来源：{SRC_EV}</p>
</section>
"""

css = """
.hero .verdict{margin:6px 0 4px}
.concl-list{margin:6px 0 0;padding-left:1.2em;display:grid;gap:8px;font-size:17px;line-height:1.7;color:var(--hero-ink)}
.concl-list mark{background:rgba(250,178,25,.28);color:#fff;font-weight:700;padding:0 3px;border-radius:3px}
.evbox{max-height:560px;overflow:auto}
table.ev{min-width:980px}
table.ev thead th{position:sticky;top:0;background:var(--chip);z-index:1}
table.ev tr.rc td{background:var(--accent-bg)}
th.r,td.r{text-align:right}
.st{display:inline-block;font-size:12px;padding:1px 8px;border-radius:999px;background:var(--chip);color:var(--ink-2)}
.st-下行{background:var(--bad-bg);color:var(--bad)} .st-上行{background:var(--good-bg);color:var(--good)}
.src{font-size:12px;color:var(--ink-3);margin:6px 0 0;max-width:62em}
.qs{margin:0;padding-left:1.4em;display:grid;gap:10px}
.qs li span{display:block;color:var(--ink-2);font-size:14px}
.qs a{color:var(--ink);text-decoration:none} .qs a:hover b{color:var(--accent)}
.method{display:grid;grid-template-columns:6em 1fr;gap:8px 14px;margin:0} .method dt{color:var(--ink-3);font-size:13.5px} .method dd{margin:0}
h3.q{font-size:18px;margin:26px 0 10px;scroll-margin-top:70px} h3.q:first-of-type{margin-top:4px}
section > .keybox,section > .src{margin-top:10px}
svg.ch{min-width:620px;width:100%}
@media (max-width:560px){.method{grid-template-columns:1fr}.concl-list{font-size:15.5px}}
"""

js = r"""
const D=__DATA__;
const COL={sh000016:'#56B4E9',sh000300:'#0072B2',sh000001:'#E69F00',sz399006:'#CC79A7',sh000688:'#6B4FBB'};
const NS='http://www.w3.org/2000/svg', tip=document.getElementById('tip');
function showTip(e,h){tip.innerHTML=h;tip.style.display='block';const x=Math.min(e.clientX+14,innerWidth-230);tip.style.left=x+'px';tip.style.top=(e.clientY+14)+'px';}
function hideTip(){tip.style.display='none';}
function el(t,a,p){const n=document.createElementNS(NS,t);for(const k in a)n.setAttribute(k,a[k]);if(p)p.appendChild(n);return n;}
function txt(p,x,y,s,cls,anc){const t=el('text',{x,y,'text-anchor':anc||'middle',class:cls||''},p);t.textContent=s;return t;}
const pf=(v,d=2)=>(v>0?'+':'')+v.toFixed(d)+'%';
function R(l,v){return `<div class="r"><span>${l}</span><b>${v}</b></div>`;}
function legend(id){document.getElementById(id).innerHTML=D.ord.map(c=>`<span><span class="sw" style="background:${COL[c]}"></span>${D.sh[c]}</span>`).join('');}
function hover(node,f){node.addEventListener('mousemove',e=>showTip(e,f()));node.addEventListener('mouseleave',hideTip);node.style.cursor='default';}
/* 分组柱状图：groups=[{name, items:[{v, base, color, tip}]}] */
function grouped(svg,groups,unit,opt={}){
  svg.innerHTML='';const L=52,T=26,W=820,H=opt.h||220;
  let vs=[];groups.forEach(g=>g.items.forEach(i=>{vs.push(i.v);if(i.base!=null)vs.push(i.base);}));
  let lo=Math.min(0,...vs),hi=Math.max(0,...vs);const pad=(hi-lo)*0.12||1;hi+=pad;if(lo<0)lo-=pad;
  const step=unit==='%p'?(hi-lo>60?20:10):(hi-lo>4?1:0.5);lo=Math.floor(lo/step)*step;hi=Math.ceil(hi/step)*step;
  const Y=v=>T+H*(hi-v)/(hi-lo);
  for(let v=lo;v<=hi+1e-9;v+=step){el('line',{x1:L,x2:L+W,y1:Y(v),y2:Y(v),class:'gridline'},svg);txt(svg,L-6,Y(v)+4,(unit==='%p'?v.toFixed(0):(v>0?'+':'')+v.toFixed(1))+'%','mono','end');}
  el('line',{x1:L,x2:L+W,y1:Y(0),y2:Y(0),stroke:'var(--ink-3)','stroke-width':1},svg);
  const gw=W/groups.length;
  groups.forEach((g,gi)=>{const n=g.items.length,bw=Math.min(30,(gw*0.78)/n-2),x0=L+gw*gi+(gw-(bw+2)*n)/2;
    g.items.forEach((it,i)=>{const x=x0+i*(bw+2),y=Math.min(Y(it.v),Y(0)),h=Math.max(1,Math.abs(Y(it.v)-Y(0)));
      el('rect',{x,y,width:bw,height:h,rx:3,fill:it.color},svg);
      if(it.base!=null) el('line',{x1:x-2,x2:x+bw+2,y1:Y(it.base),y2:Y(it.base),stroke:'var(--ink-2)','stroke-width':2},svg);
      const hit=el('rect',{x:x-1,y:T,width:bw+2,height:H,fill:'transparent'},svg);hover(hit,it.tip);});
    txt(svg,L+gw*gi+gw/2,T+H+20,g.name,'strong');if(g.sub)txt(svg,L+gw*gi+gw/2,T+H+36,g.sub,'');});
  if(opt.title)txt(svg,L,10,opt.title,'lbl','start');
  if(opt.baseLine!=null){const y=Y(opt.baseLine);el('line',{x1:L,x2:L+W,y1:y,y2:y,stroke:'var(--base)','stroke-width':1.5,'stroke-dasharray':'5 4'},svg);txt(svg,L+W-4,y-6,opt.baseLabel,'mono lbl','end');}
}
function tipS(t,s,extra){return `<div class="t">${t}</div>`+R('次日平均',pf(s.mean))+R('平时平均',pf(s.base_mean))+R('大跌概率',s.big.toFixed(0)+'%')+R('平时大跌',s.base_big.toFixed(0)+'%')+R('次数',s.n)+(s.p_big!=null?R('p 值（大跌）',s.p_big.toFixed(2)):'')+(extra||'');}
/* 5.1 */
function drawP(k){grouped(document.getElementById('chP'),D.per.map(p=>({name:p,sub:D.period[p].sz399006.n+' 次',items:D.ord.map(c=>{const s=D.period[p][c];return{v:k==='mean'?s.mean:s.big,base:k==='mean'?s.base_mean:s.base_big,color:COL[c],tip:()=>tipS(p+' · '+D.sh[c],s)};})})),k==='mean'?'%':'%p',{title:k==='mean'?'次日平均涨跌（灰线 = 同期平时）':'次日大跌概率（灰线 = 同期平时）'});}
/* 5.2 */
function drawS(){grouped(document.getElementById('chS'),['上行','震荡','下行'].map(st=>({name:st+'期',items:D.ord.map(c=>{const s=D.state[st][c];return{v:s.big,base:s.base_big,color:COL[c],tip:()=>tipS(st+'期 · '+D.sh[c],s)};})})),'%p',{title:'次日大跌概率（灰线 = 同一状态平时）'});}
function drawMix(){const svg=document.getElementById('chMix');svg.innerHTML='';const L=150,W=700,bh=26,C3={'上行':'var(--good)','震荡':'var(--base)','下行':'var(--bad)'};
  txt(svg,L,14,'创业板公告时的行情状态构成','lbl','start');
  D.per.forEach((p,i)=>{const y=26+i*(bh+12);txt(svg,L-10,y+bh/2+4,p,'','end');let x=L;
    ['上行','震荡','下行'].forEach(st=>{const v=D.mix[p][st]||0;if(v<=0)return;const w=W*v;el('rect',{x,y,width:Math.max(w-2,1),height:bh,rx:3,fill:C3[st],opacity:.85},svg);
      if(w>46)txt(svg,x+w/2,y+bh/2+4,st+' '+(v*100).toFixed(0)+'%','',null).setAttribute('fill','#fff');
      const hit=el('rect',{x,y,width:w,height:bh,fill:'transparent'},svg);hover(hit,()=>`<div class="t">${p} · 创业板</div>`+R(st+'期占比',(v*100).toFixed(1)+'%'));x+=w;});});}
/* 5.3 */
function drawR(){grouped(document.getElementById('chR'),D.ord.map(c=>{const a=D.split[c]['公告次日'],b=D.split[c]['其他日子'];
  return{name:D.sh[c],items:[{v:a.mean,color:'var(--accent)',tip:()=>`<div class="t">2026-09 以来 · ${D.sh[c]} · 公告次日</div>`+R('平均涨跌',pf(a.mean))+R('下跌概率',a.down.toFixed(0)+'%')+R('大跌概率',a.big.toFixed(0)+'%')+R('次数',a.n)+R('p 值（更低）',a.p_low.toFixed(3))},
    {v:b.mean,color:'var(--base)',tip:()=>`<div class="t">2026-09 以来 · ${D.sh[c]} · 其他日子</div>`+R('平均涨跌',pf(b.mean))+R('下跌概率',b.down.toFixed(0)+'%')+R('大跌概率',b.big.toFixed(0)+'%')+R('天数',b.n)}]};}),'%',{title:'2026-09 以来次日平均涨跌'});}
function drawPx(){const svg=document.getElementById('chPx');svg.innerHTML='';const L=56,T=20,W=816,H=190,px=D.px;
  const vs=px.map(p=>p[1]),lo=Math.min(...vs)*0.98,hi=Math.max(...vs)*1.02,X=i=>L+W*i/(px.length-1),Y=v=>T+H*(hi-v)/(hi-lo);
  const st=Math.pow(10,Math.floor(Math.log10((hi-lo)/4)));const s2=Math.ceil((hi-lo)/4/st)*st;
  for(let v=Math.ceil(lo/s2)*s2;v<=hi;v+=s2){el('line',{x1:L,x2:L+W,y1:Y(v),y2:Y(v),class:'gridline'},svg);txt(svg,L-6,Y(v)+4,v.toFixed(0),'mono','end');}
  txt(svg,L,12,'创业板指收盘价','lbl','start');
  el('path',{d:px.map((p,i)=>(i?'L':'M')+X(i).toFixed(1)+' '+Y(p[1]).toFixed(1)).join(''),fill:'none',stroke:'var(--accent)','stroke-width':2},svg);
  [0,Math.floor(px.length/3),Math.floor(px.length*2/3),px.length-1].forEach(i=>txt(svg,X(i),T+H+18,px[i][0],'mono'));
  const idx={};px.forEach((p,i)=>idx[p[0]]=i);
  const cross=el('line',{y1:T,y2:T+H,stroke:'var(--ink-3)','stroke-dasharray':'3 3',visibility:'hidden'},svg);
  const dot=el('circle',{r:4,fill:'var(--accent)',stroke:'var(--surface)','stroke-width':2,visibility:'hidden'},svg);
  const ov=el('rect',{x:L,y:T,width:W,height:H,fill:'transparent'},svg);
  ov.addEventListener('mousemove',e=>{const r=svg.getBoundingClientRect(),sx=(e.clientX-r.left)*900/r.width,i=Math.max(0,Math.min(px.length-1,Math.round((sx-L)/W*(px.length-1))));
    cross.setAttribute('x1',X(i));cross.setAttribute('x2',X(i));cross.setAttribute('visibility','visible');dot.setAttribute('cx',X(i));dot.setAttribute('cy',Y(px[i][1]));dot.setAttribute('visibility','visible');
    const ch=i?(px[i][1]/px[i-1][1]-1)*100:null;showTip(e,`<div class="t">${px[i][0]}</div>`+R('收盘',px[i][1].toFixed(2))+(ch!=null?R('当天涨跌',pf(ch)):''));});
  ov.addEventListener('mouseleave',()=>{hideTip();cross.setAttribute('visibility','hidden');dot.setAttribute('visibility','hidden');});
  D.ev.forEach(ev=>{const i=idx[ev.day];if(i==null)return;const c=el('circle',{cx:X(i),cy:Y(px[i][1]),r:6,fill:ev.r<0?'var(--down)':'var(--up)',stroke:'var(--surface)','stroke-width':2},svg);
    hover(c,()=>`<div class="t">${ev.day} · 公告反应日</div><div style="max-width:220px;margin:2px 0 4px">${ev.head}</div>`+R('创业板当天',pf(ev.r)));});
  el('circle',{cx:L+W-170,cy:10,r:5,fill:'var(--down)'},svg);txt(svg,L+W-160,14,'公告次日下跌','lbl','start');el('circle',{cx:L+W-70,cy:10,r:5,fill:'var(--up)'},svg);txt(svg,L+W-60,14,'上涨','lbl','start');}
/* 5.4 */
function drawF(){const g={net:'净投放',tenor:'期限'};grouped(document.getElementById('chF'),D.fac.map(([k,lab,s])=>({name:lab.replace(/（.*）/,''),sub:g[k]+' · '+s.n+' 次',items:[{v:s.big,color:'#CC79A7',tip:()=>tipS(g[k]+' · '+lab+' · 创业板',s)}]})),'%p',{baseLine:D.fac[0][2].base_big,title:'创业板次日大跌概率',baseLabel:'平时大跌 '+D.fac[0][2].base_big.toFixed(0)+'%'});}
legend('lgP');legend('lgS');drawP('mean');drawS();drawMix();drawR();drawPx();drawF();
document.getElementById('segP').addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;document.querySelectorAll('#segP button').forEach(x=>x.setAttribute('aria-pressed',x===b));drawP(b.dataset.k);});
""".replace("__DATA__", json.dumps(D, ensure_ascii=False))

page = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>央行宣布逆回购后，A 股会大跌吗？ · 理论研究</title>
<meta name="description" content="下跌趋势里，央行宣布逆回购后第二天创业板、科创50 容易大跌；上涨、震荡行情里没有这个规律。">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@600;700&family=Noto+Sans+SC:wght@400;500;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<link rel="stylesheet" href="../assets/site.css?v=4"><script>if(top!==self)document.documentElement.className+=" in-app"</script>
<style>{css}</style>
</head><body>
<header class="top"><div class="bar"><a class="hub" href="https://wanan99999.github.io/strategy-hub/" title="返回策略汇总">← 策略汇总</a><a class="brand" href="../index.html">理论研究</a><nav><a href="../index.html">全部研究</a></nav></div></header>
<main class="wrap"><nav class="crumb"><a class="back" href="../index.html#index" data-back>返回</a></nav>{body}</main>
<div class="tip" id="tip"></div>
<script>document.querySelectorAll("[data-back]").forEach(function (a) {{ a.addEventListener("click", function (e) {{ try {{ if (document.referrer && new URL(document.referrer).origin === location.origin && history.length > 1) {{ e.preventDefault(); history.back(); }} }} catch (err) {{}} }}); }});</script>
<footer class="foot"><div class="wrap-f">数据截至 {C['asof']} · 仅供研究参考，不构成投资建议 · 历史版本：<a href="reverse-repo-v2.html">第2版</a> · <a href="reverse-repo-v1.html">第1版</a></div></footer>
<script>{js}</script>
</body></html>"""
open(os.path.join(ROOT, "reports", "reverse-repo.html"), "w", encoding="utf-8").write(page)
print("ok", len(page))
