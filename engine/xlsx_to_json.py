"""Convert Khaled's 'Iman Brokers Hub Availability.xlsx' (tabs Units, Projects) into the
sheet_units.json / sheet_projects.json row arrays that build.py reads.
Price after discount and AED/sqft are recalculated here (the file uses formulas).
Usage: python3 xlsx_to_json.py <file.xlsx> <out_units.json> <out_projects.json>"""
import json, sys, math
r0 = lambda x: int(math.floor(x + 0.5))  # Excel-style rounding
from openpyxl import load_workbook
src, ou, op = sys.argv[1:4]
wb = load_workbook(src, data_only=False)
def cell(v):
    return '' if v is None else v
def pct(v):
    if v in (None, '', '-'): return '-', 0.0
    if isinstance(v, (int, float)): f = float(v) if v <= 1 else float(v) / 100
    else:
        s = str(v).strip(); f = float(s.rstrip('%')) / 100 if s.endswith('%') else float(s)
        if f > 1: f /= 100
    return f"{round(f * 100, 2):g}%", f
def num(v):
    if v in (None, ''): return ''
    if isinstance(v, (int, float)): return v
    s = str(v).replace(',', '').replace('AED', '').strip()
    if s.startswith('='): return None
    return float(s) if s else ''
ws = wb['Units']; rows = list(ws.iter_rows(values_only=True))
hdr = [cell(h) for h in rows[0]]; out = [hdr]
for r in rows[1:]:
    r = list(r) + [None] * (len(hdr) - len(r))
    if not r[0] or not r[1]: continue
    price, total = num(r[8]), num(r[7])
    dstr, d = pct(r[9])
    after = num(r[10]); after = r0(price * (1 - d)) if after is None or after == '' else after
    psf = r0(after / total) if total else ''
    row = [cell(x) for x in r]
    row[5], row[6], row[7], row[8] = num(r[5]), num(r[6]), total, price
    row[9], row[10], row[11] = dstr, after, psf
    out.append([str(x) if isinstance(x, str) else x for x in row])
json.dump(out, open(ou, 'w'), ensure_ascii=False)
ws = wb['Projects']; rows = list(ws.iter_rows(values_only=True))
json.dump([[('' if x is None else (str(int(x)) if isinstance(x,float) and x.is_integer() else str(x))) for x in r] for r in rows if any(r)], open(op, 'w'), ensure_ascii=False)
print(f"{len(out)-1} units, {len(rows)-1} projects")
