# 美联储议息研究 · 数据准备
# raw/：美联储官网议息日历（fomccalendars.htm、fomchistorical<年>.htm）、FRED 联邦基金利率目标上限 DFEDTARU、标普500 SP500
# 输出 cache/events.pkl（每次议息：美国公布日、A股次日、加/降/不变、是否有点阵图、标普当天涨跌）、idx.pkl、breadth.pkl
import os, re, json, pickle, urllib.request
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)); RAW = os.path.join(HERE, "raw")
C = os.path.join(HERE, "cache"); os.makedirs(C, exist_ok=True)
SM = r"D:\signal-monitor\cache"
MON = {m: i + 1 for i, m in enumerate("January February March April May June July August September October November December".split())}

# 1) 议息日（会议第二天 = 美东 14:00 公布，北京时间次日凌晨 2~3 点）
ev = []
s = open(os.path.join(RAW, "cal.html"), encoding="utf-8").read()
for blk in re.split(r'<h4[^>]*>', s)[1:]:
    y = re.search(r'(\d{4}) FOMC Meetings', blk[:300])
    if not y or int(y.group(1)) > 2026:
        continue
    for m, d in re.findall(r'fomc-meeting__month[^>]*>\s*<strong>([^<]+)</strong>.*?fomc-meeting__date[^>]*>([^<]+)<', blk, re.S):
        if "notation" in d or "unscheduled" in d or "cancel" in d.lower():
            continue
        mm = m.split("/")[-1]; dd = re.findall(r'\d+', d)[-1]
        ev.append(dict(us=pd.Timestamp(int(y.group(1)), MON[mm] if mm in MON else MON[[k for k in MON if k.startswith(mm)][0]], int(dd)), sep="*" in d, kind="例会"))
for y in range(2015, 2021):
    h = open(os.path.join(RAW, f"h{y}.html"), encoding="utf-8").read()
    for t in re.findall(r'<h5[^>]*>([^<]+) Meeting - \d{4}</h5>', h):
        if "(" in t:
            continue
        mm, dd = t.rsplit(" ", 1); mm = mm.split("/")[-1]; dd = re.findall(r'\d+', dd)[-1]
        mo = MON.get(mm) or [v for k, v in MON.items() if k.startswith(mm)][0]
        ev.append(dict(us=pd.Timestamp(y, mo, int(dd)), sep=mo in (3, 6, 9, 12), kind="例会"))
ev += [dict(us=pd.Timestamp("2020-03-03"), sep=False, kind="紧急"), dict(us=pd.Timestamp("2020-03-15"), sep=False, kind="紧急")]
E = pd.DataFrame(ev).drop_duplicates("us").sort_values("us").reset_index(drop=True)

# 2) 利率决定：公布日前后目标上限的变化
tar = pd.read_csv(os.path.join(RAW, "tar.csv"), parse_dates=[0], index_col=0).iloc[:, 0].dropna()
def chg(d):
    a = tar[tar.index < d].iloc[-1]; b = tar[tar.index <= d + pd.Timedelta(days=4)].iloc[-1]
    return round((b - a) * 100)
E["bp"] = E.us.map(chg)
E["act"] = E.bp.map(lambda x: "加息" if x > 0 else ("降息" if x < 0 else "不变"))
sp = pd.read_csv(os.path.join(RAW, "sp.csv"), parse_dates=[0], index_col=0).iloc[:, 0].astype(str).replace(".", None).astype(float).dropna()
spr = sp.pct_change() * 100
E["spx"] = E.us.map(lambda d: round(spr.get(d, float("nan")), 2))

# 3) 指数日线（腾讯，科创综指用新浪回溯）
IDX = {"sh000001": "上证指数", "sz399006": "创业板指", "sh000680": "科创综指"}
def kline(code):
    if code == "sh000680":
        import akshare as ak
        df = ak.stock_zh_index_daily(symbol=code)[["date", "open", "close"]]
        df["date"] = pd.to_datetime(df["date"]); return df.set_index("date").astype(float)
    out = []
    for a, b in [("2014-01-01", "2019-12-31"), ("2020-01-01", "2026-12-31")]:
        u = "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=%s,day,%s,%s,2000,qfq" % (code, a, b)
        d = json.loads(urllib.request.urlopen(u, timeout=30).read())["data"][code]
        out += d.get("day") or d.get("qfqday")
    df = pd.DataFrame([r[:3] for r in out], columns=["date", "open", "close"])
    df["date"] = pd.to_datetime(df["date"]); return df.drop_duplicates("date").set_index("date").astype(float)
idx = {c: kline(c) for c in IDX}
pickle.dump(idx, open(os.path.join(C, "idx.pkl"), "wb"))
days = idx["sh000001"].index
E["cn"] = E.us.map(lambda d: days[days > d][0] if (days > d).any() else pd.NaT)
E["cn_prev"] = E.us.map(lambda d: days[days <= d][-1])        # 公布前最后一个 A 股交易日（会议当天北京时间白天）
E = E[E.cn.notna()].reset_index(drop=True)
pickle.dump(E, open(os.path.join(C, "events.pkl"), "wb"))

# 4) 全 A 上涨/下跌家数（信号引擎缓存，前复权）
def rets(p):
    H = pickle.load(open(p, "rb")); adj = H["close"] / H["fac"]; return adj.pct_change(fill_method=None)
a = rets(os.path.join(SM, "bt", "hist.pkl")); b = rets(os.path.join(SM, "hist.pkl"))
r = pd.concat([a.iloc[1:], b[b.index > a.index[-1]]])
br = pd.DataFrame({"up": (r > 0.0001).sum(1), "down": (r < -0.0001).sum(1)})
pickle.dump(br, open(os.path.join(C, "breadth.pkl"), "wb"))
print({c: (d.index[-1].date(), len(d)) for c, d in idx.items()}, "breadth", br.index[-1].date())
print(len(E), E.groupby([E.us.dt.year, "act"]).size().unstack(fill_value=0))
print(E.tail(12).to_string())
