"""「庄家联合减持预告拉升」检验：减持预披露后走势，按多维度分组，并和同组普通股票-交易日对照 → results_zj.json"""
import pandas as pd, numpy as np, json, os, itertools
from scipy import stats
import evlib as E

P = pd.read_pickle(os.path.join(E.CACHE, "px.pkl"))
M = E.Market()
T, N = M.r.shape
cols = list(P["adj"].columns)
dates = M.dates
A = M.ar * 100
R = M.r * 100


def rsum(a, n):          # 截至 t（含）过去 n 天之和
    c = np.nancumsum(np.nan_to_num(a), axis=0)
    out = np.full_like(a, np.nan); out[n - 1:] = c[n - 1:] - np.vstack([np.zeros((1, a.shape[1])), c[:-n]])
    return out


def fwd(a, n):           # t+1..t+n 之和
    s = rsum(a, n)
    out = np.full_like(a, np.nan); out[:-n] = s[n:]
    return out


def lag(a):              # 用 t-1 的值
    out = np.full_like(a, np.nan); out[1:] = a[:-1]; return out


cnt = rsum(np.isfinite(A).astype(float), 20)
pre20 = lag(rsum(A, 20)); pre60 = lag(rsum(A, 60))
amt = P["amt"].values.astype(float); mv = P["mv"].values.astype(float) * 1e8
turn20 = lag(pd.DataFrame(amt / mv * 100).rolling(20, min_periods=15).mean().values)
vol20 = lag(pd.DataFrame(R).rolling(20, min_periods=15).std().values)
code = np.array([c[2:] for c in cols])
lim = np.where(np.char.startswith(code, "30") | np.char.startswith(code, "688"), 19.5, 9.5)[None, :]
lu20 = lag(rsum((R >= lim).astype(float), 20))
price = lag(P["close"].values.astype(float))
hi = P["high"].values.astype(float); adj = P["adj"].values.astype(float)
hh250 = lag(pd.DataFrame(hi).rolling(250, min_periods=120).max().values)
dd = (lag(adj) / hh250 - 1) * 100            # 距 250 日最高点的回撤
f5, f20, f60 = fwd(A, 5), fwd(A, 20), fwd(A, 60)
board = np.where(np.char.startswith(code, "688"), "科创板", np.where(np.char.startswith(code, "30"), "创业板", "主板"))

IDX = pd.read_pickle(r"D:\theory-research\research\fomc\cache\idx.pkl")["sh000001"]["close"]
ma60 = IDX.rolling(60).mean()
up = ((IDX > ma60) & (ma60 > ma60.shift(20))).reindex(dates).fillna(False).values

CUT = dict(
    bk=None,
    board=None,
    pre20=([-1e9, -10, 0, 10, 20, 1e9], ["跑输超 10%", "跑输 0~10%", "跑赢 0~10%", "跑赢 10~20%", "跑赢超 20%"]),
    pre60=([-1e9, -20, 0, 20, 50, 1e9], ["跑输超 20%", "跑输 0~20%", "跑赢 0~20%", "跑赢 20~50%", "跑赢超 50%"]),
    turn=([-1, 1, 2, 4, 8, 1e9], ["< 1%", "1~2%", "2~4%", "4~8%", "> 8%"]),
    vol=([-1, 2, 3, 4, 1e9], ["< 2%", "2~3%", "3~4%", "> 4%"]),
    lu=([-1, 0.5, 1.5, 1e9], ["没有涨停", "1 次涨停", "2 次及以上"]),
    price=([-1, 5, 10, 20, 50, 1e9], ["< 5 元", "5~10 元", "10~20 元", "20~50 元", "> 50 元"]),
    dd=([-1e9, -50, -30, -15, 1e9], ["回撤超 50%", "回撤 30~50%", "回撤 15~30%", "离高点 15% 以内"]),
    st=None,
)
DN = dict(bk="市值", board="板块", pre20="公告前 20 天走势", pre60="公告前 60 天走势", turn="换手率（前 20 天日均）", vol="波动（前 20 天日涨跌标准差）",
          lu="前 20 天涨停次数", price="股价", dd="离 250 日最高点", st="市场状态")


def binv(k, v):
    b, l = CUT[k]
    i = np.digitize(v, b[1:-1], right=False)
    return np.where(np.isfinite(v), np.array(l, dtype=object)[i], None)


# ---- 平时基准：2023 起所有股票-交易日（抽样） ----
s0 = int(np.searchsorted(dates.values, np.datetime64("2023-01-01")))
tt, jj = np.where(np.isfinite(A[s0:T - 1]) & (M.bk[s0:T - 1] >= 0) & (cnt[s0:T - 1] >= 15))
tt = tt + s0
rng = np.random.default_rng(0)
pick = rng.choice(len(tt), min(len(tt), 1500000), replace=False)
tt, jj = tt[pick], jj[pick]


def feats(t, j):
    d = dict(bk=np.array(E.BNAMES, dtype=object)[M.bk[t, j]], board=board[j], st=np.where(up[t], "上涨趋势", "非上涨趋势"),
             d0=A[t, j], p5=f5[t, j], p20=f20[t, j], p60=f60[t, j], year=dates.year.values[t])
    for k, v in [("pre20", pre20), ("pre60", pre60), ("turn", turn20), ("vol", vol20), ("lu", lu20), ("price", price), ("dd", dd)]:
        d[k] = binv(k, v[t, j]); d[k + "_v"] = v[t, j]
    return pd.DataFrame(d)


BASE = feats(tt, jj)
# p60 只有 60 天后才完整
BASE.loc[tt > T - 61, "p60"] = np.nan; BASE.loc[tt > T - 21, "p20"] = np.nan; BASE.loc[tt > T - 6, "p5"] = np.nan

# ---- 减持预披露事件 ----
D = pd.read_pickle(os.path.join(E.CACHE, "D.pkl"))
ev = pd.read_pickle(os.path.join(E.CACHE, "events.pkl"))
J = D[D.type == "减持计划"].copy()
J["t"] = [M.t0(d) for d in J.date]; J["j"] = [M.cols[c] for c in J.col]
F = feats(J.t.values, J.j.values)
F.index = J.index
for c in ["who", "name", "col", "date", "mv"]:
    F[c] = J[c]
F["isst"] = F.name.str.contains("ST")
for k in ["p5", "p20", "p60"]:
    F[k] = J[k].values          # 与主报告同口径
F["d0"] = J.d0.values
F["react"] = pd.cut(F.d0, [-1e9, -3, 0, 1e9], labels=["当天跌超 3%", "当天跌 0~3%", "当天不跌反涨"]).astype(str)
# 之后是否真的减持：公告后 180 天内同一只股票有股东开始减持（东财股东增减持明细的「变动开始日」）；
# 公告里没有股东名字，只能按股票匹配。离数据截止不满 180 天的公告还看不全，不参与这项比较（记为空）
gz = pd.read_pickle(os.path.join(os.path.dirname(E.CACHE), "raw", "ggcg.pkl"))
gz = gz[gz["持股变动信息-增减"] == "减持"]
gz = pd.DataFrame({"code": gz["代码"].astype(str).str.zfill(6), "st": pd.to_datetime(gz["变动开始日"], errors="coerce")}).dropna()
rs = gz.groupby("code").st.apply(lambda s: np.sort(s.values))
LASTD = pd.Timestamp(M.dates[-1])
def _sold(c, d):
    d = pd.Timestamp(d)
    if d + pd.Timedelta(days=180) > LASTD:
        return np.nan
    x = rs.get(c[-6:], np.array([], dtype="datetime64[ns]"))
    return float(((x > np.datetime64(d)) & (x <= np.datetime64(d + pd.Timedelta(days=180)))).any())
F["sold"] = [_sold(c, d) for c, d in zip(F.col, F.date)]
# 公告后 60 天最大超额涨幅（拉升没有）
O = -E.W[0]
F["max60"] = [np.nanmax(np.nancumsum(np.nan_to_num(A[t + 1:t + 61, j]))) if t + 1 < T else np.nan for t, j in zip(J.t, J.j)]
F["n20"] = F.d0 + F.p20; F["n60"] = F.d0 + F.p60
BASE["n20"] = BASE.d0 + BASE.p20; BASE["n60"] = BASE.d0 + BASE.p60
cm = np.zeros(len(tt)); mx = np.full(len(tt), -np.inf)
for k in range(1, 61):
    v = A[np.minimum(tt + k, T - 1), jj]; v = np.where(tt + k < T, np.nan_to_num(v), 0); cm += v; mx = np.maximum(mx, cm)
BASE["max60"] = np.where(tt <= T - 61, mx, np.nan)
F.loc[J.t.values > T - 61, "max60"] = np.nan
F.to_pickle(os.path.join(E.CACHE, "F_zj.pkl")); BASE.to_pickle(os.path.join(E.CACHE, "BASE_zj.pkl"))


def tst(x):
    x = pd.Series(x).dropna()
    return None if len(x) < 5 else x


def grp(dim, sub=None, base_sub=None):
    f = F if sub is None else F[sub]; b = BASE if base_sub is None else BASE[base_sub]
    out = []
    labels = CUT[dim][1] if CUT.get(dim) else sorted(f[dim].dropna().unique(), key=lambda v: (E.BNAMES + ["主板", "创业板", "科创板", "上涨趋势", "非上涨趋势"]).index(v) if v in E.BNAMES + ["主板", "创业板", "科创板", "上涨趋势", "非上涨趋势"] else 99)
    for l in labels:
        x, y = f[f[dim] == l], b[b[dim] == l]
        o = dict(g=l, n=int(len(x)))
        for m in ["d0", "p5", "p20", "p60", "n20", "n60"]:
            a, c = x[m].dropna(), y[m].dropna()
            if len(a) < 10:
                o[m] = None; continue
            dlt = a.mean() - c.mean()
            p = stats.ttest_ind(a, c, equal_var=False).pvalue
            o[m] = dict(mean=round(a.mean(), 3), base=round(c.mean(), 3), diff=round(dlt, 3), up=round((a > 0).mean() * 100, 1), bup=round((c > 0).mean() * 100, 1), p=round(float(p), 4), n=int(len(a)))
        out.append(o)
    return out


RES = dict(asof=dates[-1].strftime("%Y-%m-%d"), n=int(len(F)))
RES["dims"] = {k: grp(k) for k in ["bk", "board", "pre20", "pre60", "turn", "vol", "lu", "price", "dd", "st"]}
# 谁减持、ST、当天反应：只能在事件之间比较（基准用全部股票-交易日）
def grp2(col, labels):
    out = []
    for l in labels:
        x = F[F[col] == l]
        o = dict(g=str(l), n=int(len(x)))
        for m in ["d0", "p5", "p20", "p60", "n20", "n60"]:
            a = x[m].dropna(); c = BASE[m].dropna()
            o[m] = None if len(a) < 10 else dict(mean=round(a.mean(), 3), base=round(c.mean(), 3), diff=round(a.mean() - c.mean(), 3), up=round((a > 0).mean() * 100, 1),
                                                  bup=round((c > 0).mean() * 100, 1), p=round(float(stats.ttest_1samp(a, c.mean()).pvalue), 4), n=int(len(a)))
        out.append(o)
    return out


RES["who"] = grp2("who", ["大股东", "董监高", "其他股东"])
RES["isst"] = grp2("isst", [True, False])
RES["react"] = grp2("react", ["当天跌超 3%", "当天跌 0~3%", "当天不跌反涨"])
RES["sold"] = grp2("sold", [True, False])
# 全部
a = F.p20.dropna()
RES["all"] = {m: dict(mean=round(F[m].mean(), 3), base=round(BASE[m].mean(), 3), up=round((F[m].dropna() > 0).mean() * 100, 1), bup=round((BASE[m].dropna() > 0).mean() * 100, 1),
                      p=round(float(stats.ttest_1samp(F[m].dropna(), BASE[m].mean()).pvalue), 4)) for m in ["d0", "p5", "p20", "p60", "n20", "n60"]}
# 拉升：公告后 60 天内最大累计超额 > 30%
RES["pump"] = dict(ev=round(float((F.max60.dropna() > 30).mean() * 100), 1), base=round(float((BASE.max60.dropna() > 30).mean() * 100), 1))
RES["pump_g"] = {}
for k in ["bk", "board"]:
    RES["pump_g"][k] = [dict(g=l, ev=round(float((F[F[k] == l].max60.dropna() > 30).mean() * 100), 1), base=round(float((BASE[BASE[k] == l].max60.dropna() > 30).mean() * 100), 1))
                        for l in (E.BNAMES if k == "bk" else ["主板", "创业板", "科创板"])]
F["yr"] = F.date.str[:4]
RES["yr"] = {}
for y in ["2023", "2024", "2025", "2026"]:
    x, b = F[F.yr == y], BASE[BASE.year == int(y)]
    RES["yr"][y] = {m: dict(mean=round(x[m].mean(), 3), base=round(b[m].mean(), 3), p=round(float(stats.ttest_ind(x[m].dropna(), b[m].dropna(), equal_var=False).pvalue), 4), n=int(x[m].notna().sum())) for m in ["d0", "p20", "n20", "p60", "n60"]}

# 两维组合扫描（找「公告后反而涨」的组合）：组内事件 vs 同组普通股票-交易日
DIMS = ["bk", "board", "pre20", "pre60", "turn", "vol", "lu", "price", "dd", "st"]
scan = []
F["half"] = np.where(F.date < "2025-01-01", "前半", "后半"); BASE["half"] = np.where(BASE.year < 2025, "前半", "后半")
for d1, d2 in itertools.combinations(DIMS, 2):
    for (v1, v2), x in F.groupby([d1, d2]):
        if len(x) < 80: continue
        y = BASE[(BASE[d1] == v1) & (BASE[d2] == v2)]
        for m in ["p20", "p60"]:
            a, c = x[m].dropna(), y[m].dropna()
            if len(a) < 60: continue
            p = stats.ttest_ind(a, c, equal_var=False).pvalue
            hv = {}
            for h in ["前半", "后半"]:
                aa, cc = x[x.half == h][m].dropna(), y[y.half == h][m].dropna()
                hv[h] = None if len(aa) < 20 else round(aa.mean() - cc.mean(), 2)
            scan.append(dict(d1=DN[d1], v1=v1, d2=DN[d2], v2=v2, m=m, n=int(len(a)), mean=round(a.mean(), 2), base=round(c.mean(), 2), diff=round(a.mean() - c.mean(), 2),
                             up=round((a > 0).mean() * 100, 1), bup=round((c > 0).mean() * 100, 1), p=float(p), h1=hv["前半"], h2=hv["后半"], d0=round(x.d0.mean(), 2)))
S = pd.DataFrame(scan)
S["ntest"] = len(S)
S["bonf"] = (S.p * len(S)).clip(upper=1)
RES["scan_n"] = int(len(S))
RES["scan_pos"] = S[(S["diff"] > 0)].sort_values("p").head(25).to_dict("records")
RES["scan_neg"] = S[(S["diff"] < 0)].sort_values("p").head(10).to_dict("records")
RES["dn"] = DN
json.dump(RES, open(os.path.join(E.HERE, "results_zj.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=float)

print("all", RES["all"])
for k, v in RES["dims"].items():
    print("==", DN[k])
    for o in v:
        print("  %-10s n=%5d" % (o["g"], o["n"]), " ".join("%s %+.2f(基%+.2f,p%.3f)" % (m, o[m]["mean"], o[m]["base"], o[m]["p"]) if o[m] else m + " -" for m in ["d0", "p20", "p60"]))
for k in ["who", "isst", "react", "sold"]:
    print("==", k)
    for o in RES[k]:
        print("  %-10s n=%5d" % (o["g"], o["n"]), " ".join("%s %+.2f(%.0f%%,p%.3f)" % (m, o[m]["mean"], o[m]["up"], o[m]["p"]) if o[m] else "-" for m in ["d0", "p20", "p60"]))
print("pump", RES["pump"], "scan", len(S))
print(S[S["diff"] > 0].sort_values("p").head(20)[["d1", "v1", "d2", "v2", "m", "n", "mean", "base", "diff", "up", "bup", "p", "bonf", "h1", "h2"]].to_string())
