"""把原始公告整理成事件表 cache/events.pkl
type: 增持计划 / 回购预案 / 减持计划 / 增持结果 / 减持结果
"""
import pandas as pd, numpy as np, os, re
from evlib import CACHE, HERE, to_col

RAW = os.path.join(HERE, "raw")
START = "2023-01-01"


def clean(t):
    return re.sub(r"<.*?>", "", str(t))


def who(t):
    if re.search(r"控股股东|实际控制人|实控人|控股公司|间接控股", t): return "大股东"
    if re.search(r"董事|监事|高级管理|高管|董监高|管理人员|管理层|核心|总经理|董事长|财务总监|副总", t): return "董监高"
    return "其他股东"


def cninfo(kw, inc, exc):
    d = pd.read_pickle(os.path.join(RAW, "cninfo_%s.pkl" % kw))
    d["title"] = d.title.map(clean)
    d = d[d.title.str.contains(kw) & d.title.str.contains(inc) & ~d.title.str.contains(exc)].copy()
    d["date"] = (pd.to_datetime(d.ts, unit="ms") + pd.Timedelta(hours=8)).dt.normalize()
    d["col"] = d.code.map(to_col)
    d["who"] = d.title.map(who)
    return d[d.col.notna() & (d.date >= START)][["col", "name", "date", "title", "who"]]


EX_COMMON = "结果|进展|完成|届满|实施完毕|实施情况|终止|延期|变更|调整|核查|法律意见|律师|期限|激励|质押|补充|更正|取消|时间过半|数量过半|提前"
zc = cninfo("增持", "计划|拟", EX_COMMON + "|不减持|减持|回购|员工持股|提示性")
zc["type"] = "增持计划"
jc = cninfo("减持", "计划|预披露|拟", EX_COMMON + "|不减持|未减持|增持|回购|权益变动|承诺|询价|转让|大宗")
jc["type"] = "减持计划"

# 回购：巨潮「回购…方案/预案」与「提议回购」公告，取首次披露；回购比例、金额从东方财富回购数据按股票+日期就近匹配
def cn_files(prefix):
    return pd.concat([pd.read_pickle(os.path.join(RAW, f)) for f in os.listdir(RAW) if f.startswith("cninfo_" + prefix)])


def cn_clean(d, inc, exc):
    d = d.drop_duplicates("aid").copy(); d["title"] = d.title.map(clean)
    d = d[d.title.str.contains("回购") & d.title.str.contains(inc) & ~d.title.str.contains(exc)]
    d["date"] = (pd.to_datetime(d.ts, unit="ms") + pd.Timedelta(hours=8)).dt.normalize()
    d["col"] = d.code.map(to_col)
    return d[d.col.notna() & (d.date >= START)][["col", "name", "date", "title"]]


EXH = "进展|实施结果|完成|届满|终止|调整|变更|注销|用途|法律意见|律师|期限|补充|更正|取消|报告书|股东大会|延期|激励|员工持股|增持|首次回购|比例达到|暨回购|回购结果|实施公告|权益分派|上限|价格|H股|B股"
hg = pd.concat([cn_clean(cn_files("回购方案"), "方案|预案", EXH), cn_clean(cn_files("提议回购"), "提议", EXH + "|未")])
hg["who"] = "公司"; hg["type"] = "回购预案"
rp = pd.read_pickle(os.path.join(RAW, "rep.pkl"))
rp["d"] = pd.to_datetime(rp["回购起始时间"]).dt.normalize().astype("datetime64[ns]")
rp["col"] = rp["股票代码"].map(to_col)
rp["pct"] = rp[["占公告前一日总股本比例-下限", "占公告前一日总股本比例-上限"]].mean(axis=1)
rp["amt"] = rp[["计划回购金额区间-下限", "计划回购金额区间-上限"]].mean(axis=1) / 1e8
rp = rp.dropna(subset=["col", "d"]).sort_values("d")
hg["date"] = hg.date.astype("datetime64[ns]"); hg = hg.sort_values("date")
hg = pd.merge_asof(hg, rp[["col", "d", "pct", "amt"]], left_on="date", right_on="d", by="col", direction="nearest",
                   tolerance=pd.Timedelta(days=45)).drop(columns="d")

# 事后结果：东方财富股东增减持明细（实际买卖完成后披露）
g = pd.read_pickle(os.path.join(RAW, "ggcg.pkl"))
g["date"] = pd.to_datetime(g["公告日"]).dt.normalize()
g = g[g.date >= START]
g = g.groupby(["代码", "名称", "date", "持股变动信息-增减"], as_index=False)["持股变动信息-占总股本比例"].sum()
gg = pd.DataFrame(dict(col=g["代码"].map(to_col), name=g["名称"], date=g.date, title="", who="", type=g["持股变动信息-增减"] + "结果",
                       pct=g["持股变动信息-占总股本比例"]))
gg = gg[gg.col.notna()]

ev = pd.concat([zc, jc, hg, gg], ignore_index=True)
ev = ev.sort_values(["type", "col", "date"])
# 同一只股票同类公告 60 天内只保留第一次（避免重复披露、再次披露）
keep = []
for (t, c), x in ev.groupby(["type", "col"]):
    last = None
    for i, d in zip(x.index, x.date):
        if last is None or (d - last).days > 60:
            keep.append(i); last = d
ev = ev.loc[keep].reset_index(drop=True)
ev.to_pickle(os.path.join(CACHE, "events.pkl"))
print(ev.groupby(["type", ev.date.dt.year]).size().unstack())
print(ev.groupby(["type", "who"]).size())
