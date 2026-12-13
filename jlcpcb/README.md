# JLCPCB assembly (branch `jlcpcb`)

Files for ordering the main board as a **JLCPCB-only build**: every part is stocked by LCSC and fitted by JLCPCB. The only exception is J361, the Tag-Connect footprint, which is pads only.

| File | Use |
|---|---|
| `MainBoard-gerbers.zip` | Gerbers + Excellon drill, 4 layers, absolute origin |
| `BOM-JLCPCB.csv` | Assembly BOM, one line per LCSC part (95 lines, 596 parts) |
| `CPL-JLCPCB.csv` | Placement file; all parts on top except U101 (Bottom, THT) and D1106/D1206/D1306/D1406 (Bottom, SOD-123) |
| `self-fit.csv` | Parts JLCPCB does not fit (only J361, no part) |

Regenerate after any schematic or layout change:

```
python scripts/jlcpcb.py apply    # writes LCSC / JLCPCB fields and the value changes into the sheets
                                  # then sync the PCB (F8 in pcbnew), ERC + DRC
python scripts/jlcpcb.py export   # rewrites the files above
```

The part choices live in `scripts/jlcpcb.py` (`RULES`, `FIELD_CHANGES`), with a note per line.
Every symbol has an `LCSC` field. A `JLCPCB` field set to `self-fit` keeps that part out of the JLCPCB files.

State after the changes below: ERC 0, DRC 0, unconnected 0, schematic parity 0.

## Order settings

- **PCB:**
  - 4 layers, 150 × 150 mm, 1.6 mm.
  - Green is the only colour Economic 4-layer offers.
- **Assembly, 2 to 50 boards:** use **Economic**.
  - Economic only assembles one side (top), so the bottom parts are not fitted:
    - U101: untick it in JLCPCB's BOM check, or delete its line from both CSV files.
    - D1106/D1206/D1306/D1406 (1N4148W, SOD-123): delete their four rows from the CPL. They stay in the shared 1N4148W BOM line.
  - Order U101 (C41355399) and 4 × 1N4148W (C81598) in the same order as loose parts.
  - Hand work: U101's 6 pins and the four SOD-123 diodes (8 joints), all on the bottom.
- **Assembly, more than 50 boards, or no hand work at all:** use **Standard**, double-sided. JLCPCB machine-places D1106–D1406 on the bottom and hand-solders U101. The bottom side is already paid for by U101, so the diodes add no setup cost.
- **Board meets Economic's limits:**
  - Smallest part is 0402 (C341/C342).
  - Finest pitch is 0.5 mm (LQFP-144, LGA sensors).
- **X-ray:** worth ticking, since the LGA sensors (ASM330LHH, LIS2MDL, BMP581) cannot be inspected optically.
- **Check the rotation of every IC, diode and polarised part in JLCPCB's placement preview.**
  - The CPL carries KiCad's raw rotation.
  - EasyEDA-derived footprints usually match. KiCad-library ones (SOT-23, SOIC, LQFP) are often off by 90° or 180°.
- **CN1 (KF2EDGV-7.62-2P):** the footprint keeps three hole rows from the Phoenix part. Add this order remark: "CN1: fit on the holes at y = 159.4 / 164.5 mm". The third row overlaps L101/C101 for one orientation of the Kefa body.
- **Mating plugs:** buy them from the same maker (Kefa KF2EDGK-3.81 / -5.08 / -7.62). Do not count on Phoenix plugs fitting the clones.

## Cost (LCSC/JLCPCB prices and stock checked 2026-12-13)

The **parts** and **fee** figures are live prices from JLCPCB's parts API and its [assembly price page](https://jlcpcb.com/help/article/pcb-assembly-price) (updated 2026-10-22).

PCB fab, shipping and customs are **estimates**, so check them in the JLCPCB cart:
- **PCB fab:** JLCPCB's last published 4-layer rate is $70.6/m² ([2024](https://jlcpcb.com/blog/special-discount-on-quality-4-layers-pcbs)). The [Aug 2026 adjustment](https://jlcpcb.com/news/jlcpcb-fr4-pcb-price-adjustment-august2026) gives no figures.
- **Shipping:** DHL to CZ, by weight.
- **Customs clearance:** DHL charges about 2 % of the taxes, minimum about €15 ([EU customs FAQ](https://jlcpcb.com/help/article/eu-customs-reform-faq)).
- **Import duty** on assembled boards (0–3 %) is not included.

The table predates the four 1N4148W diodes D1106–D1406 (section 3 below). They join an existing Basic line (C81598, about $0.01 each) and add 8 SMT joints per board on Standard, so the totals move by cents.

3 boards means 5 PCBs made (JLCPCB minimum) with 3 assembled. Parts are bought at the order quantity plus JLCPCB's attrition and minimum lots (e.g. 20 for Basic resistors).

| USD | 3 Economic + U101 by us | 3 Standard | 10 Economic + U101 by us | 10 Standard | 100 Standard |
|---|---:|---:|---:|---:|---:|
| Parts fitted by JLCPCB (incl. attrition/min. lots) | 237.53 | 287.83 | 669.22 | 828.55 | 6 635.09 |
| — of which attrition/min. lot surplus | 9.26 | 9.26 | 7.37 | 7.37 | 5.72 |
| U101 brick bought loose | 50.30 | — | 159.33 | — | — |
| Part feeder fees | 128.94 (42 Extended × 3.07) | 145.35 (95 lines × 1.53) | 128.94 | 145.35 | 145.35 |
| Setup + stencil | 9.71 | 67.54 (double-sided) | 9.71 | 67.54 | 67.54 |
| SMT joints (1 667/board) | 8.00 | 8.00 | 26.67 | 26.67 | 266.72 |
| THT joints, hand-solder fee, fixtures | 10.32 | 27.04 | 26.05 | 43.45 | 254.52 |
| Packing | — | 0.51 | — | 0.51 | 0.51 |
| X-ray (optional) | 4.92 | 4.92 | 16.40 | 16.40 | 49.00 |
| PCB fab *(estimate)* | 30 | 30 | 45 | 45 | 175 |
| Shipping to CZ *(estimate)* | 30 | 30 | 45 | 45 | 160 |
| **Subtotal** | **509.72** | **601.19** | **1 126.32** | **1 218.47** | **7 753.73** |
| Import VAT 21 % (reclaimable for a VAT payer) | 107.04 | 126.25 | 236.53 | 255.88 | 1 628.28 |
| DHL customs clearance *(estimate)* | 17.50 | 17.50 | 17.50 | 17.50 | 32.57 |
| **Total** | **634.27** | **744.94** | **1 380.34** | **1 491.85** | **9 414.58** |
| **Per board, excl. VAT** | **169.91** | **200.40** | **112.63** | **121.85** | **77.54** |
| Per board, incl. VAT | 211.42 | 248.31 | 138.03 | 149.18 | 94.15 |

Where the parts money goes (per board at 10 / 100 boards):

| Part | Qty | 10 boards | 100 boards |
|---|---:|---:|---:|
| VRB4812LD-50WR3 brick (U101) | 1 | 15.93 | 13.23 |
| VND7050AJ high-side switch | 12 | 10.92 | 9.63 |
| STM32H723ZGT6 | 1 | 10.72 | 8.33 |
| BSC070N10LS5 MOSFET | 4 | 5.52 | 4.59 |
| CC6920BSO-10A current sensor | 4 | 5.22 | 4.55 |
| LIS2MDLTR | 1 | 4.29 | 3.40 |
| ASM330LHHTR | 1 | 3.92 | 3.10 |
| 1206L005/60WR PPTC | 8 | 2.54 | 1.88 |
| CA-IS2062W CAN | 1 | 2.38 | 1.78 |
| BMP581 | 1 | 1.94 | 1.43 |
| other 85 lines | | 21.47 | 14.43 |
| **Total** | | **82.85** | **66.35** |

### Stock (2026-12-13)

Enough stock for 3 or 10 boards, apart from these lines that sit close to the limit:

| Part | LCSC | Stock | 100 boards need |
|---|---|---:|---:|
| VRB4812LD-50WR3 | C41355399 | 22 | 100 |
| LIS2MDLTR | C919695 | 31 | 100 |
| YX-SMD9650 buzzer | C781888 | 30 | 100 |
| 0448012.MR fuse | C187550 | 306 | 400 |
| STM32H723ZGT6 | C730146 | 118 | 100 |
| FXL0840-150-M | C5298372 | 386 | 100 |

For 100 boards, pre-order the short lines through JLCPCB's "global sourcing" / parts pre-order. Unit prices then differ from the figures above.

## What changed on this branch

### 1. Basic-part and fee merges (first commit)

| Ref | Before | After | Why |
|---|---|---|---|
| R122 | 11k8 | 12k (Basic) | 0.8 V × (1 + 62k/12k) = 4.93 V (11k8 gave 5.0 V) |
| C1001, C1002 | 2u2/100V 1210 | 4u7/100V X7S 1210 | same part as C101/C102: one line instead of two |
| C201 | 4u7/50V 1210 | 4u7/100V X7S 1210 | same reason |
| Y341 | ABM8G-12.000MHZ-B4Y-T | YXC X322512MSB4SI, C9002 (Basic, 20 pF load) | Basic crystal |
| C341, C342 | 18 pF 0402 | 33 pF 0402 (Basic) | load caps for a 20 pF crystal |

Same value and footprint, with an LCSC part in place of the schematic MPN:
- **Inductors:** Cenker FXL08x0 molded inductors in place of the Pulse parts.
- **Diodes:** SS34C (D211), SMF6.0A, and Preferred BAT54S, BZT52C5V1 and SD103AW.
- **Ferrite beads:** BLM18PG121SN1D and GZ1608D601TF. L701 is a CBW322513U101T.
- **Capacitors:**
  - 470 nF switch-input caps → 25 V X7R.
  - 22 µF/16 V → 25 V X5R.

### 2. JLCPCB-only variant

| Ref | Before | After (LCSC) | Notes |
|---|---|---|---|
| IC111, IC131 | RT8293BHZSP (1.2 MHz) | **RT8293AHZSP** C116810 | same SOP-8 EP footprint and pinout, 0.8 V ref, 340 kHz |
| R112 / C115 (5 V comp.) | 33k / 2n2 | **20k / 3n3** | RT8293A datasheet Table 1, 12 V → 5 V |
| R132 / C135 (3.3 V comp.) | 22k / 2n2 | **13k / 3n3** | RT8293A Table 1, 12 V → 3.3 V |
| L121 (5 V) | 6u8/5A | **15u/5A** FXL0840-150-M C5298372 | same 8 × 8 mm footprint. Ripple 0.57 A at 340 kHz |
| L141 (3.3 V) | 4u7/6A | **10u/6A** FXL0840-100-M C5298371 | same footprint. Ripple 0.70 A |
| IC421 | IIS2MDCTR | **LIS2MDLTR** C919695 | same LGA-12, pinout and registers. Firmware unchanged; consumer temperature grade |
| U101 | CUI PRC60-48-S12 (60 W) | **YLPTEC VRB4812LD-50WR3** C41355399 (50 W) | same hole positions and pin functions. Footprint and symbol unchanged |
| U1001 | TBA 1-0512 | **B0512S-1WR3** C7465188 | drop-in THT module |
| CN1 | Phoenix PCV 5/2-G-7,62 | **Kefa KF2EDGV-7.62-2P** C441364 | 15 A rating is enough for the heaters (4 × 5 A max); holes 1.3 → 1.6 mm |
| CN2 | Phoenix MCV 1,5/7-G-3.81 | **KF2EDGV-3.81-7P** C441337 | holes 1.2 → 1.4 mm |
| J1 | Phoenix MCV 1,5/4-G-3.81 | **KF2EDGV-3.81-4P** C441334 | holes 1.2 → 1.4 mm |
| J11x2 (×4) | Phoenix MCV 1,5/3-G-3.81 | **KF2EDGV-3.81-3P** C441333 | holes 1.2 → 1.4 mm |
| J11x1 (×4) | Phoenix MSTBVA 2,5/2-G-5,08 | **KF2EDGV-5.08-2P** C441354 | holes 1.4 → 1.6 mm |
| J2, J3 | 2 × 25 header (no LCSC part) | HC-PZ254-13.8L-2x25PWA C42163078 | right-angle 2.54 mm, same footprint |

The Kefa pins are square: 0.8 mm on the 3.81 mm parts, 1.0 mm on the 5.08 and 7.62 mm parts. Their pin positions match the Phoenix footprints, so only the drill sizes in `VELION_VCU_Library.pretty` changed. Pad copper was kept, and DRC is clean. The Kefa bodies were checked against neighbouring courtyards in both orientations.

The 3D models still show the original parts. Their footprints and outlines are unchanged.

### 3. Review fixes ported from dev02 (53bbac4)

| Ref | Change | Why |
|---|---|---|
| JP211 | Bridged solder jumper on the bottom, between VBUS and the D211 anode | Cut it to stop USB VBUS back-feeding +5V, and +12V through the 12 V buck's body diode. Copper only, not in the BOM. |
| D1106, D1206, D1306, D1406 | 1N4148W (C81598) across R1n03, on the bottom | Gate turn-on current bypasses R1n03, so Q1n02's base-emitter junction stays under ~0.7 V reverse (VEBO 5 V). |

The front around each gate driver is full, so the diodes sit on the bottom, between the HOUT pours. This is why Economic assembly now needs them hand-soldered (see Order settings).

### RT8293A compensation

- The RT8293A has the same error amplifier as the B part: 0.8 V reference, GEA 940 µA/V, GCS 5.4 A/V.
- It switches at 340 kHz instead of 1.2 MHz.
- **Values:** taken from the datasheet's recommended-component table for 12 V in.
  - 5 V: R1 62k / R2 11.8k, Rc 20k, Cc 3.3 nF, L 15 µH.
  - 3.3 V: R1 75k / R2 24k, Rc 13k, Cc 3.3 nF, L 10 µH.
  - Cout 2 × 22 µF in the table. The board keeps its 3 × 22 µF, which lowers the crossover slightly.
- **R122:** kept at 12k, a Basic part, so 5 V comes out at about 4.93 V. If 5.0 V matters, go back to 11k8 (Extended, one more fee).
- **Cp:** C116/C136 (100 pF) stay. The table calls for none, and 100 pF puts a high-frequency pole well above crossover.
- **Bench check:** look at the 5 V and 3.3 V load-step response on the first boards.

### VRB4812LD-50WR3 on a 48 V lithium pack

| | Brick | 13S Li-ion (48 V) | 14S Li-ion |
|---|---|---|---|
| Max (4.2 V/cell) | 75 V continuous, 100 V surge (1 s) | 54.6 V ✔ | 58.8 V ✔ |
| Nominal (3.7 V/cell) | 48 V | 48.1 V | 51.8 V |
| Low end | start-up ≤ 36 V, runs from 36 V | 39 V at 3.0 V/cell ✔; 36.4 V at 2.8 V/cell (marginal) | 39.2 V at 2.8 V/cell ✔ |

- The pack's maximum voltage has a wide margin. Even 16S (67.2 V) fits.
- The weak end is a deeply discharged 13S pack: the 12 V rail drops out below about 36 V. That is about 2.8 V/cell, near most BMS cut-offs, so the board shuts down at about the same time the pack does.
- The old PRC60 ran down to 18 V.
- Other brick data:
  - 1 500 VDC isolation, so BAT± stays isolated.
  - No minimum load.
  - CTRL is positive logic and on when floating, the same as the PRC60. On our board CTRL is unconnected.

### Open point: brick input/output capacitance

The datasheet asks for about 100 µF on the input and 100 µF on the output at 12 V. Its EMC circuit uses 330 µF/100 V electrolytics.

The board has:
- **Input:** 2 × 4.7 µF/100 V ceramic (C101/C102) after L101 (6.8 µH). This is an undamped LC filter.
- **Output:** 5 × 10 µF/25 V ceramic (C105–C109).

Add footprints for a 100 µF/100 V electrolytic at U101 VIN and about 100 µF/25 V on +12 V on the next layout pass. The electrolytic's ESR also damps the input filter.

## Further fee cuts (not done, they change the layout)

On Economic, each line below removes one Extended fee ($3.07 per order).

| Change | Effect |
|---|---|
| C701/C702/C704 10 µF 1210 → 0805/1206 footprint | Basic C15850 (25 V) or C13585 (50 V) |
| L701 1210 ferrite → 0805 footprint | Basic GZ2012D101TF C1015 |
| C103/C104 2n2/2kV 1210 → 1n/2kV 1206 | same Basic part as C706 (C9196) |
| Q1/Q2 DTC123Y → MMBT3904 + 2 Basic resistors | removes the digital-transistor line |
