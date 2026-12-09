# 财联社电报 → 央行逆回购公告事件表（按财联社发布时间区分盘前/盘中/盘后，对应反应交易日）
import json, os, re
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "cache")
px = pd.read_pickle(os.path.join(D, "idx_daily.pkl")).sort_values(["code", "date"])
px["ret"] = px.groupby("code")["close"].pct_change() * 100
px["gap"] = (px["open"] / px.groupby("code")["close"].shift() - 1) * 100
px["oc"] = (px["close"] / px["open"] - 1) * 100
days = pd.DatetimeIndex(sorted(px[px.code == "sh000001"].date.unique()))
m60 = pd.read_pickle(os.path.join(D, "idx_60m.pkl"))


def head(x):
    t = x["text"].replace("\n", " ")
    m = re.match(r"【(.*?)】", t)
    if m:
        return m.group(1), t
    t2 = re.sub(r"^财联社\d+月\d+日电[，,]\s*", "", t)
    return re.split(r"[。；]", t2)[0][:90], t


EXCL = r"下周|本周|全周|专家|人士|基金|研报|指出|认为|沙特|韩国|日本|印尼|印度|美联储|RRP|欧洲|早间|精选|日历|晚间|前瞻|解读|分析|点评|收评|周报|观点|现阶段|研究逐步|发布会|债市|有望|或将|料将|预计"


def kind(h, t, ts):
    first = t[:160]
    if re.search(EXCL, h):
        return None
    if not re.search(r"央行|人民银行", h) or "逆回购" not in h:
        return None
    if re.search(r"利率.{0,12}(下调|调整为|调整至|降低)|下调.{0,10}逆回购.{0,6}利率|降低中央银行政策利率", h):
        return "逆回购利率调整"
    if re.search(r"今日(进行|开展)", h) and "买断式" not in h:
        return "日常操作"
    if "买断式" in h and re.search(r"\d+月(中国)?(人民银行|开展了)|月开展了|月开展\d|月以固定数量", h) and not re.search(r"\d+月\d+日", h):
        return "买断式·月度结果"
    if re.search(r"每个工作日|启用|即日起", h):
        return "逆回购机制公告"
    m = re.search(r"(\d+)月(\d+)日", h)
    if not m and "买断式" in h and "开展" in h and "今日" not in h and not re.search(r"续做|续作", h) and ts.hour >= 15:
        return "逆回购·预告（买断式/7天）"
    if m and re.search(r"开展", h):
        mo, dd = int(m.group(1)), int(m.group(2))
        tgt = pd.Timestamp(ts.year + (1 if mo < ts.month - 6 else 0), mo, dd)
        if tgt.normalize() > ts.normalize():
            if "隔夜" in h and re.search(r"至|、", h):
                return "隔夜逆回购·期间预告"
            return "逆回购·预告（买断式/7天）"
    if re.search(r"每个工作日|启用|即日起|将在.*隔夜|增加隔夜", h):
        return "逆回购机制公告"
    if "买断式" in h and "今日" in h:
        return "买断式·当日操作"
    return None


def react(ts):
    d = pd.Timestamp(ts.date()); hm = ts.hour * 60 + ts.minute
    if d in days and hm < 570:
        return d, "盘前"
    if d in days and hm < 900:
        return d, "盘中"
    n = days[days > d]
    return (n[0] if len(n) else None), "盘后"


def build():
    raw = json.load(open(os.path.join(D, "cls.json"), encoding="utf-8"))
    ev = []
    for x in raw:
        h, t = head(x); ts0 = pd.Timestamp(x["ts"]); k = kind(h, t, ts0)
        if not k:
            continue
        ts = pd.Timestamp(x["ts"]); d, seg = react(ts)
        ev.append({"ts": ts, "head": h, "kind": k, "day": d, "seg": seg,
                   "amt": (lambda m: float(m.group(1)) * (10000 if m.group(2) == "万亿" else 1) if m else None)(re.search(r"(\d+(?:\.\d+)?)(万亿|亿)", h))})
    ev = pd.DataFrame(ev).sort_values("ts")
    # 同一公告财联社可能发多条（快讯+正文）：同类型同反应日只留最早一条
    ev = ev.drop_duplicates(["kind", "day"], keep="first").reset_index(drop=True)
    w = px.pivot(index="date", columns="code", values="ret")
    for c in ["sh000016", "sh000300", "sh000001", "sz399006", "sh000688"]:
        ev[c] = ev.day.map(w[c])
    return ev


if __name__ == "__main__":
    ev = build()
    ev.to_pickle(os.path.join(D, "cls_events.pkl"))
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); pd.set_option("display.max_colwidth", 40)
    print(ev.kind.value_counts())
    print(ev[ev.kind != "日常操作"][["ts", "seg", "day", "kind", "amt", "sh000016", "sh000001", "sz399006", "sh000688", "head"]].round(2).to_string())
