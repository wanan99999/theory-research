# 抓取人民银行「公开市场业务交易公告」全部列表与正文（含发布时间），缓存到 cache/
import re, os, json, time, sys, urllib.request, ssl
BASE = "https://www.pbc.gov.cn"
COL = "/zhengcehuobisi/125207/125213/125431/125475/"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"}
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
ctx = ssl.create_default_context()
def get(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25, context=ctx) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception:
            time.sleep(2 + 3 * i)
    raise RuntimeError(url)
def strip(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t))
MIN_YEAR = int(sys.argv[1]) if len(sys.argv) > 1 else 2015
idx_path = os.path.join(D, "index.json")
idx = json.load(open(idx_path, encoding="utf-8")) if os.path.exists(idx_path) else {}
for p in (range(1, 400) if not os.environ.get("SKIP_LIST") else []):
    url = BASE + COL + ("index.html" if p == 1 else f"17081-{p}.html")
    items = []
    for k in range(3):
        t = get(url)
        items = re.findall(r'href="(' + re.escape(COL) + r'\d+/index.html)"[^>]*>[^<]*</a></font><span class="hui12">(\d{4}-\d{2}-\d{2})<', t)
        if items: break
        time.sleep(5)
    if not items: print("empty page", p); break
    for href, d in items: idx[href] = d.replace("-", "")
    print("page", p, len(items), "oldest", min(d for _, d in items), flush=True)
    if int(min(d for _, d in items)[:4]) < MIN_YEAR: break
    time.sleep(0.4)
json.dump(idx, open(idx_path, "w", encoding="utf-8"))
det_path = os.path.join(D, "notices.json")
det = json.load(open(det_path, encoding="utf-8")) if os.path.exists(det_path) else {}
todo = [h for h, d8 in idx.items() if h not in det and int(d8[:4]) >= MIN_YEAR]
print("todo", len(todo), flush=True)
from concurrent.futures import ThreadPoolExecutor
def one(h):
    try:
        s = strip(get(BASE + h))
    except Exception:
        return h, None
    m = re.search(r"文章来源：\s*(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})", s)
    k = s.find("打印本页")
    body = s[k + 4:s.find("打印本页", k + 4)] if k >= 0 else s[-1500:]
    return h, {"time": m.group(1) if m else None, "body": body.strip()[:1500]}
with ThreadPoolExecutor(int(os.environ.get("NT", "4"))) as ex:
    for i, (h, r) in enumerate(ex.map(one, sorted(todo))):
        if r: det[h] = r
        else: print("fail", h)
        if i % 100 == 0:
            print(i, h, r and r["time"], flush=True)
            json.dump(det, open(det_path, "w", encoding="utf-8"), ensure_ascii=False)
json.dump(det, open(det_path, "w", encoding="utf-8"), ensure_ascii=False)
print("done", len(det))
