"""Footprint -> (category, package body area mm2, mass g, mass source).

Body area = nominal package body (L x W) from the footprint name / JEDEC outline,
not the courtyard. Masses: 'ds' = datasheet in the repo, 'typ' = typical
package mass from manufacturers' package-weight tables (estimate).
"""

# category codes
#   R       chip resistor            C   MLCC              L   inductor / ferrite
#   D       diode (Si die)           Q   transistor/MOSFET (Si die)
#   IC      integrated circuit       MOD power module (DC/DC brick, SIP)
#   X       crystal                  F   fuse / PPTC       BZ  buzzer
#   CONN    connector

FP = {
    # passives ---------------------------------------------------------------
    "R_0603_1608Metric":  ("R", 1.6 * 0.8, 0.002, "typ"),
    "R_0805_2012Metric":  ("R", 2.0 * 1.25, 0.005, "typ"),
    "R_1206_3216Metric":  ("R", 3.2 * 1.6, 0.010, "typ"),
    "C_0402_1005Metric":  ("C", 1.0 * 0.5, 0.001, "typ"),
    "C_0603_1608Metric":  ("C", 1.6 * 0.8, 0.005, "typ"),
    "C_0805_2012Metric":  ("C", 2.0 * 1.25, 0.012, "typ"),
    "C_1206_3216Metric":  ("C", 3.2 * 1.6, 0.025, "typ"),
    "C_1210_3225Metric":  ("C", 3.2 * 2.5, 0.050, "typ"),
    "L_0603_1608Metric":  ("L", 1.6 * 0.8, 0.004, "typ"),
    "L_1210_3225Metric":  ("L", 3.2 * 2.5, 0.040, "typ"),
    "L_APV_APH0850":      ("L", 8.5 * 8.0, 1.70, "typ"),   # 8.5x8x5 mm moulded power inductor
    "L_APV_APH0650":      ("L", 7.0 * 6.6, 1.00, "typ"),
    "PPTC_1206_3216Metric": ("F", 3.2 * 1.6, 0.020, "typ"),
    "FUSE-SMD_L6.1-W2.6": ("F", 6.1 * 2.6, 0.080, "typ"),
    "Crystal_SMD_Abracon_ABM8G-4Pin_3.2x2.5mm": ("X", 3.2 * 2.5, 0.030, "typ"),
    "Crystal_SMD_EuroQuartz_EQ161-2Pin_3.2x1.5mm": ("X", 3.2 * 1.5, 0.020, "typ"),
    "BUZ-SMD_L9.6-W9.6-LS10.0-R": ("BZ", 9.6 * 9.6, 1.00, "typ"),
    # discretes ------------------------------------------------------------
    "D_SMF":        ("D", 2.8 * 1.8, 0.015, "typ"),
    "D_SOD-123":    ("D", 2.7 * 1.6, 0.010, "ds"),     # BZT52C datasheet 0.010 g
    "D_SMB":        ("D", 4.3 * 3.6, 0.093, "typ"),
    "D_SMC":        ("D", 6.9 * 5.9, 0.210, "typ"),
    "SOT-23":       ("D", 2.9 * 1.3, 0.008, "typ"),    # reassigned to Q below by ref
    "SOT-23-3":     ("D", 2.9 * 1.3, 0.008, "typ"),
    "SOT-323_SC-70": ("D", 2.0 * 1.25, 0.006, "typ"),
    "PG-TDSON-8_L5.0-W6.0-P1.27-BL-EP": ("Q", 5.15 * 6.15, 0.110, "typ"),
    # ICs ----------------------------------------------------------------
    "SOT-666":      ("IC", 1.6 * 1.2, 0.003, "typ"),
    "SOT-23-5":     ("IC", 2.9 * 1.6, 0.014, "typ"),
    "SOT-223-3_L6.5-W3.4-P2.30-LS7.0-BR": ("IC", 6.5 * 3.5, 0.120, "typ"),
    "SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL": ("IC", 4.9 * 3.9, 0.075, "typ"),
    "SOIC127P600X175-9N": ("IC", 4.9 * 3.9, 0.080, "typ"),
    "SOIC-14_3.9x8.7mm_P1.27mm": ("IC", 8.65 * 3.9, 0.120, "typ"),
    "SOIC-16W_7.5x10.3mm_P1.27mm": ("IC", 10.3 * 7.5, 0.420, "typ"),
    "PowerSSO-16-1EP_3.9x4.9mm_P0.5mm_EP2.5x3.61mm": ("IC", 4.9 * 3.9, 0.075, "typ"),
    "LQFP-144_20x20mm_P0.5mm": ("IC", 20.0 * 20.0, 1.30, "typ"),
    "LSM6DS3USTR":  ("IC", 2.5 * 3.0, 0.012, "typ"),   # LGA-14L 2.5x3
    "IIS2MDCTR":    ("IC", 2.0 * 2.0, 0.005, "typ"),   # LGA-12 2x2
    "BMP581":       ("IC", 2.0 * 2.0, 0.005, "typ"),   # LGA-10 2x2
    "OPTO-SMD-5_L3.7-W4.6-P1.27-LS7.0-BR": ("IC", 3.7 * 4.55, 0.080, "typ"),  # TLP2361 SO6(5)
    "SOP-4_L4.3-W4.4-P2.54-LS7.0-BL": ("IC", 4.3 * 4.4, 0.100, "typ"),        # AQY210 SOP4
    # modules --------------------------------------------------------------
    "PWRM-TH_4P-L11.6-W6.0-P2.54": ("MOD", 11.68 * 6.0, 1.60, "ds"),  # Traco TBA 1-0512, 1.6 g
    "Untitled":     ("MOD", None, 37.6, "ds"),          # CUI PRC60 brick, 37.6 g (area = courtyard)
    # connectors ----------------------------------------------------------
    "PhoenixContact_MCV_1,5_3-G-3.81_1x03_P3.81mm_Vertical": ("CONN", None, 0.80, "ds"),
    "PhoenixContact_MCV_1,5_4-G-3.81_1x04_P3.81mm_Vertical": ("CONN", None, 1.259, "ds"),
    "PhoenixContact_MCV_1,5_7-G-3.81_1x07_P3.81mm_Vertical": ("CONN", None, 1.97, "ds"),
    "PhoenixContact_MSTBVA_2,5_2-G-5,08_1x02_P5.08mm_Vertical": ("CONN", None, 1.364, "ds"),
    "CONN-TH_1720576": ("CONN", None, 5.0, "ds"),
    "USB_C_Receptacle_GCT_USB4110-GF-A": ("CONN", None, 0.55, "typ"),
    "PinHeader_2x25_P2.54mm_Horizontal": ("CONN", None, 4.0, "typ"),
    "Tag-Connect_TC2030-IDC-FP_2x03_P1.27mm_Vertical": ("CONN", None, 0.30, "typ"),
}

# SOT-23 parts that are transistors (by reference prefix Q)
# IC identification by value for the detailed model
BARE_BOARD_KG_PER_M2 = 3.1   # 1.6 mm 4-layer FR-4 incl. copper + mask (typ 3.0-3.2 kg/m2)
SOLDER_G = 1.5               # SAC paste after reflow + THT solder joints (estimate)
