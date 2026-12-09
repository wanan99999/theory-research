# 解析每日「公开市场业务交易公告」→ 每日逆回购投放量/到期量/净投放，以及发布时点
import json, re, os
import pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
TEN = {"隔夜": 1}


def tenor_days(t):
    return 1 if t == "隔夜" else int(t[:-1])


def parse(body):
    b = body.replace(" ", "")
    ops = []
    # 只取「逆回购」相关段落（正回购/央票/国库现金等不计）
    if "逆回购" not in b:
        return ops
    seg = b[b.find("逆回购操作情况"):] if "逆回购操作情况" in b else b
    seg = seg.split("中国人民银行公开市场业务操作室")[0]
    if "正回购" in seg:
        seg = seg.split("正回购")[0]
    for t, a in re.findall(r"(隔夜|\d{1,3}天)(?:[\d.]+%)?(\d+(?:\.\d+)?)亿元", seg):
        ops.append((tenor_days(t), float(a)))
    if not ops:
        # 表头在前的格式："期限 操作利率 投标量 中标量 7天 1.40% 1648亿元 1648亿元"
        for t, a in re.findall(r"(隔夜|\d{1,3}天)[\d.]+%\d+(?:\.\d+)?亿元(\d+(?:\.\d+)?)亿元", seg):
            ops.append((tenor_days(t), float(a)))
    return ops


def build():
    det = json.load(open(os.path.join(D, "notices.json"), encoding="utf-8"))
    px = pd.read_pickle(os.path.join(D, "idx_daily.pkl"))
    days = pd.DatetimeIndex(sorted(px[px.code == "sh000001"]["date"].unique()))
    recs = []
    for h, r in det.items():
        if not r["time"]:
            continue
        ts = pd.Timestamp(r["time"])
        ops = parse(r["body"])
        recs.append({"ts": ts, "date": pd.Timestamp(ts.date()), "ops": ops, "gross": sum(a for _, a in ops),
                     "temp": "临时" in r["body"], "n_ops": len(ops), "body": r["body"][:200]})
    df = pd.DataFrame(recs).sort_values("ts")
    # 到期：起息日+期限（自然日），遇非交易日顺延至下一交易日
    mat = {}
    for _, r in df.iterrows():
        for t, a in r.ops:
            m = r.date + pd.Timedelta(days=t)
            nx = days[days >= m]
            if len(nx):
                mat[nx[0]] = mat.get(nx[0], 0) + a
    day = df.groupby("date").agg(ts=("ts", "min"), gross=("gross", "sum"), n=("ts", "size"),
                                 has_ops=("n_ops", "sum"), temp=("temp", "max")).reset_index()
    day["maturing"] = day["date"].map(mat).fillna(0)
    day["net"] = day["gross"] - day["maturing"]
    day.to_pickle(os.path.join(D, "daily_ops.pkl"))
    return df, day


if __name__ == "__main__":
    df, day = build()
    pd.set_option("display.width", 200)
    print(len(df), "notices;", (df.n_ops == 0).sum(), "without reverse repo amounts")
    print(df[df.n_ops == 0].body.str[:120].head(8).to_string())
    print(day.tail(10))
    print(day.ts.dt.strftime("%H:%M").value_counts().head(10))
