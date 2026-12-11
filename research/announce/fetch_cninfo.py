"""巨潮全文搜索：按月抓标题含「增持/减持」的公告（沪深），存 raw/cninfo_<kw>.pkl"""
import requests, time, pandas as pd, sys, os
U = 'http://www.cninfo.com.cn/new/hisAnnouncement/query'
H = {'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
     'X-Requested-With': 'XMLHttpRequest'}
OUT = os.path.join(os.path.dirname(__file__), 'raw')

def q(kw, d0, d1, p):
    d = dict(pageNum=p, pageSize=30, column='szse', tabName='fulltext', plate='', stock='', searchkey=kw, secid='',
             category='', trade='', seDate='%s~%s' % (d0, d1), sortName='', sortType='', isHLtitle='false')
    for i in range(5):
        try:
            return requests.post(U, data=d, headers=H, timeout=30).json()
        except Exception:
            time.sleep(3 + 3 * i)
    raise RuntimeError('fail %s %s %s' % (kw, d0, p))

def run(kw, s="2023-01-01", e="2026-12-31", tag=""):
    rows = []
    days = pd.date_range(s, e, freq="D")
    # 按半月切片，避免单次结果超过翻页上限
    cuts = [d for d in days if d.day in (1, 16)] + [pd.Timestamp(e) + pd.Timedelta(days=1)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        b = b - pd.Timedelta(days=1)
        j = q(kw, a.date(), b.date(), 1); tp = j.get('totalpages') or 0
        for p in range(1, tp + 2):
            if p > 1:
                j = q(kw, a.date(), b.date(), p)
            for x in j.get('announcements') or []:
                rows.append((x['secCode'], x['secName'], x['announcementTitle'], x['announcementTime'], x.get('announcementId')))
            time.sleep(0.15)
        print(kw, a.date(), j.get('totalAnnouncement'), tp, len(rows), flush=True)
    df = pd.DataFrame(rows, columns=['code', 'name', 'title', 'ts', 'aid']).drop_duplicates('aid')
    df.to_pickle(os.path.join(OUT, 'cninfo_%s%s.pkl' % (kw, tag)))

def part():
    kw, s, e = sys.argv[2:5]
    run(kw, s, e, "_" + s[:4])


if __name__ == '__main__':
    if sys.argv[1] == "part":
        part(); sys.exit()
    for kw in sys.argv[1:]:
        run(kw)
