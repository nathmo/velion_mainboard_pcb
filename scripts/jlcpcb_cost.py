#!/usr/bin/env python3
"""JLCPCB order cost for the VELION main board, with a per-part MOQ table.

    python scripts/jlcpcb_cost.py          # print the tables
    python scripts/jlcpcb_cost.py --readme # also rewrite the cost section of jlcpcb/README.md

Reads jlcpcb/BOM-JLCPCB.csv and CPL-JLCPCB.csv (run `jlcpcb.py export` first), takes live
part data (price breaks, stock, minimum order, attrition) from JLCPCB's parts API and the
SMD / THT joint counts from MainBoard.kicad_pcb (KiCad's python).

Buying rule (JLCPCB): order = max(boards x qty + attrition, minimum order quantity),
priced at the price break of that order quantity.
"""
import csv, datetime, json, os, re, subprocess, sys, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "jlcpcb")
URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
KIPY = os.environ.get("KICAD_PYTHON", r"C:/Program Files/KiCad/10.0/bin/python.exe")

# ---- fees (jlcpcb.com/help/article/pcb-assembly-price, updated 2026-10-22) -----------
ECO = dict(setup=8.18, stencil=1.53, smt=0.0016, manual=0.0164, hand_order=3.58, feeder_ext=3.07)
STD = dict(setup_ds=51.12, stencil_ds=16.42, smt=0.0016, manual=0.0164, hand_order=3.58, feeder_all=1.53,
           fixture=16.42, packing=0.51)
XRAY = [(10, 1.64), (50, 0.82), (200, 0.49)]
# ---- estimates (no live source) ---------------------------------------------------------
PCB = {5: 30.0, 10: 45.0, 100: 175.0}        # 4 layers, 150x150, 1.6 mm, ENIG, green
SHIP = {5: 30.0, 10: 45.0, 100: 160.0}       # DHL Express to CZ by weight
VAT = 0.21
SCEN = ((3, "eco"), (3, "std"), (10, "eco"), (10, "std"), (100, "std"))
TYPE = {"base": "Basic", "expand": "Extended"}


def part(code):
    body = json.dumps({"keyword": code, "currentPage": 1, "pageSize": 10}).encode()
    req = urllib.request.Request(URL, data=body, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    for i in range(4):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=40))
            break
        except Exception:
            time.sleep(2 + 3 * i)
    else:
        raise SystemExit("JLCPCB API not reachable for " + code)
    c = next((x for x in d["data"]["componentPageInfo"]["list"] or [] if x["componentCode"] == code), None)
    if c is None:
        raise SystemExit("not in the JLCPCB catalogue: " + code)
    kind = "Preferred" if c["preferredComponentFlag"] and c["componentLibraryType"] != "base" else TYPE.get(c["componentLibraryType"], c["componentLibraryType"])
    return dict(model=c["componentModelEn"], kind=kind, stock=c["stockCount"], moq=c.get("leastPatchNumber") or 0,
                loss=c.get("lossNumber") or 0, prices=sorted(c["componentPrices"], key=lambda p: p["startNumber"]))


def unit(prices, q):
    return [p["productPrice"] for p in prices if p["startNumber"] <= max(q, 1)][-1]


def joints(refs):
    """SMD and THT joints per board of the fitted refs, from the layout."""
    code = r'''
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1]); refs = set(json.load(open(sys.argv[2])))
smd = tht = 0
for f in b.GetFootprints():
    if f.GetReference() not in refs: continue
    for p in f.Pads():
        a = p.GetAttribute()
        if a == pcbnew.PAD_ATTRIB_PTH: tht += 1
        elif a == pcbnew.PAD_ATTRIB_SMD: smd += 1
print(json.dumps([smd, tht]))
'''
    tmp = os.path.join(OUT, ".refs.json")
    json.dump(sorted(refs), open(tmp, "w"))
    try:
        r = subprocess.run([KIPY, "-c", code, os.path.join(ROOT, "MainBoard.kicad_pcb"), tmp], capture_output=True, text=True)
    finally:
        os.remove(tmp)
    return json.loads(r.stdout.strip().splitlines()[-1])


def money(v):
    return f"{v:,.2f}".replace(",", " ")


def main():
    bom = list(csv.DictReader(open(os.path.join(OUT, "BOM-JLCPCB.csv"), encoding="utf-8")))
    cpl = {r["Designator"]: r["Layer"] for r in csv.DictReader(open(os.path.join(OUT, "CPL-JLCPCB.csv"), encoding="utf-8"))}
    lines = []
    for r in bom:
        refs = r["Designator"].split(",")
        c = part(r["LCSC Part #"])
        c.update(code=r["LCSC Part #"], value=r["Comment"], refs=refs, n=len(refs), bottom=all(cpl.get(x) == "Bottom" for x in refs))
        lines.append(c)
    allrefs = [x for c in lines for x in c["refs"]]
    smd, tht = joints(allrefs)
    bot_smd, bot_tht = joints([x for c in lines if c["bottom"] for x in c["refs"]])

    def buy(c, boards):
        need = c["n"] * boards
        order = max(need + c["loss"], c["moq"])
        return need, order, unit(c["prices"], order) * order

    def scenario(boards, kind):
        pcbs = max(boards, 5)
        o = {}
        fitted = [c for c in lines if not (kind == "eco" and c["bottom"])]
        cost = [buy(c, boards) for c in fitted]
        o["parts"] = sum(x[2] for x in cost)
        o["surplus"] = sum(unit(c["prices"], x[1]) * (x[1] - x[0]) for c, x in zip(fitted, cost))
        if kind == "eco":
            o["loose"] = sum(buy(c, boards)[2] for c in lines if c["bottom"])
            ext = sum(c["kind"] == "Extended" for c in fitted)
            o["feeder"] = ext * ECO["feeder_ext"]; o["feeder_txt"] = f"{money(o['feeder'])} ({ext} Extended × {ECO['feeder_ext']})"
            o["setup"] = ECO["setup"] + ECO["stencil"]
            o["smt"] = (smd - bot_smd) * boards * ECO["smt"]
            o["tht"] = (tht - bot_tht) * boards * ECO["manual"] + ECO["hand_order"]
            o["packing"] = 0.0
        else:
            o["loose"] = 0.0
            o["feeder"] = len(fitted) * STD["feeder_all"]; o["feeder_txt"] = f"{money(o['feeder'])} ({len(fitted)} lines × {STD['feeder_all']})"
            o["setup"] = STD["setup_ds"] + STD["stencil_ds"]
            o["smt"] = smd * boards * STD["smt"]
            o["tht"] = tht * boards * STD["manual"] + STD["hand_order"] + STD["fixture"]
            o["packing"] = STD["packing"]
        o["xray"] = next(p for lim, p in XRAY if boards <= lim) * boards
        o["pcb"], o["ship"] = PCB[pcbs], SHIP[pcbs]
        o["sub"] = sum(o[k] for k in ("parts", "loose", "feeder", "setup", "smt", "tht", "packing", "xray", "pcb", "ship"))
        o["vat"] = o["sub"] * VAT
        o["customs"] = max(17.5, 0.02 * o["vat"])
        o["total"] = o["sub"] + o["vat"] + o["customs"]
        return o

    S = [(b, k, scenario(b, k)) for b, k in SCEN]
    today = datetime.date.today().isoformat()
    md = []
    md.append(f"## Cost (LCSC/JLCPCB prices, minimum orders and stock checked {today})\n")
    md.append("Generated by `python scripts/jlcpcb_cost.py --readme` from the BOM/CPL in this folder.\n")
    md.append("The **parts** and **fee** figures are live prices from JLCPCB's parts API and its [assembly price page](https://jlcpcb.com/help/article/pcb-assembly-price) (updated 2026-10-22).\n")
    md.append("PCB fab, shipping and customs are **estimates**, so check them in the JLCPCB cart:")
    md.append("- **PCB fab:** JLCPCB's last published 4-layer rate is $70.6/m² ([2024](https://jlcpcb.com/blog/special-discount-on-quality-4-layers-pcbs)). The [Aug 2026 adjustment](https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026) gives no figures.")
    md.append("- **Shipping:** DHL to CZ, by weight.")
    md.append("- **Customs clearance:** DHL charges about 2 % of the taxes, minimum about €15 ([EU customs FAQ](https://jlcpcb.com/help/article/eu-customs-reform-faq)).")
    md.append("- **Import duty** on assembled boards (0–3 %) is not included.\n")
    md.append("3 boards means 5 PCBs made (JLCPCB minimum) with 3 assembled. Each part is bought at max(boards × qty + attrition, minimum order); the MOQ table below shows where that lands.\n")
    hdr = ["3 Economic + U101 by us", "3 Standard", "10 Economic + U101 by us", "10 Standard", "100 Standard"]
    md.append("| USD | " + " | ".join(hdr) + " |")
    md.append("|---|" + "---:|" * len(hdr))
    def row(label, key, fmt=money, bold=False):
        cells = []
        for b, k, o in S:
            v = o[key]
            t = o[key + "_txt"] if key + "_txt" in o and o[key] else ("—" if v == 0 else fmt(v))
            cells.append(f"**{t}**" if bold else t)
        lab = f"**{label}**" if bold else label
        md.append(f"| {lab} | " + " | ".join(cells) + " |")
    row("Parts fitted by JLCPCB (incl. attrition/min. orders)", "parts")
    row("— of which attrition/min. order surplus", "surplus")
    row("U101 brick bought loose", "loose")
    row("Part feeder fees", "feeder")
    row("Setup + stencil", "setup")
    row(f"SMT joints ({smd} per board, {smd - bot_smd} on Economic)", "smt")
    row(f"THT joints ({tht} per board), hand-solder fee, fixtures", "tht")
    row("Packing", "packing")
    row("X-ray (optional)", "xray")
    row("PCB fab *(estimate)*", "pcb", lambda v: f"{v:.0f}")
    row("Shipping to CZ *(estimate)*", "ship", lambda v: f"{v:.0f}")
    row("Subtotal", "sub", bold=True)
    row("Import VAT 21 % (reclaimable for a VAT payer)", "vat")
    row("DHL customs clearance *(estimate)*", "customs")
    row("Total", "total", bold=True)
    md.append("| **Per board, excl. VAT** | " + " | ".join(f"**{money(o['sub'] / b)}**" for b, k, o in S) + " |")
    md.append("| Per board, incl. VAT | " + " | ".join(money(o["total"] / b) for b, k, o in S) + " |")
    md.append("")
    md.append("### Parts, minimum orders and attrition\n")
    md.append("One line per LCSC part, most expensive first (at 10 boards). Columns:")
    md.append("- **Type:** Basic and Preferred carry no feeder fee on Economic. Each Extended line costs $3.07 per order on Economic; on Standard every line costs $1.53.")
    md.append("- **MOQ:** JLCPCB's minimum order for the part. **Attr.:** extra parts JLCPCB adds for machine loss.")
    md.append("- **Buy / USD** for 3, 10 and 100 boards: parts bought and their cost. Bold = the minimum order sets the quantity, not boards × qty + attrition.")
    md.append("- U101 (bottom) is bought loose on Economic and fitted by JLCPCB on Standard; its row is the same either way. The table total is the Standard parts figure; for Economic, subtract the U101 row.\n")
    md.append("| LCSC | Part | Value | Type | Qty/board | MOQ | Attr. | Unit USD (10 boards) | 3 boards: buy / USD | 10 boards: buy / USD | 100 boards: buy / USD | Stock |")
    md.append("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    order = sorted(lines, key=lambda c: -buy(c, 10)[2])
    tot = {3: 0.0, 10: 0.0, 100: 0.0}
    for c in order:
        cells = []
        for b in (3, 10, 100):
            need, q, v = buy(c, b); tot[b] += v
            qs = f"**{q}**" if q > need + c["loss"] else str(q)
            cells.append(f"{qs} / {money(v)}")
        u10 = unit(c["prices"], buy(c, 10)[1])
        val = c["value"].replace("|", "/")
        md.append(f"| [{c['code']}](https://www.lcsc.com/product-detail/{c['code']}.html) | {c['model']} | {val} | {c['kind']} | {c['n']} | {c['moq']} | {c['loss']} | {u10:.4f} | " + " | ".join(cells) + f" | {c['stock']:,}".replace(",", " ") + " |")
    md.append(f"| | **Total ({len(lines)} lines, {sum(c['n'] for c in lines)} parts/board)** | | | | | | | **{money(tot[3])}** | **{money(tot[10])}** | **{money(tot[100])}** | |")
    md.append("")
    text = "\n".join(md)
    print(text)
    short = [f"{c['code']} {c['model']}: need {buy(c, b)[1]} for {b} boards, stock {c['stock']}" for c in lines for b in (10, 100) if c["stock"] < buy(c, b)[1]]
    if short:
        print("\nSTOCK SHORT:\n" + "\n".join(short))
    if "--readme" in sys.argv:
        p = os.path.join(OUT, "README.md")
        t = open(p, encoding="utf-8", newline="").read()
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.replace("\r\n", "\n")
        m = re.search(r"^## Cost \(.*?(?=^### Stock)", t, re.S | re.M)
        if not m:
            raise SystemExit("README: cost section not found")
        t = t[:m.start()] + text + "\n" + t[m.end():]
        open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))
        print("\nREADME cost section rewritten")


if __name__ == "__main__":
    main()
