#!/usr/bin/env python3
"""Cost per order of the VELION main board, for 5 to 1000 boards, in two builds.

    python scripts/cost.py            # print the tables
    python scripts/cost.py --readme   # also rewrite the cost section of README.md

Hand-assembled build (this branch, dev02):
    The parts are bought loose, by line, from the cheapest source whose stock covers the order:
    - LCSC: live price ladder, minimum order, order multiple and stock from LCSC's product API.
    - Mouser, for the few dev02 parts LCSC lacks or sells dear: the fixed ladders in MOUSER.
    PCB and stencil are priced like JLCPCB (the fab is not chosen). Labour is not costed; the
    assembly hours (stencil, hand placement, reflow oven, THT by iron) are estimated by HOURS.

JLCPCB build (branch `jlcpcb`, files from `git show jlcpcb:...`):
    - Standard PCBA, both sides, so JLCPCB fits every part, U101 included.
    - Prices and fees use the model of scripts/jlcpcb_cost.py on that branch.
    - Live part data (price ladder, minimum order, attrition, stock) comes from JLCPCB's parts API.
    - The mating plugs are not fitted by JLCPCB and are bought loose at LCSC.
"""
import csv, datetime, io, json, os, re, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CLI = os.environ.get("KICAD_CLI", r"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe")
KIPY = os.environ.get("KICAD_PYTHON", r"C:/Program Files/KiCad/10.0/bin/python.exe")
JLC_URL = "https://jlcpcb.com/api/overseas-pcb-order/v1/shoppingCart/smtGood/selectSmtComponentList"
LCSC_URL = "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode={}"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
QTY = (5, 10, 20, 50, 100, 1000)

# ---- dev02 parts that differ from the jlcpcb variant (ref -> manufacturer part number) ----------
# Every other ref uses the LCSC part the jlcpcb BOM gives for the same ref (same part, or the
# same value/package from a Basic-library maker).
HAND_PARTS = {
    "U101": "PRC60-48-S12",
    "IC111": "RT8293BHZSP", "IC131": "RT8293BHZSP",
    "L101": "PA4341.682ANLT", "L121": "PA4341.682ANLT",
    "L111": "BMRA000505151R0MA1", "L131": "BMRA000505151R0MA1",
    "L141": "BMCA000606304R7MD1",
    "IC421": "IIS2MDCTR",
    "U1001": "TBA 1-0512",
    "Y341": "ABM8G-12.000MHZ-B4Y-T",
    "C341": "CL05C180JB51PNC", "C342": "CL05C180JB51PNC",
    "C1001": "CL32B225KCJSNNE", "C1002": "CL32B225KCJSNNE",
    "C201": "CL32B475KBUYNNE",
    "R122": "0603WAF1182T5E", "R112": "0603WAF3302T5E", "R132": "0603WAF2202T5E",
    "C115": "CL10B222KB8NNNC", "C135": "CL10B222KB8NNNC",
    "CN1": "1720576", "CN2": "1803471", "J1": "1803442",
    "J1102": "1803439", "J1202": "1803439", "J1302": "1803439", "J1402": "1803439",
    "J1101": "1755736", "J1201": "1755736", "J1301": "1755736", "J1401": "1755736",
}
NOT_FITTED = {"J361"}            # Tag-Connect footprint: pads only, no part

# ---- mating plugs, bought loose in both builds (MPN, qty per board) ----------------------------
PLUGS_HAND = [("1777723", 1), ("1803620", 1), ("1803594", 1), ("1803581", 4), ("1757019", 4)]
PLUGS_JLC = [("KF2EDGK-7.62-2P", 1), ("KF2EDGK-3.81-7P", 1), ("KF2EDGK-3.81-4P", 1),
             ("KF2EDGK-3.81-3P", 4), ("KF2EDGK-5.08-2P-AA", 4)]

# ---- Mouser offers for dev02 parts LCSC lacks or sells dear (USD ladder and stock, from
# findchips.com, 2026-12-17; update by hand) --------------------------------------------------------
MOUSER = {
    "PRC60-48-S12": dict(code="490-PRC60-48-S12", stock=24,
                         ladder=[(1, 91.16), (5, 88.97), (10, 88.96), (18, 82.53), (54, 82.51)]),
    "BMRA000505151R0MA1": dict(code="603-BMRA0505151R0MA1", stock=1846, ladder=[
        (1, 0.55), (10, 0.453), (100, 0.373), (500, 0.353), (1000, 0.306), (2000, 0.279), (5000, 0.267)]),
    "PA4341.682ANLT": dict(code="673-PA4341.682ANLT", stock=3328,
                           ladder=[(1, 1.02), (10, 0.838), (25, 0.731), (100, 0.681)]),
    "TBA 1-0512": dict(code="495-TBA1-0512", stock=566, ladder=[
        (1, 3.63), (10, 3.56), (20, 3.47), (50, 3.43), (100, 3.37), (200, 3.30), (500, 3.25)]),
    "RT8293BHZSP": dict(code="835-RT8293BHZSP", stock=1651, ladder=[
        (1, 0.93), (10, 0.664), (25, 0.599), (100, 0.527), (250, 0.492), (500, 0.471), (1000, 0.455)]),
    "IIS2MDCTR": dict(code="511-IIS2MDCTR", stock=0, ladder=[
        (1, 3.25), (5, 2.90), (10, 2.62), (50, 2.51), (100, 2.41), (500, 2.22), (1000, 2.14)]),
    "BMCA000606304R7MD1": dict(code="603-BMCA0606304R7MD1", stock=1705, ladder=[
        (1, 0.46), (10, 0.375), (100, 0.309), (500, 0.289), (1000, 0.253)]),
    "BSC070N10LS5ATMA1": dict(code="726-BSC070N10LS5ATM1", stock=2756, ladder=[
        (1, 2.87), (10, 1.46), (100, 1.27), (500, 1.03), (1000, 0.996), (2500, 0.899)]),
    "0448012.MR": dict(code="576-0448012.MR", stock=15793, ladder=[
        (1, 3.15), (10, 2.91), (50, 2.41), (100, 2.23), (250, 2.00), (500, 1.84), (1000, 1.63)]),
    "1720576": dict(code="651-1720576", stock=1077, ladder=[(1, 3.43)]),
    "1803471": dict(code="651-1803471", stock=501, ladder=[(1, 2.60)]),
    "1803439": dict(code="651-1803439", stock=0, ladder=[(1, 1.10)]),
    "1777723": dict(code="651-1777723", stock=945, ladder=[(1, 4.49)]),
    "1803620": dict(code="651-1803620", stock=0, ladder=[(1, 7.40)]),
}

# ---- JLCPCB fees (jlcpcb.com/help/article/pcb-assembly-price, updated 2026-10-22) -------------
ECO = dict(setup=8.18, stencil=1.53, smt=0.0016, manual=0.0164, hand_order=3.58, feeder_ext=3.07)
STD = dict(setup_ds=51.12, stencil_ds=16.42, smt=0.0016, manual=0.0164, hand_order=3.58,
           feeder_all=1.53, fixture=16.42, packing=0.51)
XRAY = [(10, 1.64), (50, 0.82), (10 ** 9, 0.49)]   # above 200 boards: 200-board rate assumed

# ---- estimates (no live source) ----------------------------------------------------------------
# PCB at JLCPCB-like prices, both builds: 4 layers, 150 x 150 mm, 1.6 mm, ENIG, about $70.6/m2
# (JLCPCB 2024) = $1.6 per board, plus set-up
PCB = {5: 30, 10: 45, 20: 65, 50: 110, 100: 175, 1000: 1600}
SHIP_ASSEMBLED = {5: 30, 10: 45, 20: 65, 50: 110, 100: 160, 1000: 900}   # DHL to CZ, by weight
SHIP_BARE = {5: 25, 10: 30, 20: 40, 50: 60, 100: 90, 1000: 450}          # bare PCBs + stencil
STENCIL = {5: 8, 10: 8, 20: 8, 50: 8, 100: 8, 1000: 16}                  # JLCPCB frameless steel, top side

# ---- hand assembly time: solder paste through the stencil, parts placed by hand (tweezers or a
# vacuum pen), reflow oven one board at a time, THT by iron. Labour is not costed.
HOURS = dict(
    order_h=3.0,          # per order: sort and label ~100 part lines, stencil jig, oven profile
    paste_min=3.0,        # per board: align the stencil and print the paste
    place_s=8.0,          # per SMD part placed (one part per line pick, parts pre-sorted)
    reflow_min=4.0,       # per board: load / unload the oven (the cycle overlaps placing the next one)
    inspect_min=15.0,     # per board: microscope check, LQFP-144 bridges and touch-up
    tht_s=6.0,            # per THT joint by iron (headers, connectors, brick, TBA)
    test_min=10.0,        # per board: power-up, rails, flash and smoke test
)
LCSC_SHIP = 25.0                  # DHL from LCSC; Mouser ships duty paid and free above 50 EUR
VAT = 0.21
CUSTOMS_MIN = 17.5                # DHL clearance per import, about 2 % of the taxes, min ~15 EUR


def get(url, data=None, tries=4):
    hdr = dict(UA, **({"Content-Type": "application/json"} if data else {}))
    for i in range(tries):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=hdr), timeout=40).read()
        except Exception:
            time.sleep(2 + 3 * i)
    raise SystemExit("not reachable: " + url)


CACHE = {}


def jlc_search(keyword):
    key = ("jlc", keyword)
    if key not in CACHE:
        body = json.dumps({"keyword": keyword, "currentPage": 1, "pageSize": 20}).encode()
        CACHE[key] = json.loads(get(JLC_URL, body))["data"]["componentPageInfo"]["list"] or []
    return CACHE[key]


def jlc_part(code):
    c = next((x for x in jlc_search(code) if x["componentCode"] == code), None)
    if c is None:
        raise SystemExit("not in the JLCPCB catalogue: " + code)
    return dict(model=c["componentModelEn"], ext=c["componentLibraryType"] != "base" and not c["preferredComponentFlag"],
                stock=c["stockCount"], moq=c.get("leastPatchNumber") or 0, loss=c.get("lossNumber") or 0,
                ladder=sorted((p["startNumber"], p["productPrice"]) for p in c["componentPrices"]))


def lcsc_code(mpn):
    """LCSC code of a manufacturer part number (exact model match, most stock first)."""
    hits = [x for x in jlc_search(mpn) if x["componentModelEn"].replace(" ", "").upper() == mpn.replace(" ", "").upper()]
    hits.sort(key=lambda x: -x["stockCount"])
    return hits[0]["componentCode"] if hits else None


def lcsc_part(code):
    key = ("lcsc", code)
    if key not in CACHE:
        d = json.loads(get(LCSC_URL.format(code)))["result"]
        if not d:   # not sold loose by LCSC any more (e.g. C1002): JLCPCB's listing of the same code
            j = jlc_part(code)
            CACHE[key] = dict(src="LCSC", code=code, model=j["model"], stock=j["stock"], moq=1, mult=1, ladder=j["ladder"])
            return CACHE[key]
        CACHE[key] = dict(src="LCSC", code=code, model=d["productModel"], stock=d["stockNumber"] or 0,
                          moq=d.get("minBuyNumber") or 1, mult=d.get("split") or 1,
                          ladder=sorted((p["ladder"], p["usdPrice"]) for p in d["productPriceList"]))
    return CACHE[key]


def unit(ladder, q):
    return [p for n, p in ladder if n <= max(q, ladder[0][0])][-1]


def buy_loose(offer, need):
    """(quantity ordered, cost) at a distributor: minimum order and order multiple."""
    q = max(need, offer["moq"])
    q = -(-q // offer["mult"]) * offer["mult"]
    return q, unit(offer["ladder"], q) * q


def pick(mpn, code, need):
    """Cheapest offer (LCSC, Mouser) whose stock covers the order; if none does, the cheapest
    listed one, flagged as short."""
    offers = [o for o in (lcsc_part(code) if code else None,
                          dict(MOUSER[mpn], src="Mouser", model=mpn, mult=1, moq=1) if mpn in MOUSER else None) if o]
    if not offers:
        raise SystemExit("no offer for " + (mpn or code))
    priced = [(o, *buy_loose(o, need)) for o in offers]
    ok = [x for x in priced if x[0]["stock"] >= x[1]]
    o, q, cost = min(ok or priced, key=lambda x: x[2])
    return o, q, cost, not ok


def kicad_bom():
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "bom.csv")
        subprocess.run([CLI, "sch", "export", "bom", os.path.join(ROOT, "MainBoard.kicad_sch"), "-o", out,
                        "--fields", "Reference,Value,Footprint,${DNP}", "--labels", "Ref,Value,Footprint,DNP",
                        "--group-by", "", "--exclude-dnp"], check=True, capture_output=True)
        return [r for r in csv.DictReader(open(out, encoding="utf-8")) if not r["DNP"]]


def git_show(path):
    return subprocess.run(["git", "-C", ROOT, "show", "jlcpcb:" + path], check=True, capture_output=True).stdout


def joints(pcb_path, refs):
    """SMD joints, THT joints and parts with SMD pads, for the given refs, from the layout."""
    code = r'''
import pcbnew, json, sys
b = pcbnew.LoadBoard(sys.argv[1]); refs = set(json.load(open(sys.argv[2])))
smd = tht = smd_parts = 0
for f in b.GetFootprints():
    if f.GetReference() not in refs: continue
    kinds = [p.GetAttribute() for p in f.Pads()]
    smd += kinds.count(pcbnew.PAD_ATTRIB_SMD)
    tht += kinds.count(pcbnew.PAD_ATTRIB_PTH)
    smd_parts += pcbnew.PAD_ATTRIB_SMD in kinds
print(json.dumps([smd, tht, smd_parts]))
'''
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(sorted(refs), f)
    try:
        r = subprocess.run([KIPY, "-c", code, pcb_path, f.name], capture_output=True, text=True, check=True)
    finally:
        os.remove(f.name)
    return json.loads(r.stdout.strip().splitlines()[-1])


def money(v):
    return "—" if not v else f"{v:,.0f}".replace(",", " ")


def table(title, rows, totals):
    md = [f"| {title} | " + " | ".join(str(n) for n in QTY) + " |", "|---|" + "---:|" * len(QTY)]
    for label, vals, *bold in rows:
        b = "**" if bold else ""
        md.append(f"| {b}{label}{b} | " + " | ".join(f"{b}{money(v)}{b}" for v in vals) + " |")
    for label, vals in totals:
        md.append(f"| {label} | " + " | ".join(f"{v:,.2f}".replace(",", " ") for v in vals) + " |")
    return md


def main():
    # ---------------- JLCPCB build ----------------
    jbom = list(csv.DictReader(io.StringIO(git_show("jlcpcb/BOM-JLCPCB.csv").decode("utf-8"))))
    ref_code = {x: r["LCSC Part #"] for r in jbom for x in r["Designator"].split(",")}
    jlines = []
    for r in jbom:
        c = jlc_part(r["LCSC Part #"])
        c.update(code=r["LCSC Part #"], n=len(r["Designator"].split(",")), refs=r["Designator"].split(","))
        jlines.append(c)
    with tempfile.TemporaryDirectory() as d:
        pcb = os.path.join(d, "MainBoard.kicad_pcb")
        open(pcb, "wb").write(git_show("MainBoard.kicad_pcb"))
        j_smd, j_tht, _ = joints(pcb, ref_code)
        cpl = {r["Designator"]: r["Layer"] for r in csv.DictReader(io.StringIO(git_show("jlcpcb/CPL-JLCPCB.csv").decode()))}
        bot = [x for x in ref_code if cpl.get(x) == "Bottom"]
        b_smd, b_tht, _ = joints(pcb, bot)

    def jlc(n):
        o, short = {}, []
        for c in jlines:
            q = max(c["n"] * n + c["loss"], c["moq"])
            o["parts"] = o.get("parts", 0) + unit(c["ladder"], q) * q
            if c["stock"] < q:
                short.append(c["model"])
        o["feeder"] = len(jlines) * STD["feeder_all"]
        o["setup"] = STD["setup_ds"] + STD["stencil_ds"] + STD["packing"]
        o["assembly"] = (j_smd * STD["smt"] + j_tht * STD["manual"]) * n + STD["hand_order"] + STD["fixture"]
        o["xray"] = next(p for lim, p in XRAY if n <= lim) * n
        o["pcb"], o["ship"] = PCB[n], SHIP_ASSEMBLED[n]
        o["plugs"] = 0.0
        for mpn, k in PLUGS_JLC:
            off, q, cost, s = pick(None, lcsc_code(mpn), k * n)
            o["plugs"] += cost
            short += [mpn] if s else []
        o["sub"] = sum(o[k] for k in ("parts", "feeder", "setup", "assembly", "xray", "pcb", "ship", "plugs")) + LCSC_SHIP
        o["vat"] = o["sub"] * VAT
        o["customs"] = 2 * CUSTOMS_MIN
        o["total"] = o["sub"] + o["vat"] + o["customs"]
        # Economic alternative (top side only, up to 50 boards): U101 bought loose, hand-soldered
        if n <= 50:
            fitted = [c for c in jlines if not set(c["refs"]) <= set(bot)]
            ext = sum(c["ext"] for c in fitted)
            loose = [c for c in jlines if set(c["refs"]) <= set(bot)]
            eco = (sum(unit(c["ladder"], q) * q for c in fitted for q in [max(c["n"] * n + c["loss"], c["moq"])])
                   + sum(unit(c["ladder"], c["n"] * n) * c["n"] * n for c in loose)
                   + ext * ECO["feeder_ext"] + ECO["setup"] + ECO["stencil"]
                   + ((j_smd - b_smd) * ECO["smt"] + (j_tht - b_tht) * ECO["manual"]) * n + ECO["hand_order"]
                   + o["xray"] + o["pcb"] + o["ship"] + o["plugs"] + LCSC_SHIP)
            o["eco_total"] = eco * (1 + VAT) + o["customs"]
        return o, short

    # ---------------- hand-assembled build (dev02) ----------------
    bom = [r for r in kicad_bom() if r["Ref"] not in NOT_FITTED]
    hlines = {}
    for r in bom:
        ref = r["Ref"]
        if ref in HAND_PARTS:
            mpn = HAND_PARTS[ref]
            code = lcsc_code(mpn)
        elif ref in ref_code:
            code = ref_code[ref]
            mpn = lcsc_part(code)["model"]
        else:
            raise SystemExit(f"{ref} {r['Value']}: no part (add it to HAND_PARTS)")
        line = hlines.setdefault((mpn, code), dict(mpn=mpn, code=code, n=0, refs=[]))
        line["n"] += 1
        line["refs"].append(ref)
    h_smd, h_tht, h_smd_parts = joints(os.path.join(ROOT, "MainBoard.kicad_pcb"), [r["Ref"] for r in bom])

    h = HOURS
    board_min = (h["paste_min"] + h["place_s"] * h_smd_parts / 60 + h["reflow_min"] + h["inspect_min"]
                 + h["tht_s"] * h_tht / 60 + h["test_min"])

    def hand(n):
        o, short, mouser = {"parts": 0.0, "plugs": 0.0}, [], set()
        for ln in hlines.values():
            off, q, cost, s = pick(ln["mpn"], ln["code"], ln["n"] * n)
            o["parts"] += cost
            short += [ln["mpn"]] if s else []
            if off["src"] != "LCSC":
                mouser.add(f"{ln['mpn']} ({off['src']})")
        for mpn, k in PLUGS_HAND:
            off, q, cost, s = pick(mpn, lcsc_code(mpn), k * n)
            o["plugs"] += cost
            short += [mpn] if s else []
            if off["src"] != "LCSC":
                mouser.add(f"{mpn} ({off['src']})")
        o["pcb"], o["stencil"] = PCB[n], STENCIL[n]
        o["ship"] = SHIP_BARE[n] + LCSC_SHIP
        o["sub"] = sum(o[k] for k in ("parts", "plugs", "pcb", "stencil", "ship"))
        o["hours"] = HOURS["order_h"] + n * board_min / 60
        o["vat"] = o["sub"] * VAT
        o["customs"] = 2 * CUSTOMS_MIN
        o["total"] = o["sub"] + o["vat"] + o["customs"]
        return o, short, mouser

    H = {n: hand(n) for n in QTY}
    J = {n: jlc(n) for n in QTY}
    nparts = sum(ln["n"] for ln in hlines.values())

    today = datetime.date.today().isoformat()
    md = [f"## Cost per order (USD, prices checked {today})", ""]
    md.append("Generated by `python scripts/cost.py --readme`. LCSC and JLCPCB part prices are live; Mouser prices are a fixed "
              "table in the script (2026-12-17). Every line is priced at the quantity actually bought "
              "(price break, minimum order, order multiple, and JLCPCB's attrition for the JLCPCB build). "
              "Rows in *italics* are estimates. Import VAT is reclaimable for a VAT payer.")
    md.append("")
    md.append("### Hand-assembled (this branch)")
    md.append("")
    md.append(f"{len(hlines)} part lines, {nparts} parts ({h_smd_parts} SMD) and {h_smd} SMD + {h_tht} THT joints per board. "
              "Each line is bought where it is cheapest with enough stock: LCSC, or Mouser for the few dev02 parts LCSC lacks. "
              "PCB and stencil are priced like JLCPCB. Our assembly work is not costed; its hours are in the last row: "
              f"stencil + paste, parts placed by hand, reflow oven, THT by iron, about {board_min:.0f} min per board "
              f"plus {HOURS['order_h']:.0f} h per order (`HOURS` in the script).")
    md.append("")
    hrows = [
        ("Parts", [H[n][0]["parts"] for n in QTY]),
        ("Mating plugs (Phoenix)", [H[n][0]["plugs"] for n in QTY]),
        ("*PCB fab, 4 layers ENIG*", [H[n][0]["pcb"] for n in QTY]),
        ("*Stencil (steel, frameless)*", [H[n][0]["stencil"] for n in QTY]),
        ("*Shipping (PCB + LCSC)*", [H[n][0]["ship"] for n in QTY]),
        ("Subtotal", [H[n][0]["sub"] for n in QTY], 1),
        ("Import VAT 21 %", [H[n][0]["vat"] for n in QTY]),
        ("*Customs clearance (2 imports)*", [H[n][0]["customs"] for n in QTY]),
        ("Total", [H[n][0]["total"] for n in QTY], 1),
    ]
    md += table("Boards", hrows, [("**Per board, excl. VAT**", [H[n][0]["sub"] / n for n in QTY]),
                                  ("Per board, incl. VAT", [H[n][0]["total"] / n for n in QTY])])
    md.append("| *Assembly work, hours (not costed)* | " + " | ".join(f"{H[n][0]['hours']:,.0f}".replace(",", " ") for n in QTY) + " |")
    md.append("")
    md.append("### JLCPCB build (branch `jlcpcb`): JLCPCB fits every part")
    md.append("")
    md.append(f"{len(jlines)} LCSC lines, {sum(c['n'] for c in jlines)} parts and {j_smd} SMD + {j_tht} THT joints per board. "
              "Standard PCBA, both sides, U101 included. Only the mating plugs (Kefa KF2EDGK) are bought separately, at LCSC. "
              "Fees: [JLCPCB assembly price page](https://jlcpcb.com/help/article/pcb-assembly-price).")
    md.append("")
    jrows = [
        ("Parts fitted by JLCPCB, incl. attrition", [J[n][0]["parts"] for n in QTY]),
        (f"Feeder fees ({len(jlines)} lines × {STD['feeder_all']})", [J[n][0]["feeder"] for n in QTY]),
        ("Setup, stencils, packing", [J[n][0]["setup"] for n in QTY]),
        ("SMT + THT joints, fixture", [J[n][0]["assembly"] for n in QTY]),
        ("X-ray (LGA sensors)", [J[n][0]["xray"] for n in QTY]),
        ("*PCB fab, 4 layers ENIG*", [J[n][0]["pcb"] for n in QTY]),
        ("*Shipping (DHL to CZ)*", [J[n][0]["ship"] for n in QTY]),
        ("Mating plugs (Kefa, LCSC) + *shipping*", [J[n][0]["plugs"] + LCSC_SHIP for n in QTY]),
        ("Subtotal", [J[n][0]["sub"] for n in QTY], 1),
        ("Import VAT 21 %", [J[n][0]["vat"] for n in QTY]),
        ("*Customs clearance (2 imports)*", [J[n][0]["customs"] for n in QTY]),
        ("Total", [J[n][0]["total"] for n in QTY], 1),
    ]
    md += table("Boards", jrows, [("**Per board, excl. VAT**", [J[n][0]["sub"] / n for n in QTY]),
                                  ("Per board, incl. VAT", [J[n][0]["total"] / n for n in QTY])])
    md.append("")
    md.append("Up to 50 boards, Economic PCBA (top side only, U101 bought loose and hand-soldered by us) brings the total "
              "incl. VAT to " + ", ".join(f"{J[n][0]['eco_total']:,.0f}".replace(",", " ") + f" ({n})" for n in QTY if n <= 50) + ".")
    md.append("")
    md.append("Stock does not cover these lines (as checked); the price shown is the listed one, so pre-order or source them elsewhere:")
    md.append("")
    for n in QTY:
        hs, js = sorted(set(H[n][1])), sorted(set(J[n][1]))
        if hs or js:
            md.append(f"- **{n} boards:** hand {', '.join(hs) or '—'}; JLCPCB {', '.join(js) or '—'}")
    mouser = sorted(set().union(*(H[n][2] for n in QTY)))
    md.append("")
    md.append("Hand build lines bought at Mouser for at least one quantity: " + ", ".join(m.split(" (")[0] for m in mouser) + ".")
    text = "\n".join(md)
    print(text)

    if "--readme" in sys.argv:
        p = os.path.join(ROOT, "README.md")
        t = open(p, encoding="utf-8", newline="").read()
        nl = "\r\n" if "\r\n" in t else "\n"
        t = t.replace("\r\n", "\n")
        start, end = "<!-- cost:start -->", "<!-- cost:end -->"
        block = f"{start}\n{text}\n{end}"
        if start in t:
            t = re.sub(re.escape(start) + ".*?" + re.escape(end), lambda m: block, t, flags=re.S)
        else:
            t = t.replace("## Repository layout", block + "\n\n## Repository layout")
        open(p, "w", encoding="utf-8", newline="").write(t.replace("\n", nl))
        print("\nREADME cost section rewritten")


if __name__ == "__main__":
    main()
