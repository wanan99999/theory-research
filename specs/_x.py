# specs 共用：读 Excel 成 list[dict]
import openpyxl, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from report_lib import pc, pp, table  # noqa


def rows(f, sheet, header=0):
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    ws = wb[sheet]
    data = [list(r) for r in ws.iter_rows(values_only=True)]
    h = [str(x) if x is not None else f"c{i}" for i, x in enumerate(data[header])]
    return [dict(zip(h, r)) for r in data[header + 1:] if any(v is not None for v in r)]


def r1(x, d=1):
    return None if x is None else round(float(x), d)
