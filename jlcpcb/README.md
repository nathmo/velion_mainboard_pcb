# JLCPCB assembly (branch `jlcpcb`)

Files for ordering the main board as **JLCPCB Economic PCBA** (assembly on the top side only), plus the parts we solder ourselves.

| File | Use |
|---|---|
| `MainBoard-gerbers.zip` | Gerbers + Excellon drill, 4 layers, absolute origin |
| `BOM-JLCPCB.csv` | Assembly BOM, one line per LCSC part (84 lines, 574 parts) |
| `CPL-JLCPCB.csv` | Placement file for the same parts (top side only) |
| `self-fit.csv` | Parts JLCPCB does not fit: we buy and solder them (19 parts) |

Regenerate after any schematic or layout change:

```
python scripts/jlcpcb.py apply    # writes the LCSC / JLCPCB fields into the sheets
                                  # then sync the PCB (F8 in pcbnew), ERC + DRC
python scripts/jlcpcb.py export   # rewrites the files above
```

The part choices live in `scripts/jlcpcb.py` (`RULES`, `REF_OVERRIDES`, `FIELD_CHANGES`), with a note per line.
Every symbol now has an `LCSC` field. A `JLCPCB` field set to `self-fit` keeps that part out of the JLCPCB files.

## Order settings

- PCB: 4 layers, 150 × 150 mm, 1.6 mm, green (Economic 4-layer comes only in green).
- Assembly: **Economic**, top side, 2–50 boards. The board meets its limits: smallest part 0402 (C341/C342), finest pitch 0.5 mm (LQFP-144 and the LGA sensors), all SMD parts on the top. U101 is the only part on the bottom, and it is self-fit.
- **Check the rotation of every IC, diode and polarised part in JLCPCB's placement preview.** The CPL carries KiCad's raw rotation. Footprints that came from EasyEDA usually match, but KiCad-library footprints (SOT-23, SOIC, LQFP) are often off by 90° or 180° in JLCPCB's viewer.

## Cost (prices checked 2026-12-13, 5 boards)

| Item | Cost |
|---|---|
| Parts for 5 boards | ≈ $338 (≈ $68 per board) |
| Extended-part setup fee | 32 unique Extended parts × $3 ≈ $96 per order (JLCPCB pages also list $1.50, so check the live price) |
| Basic + Preferred parts | 52 lines, no setup fee on Economic |
| Economic setup | ≈ $8 per order |
| PCB, stencil, shipping, self-fit parts | not included |

The parts cost is mostly a few ICs: 12 × VND7050AJ ($13 per board), STM32H723 ($12), 4 × BSC070N10LS5 ($6), 4 × CC6920 ($6), ASM330LHH ($4.6) and BMP581 ($2.2).

Stock to watch (5 boards): STM32H723ZGT6 C730146 (118 in stock), BSC070N10LS5 C3278731 (989), CC6920BSO-10A C2880431 (963), buzzer C781888 (30), 0448012.MR C187550 (306), SMF13A C41376087 (3 430, 21 per board).

## What changed on this branch

**Value or part changes.** Each one replaces an Extended part with a Basic one, or merges two Extended lines into one:

| Ref | Before | After | Why |
|---|---|---|---|
| R122 | 11k8 | 12k (Basic) | 11k8 is Extended. 0.808 V × (1 + 62k/12k) = 4.98 V instead of 5.05 V |
| C1001, C1002 | 2u2/100V 1210 | 4u7/100V X7S 1210 | same part as C101/C102: one fee instead of two |
| C201 | 4u7/50V 1210 | 4u7/100V X7S 1210 | same reason |
| Y341 | ABM8G-12.000MHZ-B4Y-T (Extended) | YXC X322512MSB4SI, C9002 (Basic, 20 pF load, −40…85 °C) | Basic crystal |
| C341, C342 | 18 pF 0402 | 33 pF 0402 (Basic) | load caps for a 20 pF crystal: 2 × (20 − ~4 pF stray) |

**Same value and footprint, JLCPCB part instead of the MPN in the schematic:**

- **Inductors:**
  - L101/L121: FXL0840-6R8-M
  - L111/L131: FXL0630-1R0-M
  - L141: FXL0840-4R7-M

  These are molded parts of the same size; the Pulse parts are not at LCSC.
- **Diodes:**
  - D211 SK310 → SS34C (Preferred, SMC). It only OR-s 5 V.
  - SMF6V0A → SMF6.0A
  - BAT54S, BZT52C5V1, SD103AW → Preferred versions
  - STPS3H100U → C283521. The old LCSC code C32398 no longer exists.
- **Ferrite beads:**
  - FB7xx–FB9xx "100R" → BLM18PG121SN1D (120 Ω, Basic)
  - FB411/421/431 → GZ1608D601TF (Basic)
  - L701 (value was blank) → CBW322513U101T 1210, 100 Ω, 4 A
- **Capacitors:**
  - 470 nF switch-input caps → 25 V X7R (Basic). Those nets are clamped to 3.3 V.
  - 22 µF/16 V X7R → 25 V X5R (Basic). The original MPN was X5R too.
- The MPN and Manufacturer fields still name the original parts, except C201, C341, C342 and Y341. On this branch the `LCSC` field is the part that gets fitted.

ERC 0, DRC 0, unconnected 0 and schematic parity 0 after these changes.

## Parts we solder ourselves (`self-fit.csv`)

| Ref | Part | Why |
|---|---|---|
| U101 | CUI PRC60-48-S12 brick | not sold by LCSC; THT on the back |
| IC111, IC131 | RT8293BHZSP | LCSC has 3 pcs (C193379) |
| IC421 | IIS2MDCTR | LCSC has 1 pc (C2655002). LGA-12 2 × 2 mm: hot air + stencil |
| U1001 | TBA 1-0512 | THT module; LCSC drop-in B0512S-1WR3 C7465188 |
| CN1, CN2, J1, J11x1, J11x2 (×4 each) | Phoenix headers | THT; CN2 (1803471) is not at LCSC, J1102-type has 53 in stock |
| J2, J3 | 2 × 25 pin headers | THT |
| J361 | Tag-Connect pads | no part to fit |

IC111/IC131/IC421 sit among SMD parts and need paste. Order the stencil with the PCB, or have JLCPCB fit them from parts we send them ("consigned" parts) if hand soldering the LGA is a problem.

## Further fee cuts (not done, they change the layout)

Each line removes one Extended setup fee (~$3 per order).

| Change | Effect |
|---|---|
| C701/C702/C704 10 µF 1210 → 0805 or 1206 footprint | Basic C15850 (25 V) or C13585 (50 V) |
| L701 1210 ferrite → 0805 footprint | Basic GZ2012D101TF C1015 |
| C103/C104 2n2/2kV 1210 → 1n/2kV 1206 | same Basic part as C706 (C9196); halves the isolation-barrier capacitance |
| L141 4u7 → 6u8 (same footprint as L101/L121) | one inductor line fewer; lower ripple, check the RT8293B loop |
| Q1/Q2 DTC123Y → MMBT3904/S8050 + 2 Basic resistors | removes the digital-transistor line |

## JLCPCB-only variant (proposal)

What it would take to have JLCPCB fit everything except the THT parts:

| Today | JLCPCB-stocked replacement | Impact |
|---|---|---|
| RT8293BHZSP ×2 (1.2 MHz) | **RT8293AHZSP C116810** (5 469 in stock): same pinout, package and 0.8 V reference, 340 kHz | **Recommended.** Drop-in on the same footprint. Re-tune the compensation (R112/C115, R132/C135) from the RT8293A table. Inductor ripple rises to ~1.3 A (5 V) and ~1.5 A (3.3 V): keep the 6u8/4u7 parts, or go to 10 µH / 6u8 |
| | TPS5430DDAR C9864 (**Basic**, 36 V, 3 A, 500 kHz, internal compensation) | No setup fee and fewer parts, but a different pinout: new layout for both bucks, 1.221 V reference |
| IIS2MDCTR | LIS2MDLTR C919695 (same LGA-12, same pinout and registers, consumer grade, 31 in stock) | drop-in; firmware unchanged |
| PRC60-48-S12 60 W brick | Mornsun VRB4812LD-50WR3 C41355399 (50 W, 36–72 V in, 22 in stock) or TURB4812YMD-30WR3 C5441773 (30 W) | only if the 12 V budget fits 50 W or 30 W; new footprint, THT. Keeps BAT± isolated, unlike a non-isolated 48→12 V buck |
| TBA 1-0512 | B0512S-1WR3 C7465188 | drop-in, THT |
| Phoenix MCV 3.81 vertical (CN2, J1, J11x2) | Kefa KF2EDGV-3.81-nP (C441337 7P) / Degson 15EDGVC-3.81-0nP (C507011 3P) | same pitch and style; check the drill size against the Phoenix footprint. Plugs must be the same brand |
| Phoenix PCV 5/2-G-7,62 (CN1) | KF2EDGV-7.62-2P C441364 | **rated 15 A**, the Phoenix part 32 A: too low if the four heaters (4 × 5 A) run together. Keep Phoenix |
| Phoenix MSTBVA 5.08 (J11x1) | KF2EDGV-5.08-2P C441354 (15 A) | fine for 5 A heaters |

THT parts can be fitted by JLCPCB too (Economic does one-side THT), but each joint is charged. For a few boards, hand soldering the connectors is cheaper.
