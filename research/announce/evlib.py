"""公告事件研究公共函数：价格矩阵、市值分组、同组等权基准、单事件超额收益路径"""
import numpy as np, pandas as pd, os

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
BUCKETS = [("大盘股", 300, 1e9), ("中盘股", 100, 300), ("小盘股", 30, 100), ("微盘股", 0, 30)]
BNAMES = [b[0] for b in BUCKETS]
W = (-10, 61)          # 事件窗：反应日前 10 天 ~ 后 61 天（创业板两天合并后仍有 60 天）


def to_col(c):
    c = str(c).zfill(6)
    if c[0] == "6": return "sh" + c
    if c[0] in "03": return "sz" + c
    return None


def bucket_of(mv):
    out = np.full(mv.shape, -1, dtype=np.int8)
    for i, (_, lo, hi) in enumerate(BUCKETS):
        out[(mv >= lo) & (mv < hi)] = i
    return out


class Market:
    def __init__(self):
        P = pd.read_pickle(os.path.join(CACHE, "px.pkl"))
        adj, op, mv = P["adj"], P["open"], P["mv"]
        self.dates = adj.index
        self.cols = {c: i for i, c in enumerate(adj.columns)}
        a = adj.values.astype("float64")
        o = op.values.astype("float64")
        prev = np.vstack([np.full((1, a.shape[1]), np.nan), a[:-1]])
        r = a / prev - 1
        g = o / prev - 1                                  # 开盘跳空
        n = r / 1  # noqa
        # 上市前 20 个交易日剔除（新股涨跌失真）；单日涨跌超 ±21% 视为数据问题
        listed = np.cumsum(np.isfinite(a), axis=0)
        bad = (listed <= 20) | (np.abs(r) > 0.21)
        r[bad] = np.nan; g[bad] = np.nan
        self.r, self.g = r, g
        mvl = np.vstack([np.full((1, a.shape[1]), np.nan), mv.values[:-1]])   # 前一日流通市值
        self.bk = bucket_of(mvl)
        self.mvl = mvl
        # 各组每日等权平均（基准）
        T = len(self.dates)
        self.br = np.full((T, len(BUCKETS)), np.nan); self.bg = np.full((T, len(BUCKETS)), np.nan)
        for k in range(len(BUCKETS)):
            m = self.bk == k
            with np.errstate(invalid="ignore"):
                self.br[:, k] = np.nanmean(np.where(m, r, np.nan), axis=1)
                self.bg[:, k] = np.nanmean(np.where(m, g, np.nan), axis=1)
        self.ar = r - np.take_along_axis(self.br, np.clip(self.bk, 0, None).astype(int), axis=1)
        self.ag = g - np.take_along_axis(self.bg, np.clip(self.bk, 0, None).astype(int), axis=1)
        self.ar[self.bk < 0] = np.nan; self.ag[self.bk < 0] = np.nan
        # 上证 MA60 状态（前一日）
        self.adj = a

    def t0(self, d):
        """公告日 d 当天或之后第一个交易日的位置"""
        return int(np.searchsorted(self.dates.values, np.datetime64(pd.Timestamp(d)), side="left"))

    def path(self, col, t0):
        j = self.cols.get(col)
        if j is None: return None
        lo, hi = t0 + W[0], t0 + W[1]
        if lo < 1 or t0 >= len(self.dates): return None
        k = self.bk[t0, j]
        if k < 0 or not np.isfinite(self.r[t0, j]) and not np.isfinite(self.r[min(t0 + 1, len(self.dates) - 1), j]):
            return None
        idx = np.arange(lo, hi + 1)
        ok = idx < len(self.dates)
        ar = np.full(len(idx), np.nan); raw = np.full(len(idx), np.nan)
        ar[ok] = self.ar[idx[ok], j]; raw[ok] = self.r[idx[ok], j]
        return dict(bk=int(k), mv=float(self.mvl[t0, j]), ar=ar, raw=raw, ag0=float(self.ag[t0, j]), g0=float(self.g[t0, j]),
                    ag1=float(self.ag[t0 + 1, j]) if t0 + 1 < len(self.dates) else np.nan,
                    pre20=float(np.nansum(self.ar[t0 - 20:t0, j])))
