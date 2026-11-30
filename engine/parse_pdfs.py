"""Read Iman availability PDFs from the Broker Hub Inventory folder and print the units found.
Usage: python3 parse_pdfs.py <folder>  ->  writes pdf_units.json: [[project, unit, plan_hint, list_price], ...]
Rows are matched by unit number; areas/types come from the PDF text."""
import json, os, re, subprocess, sys

folder = sys.argv[1]
out = []
for f in sorted(os.listdir(folder)):
    if not f.lower().endswith(".pdf"): continue
    txt = subprocess.run(["pdftotext", "-layout", os.path.join(folder, f), "-"], capture_output=True, text=True).stdout
    name = f.lower()
    plan = "100% Full" if "full cash" in name else "60% DP" if "60" in name and "dp" in name else "40-60 PP"
    for line in txt.splitlines():
        if not re.search(r"\bAvailable\b", line): continue
        price = re.findall(r"\d{1,3}(?:,\d{3})+\.\d{2}", line)
        if not price: continue
        if "113 RESIDENCES" in line.upper(): proj, unit = "113 Residences", line.split()[2]
        elif "One Sky Park" in line: proj, unit = "One Sky Park", re.search(r"\b[A-Z]\d{3}\b", line).group()
        elif "15 Cascade" in line: proj, unit = "15 Cascade", re.findall(r"\s(\d{3})\s", line)[0]
        elif "RETAIL-" in line: proj, unit = "Sierra", re.search(r"RETAIL-\d+", line).group()
        else: continue
        out.append([proj, unit, plan, float(price[-1].replace(",", "")), f])
json.dump(out, open("pdf_units.json", "w"), indent=0)
for r in out: print(r[:4])
print(len(out), "units")
