#!/usr/bin/env python3
"""JLCPCB assembly support for the VELION main board.

    python scripts/jlcpcb.py apply    # write LCSC / JLCPCB fields into the schematic sheets
    python scripts/jlcpcb.py export   # write jlcpcb/ : BOM, CPL, gerbers + drill zip

Part choice rules (see jlcpcb/README.md for the reasoning and the cost table):
  * JLCPCB Basic and Preferred-extended parts have no feeder-loading fee on Economic PCBA,
    every Extended part costs one fee per unique part per order: prefer Basic > Preferred > Extended.
  * Same footprint as the layout, voltage / dielectric / tolerance at least as good as the
    original part, unless the entry says "value change".
  * JLCPCB field = "self-fit": we solder it ourselves (THT parts, modules, parts JLCPCB has
    no stock for). Those refs never reach the JLCPCB BOM / CPL.

The rules match on (Value, footprint name) so new refs with the same part pick up the
same LCSC number; REF_OVERRIDES wins over the rules.
"""
import csv, io, os, re, subprocess, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "jlcpcb")
SELF = "self-fit"

# (value, footprint name without library) -> (LCSC, class, note)
# class: B = Basic, P = Preferred extended, E = Extended
RULES = {
    # ---- capacitors -------------------------------------------------------------
    ("470nF", "C_0603_1608Metric"): ("C1623", "B", "CL10B474KA8NNNC 25V X7R, inputs clamped to 3.3V"),
    ("4u7/100V/X7S", "C_1210_3225Metric"): ("C697607", "E", "Taiyo HMK325C7475KN-TE 100V X7S"),
    ("100u/25V", "CP_Elec_6.3x7.7"): ("C3338", "E", "Lelon RVT1E101M0607 aluminium electrolytic, brick output bulk"),
    ("2n2/2kV/X7R", "C_1210_3225Metric"): ("C304014", "E", "Fenghua 1210B222K202NT 2kV X7R"),
    ("10u/25V/X5R", "C_0805_2012Metric"): ("C15850", "B", "Samsung CL21A106KAYNNNE 25V X5R"),
    ("0u1", "C_0603_1608Metric"): ("C14663", "B", "Yageo CC0603KRX7R9BB104 50V X7R"),
    ("22n/X7R", "C_0603_1608Metric"): ("C21122", "B", "Samsung CL10B223KB8NNNC 50V X7R"),
    ("2n2", "C_0603_1608Metric"): ("C1604", "B", "Fenghua 0603B222K500NT 50V X7R"),
    ("100p", "C_0603_1608Metric"): ("C14858", "B", "Samsung CL10C101JB8NNNC 50V C0G"),
    ("22u/16V/X7R", "C_0805_2012Metric"): ("C45783", "B", "Samsung CL21A226MAQNNNE 25V X5R (original MPN was X5R too)"),
    ("0u22", "C_0603_1608Metric"): ("C21120", "B", "Samsung CL10B224KA8NNNC 25V X7R"),
    ("2u2/16V/X7R", "C_0805_2012Metric"): ("C377773", "B", "Samsung CL21A225KBQNNNE 50V X5R"),
    ("10u/16V/X7R", "C_0805_2012Metric"): ("C15850", "B", "Samsung CL21A106KAYNNNE 25V X5R"),
    ("33p", "C_0402_1005Metric"): ("C1562", "B", "Fenghua 0402CG330J500NT 50V C0G, load caps for the 20 pF crystal"),
    ("12p", "C_0603_1608Metric"): ("C38523", "B", "Samsung CL10C120JB8NNNC 50V C0G"),
    ("100nF", "C_0603_1608Metric"): ("C14663", "B", "Yageo CC0603KRX7R9BB104 50V X7R"),
    ("100n", "C_0603_1608Metric"): ("C14663", "B", "Yageo CC0603KRX7R9BB104 50V X7R"),
    ("1n", "C_0603_1608Metric"): ("C1588", "B", "Samsung CL10B102KB8NNNC 50V X7R"),
    ("10u", "C_1210_3225Metric"): ("C39232", "E", "Samsung CL32B106KAJNNNE 25V X7R"),
    ("1n/1kV", "C_1206_3216Metric"): ("C9196", "B", "Fenghua 1206B102K202NT 2kV X7R"),
    # ---- resistors (UNI-ROYAL 0603WAF..., 1 %) ------------------------------------
    ("1k2", "R_0603_1608Metric"): ("C22765", "B", ""),
    ("33k", "R_0603_1608Metric"): ("C4216", "B", ""),
    ("10k", "R_0603_1608Metric"): ("C25804", "B", ""),
    ("100k", "R_0603_1608Metric"): ("C25803", "B", ""),
    ("62k", "R_0603_1608Metric"): ("C23221", "P", ""),
    ("12k", "R_0603_1608Metric"): ("C22790", "B", ""),
    ("22k", "R_0603_1608Metric"): ("C31850", "B", ""),
    ("75k", "R_0603_1608Metric"): ("C23242", "B", ""),
    ("24k", "R_0603_1608Metric"): ("C23352", "B", ""),
    ("2k2", "R_0603_1608Metric"): ("C4190", "B", ""),
    ("1k8", "R_0603_1608Metric"): ("C4177", "B", ""),
    ("1M", "R_0805_2012Metric"): ("C17514", "B", ""),
    ("5k1", "R_0603_1608Metric"): ("C23186", "B", ""),
    ("0R", "R_0603_1608Metric"): ("C21189", "B", ""),
    ("1k", "R_0603_1608Metric"): ("C21190", "B", ""),
    ("4k7", "R_0603_1608Metric"): ("C23162", "B", ""),
    ("22R", "R_0603_1608Metric"): ("C23345", "B", ""),
    ("10R", "R_0603_1608Metric"): ("C22859", "B", ""),
    ("1M", "R_1206_3216Metric"): ("C17927", "B", ""),
    ("1R", "R_1206_3216Metric"): ("C17928", "B", "UNI-ROYAL 1206W4F100KT5E, brick input damper"),
    ("120R", "R_0603_1608Metric"): ("C22787", "B", ""),
    ("20k", "R_0603_1608Metric"): ("C4184", "B", ""),
    ("15k", "R_0603_1608Metric"): ("C22809", "B", ""),
    ("330R", "R_0603_1608Metric"): ("C23138", "B", ""),
    ("330R 1%", "R_0603_1608Metric"): ("C23138", "B", ""),
    ("1M", "R_0603_1608Metric"): ("C22935", "B", ""),
    ("47R", "R_0603_1608Metric"): ("C23182", "B", ""),
    ("4R7 pulse", "R_1206_3216Metric"): ("C313986", "E", "Vishay CRCW12064R70FKEAHP pulse-proof 0.75 W"),
    ("4k7 0.1%", "R_0603_1608Metric"): ("C513565", "E", "Yageo RT0603BRD074K7L thin film 0.1 % 25 ppm"),
    ("1k5 0.1%", "R_0603_1608Metric"): ("C705741", "E", "Yageo RT0603BRD071K5L (DNP, no fee while unfitted)"),
    # ---- magnetics ----------------------------------------------------------------
    ("FerriteBead_Small", "L_0603_1608Metric"): ("C1002", "B", "Sunlord GZ1608D601TF 600R@100MHz 200 mA"),
    ("100R", "L_0603_1608Metric"): ("C14709", "B", "Murata BLM18PG121SN1D 120R@100MHz 2 A"),
    ("6u8/5A", "L_APV_APH0850"): ("C5359253", "E", "Cenker FXL0840-6R8-M 8.8x8.2 mm, 8 A sat"),
    ("1u/5A", "L_APV_APH0650"): ("C167216", "E", "Cenker FXL0630-1R0-M 7x6.6 mm, 12 A sat"),
    ("10u/450mA", "L_1210_3225Metric"): ("C250231", "E", "TDK NLCV32T-100K-EF (same as MPN)"),
    ("L_Ferrite", "L_1210_3225Metric"): ("C139202", "E", "Sunlord CBW322513U101T 100R@100MHz 4 A (value not set in schematic)"),
    # ---- diodes -------------------------------------------------------------------
    ("1N4148W", "D_SOD-123"): ("C81598", "B", ""),
    ("1N4148WS", "D_SOD-323"): ("C2128", "B", ""),
    ("BAT54C", "SOT-23"): ("C37704", "P", "Nexperia BAT54C,215"),
    ("ESDA25W", "SOT-323_SC-70"): ("C3021136", "E", ""),
    ("SMF6V0A", "D_SMF"): ("C19077499", "P", "SMF6.0A"),
    ("SK310", "D_SMC"): ("C18199192", "P", "SS34C 40 V 3 A: only sees the 5 V USB / +5V OR-ing"),
    ("STPS3H100U", "D_SMB"): ("C283521", "E", "ST STPS3H100U"),
    ("SD103AW", "D_SOD-123"): ("C7502706", "P", "SD103AW 40 V 350 mA"),
    ("BAT54S_C7420333", "SOT-23-3"): ("C7420333", "P", ""),
    ("BAT54S", "SOT-23"): ("C7420333", "P", "same part as the other BAT54S"),
    ("PESD2CAN", "SOT-23"): ("C2687131", "E", ""),
    ("SMF13A", "D_SMF"): ("C41376087", "P", ""),
    ("SMBJ60A", "D_SMB"): ("C353345", "E", ""),
    ("BZT52C5V1", "D_SOD-123"): ("C19077401", "P", ""),
    ("SMF5.0CA", "D_SMF"): ("C19077498", "P", ""),
    # ---- protection -----------------------------------------------------------------
    ("3A 125V slow", "FUSE-SMD_L6.1-W2.6"): ("C99550", "E", "Littelfuse 0452003.MRL"),
    ("12A 85V", "FUSE-SMD_L6.1-W2.6"): ("C187550", "E", "Littelfuse 0448012.MR"),
    ("1206L005/60WR", "PPTC_1206_3216Metric"): ("C315892", "E", ""),
    # ---- transistors ----------------------------------------------------------------
    ("DTC123Y", "SOT-23"): ("C56452", "E", "DTC123YCA"),
    ("AO3400A", "SOT-23"): ("C20917", "B", ""),
    ("MMBT5401", "SOT-23"): ("C8326", "B", ""),
    ("BSC070N10LS5ATMA1", "PG-TDSON-8_L5.0-W6.0-P1.27-BL-EP"): ("C3278731", "E", ""),
    # ---- ICs ------------------------------------------------------------------------
    ("ASM330LHHTR", "LSM6DS3USTR"): ("C459826", "E", ""),
    ("USB_C_2.0", "USB_C_Receptacle_GCT_USB4110-GF-A"): ("C5143397", "E", "GCT USB4110-GF-A"),
    ("USBLC6-2P6", "SOT-666"): ("C2827693", "E", ""),
    ("AMS1117-3.3", "SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR"): ("C6186", "B", ""),
    ("LM66100DCK", "SOT-363_SC-70-6"): ("C2869734", "E", "TI LM66100DCKR ideal diode, 3.3 V back-feed block"),
    ("STM32H723ZGT6", "LQFP-144_20x20mm_P0.5mm"): ("C730146", "E", ""),
    ("24AA02-OT", "SOT-23-5"): ("C478090", "E", "24AA02T-I/OT"),
    ("BMP581", "BMP581"): ("C5362283", "E", ""),
    ("VND7050AJTR", "PowerSSO-16-1EP_3.9x4.9mm_P0.5mm_EP2.5x3.61mm"): ("C443997", "E", ""),
    ("CA-IS2062W", "SOIC-16W_7.5x10.3mm_P1.27mm"): ("C5121953", "E", ""),
    ("AQY210SX", "SOP-4_L4.3-W4.4-P2.54-LS7.0-BL"): ("C126989", "E", ""),
    ("LM339DR", "SOIC-14_3.9x8.7mm_P1.27mm"): ("C7948", "E", "TI LM339DR"),
    ("CC6920BSO-10A", "SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL"): ("C2880431", "E", ""),
    ("TLP2361", "OPTO-SMD-5_L3.7-W4.6-P1.27-LS7.0-BR"): ("C107626", "E", ""),
    ("12M", "Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm"): ("C9002", "B", "YXC X322512MSB4SI 12 MHz 20 pF, 3225-4P"),
    ("32,768kHz", "Crystal_SMD_EuroQuartz_EQ161-2Pin_3.2x1.5mm"): ("", "", "DNP"),
    ("YX-SMD9650", "BUZ-SMD_L9.6-W9.6-LS10.0-R"): ("C781888", "E", ""),
    # ---- JLCPCB-only variant: through-hole parts fitted by JLCPCB too ----------------
    ("RT8293AHZSP", "SOIC127P600X175-9N"): ("C116810", "E", "Richtek RT8293AHZSP, 340 kHz, pin-compatible with RT8293B"),
    ("LIS2MDLTR", "IIS2MDCTR"): ("C919695", "E", "ST LIS2MDLTR, same LGA-12 and registers as IIS2MDC"),
    ("VRB4812LD-50WR3", "Untitled"): ("C41355399", "E", "YLPTEC 50 W 2x1 brick, 36-75 V in, same pin positions as PRC60 (bottom side)"),
    ("B0512S-1WR3", "PWRM-TH_4P-L11.6-W6.0-P2.54"): ("C7465188", "E", "Mornsun-style B0512S-1WR3, drop-in for TBA 1-0512"),
    ("15u/5A", "L_APV_APH0850"): ("C5298372", "E", "Cenker FXL0840-150-M 8.8x8.2 mm, 5.5 A sat (RT8293A 5 V table: 15 uH)"),
    ("10u/6A", "L_APV_APH0850"): ("C5298371", "E", "Cenker FXL0840-100-M 8.8x8.2 mm, 8 A sat (RT8293A 3.3 V table: 10 uH)"),
    ("13k", "R_0603_1608Metric"): ("C22797", "B", ""),
    ("3n3", "C_0603_1608Metric"): ("C1613", "B", "Samsung CL10B332KB8NNNC 50V X7R"),
    ("KF2EDGV-7.62-2P", "CONN-TH_1720576"): ("C441364", "E", "Kefa, pins in the middle row of the PCV footprint, 1.6 mm holes"),
    ("KF2EDGV-3.81-7P", "PhoenixContact_MCV_1,5_7-G-3.81_1x07_P3.81mm_Vertical"): ("C441337", "E", "Kefa, 1.4 mm holes"),
    ("KF2EDGV-3.81-4P", "PhoenixContact_MCV_1,5_4-G-3.81_1x04_P3.81mm_Vertical"): ("C441334", "E", "Kefa, 1.4 mm holes"),
    ("KF2EDGV-3.81-3P", "PhoenixContact_MCV_1,5_3-G-3.81_1x03_P3.81mm_Vertical"): ("C441333", "E", "Kefa, 1.4 mm holes"),
    ("KF2EDGV-5.08-2P", "PhoenixContact_MSTBVA_2,5_2-G-5,08_1x02_P5.08mm_Vertical"): ("C441354", "E", "Kefa, 1.6 mm holes"),
    ("Conn_02x25_Odd_Even", "PinHeader_2x25_P2.54mm_Horizontal"): ("C42163078", "E", "HC-PZ254-13.8L-2x25PWA right-angle header"),
    ("Conn_01x06_Pin", "Tag-Connect_TC2030-IDC-FP_2x03_P1.27mm_Vertical"): ("", SELF, "pads only, no part"),
}

# ref -> (LCSC, class, note); wins over RULES
REF_OVERRIDES = {}

LCSC_URL = "https://www.lcsc.com/product-detail/{}.html"

# value / field changes made for JLCPCB on this branch (applied by `apply`, idempotent).
# "MPN*" sets "Manufacturer Part Number" and also "MPN" where a symbol uses that name;
# a key starting with "?" is only changed where the field already exists.
def _part(value, mpn, mfr, lcsc):
    return {"Value": value, "MPN*": mpn, "Manufacturer": mfr, "Datasheet": LCSC_URL.format(lcsc), "?Mouser": ""}

FIELD_CHANGES = {
    # 11k8 is Extended; 62k/12k gives 0.808 V * (1 + 62/12) = 4.98 V instead of 5.05 V
    "R122": {"Value": "12k"},
    # one 100 V 4.7 uF 1210 line instead of three 1210 lines (2u2/100V, 4u7/50V, 4u7/100V)
    "C1001": {"Value": "4u7/100V/X7S"},
    "C1002": {"Value": "4u7/100V/X7S"},
    "C201": {"Value": "4u7/100V/X7S", "Manufacturer Part Number": "C3225X7S2A475K200AB", "Manufacturer": "TDK"},
    # Basic 12 MHz crystal (CL 20 pF) -> load caps 2 x (20 - ~4 pF stray) = 33 pF
    "Y341": {"Manufacturer Part Number": "X322512MSB4SI", "Manufacturer": "YXC"},
    "C341": {"Value": "33p", "Manufacturer Part Number": "0402CG330J500NT", "Manufacturer": "FH"},
    "C342": {"Value": "33p", "Manufacturer Part Number": "0402CG330J500NT", "Manufacturer": "FH"},
    # RT8293B (1.2 MHz, not stocked) -> RT8293A (340 kHz): values from the RT8293A Table 1
    # (5 V: Rc 20k, Cc 3.3 nF, L 15 uH; 3.3 V: Rc 13k, Cc 3.3 nF, L 10 uH; dividers unchanged)
    "IC111": _part("RT8293AHZSP", "RT8293AHZSP", "Richtek", "C116810"),
    "IC131": _part("RT8293AHZSP", "RT8293AHZSP", "Richtek", "C116810"),
    "R112": {"Value": "20k"},
    "C115": {"Value": "3n3"},
    "R132": {"Value": "13k"},
    "C135": {"Value": "3n3"},
    "L121": {"Value": "15u/5A", "MPN*": "FXL0840-150-M", "Manufacturer": "Cenker", "Datasheet": LCSC_URL.format("C5298372")},
    "L141": {"Value": "10u/6A", "MPN*": "FXL0840-100-M", "Manufacturer": "Cenker", "Datasheet": LCSC_URL.format("C5298371")},
    # IIS2MDC (not stocked) -> LIS2MDL, same package, pinout and register map
    "IC421": _part("LIS2MDLTR", "LIS2MDLTR", "STMicroelectronics", "C919695"),
    # PRC60-48-S12 -> 50 W 2"x1" brick, same hole positions and functions, CTRL open = on
    "U101": _part("VRB4812LD-50WR3", "VRB4812LD-50WR3", "YLPTEC", "C41355399"),
    "U1001": _part("B0512S-1WR3", "B0512S-1WR3", "Mornsun", "C7465188"),
    # Phoenix headers -> Kefa KF2EDGV (same pitch and pin positions; plugs: KF2EDGK)
    "CN1": _part("KF2EDGV-7.62-2P", "KF2EDGV-7.62-2P", "Cixi Kefa", "C441364"),
    "CN2": _part("KF2EDGV-3.81-7P", "KF2EDGV-3.81-7P", "Cixi Kefa", "C441337"),
    "J1": _part("KF2EDGV-3.81-4P", "KF2EDGV-3.81-4P", "Cixi Kefa", "C441334"),
    "J1102": _part("KF2EDGV-3.81-3P", "KF2EDGV-3.81-3P", "Cixi Kefa", "C441333"),
    "J1101": _part("KF2EDGV-5.08-2P", "KF2EDGV-5.08-2P", "Cixi Kefa", "C441354"),
    "J2": {"MPN*": "HC-PZ254-13.8L-2x25PWA", "Manufacturer": "HC", "?Mouser": ""},
    "J3": {"MPN*": "HC-PZ254-13.8L-2x25PWA", "Manufacturer": "HC", "?Mouser": ""},
}

PROJECT = "MainBoard"


def sheets(top=PROJECT + ".kicad_sch", seen=None):
    """Sheet files reachable from the root sheet (stale sheets in the folder are skipped)."""
    seen = [] if seen is None else seen
    if top in seen:
        return seen
    seen.append(top)
    text = open(os.path.join(ROOT, top), encoding="utf-8").read()
    for child in re.findall(r'\(property "Sheetfile" "([^"]+)"', text):
        sheets(child, seen)
    return seen


def lookup(ref, value, footprint):
    if ref in REF_OVERRIDES:
        return REF_OVERRIDES[ref]
    fp = footprint.split(":")[-1]
    return RULES.get((value, fp))


# ---------------------------------------------------------------------------------
# schematic editing (text level, keeps CRLF and the KiCad layout of the file)
# ---------------------------------------------------------------------------------
PROP_RE = re.compile(r'^\t\t\(property "([^"]*)" "((?:[^"\\]|\\.)*)"', re.M)


def symbol_blocks(text, nl):
    """Yield (start, end) of every top-level placed symbol block."""
    start_tok = "\t(symbol" + nl
    end_tok = nl + "\t)" + nl
    pos = 0
    while True:
        s = text.find(nl + start_tok, pos)
        if s < 0:
            return
        s += len(nl)
        e = text.find(end_tok, s)
        yield s, e + len(end_tok)
        pos = e


def prop_span(block, name):
    m = re.search(r'^\t\t\(property "' + re.escape(name) + r'" ', block, re.M)
    if not m:
        return None
    # property block ends at the first line that is exactly "\t\t)"
    end = re.compile(r"^\t\t\)(?=\r?\n)", re.M).search(block, m.end())
    return m.start(), end.end()


def set_prop(block, name, value, nl):
    sp = prop_span(block, name)
    val = value.replace('"', '\\"')
    if sp:
        s, e = sp
        head = re.match(r'(\t\t\(property "[^"]*" )"((?:[^"\\]|\\.)*)"', block[s:e])
        return block[:s] + head.group(1) + '"' + val + '"' + block[s + head.end():]
    # new hidden field cloned from the Footprint field (which is hidden in this project)
    fs, fe = prop_span(block, "Footprint")
    tmpl = block[fs:fe]
    tmpl = re.sub(r'^(\t\t\(property )"Footprint" "(?:[^"\\]|\\.)*"', lambda m: m.group(1) + '"' + name + '" "' + val + '"', tmpl)
    if "(hide yes)" not in tmpl:
        tmpl = tmpl.replace("\t\t\t(show_name no)", "\t\t\t(hide yes)" + nl + "\t\t\t(show_name no)", 1)
    # insert after the last property block
    last = None
    for m in PROP_RE.finditer(block):
        last = m
    ls, le = prop_span(block, last.group(1))
    return block[:le] + nl + tmpl + block[le:]


def block_refs(block):
    """References of this symbol in the current project only (some sheets still carry
    instance data from the robot-controller project they were copied from)."""
    refs = set()
    for seg in block.split('(project "')[1:]:
        if seg.startswith(PROJECT + '"'):
            refs |= set(re.findall(r'\(reference "([^"]+)"\)', seg))
    return {r for r in refs if not r.startswith("#")}


def apply():
    changed = 0
    missing = []
    for sh in sheets():
        path = os.path.join(ROOT, sh)
        raw = open(path, "rb").read().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        out, last = [], 0
        for s, e in symbol_blocks(raw, nl):
            block = raw[s:e]
            refs = block_refs(block)
            if not refs or 'lib_id "power:' in block:
                continue
            new = block
            for ref in sorted(refs):
                for k, v in FIELD_CHANGES.get(ref, {}).items():
                    if k == "MPN*":
                        has_mpn = prop_span(new, "MPN") is not None
                        if prop_span(new, "Manufacturer Part Number") or not has_mpn:
                            new = set_prop(new, "Manufacturer Part Number", v, nl)
                        if has_mpn:
                            new = set_prop(new, "MPN", v, nl)
                    elif k.startswith("?"):
                        if prop_span(new, k[1:]):
                            new = set_prop(new, k[1:], v, nl)
                    else:
                        new = set_prop(new, k, v, nl)
            vm = re.search(r'\(property "Value" "((?:[^"\\]|\\.)*)"', new)
            fm = re.search(r'\(property "Footprint" "((?:[^"\\]|\\.)*)"', new)
            ref0 = sorted(refs)[0]
            hit = lookup(ref0, vm.group(1) if vm else "", fm.group(1) if fm else "")
            if hit is None:
                if fm and fm.group(1):
                    missing.append((sh, ",".join(sorted(refs)), vm.group(1) if vm else "", fm.group(1)))
            else:
                lcsc, cls, _ = hit
                new = set_prop(new, "LCSC", lcsc, nl)
                new = set_prop(new, "JLCPCB", SELF if cls == SELF else "", nl)
            if new != block:
                out.append(raw[last:s] + new)
                last = e
                changed += 1
        if out:
            out.append(raw[last:])
            open(path, "wb").write("".join(out).encode("utf-8"))
    print(f"updated {changed} symbol blocks")
    for m in missing:
        print("no rule:", *[x.encode("ascii", "replace").decode() for x in m])


# ---------------------------------------------------------------------------------
# outputs
# ---------------------------------------------------------------------------------
def kicad_cli():
    for c in (os.environ.get("KICAD_CLI"), r"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe", "kicad-cli"):
        if c and (os.path.exists(c) or c == "kicad-cli"):
            return c


def run(*args):
    subprocess.run([kicad_cli(), *args], check=True, cwd=ROOT, stdout=subprocess.DEVNULL)


def export():
    os.makedirs(OUT, exist_ok=True)
    tmp = os.path.join(OUT, "_tmp")
    os.makedirs(tmp, exist_ok=True)
    bom_raw = os.path.join(tmp, "bom.csv")
    run("sch", "export", "bom", "MainBoard.kicad_sch", "-o", bom_raw, "--fields",
        "Reference,Value,Footprint,DNP,LCSC,JLCPCB", "--labels", "Ref,Value,Footprint,DNP,LCSC,JLCPCB")
    pos_raw = os.path.join(tmp, "pos.csv")
    run("pcb", "export", "pos", "MainBoard.kicad_pcb", "-o", pos_raw, "--format", "csv", "--units", "mm",
        "--side", "both", "--exclude-dnp")
    rows = list(csv.DictReader(open(bom_raw, encoding="utf-8")))
    pos = {r["Ref"]: r for r in csv.DictReader(open(pos_raw, encoding="utf-8"))}

    jlc, own, groups = [], [], {}
    for r in rows:
        if r["DNP"]:
            continue
        if r["JLCPCB"] == SELF or not r["LCSC"]:
            own.append(r)
            continue
        jlc.append(r)
        # one line per LCSC number (JLCPCB charges and loads per unique part)
        groups.setdefault(r["LCSC"], []).append(r)

    def refkey(x):
        m = re.match(r"([A-Za-z]+)(\d+)", x)
        return (m.group(1), int(m.group(2))) if m else (x, 0)

    with open(os.path.join(OUT, "BOM-JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for lcsc, rs in sorted(groups.items(), key=lambda kv: min(refkey(r["Ref"]) for r in kv[1])):
            vals = sorted({r["Value"] for r in rs}, key=lambda v: -sum(r["Value"] == v for r in rs))
            fp = rs[0]["Footprint"].split(":")[-1]
            w.writerow([" / ".join(vals), ",".join(sorted((r["Ref"] for r in rs), key=refkey)), fp, lcsc])

    with open(os.path.join(OUT, "CPL-JLCPCB.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in sorted(jlc, key=lambda r: refkey(r["Ref"])):
            p = pos.get(r["Ref"])
            if not p:
                print("no position for", r["Ref"])
                continue
            w.writerow([r["Ref"], f'{float(p["PosX"]):.4f}mm', f'{float(p["PosY"]):.4f}mm',
                        "Top" if p["Side"] == "top" else "Bottom", f'{float(p["Rot"]):.0f}'])

    with open(os.path.join(OUT, "self-fit.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Ref", "Value", "Footprint", "LCSC (if any)"])
        for r in sorted(own, key=lambda r: refkey(r["Ref"])):
            w.writerow([r["Ref"], r["Value"], r["Footprint"].split(":")[-1], r["LCSC"]])

    gdir = os.path.join(tmp, "gerber")
    os.makedirs(gdir, exist_ok=True)
    run("pcb", "export", "gerbers", "MainBoard.kicad_pcb", "-o", gdir + os.sep, "--layers",
        "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts",
        "--no-x2", "--subtract-soldermask")  # absolute origin, same as the CPL and the drill files
    run("pcb", "export", "drill", "MainBoard.kicad_pcb", "-o", gdir + os.sep, "--format", "excellon",
        "--drill-origin", "absolute", "--excellon-units", "mm", "--excellon-separate-th", "--generate-map",
        "--map-format", "gerberx2")
    with zipfile.ZipFile(os.path.join(OUT, "MainBoard-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        for fn in sorted(os.listdir(gdir)):
            z.write(os.path.join(gdir, fn), fn)
    import shutil
    shutil.rmtree(tmp)
    print(f"JLCPCB BOM: {len(groups)} lines / {len(jlc)} parts; self-fit: {len(own)} parts")


if __name__ == "__main__":
    {"apply": apply, "export": export}[sys.argv[1] if len(sys.argv) > 1 else "export"]()
