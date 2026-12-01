"""Build the Brokers Hub page from the sheet's Units and Projects tabs.
Usage: python3 build.py sheet_units.json sheet_projects.json "<Updated label>" out/index.html [state.json] [extras.json] [YYYY-MM-DD]
- sheet_*.json: the tab's values as rows (header row first), as returned by the Sheets API.
- state.json (optional, updated in place): availability history that drives the New / Back in stock /
  Price drop / Just sold badges. Keep it next to index.html in the website repository.
- extras.json: map coordinates, construction progress, floor-plan links, payment schedules, form ids.
- date: today's date in Dubai (defaults to the system date)."""
import datetime, json, os, sys

def num(v):
    if v in (None, "", "-"): return 0
    if isinstance(v, (int, float)): return float(v)
    return float(str(v).replace("AED", "").replace(",", "").strip() or 0)

def rows(path):
    r = json.load(open(path))
    h = [str(x).strip() for x in r[0]]
    return [dict(zip(h, [*row, *[""] * (len(h) - len(row))])) for row in r[1:] if any(str(c).strip() for c in row)]

args = sys.argv[1:]
units_f, proj_f, updated, out = args[:4]
state_f = args[4] if len(args) > 4 else None
extras_f = args[5] if len(args) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "extras.json")
today = args[6] if len(args) > 6 else datetime.date.today().isoformat()

P = rows(proj_f)
projects = [{
    "name": p["Project"], "location": p["Location"], "handover": str(p["Handover"]), "status": p["Status"],
    "commission": p["Commission"], "discount": p["Discount range"], "plans": p["Payment plans"],
    "ladder": p["Discount ladder"], "ladder_note": p["Ladder note"], "config": p["Configuration"],
    "total": p["Total units"], "mix": p["Unit mix"],
    "img": ("element2" if p["Project"] == "Element" else p["Project"].lower().replace(" ", "-")),
    "brochure": (p.get("Brochure link") or "") if str(p.get("Brochure link") or "").startswith("https://") else "",
    "show": str(p["Show on hub"]).strip().lower() != "no",
} for p in P]
shown = {p["name"] for p in projects if p["show"]}
units = []
for u in rows(units_f):
    if u["Project"] not in shown: continue
    units.append({
        "project": u["Project"], "unit": str(u["Unit"]), "floor": u["Floor"], "type": u["Type"], "view": u["View"],
        "internal": num(u["Internal (sqft)"]), "external": num(u["External (sqft)"]), "total": num(u["Total (sqft)"]),
        "price": num(u["Selling price (AED)"]), "discount": str(u["Discount"]), "after": num(u["Price after discount (AED)"]),
        "plan": u["Payment plan"], "status": u["Status"] or "Available",
        "pick": str(u.get("Unit of the day") or "").strip().lower() in ("yes", "y", "x", "1", "true"),
        "offer": str(u.get("Sales offer") or "").strip() if str(u.get("Sales offer") or "").strip().startswith(("https://", "img/", "offers/")) else "",
    })

# ---- availability history -> badges ----
live = [u for u in units if u["status"].lower().startswith(("avail", "on hold"))]
state = json.load(open(state_f)) if state_f and os.path.exists(state_f) else {"baseline": today, "units": {}, "sold": [], "returned": {}, "drops": {}}
S = state["units"]
live_keys = {u["project"] + "|" + u["unit"] for u in live}
for k in [k for k in S if k not in live_keys]:            # dropped out of availability -> sold
    t = next((u["type"] for u in units if u["project"] + "|" + u["unit"] == k), "")
    state["sold"].append({"key": k, "type": t, "date": today}); del S[k]
sold_keys = {s["key"] for s in state["sold"]}
for u in live:
    k = u["project"] + "|" + u["unit"]
    if k not in S:
        if k in sold_keys:                                   # came back -> cancellation
            state["returned"][k] = today
            state["sold"] = [s for s in state["sold"] if s["key"] != k]
        S[k] = {"first_seen": today, "after": u["after"]}
    elif u["after"] < S[k]["after"] - 1:                     # cheaper than before
        state["drops"][k] = {"date": today, "from": S[k]["after"]}
        S[k]["after"] = u["after"]
    elif u["after"] > S[k]["after"] + 1:
        S[k]["after"] = u["after"]; state["drops"].pop(k, None)

d0 = datetime.date.fromisoformat(today)
recent = lambda d, n: (d0 - datetime.date.fromisoformat(d)).days <= n
for u in live:
    k = u["project"] + "|" + u["unit"]; b = []
    if k in state["returned"] and recent(state["returned"][k], 7): b.append("back")
    elif S[k]["first_seen"] != state["baseline"] and recent(S[k]["first_seen"], 7): b.append("new")
    if k in state["drops"] and recent(state["drops"][k]["date"], 14): b.append("drop"); u["was_after"] = state["drops"][k]["from"]
    u["badges"] = b
sold_recent = [dict(s, project=s["key"].split("|")[0], unit=s["key"].split("|")[1]) for s in state["sold"] if recent(s["date"], 7)]
if state_f: json.dump(state, open(state_f, "w"), indent=1)

# ---- unit of the day: Khaled's pick only (the row marked "Yes" in the sheet's "Unit of the day" column).
# No automatic rotation: with no new pick, yesterday's unit stays; if it is no longer available the band is hidden.
live_keys = {u["project"] + "|" + u["unit"]: u for u in live}
prev = state.get("uod", "")
picked = [u for u in live if u.get("pick")]
fresh = [u for u in picked if u["project"] + "|" + u["unit"] != prev]
uod = (fresh or picked or [live_keys.get(prev)])[0]
state["uod"] = (uod["project"] + "|" + uod["unit"]) if uod else ""
if uod and (not state.setdefault("uod_history", []) or state["uod_history"][-1]["key"] != state["uod"]):
    state["uod_history"].append({"key": state["uod"], "date": today})
if state_f: json.dump(state, open(state_f, "w"), indent=1)

extras = json.load(open(extras_f))
data = {"updated": updated, "today": today, "projects": projects, "units": live, "sold": sold_recent, "uod": (uod["project"] + "|" + uod["unit"]) if uod else "", "extras": extras}
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")).read()
html = html.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
open(out, "w").write(html)
print(f"{len(live)} available units, {len(sold_recent)} sold this week, {len(projects)} projects -> {out} ({len(html)//1024} KB)")
