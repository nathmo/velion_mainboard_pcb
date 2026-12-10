"""Cradle-to-gate climate-change (GWP100, kg CO2e) estimate of the VELION main board,
three ways:

  A  naive      : total populated-board mass x a populated-PWB per-kg factor
  B  area-based : bare board by area & layers (PCBnCO) + SMT mounting per m2
                  + ICs by package area -> die area with a fixed ratio x a
                  generic per-cm2 intensity + package
                  + other parts by type-specific per-kg factors
  C  detailed   : as B, but each chip gets its own die area (measured proxy
                  or OSSDA regression), a process-class intensity, die yield,
                  power-MOSFET dies, and the DC/DC brick broken down by part

Every factor is (central, low, high). The deterministic result uses central
values; a Monte Carlo (log-triangular per factor) gives the 5-95 % band.
"""
import json, math, os, sys, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from parts_db import FP, BARE_BOARD_KG_PER_M2, SOLDER_G

rng = np.random.default_rng(42)
N = 20000

# --------------------------------------------------------------------------
# Factors (kg CO2e per unit).  Source keys -> SOURCES table in the README.
# --------------------------------------------------------------------------
F = {
    # populated board per kg (method A)
    "pwb_pop_kg":   (161.1, 9.24, 376.0),   # UVEK PWB surface mounted unspec. Pb-free (BAFU:2025, EF3.1) via CLIC;
                                            # low: CLIC TI battery-control board 9.24; high: ecoinvent 3.11 range top (MDPI 2026)
    # bare board per m2 (PCBnCO 4 layers = 7.81*4+57.97)
    "bare_m2":      (7.81 * 4 + 57.97, 89.21 * 60.73 / 109.03, 200.5),  # low: PCBnCO 25 % quantile scaling; high: UVEK bare PWB
    "mount_m2":     (5.09, 5.09 / 2, 5.09 * 2),   # UVEK mounting SMT Pb-free per m2
    # per-kg component factors (UVEK/BAFU:2025 EF3.1 via CLIC), x/÷1.5 for v2-era data
    "R_kg":   (158.1,), "C_kg": (50.32,), "D_kg": (188.0,), "Q_kg": (151.2,),
    "Lchip_kg": (79.77,), "Lpow_kg": (38.50,),
    "conn_clamp_kg": (6.69,), "conn_pci_kg": (50.11,),
    # proxies (no dedicated dataset found) - flagged in README
    "F_kg":   (158.1,),     # fuse/PPTC -> resistor SMD
    "X_kg":   (50.32,),     # crystal -> capacitor SMD
    "BZ_kg":  (38.50,),     # buzzer -> ring-core choke
    "pkg_kg": (151.2, 151.2 / 2, 151.2 * 2),  # IC package -> transistor SMD per kg (package + small die)
    # die fabrication intensity, kg CO2e per cm2 processed wafer
    "si_generic": None,     # filled from the UCLouvain workbook below
    "si_cmos40":  (3.12, 0.59, 5.49),  # workbook median 28-65 nm; low ST fab avg 2020; high max
    "si_mature":  (3.34, 0.59, 6.60),  # workbook median 130-350 nm
    "si_power":   (2.89, 0.84, 4.00),  # PELCA IGBT die 200 mm; low Wang 2023 scope 1+2; high PELCA MC
    # DC/DC brick breakdown pieces (not sourced from the PDF list - generic, flagged)
    "steel_kg":    (2.0, 1.5, 3.0),     # from memory, unverified
    "silicone_kg": (5.0, 3.0, 8.0),     # from memory, unverified
}
for k, v in list(F.items()):
    if v is not None and len(v) == 1:
        F[k] = (v[0], v[0] / 1.5, v[0] * 1.5)

# generic die intensity: all values in the UCLouvain workbook (sheet GWP, column W)
def workbook_values():
    import openpyxl
    wb = openpyxl.load_workbook(os.path.join(HERE, "data", "UCLouvain_Environmental-Footprint-ICs.xlsx"), data_only=True, read_only=True)
    vals = []
    for r in wb["GWP"].iter_rows(values_only=True):
        # LCA-literature entries only (the 'Industry' rows are fab Scope 1+2 reports)
        if r and len(r) > 22 and isinstance(r[22], (int, float)) and r[22] > 0 and r[5] == "Literature":
            vals.append(float(r[22]))
    return np.array(vals)

WB = workbook_values()
F["si_generic"] = (float(np.median(WB)), float(np.percentile(WB, 10)), float(np.percentile(WB, 90)))

FIXED_RATIO = (0.218, 0.218 / 2.75, 0.218 * 2.75)  # OSSDA train median die/package; x/÷2.75 typical error (OSSDA paper)

# --------------------------------------------------------------------------
# Chip data for method C: die area mm2 (central, low, high), source, class
# --------------------------------------------------------------------------
ICS = {
    "STM32H723ZGT6": dict(die=(19.8, 14.46, 27.1), cls="si_cmos40",
        src="geo-mean of STM32F215ZGT6 LQFP-144 measured 14.46 (OSSDA) and QFP regression 27.1; 40 nm (ST AN4891)"),
    "VND7050AJTR": dict(die=(3.87, 1.66, 9.03), cls="si_power",
        src="geo-mean of SOP regression 1.66 and exposed-pad area 9.03 (pad-as-die proxy, Pirson & Bol 2021); VIPower M0-7"),
    "LM339DR": dict(die=(1.11, 0.97, 1.36), cls="si_mature", src="TI LM139 die 1067x1041 um (SNAO100); OSSDA LM339A 1.36"),
    "RT8293BHZSP": dict(die=(1.66, 1.26, 2.13), cls="si_mature", src="SOP regression; Richtek RT8105/RT9259A 1.26/2.13 (OSSDA)"),
    "AMS1117-3.3": dict(die=(1.96, 1.01, 3.24), cls="si_mature", src="SOP regression; SC-73 power-mgmt proxy 3.24 (OSSDA)"),
    "ASM330LHHTR": dict(die=(3.75, 2.0, 4.82), cls="si_mature", src="2-die LGA sensor 3.75 (OSSDA Fraunhofer); MEMS + ASIC SiP"),
    "IIS2MDCTR": dict(die=(2.27, 1.17, 3.0), cls="si_mature", src="BGA/LGA regression, capped by 2x2 body"),
    "BMP581": dict(die=(2.27, 1.17, 3.0), cls="si_mature", src="BGA/LGA regression, capped by 2x2 body"),
    "24AA02-OT": dict(die=(0.68, 0.33, 0.93), cls="si_mature", src="ST95020 2-kbit EEPROM 0.68 (OSSDA); AT24C16B 0.93"),
    "TLP2361": dict(die=(1.0, 0.5, 1.5), cls="si_mature", src="assumed LED + photo-IC (outside OSSDA scope)"),
    "CC6920BSO-10A": dict(die=(1.66, 0.85, 3.24), cls="si_mature", src="SOP regression"),
    "USBLC6-2P6": dict(die=(0.33, 0.15, 0.6), cls="si_mature", src="SOP regression (outside intended scope)"),
    "CA-IS2062W": dict(die=(8.17, 4.19, 15.9), cls="si_mature", src="SOP regression; multi-die isolated CAN + DC/DC"),
    "AQY210SX": dict(die=(1.5, 0.8, 3.0), cls="si_mature", src="assumed LED + PV array + MOSFETs (outside OSSDA scope)"),
}
MOSFET_DIE = dict(die=(6.26, 3.2, 12.0), cls="si_power", src="QFN regression for TDSON-8 5x6 (invalid for discretes - assumption)")

# --------------------------------------------------------------------------
board = json.load(open(os.path.join(HERE, "data", "board.json")))
AREA_M2 = board["outline_mm2"] * 1e-6
LAYERS = board["cu_layers"]

parts = []
for p in board["parts"]:
    if p["dnp"] or p["exclude_bom"]:
        continue
    fpn = p["fpid"].split(":")[-1]
    cat, area, mass, msrc = FP[fpn]
    if p["ref"].startswith("Q") and cat == "D":
        cat = "Q"
    if area is None:
        area = p["courtyard_mm2"]
    parts.append(dict(ref=p["ref"], value=p["value"].strip(), fp=fpn, cat=cat, area=area, mass=mass, msrc=msrc))

GROUP = {"IC": "ICs", "D": "Discrete semis", "Q": "Discrete semis", "R": "Passives", "C": "Passives",
         "L": "Passives", "F": "Passives", "X": "Passives", "BZ": "Passives", "MOD": "Power modules",
         "CONN": "Connectors"}
GROUPS = ["ICs", "Bare PCB + assembly", "Discrete semis", "Passives", "Power modules", "Connectors"]

def label(p):
    v = p["value"]
    if p["cat"] == "MOD":
        return "PRC60 DC/DC brick" if p["ref"] == "U101" else "TBA 1-0512 DC/DC"
    return v

# --------------------------------------------------------------------------
# Model, written once over a "draw" function so central and MC share code
# --------------------------------------------------------------------------
def murphy_yield(a_cm2, d0=0.1):
    x = a_cm2 * d0
    return ((1 - math.exp(-x)) / x) ** 2 if x > 0 else 1.0

def per_kg_key(p):
    c = p["cat"]
    if c == "L":
        return "Lpow_kg" if p["mass"] > 0.5 else "Lchip_kg"
    if c == "CONN":
        return "conn_clamp_kg" if "Phoenix" in p["fp"] or "CONN-TH_1720576" in p["fp"] else "conn_pci_kg"
    return {"R": "R_kg", "C": "C_kg", "D": "D_kg", "Q": "Q_kg", "F": "F_kg", "X": "X_kg", "BZ": "BZ_kg"}[c]

def prc60(g, mass_mult):
    """Assumed teardown of the 50.8x25.4 mm metal-case, silicone-potted 60 W brick (37.6 g)."""
    pcb = g("bare_m2") * 0.0011 + g("mount_m2") * 0.0011      # ~48x23 mm internal 4-layer board
    ctrl = 3.0 / 100 * g("si_mature") + 0.1e-3 * g("pkg_kg")   # PWM controller ~3 mm2 die
    fets = 4 * (6.0 / 100 * g("si_power") + 0.1e-3 * g("pkg_kg"))  # 4 power MOSFETs ~6 mm2 each
    magn = 8e-3 * g("Lpow_kg")                                  # transformer + output choke ~8 g
    pas = 1.5e-3 * g("C_kg") + 0.3e-3 * g("R_kg")               # ~60 passives
    case = 6e-3 * g("steel_kg") + 15e-3 * g("silicone_kg")      # case + potting (rest of the mass)
    return (pcb + ctrl + fets + magn + pas + case) * mass_mult

def tba(g, mass_mult):
    """1.6 g SIP: tiny transformer, driver die, small board, resin."""
    return (0.6e-3 * g("Lpow_kg") + 1.5 / 100 * g("si_mature") + g("bare_m2") * 0.00007
            + 0.2e-3 * g("C_kg") + 0.5e-3 * g("pkg_kg")) * mass_mult

def run(method, g, mass_g, die_g, ratio):
    """Return {group: kgCO2e} and per-item list. g(key)->factor, mass_g(part)->g, die_g(name)->mm2."""
    out = collections.defaultdict(float)
    items = collections.defaultdict(float)
    total_mass = sum(mass_g(p) for p in parts) + AREA_M2 * BARE_BOARD_KG_PER_M2 * 1000 + SOLDER_G
    if method == "A":
        ef = g("pwb_pop_kg")
        out["Bare PCB + assembly"] += (AREA_M2 * BARE_BOARD_KG_PER_M2 * 1000 + SOLDER_G) / 1000 * ef
        items["Bare PCB (4L, 204 cm2) + assembly"] += out["Bare PCB + assembly"]
        for p in parts:
            v = mass_g(p) / 1000 * ef
            out[GROUP[p["cat"]]] += v
            items[label(p)] += v
        return out, items, total_mass
    pcb = g("bare_m2") * AREA_M2 + g("mount_m2") * AREA_M2
    out["Bare PCB + assembly"] += pcb
    items["Bare PCB (4L, 204 cm2) + assembly"] += pcb
    for p in parts:
        m_kg = mass_g(p) / 1000
        c = p["cat"]
        if c == "IC":
            pkg = m_kg * g("pkg_kg")
            if method == "B":
                die_cm2 = ratio * p["area"] / 100
                v = die_cm2 * g("si_generic") + pkg
            else:
                d = ICS[p["value"]]
                die_cm2 = die_g(p["value"]) / 100
                v = die_cm2 * g(d["cls"]) / murphy_yield(die_cm2) + pkg
        elif c == "MOD":
            if method == "B":
                v = m_kg * g("pwb_pop_kg")        # black box: treated as populated board by mass
            else:
                v = prc60(g, mass_g(p) / 37.6) if p["ref"] == "U101" else tba(g, mass_g(p) / 1.6)
        elif c == "Q" and method == "C" and p["value"].startswith("BSC070"):
            die_cm2 = die_g("BSC070") / 100
            v = die_cm2 * g("si_power") / murphy_yield(die_cm2) + m_kg * g("pkg_kg")
        else:
            v = m_kg * g(per_kg_key(p))
        out[GROUP[c]] += v
        items[label(p)] += v
    return out, items, total_mass

# ---- central -------------------------------------------------------------
gc = lambda k: F[k][0]
mc = lambda p: p["mass"]
dc = lambda n: (MOSFET_DIE if n == "BSC070" else ICS[n])["die"][0]
central = {}
for M in "ABC":
    o, it, tm = run(M, gc, mc, dc, FIXED_RATIO[0])
    central[M] = dict(groups=dict(o), items=dict(it), total=sum(o.values()), mass_g=tm)

# ---- Monte Carlo -----------------------------------------------------------
def logtri(c, lo, hi, n):
    return np.exp(rng.triangular(math.log(lo), math.log(c), math.log(hi), n))

fac_draw = {k: logtri(*v, N) for k, v in F.items()}
mass_mult_typ = logtri(1.0, 1 / 1.3, 1.3, N)       # shared bias on typical masses
die_draw = {n: logtri(*d["die"], N) for n, d in ICS.items()}
die_draw["BSC070"] = logtri(*MOSFET_DIE["die"], N)
ratio_draw = logtri(*FIXED_RATIO, N)

mc_tot = {M: np.empty(N) for M in "ABC"}
for i in range(N):
    g = lambda k: fac_draw[k][i]
    mg = lambda p: p["mass"] * (mass_mult_typ[i] if p["msrc"] == "typ" else 1.0)
    dg = lambda n: die_draw[n][i]
    for M in "ABC":
        o, _, _ = run(M, g, mg, dg, ratio_draw[i])
        mc_tot[M][i] = sum(o.values())

res = dict(
    board=dict(area_cm2=AREA_M2 * 1e4, layers=LAYERS, n_parts=len(parts)),
    factors=F, generic_si=dict(n=len(WB), median=F["si_generic"][0], p10=F["si_generic"][1], p90=F["si_generic"][2]),
    central=central,
    mc={M: dict(p5=float(np.percentile(v, 5)), p50=float(np.percentile(v, 50)), p95=float(np.percentile(v, 95)))
        for M, v in mc_tot.items()},
    mass_by_group={},
)
mg = collections.defaultdict(float)
mg["Bare PCB + assembly"] = AREA_M2 * BARE_BOARD_KG_PER_M2 * 1000 + SOLDER_G
for p in parts:
    mg[GROUP[p["cat"]]] += p["mass"]
res["mass_by_group"] = dict(mg)

# chip table for the die-area plot
chips = []
seen = set()
for p in parts:
    if p["cat"] == "IC" and p["value"] not in seen:
        seen.add(p["value"])
        n = sum(1 for q in parts if q["value"] == p["value"])
        d = ICS[p["value"]]
        chips.append(dict(name=p["value"], n=n, pkg_mm2=p["area"], fixed=FIXED_RATIO[0] * p["area"],
                          die=d["die"], cls=d["cls"], src=d["src"]))
res["chips"] = chips
np.save(os.path.join(HERE, "data", "mc.npy"), np.vstack([mc_tot[M] for M in "ABC"]))
json.dump(res, open(os.path.join(HERE, "data", "results.json"), "w"), indent=1)

for M in "ABC":
    c = central[M]
    print(M, f"total {c['total']:.2f} kg CO2e", "MC 5/50/95:", {k: round(v, 2) for k, v in res["mc"][M].items()})
    for gname in GROUPS:
        print("   ", f"{gname:22s} {c['groups'].get(gname, 0):7.3f}")
print("mass g", round(central['A']['mass_g'], 1), "generic Si", res["generic_si"])
for M in "ABC":
    print(M, sorted(((round(v, 3), k) for k, v in central[M]["items"].items()), reverse=True)[:14])
