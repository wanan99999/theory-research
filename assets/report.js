/* 研究报告通用图表（按《研究报告操作手册》：可悬停看数值）
   页面里放 <svg class="ch" data-chart="id"> + window.CHARTS = {id: spec}
   spec.type = "bar"  : {cats, series:[{name,color?,values,base?}], unit, title, baseLine?, baseLabel?, extra?:[[{label:value}]] , sub?:[..]}
   spec.type = "line" : {x, series:[{name,color?,values}], unit, title, markers?:[{x, label, html}], logY?}
   unit: "ret"=带符号百分比  "prob"=0~100 概率  "pct"=无符号百分比  "num"=数字  "x"=倍数 */
(function () {
  const PAL = ["#0072B2", "#E69F00", "#CC79A7", "#56B4E9", "#6B4FBB", "#009E73", "#8B8F96"];
  const NS = "http://www.w3.org/2000/svg";
  let tip = document.getElementById("tip");
  if (!tip) { tip = document.createElement("div"); tip.className = "tip"; tip.id = "tip"; document.body.appendChild(tip); }
  const show = (e, h) => { tip.innerHTML = h; tip.style.display = "block"; const x = Math.min(e.clientX + 14, innerWidth - 240); tip.style.left = x + "px"; tip.style.top = (e.clientY + 14) + "px"; };
  const hide = () => { tip.style.display = "none"; };
  const el = (t, a, p) => { const n = document.createElementNS(NS, t); for (const k in a) n.setAttribute(k, a[k]); if (p) p.appendChild(n); return n; };
  const txt = (p, x, y, s, cls, anc) => { const t = el("text", { x, y, "text-anchor": anc || "middle", class: cls || "" }, p); t.textContent = s; return t; };
  const R = (l, v) => `<div class="r"><span>${l}</span><b>${v}</b></div>`;
  function F(unit, d) {
    return v => {
      if (v == null || isNaN(v)) return "—";
      if (unit === "ret") return (v > 0 ? "+" : "") + v.toFixed(d ?? 2) + "%";
      if (unit === "prob" || unit === "pct") return v.toFixed(d ?? 1) + "%";
      if (unit === "x") return v.toFixed(d ?? 2);
      return v.toLocaleString("zh-CN", { maximumFractionDigits: d ?? 2 });
    };
  }
  function nice(lo, hi, n) {
    const span = hi - lo || 1, raw = span / (n || 5), mag = Math.pow(10, Math.floor(Math.log10(raw)));
    const st = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= raw) || raw;
    return { lo: Math.floor(lo / st) * st, hi: Math.ceil(hi / st) * st, st };
  }
  function legend(svg, items, W) {
    let x = 0; const g = el("g", {}, svg);
    items.forEach(it => { el("rect", { x, y: 2, width: 12, height: 10, rx: 2, fill: it.color }, g); const t = txt(g, x + 17, 11, it.name, "lbl", "start"); x += 30 + it.name.length * 12.5; });
    g.setAttribute("transform", `translate(${Math.max(60, 60 + W - x)},0)`);
  }
  function bar(svg, s) {
    const VW = 900, L = 60, T = 34, W = VW - L - 20, H = s.h || 220, fmt = F(s.unit, s.d);
    const sub = s.sub && s.sub.some(Boolean);
    svg.setAttribute("viewBox", `0 0 ${VW} ${T + H + (sub ? 48 : 32)}`);
    s.series.forEach((se, i) => se.color = se.color || PAL[i % PAL.length]);
    let vs = []; s.series.forEach(se => { se.values.forEach(v => v != null && vs.push(v)); (se.base || []).forEach(v => v != null && vs.push(v)); });
    if (s.baseLine != null) vs.push(s.baseLine);
    let lo = Math.min(0, ...vs), hi = Math.max(0, ...vs); const pad = (hi - lo) * 0.08; if (hi > 0) hi += pad; if (lo < 0) lo -= pad;
    const nc = nice(lo, hi, 5); lo = nc.lo; hi = nc.hi;
    const Y = v => T + H * (hi - v) / (hi - lo);
    for (let v = lo; v <= hi + 1e-9; v += nc.st) { el("line", { x1: L, x2: L + W, y1: Y(v), y2: Y(v), class: "gridline" }, svg); txt(svg, L - 6, Y(v) + 4, fmt(+v.toFixed(6)).replace(/\.0+%$/, "%"), "mono", "end"); }
    el("line", { x1: L, x2: L + W, y1: Y(0), y2: Y(0), stroke: "var(--ink-3)", "stroke-width": 1 }, svg);
    if (s.title) txt(svg, L, 14, s.title, "lbl", "start");
    if (s.series.length > 1) legend(svg, s.series, W);
    const gw = W / s.cats.length, n = s.series.length, bw = Math.min(s.bw || 34, (gw * 0.8) / n - 2), gap = 2;
    s.cats.forEach((c, ci) => {
      const x0 = L + gw * ci + (gw - (bw + gap) * n + gap) / 2;
      s.series.forEach((se, si) => {
        const v = se.values[ci]; if (v == null) return;
        const x = x0 + si * (bw + gap), y = Math.min(Y(v), Y(0)), h = Math.max(1.5, Math.abs(Y(v) - Y(0)));
        el("rect", { x, y, width: bw, height: h, rx: 3, fill: (se.colors && se.colors[ci]) || se.color }, svg);
        const b = se.base && se.base[ci];
        if (b != null) el("line", { x1: x - 3, x2: x + bw + 3, y1: Y(b), y2: Y(b), stroke: "var(--ink-2)", "stroke-width": 2.5 }, svg);
        if (s.labels) txt(svg, x + bw / 2, v >= 0 ? y - 5 : y + h + 13, fmt(v), "mono lbl");
        const hit = el("rect", { x: x - gap / 2, y: T, width: bw + gap, height: H, fill: "transparent" }, svg);
        hit.addEventListener("mousemove", e => {
          let h = `<div class="t">${c}${n > 1 ? " · " + se.name : ""}</div>` + R(s.valueLabel || se.name || "数值", fmt(v));
          if (b != null) h += R(s.baseName || "对照", fmt(b));
          const ex = s.extra && s.extra[si] && s.extra[si][ci]; if (ex) for (const k in ex) h += R(k, ex[k]);
          show(e, h);
        });
        hit.addEventListener("mouseleave", hide);
      });
      txt(svg, L + gw * ci + gw / 2, T + H + 18, c, "strong");
      if (s.sub && s.sub[ci]) txt(svg, L + gw * ci + gw / 2, T + H + 34, s.sub[ci], "");
    });
    if (s.baseLine != null) { const y = Y(s.baseLine); el("line", { x1: L, x2: L + W, y1: y, y2: y, stroke: "var(--base)", "stroke-width": 1.5, "stroke-dasharray": "5 4" }, svg); txt(svg, L + W - 4, y - 6, s.baseLabel || "", "mono lbl", "end"); }
  }
  function line(svg, s) {
    const VW = 900, L = 60, T = 34, W = VW - L - 20, H = s.h || 230, fmt = F(s.unit, s.d), xs = s.x, N = xs.length;
    svg.setAttribute("viewBox", `0 0 ${VW} ${T + H + 30}`);
    s.series.forEach((se, i) => se.color = se.color || PAL[i % PAL.length]);
    let vs = []; s.series.forEach(se => se.values.forEach(v => v != null && vs.push(v)));
    const lg = !!s.logY, tr = v => lg ? Math.log(v) : v;
    let lo = Math.min(...vs), hi = Math.max(...vs);
    if (s.zero) { lo = Math.min(0, lo); hi = Math.max(0, hi); }
    let ticks;
    if (lg) { lo *= 0.95; hi *= 1.05; const st = (Math.log(hi) - Math.log(lo)) / 4; ticks = [0, 1, 2, 3, 4].map(i => Math.exp(Math.log(lo) + st * i)); }
    else { const nc = nice(lo, hi, 5); lo = nc.lo; hi = nc.hi; ticks = []; for (let v = lo; v <= hi + 1e-9; v += nc.st) ticks.push(+v.toFixed(6)); }
    const X = i => L + W * i / Math.max(1, N - 1), Y = v => T + H * (tr(hi) - tr(v)) / (tr(hi) - tr(lo));
    ticks.forEach(v => { el("line", { x1: L, x2: L + W, y1: Y(v), y2: Y(v), class: "gridline" }, svg); txt(svg, L - 6, Y(v) + 4, lg ? v.toFixed(v < 10 ? 2 : 0) : fmt(v).replace(/\.0+%$/, "%"), "mono", "end"); });
    if (s.title) txt(svg, L, 14, s.title, "lbl", "start");
    if (s.series.length > 1) legend(svg, s.series, W);
    if (!lg && lo < 0 && hi > 0) el("line", { x1: L, x2: L + W, y1: Y(0), y2: Y(0), stroke: "var(--ink-3)" }, svg);
    s.series.forEach(se => {
      let d = "", pen = false;
      se.values.forEach((v, i) => { if (v == null) { pen = false; return; } d += (pen ? "L" : "M") + X(i).toFixed(1) + " " + Y(v).toFixed(1); pen = true; });
      el("path", { d, fill: "none", stroke: se.color, "stroke-width": se.w || 2, "stroke-dasharray": se.dash || "" }, svg);
    });
    const k = Math.max(1, Math.floor(N / 5)); for (let i = 0; i < N; i += k) txt(svg, X(i), T + H + 18, String(xs[i]), "mono");
    const cross = el("line", { y1: T, y2: T + H, stroke: "var(--ink-3)", "stroke-dasharray": "3 3", visibility: "hidden" }, svg);
    const dots = s.series.map(se => el("circle", { r: 4, fill: se.color, stroke: "var(--surface)", "stroke-width": 2, visibility: "hidden" }, svg));
    const ov = el("rect", { x: L, y: T, width: W, height: H, fill: "transparent" }, svg);
    ov.addEventListener("mousemove", e => {
      const r = svg.getBoundingClientRect(), sx = (e.clientX - r.left) * VW / r.width, i = Math.max(0, Math.min(N - 1, Math.round((sx - L) / W * (N - 1))));
      cross.setAttribute("x1", X(i)); cross.setAttribute("x2", X(i)); cross.setAttribute("visibility", "visible");
      let h = `<div class="t">${xs[i]}</div>`;
      s.series.forEach((se, j) => { const v = se.values[i]; if (v == null) { dots[j].setAttribute("visibility", "hidden"); return; } dots[j].setAttribute("cx", X(i)); dots[j].setAttribute("cy", Y(v)); dots[j].setAttribute("visibility", "visible"); h += R(`<i class="sw" style="background:${se.color}"></i>${se.name}`, fmt(v)); });
      show(e, h);
    });
    ov.addEventListener("mouseleave", () => { hide(); cross.setAttribute("visibility", "hidden"); dots.forEach(d => d.setAttribute("visibility", "hidden")); });
    (s.markers || []).forEach(m => {
      const i = xs.indexOf(m.x); if (i < 0) return; const se = s.series[m.s || 0], v = se.values[i]; if (v == null) return;
      const c = el("circle", { cx: X(i), cy: Y(v), r: 6, fill: m.color || "var(--accent)", stroke: "var(--surface)", "stroke-width": 2 }, svg);
      c.addEventListener("mousemove", e => show(e, `<div class="t">${m.x}</div>` + (m.html || "")));
      c.addEventListener("mouseleave", hide);
    });
  }
  const C = window.CHARTS || {};
  document.querySelectorAll("svg[data-chart]").forEach(svg => {
    const s = C[svg.dataset.chart]; if (!s) return;
    (s.type === "line" ? line : bar)(svg, s);
  });
})();
