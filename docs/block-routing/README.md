# Block routing reference

On 2026-12-10 every logical block of `MainBoard.kicad_pcb` was put in a KiCad group and all copper was removed (tracks, vias and copper zones), so the blocks can be re-placed on a wider board. The routing inside each block had already worked, so it is kept three ways:

1. **Branch `routingScratch`** (commit `f9b3d2d`, local only): the board, project and DRC rules exactly as they were before the copper was removed.
2. **`scripts/replay_block_routing.py`**: copies each block's internal copper from that snapshot onto the re-placed board, following the block wherever it was moved or rotated.
3. **This page**: how each block is routed, with pictures of every layer, in case a block has to be routed by hand again.

## Contents

- [Workflow after moving the blocks](#workflow-after-moving-the-blocks)
- [What changed on dev02](#what-changed-on-dev02)
- [Layer stack and power distribution](#layer-stack-and-power-distribution)
- [Net classes and custom rules](#net-classes-and-custom-rules)
- [How each block is routed](#how-each-block-is-routed)
- [Per-block copper (what the replay restores)](#per-block-copper-what-the-replay-restores)
- [Known defects in the snapshot](#known-defects-in-the-snapshot)
- [Routing method that worked, and lessons](#routing-method-that-worked-and-lessons)

## Workflow after moving the blocks

1. **Move blocks as whole groups.** Click a part to select its group, then move it (`M`) or rotate it (`R`).
   - Double-clicking enters a group, and parts moved one by one inside it no longer match the snapshot.
   - The replay then leaves out the copper touching those parts and reports them as "moved separately".
   - Nested groups are fine: moving `Heater outputs` moves all four channels and the gate supply together.
2. **Close the board in KiCad**, then replay:

   ```sh
   git show routingScratch:MainBoard.kicad_pcb > snap.kicad_pcb
   "C:/Program Files/KiCad/10.0/bin/python.exe" scripts/replay_block_routing.py \
       snap.kicad_pcb MainBoard.kicad_pcb MainBoard.kicad_pcb --fill
   ```

   - Add `--dry-run` to see the per-block report first.
   - Use `--only "Heater CH1 output,MCU"` or `--skip ...` to pick blocks.
   - Add `--planes` to also bring back the board-level planes (GND, +3.3V, +12V, BAT±, GND1) with their old outlines.
3. **Re-route between blocks and re-draw the planes** for the new board outline.

   The replay brings back short stubs where a trunk used to leave a block, and vias that dropped into a plane. DRC reports them as dangling until the trunks and planes are back.

A test on the regrouped board brought back 4 697 tracks, vias and pours. In place, DRC showed nothing beyond the snapshot's own defects (see [Known defects in the snapshot](#known-defects-in-the-snapshot)).

A second test rotated the whole `Heater inputs` group by 90°, moved `Heater outputs`, and replayed. The copper followed both groups correctly. The only new errors came from where the test dropped the group, on top of U101 and CN1.

## What changed on dev02

- **Groups.** There are 63 logical blocks, one KiCad group each, nested as listed in [`blocks.json`](blocks.json).
  - The groups are: IMU; `Input channels` (25 channel groups); the three PSUs; voltage measurement; USB-PD; MCU; CAN; drive enable; `Lights` (front/side/back, then one group per lamp driver); panel J1; buzzer; heater control; `Heater outputs`; `Heater inputs`.
  - The design-block groups `StepDown_VIN18V_VOUT5V3A_layout`, `StepDown_VIN18V_VOUT3V3_3A_layout` and `Isolated_CAN_layout` are kept, nested in their PSU and CAN groups.
  - The unnamed group that held all lamp parts was replaced by `Lights`.
  - Left ungrouped on purpose (edge-bound): CN1, CN2, J2, J3, H1–H6, FID1–FID6.
- **Rule areas** (lamp-driver and MCU `Breakout`, the buck keep-outs, `YCAP`) are now members of their block's group, so they move with it.
- **Heater split into two rectangles**, parked to the right of the board outline:
  - **`Heater outputs`**, about x 305–339, y 95–190. From top to bottom: the four channel output stages at an 18.3 mm pitch, each with its MSTBVA connector J1n01 on the right (HOUT on top), then the gate supply band (U1001 cluster rotated so its +5V side faces left, the VGO gate rail, and the BAT bus clamp D1001/C1001/C1002).
    - Each output stage holds the hall sensor U1n01 + C1n01/C1n02, the opto U1n02 + R1n01, the gate drive, the MOSFET, the fuse and the freewheel diode.
    - The logic side of each channel is the left edge: hall and opto logic pins, C1n01, C1n02 and R1n01. The BAT side is the right.
  - **`Heater inputs`**, about x 345–368, y 95–155. The four temperature-sensor front-ends at a 15 mm pitch, each with its MCV connector J1n02 on the left, pins VCC_S, DATA and GND from top to bottom.
  - **CH4 now uses exactly the CH1 layout.** It only differed because of the PRC60 pins next to it. Its routing is replayed from CH1 (`template` in `blocks.json`).
  - **Moved inside the channel:** C1n01 (hall VCC), C1n02 (ISENSE filter) and R1n01 (opto LED) used to sit in the sensor rows. They are now beside the hall and opto logic pins. These three parts and both connectors have no replayed copper; route them by hand. They are short F.Cu links.
- `Heater control (logic)` (LM339 U1002, Q1001 HEAT_ARM, Q1002 KILL, VTRIP divider) stays on the logic side near the MCU.

## Layer stack and power distribution

| Layer | Role for logic | Planes and pours in the snapshot |
|---|---|---|
| F.Cu | Components, short links, fan-outs | Local pours only: buck nodes `BK1_*`/`BK2_*`, heater power path `HTn_F_*`, lamp outputs `LMPnn_F_O0/O1`, U101 input filter `IN_A/B/C`, `P12_F_U101`, BAT feed `BATP_F_CN1*`/`BATM_F_*`, `VBUS_USB_TOP`, +3.3V and +5V near the bucks |
| In1.Cu | **Vertical** signals | `GND_I1` (GND, whole board, priority 1); BAT column `BATM_I1_W` (BAT−, x 177–187), `BATP_I1` (BAT+, x 187–210), `BATM_I1_BAND` (BAT− along the bottom edge); `GND1_I1` (isolated CAN ground, x 217–234, y 176–210) |
| In2.Cu | **Horizontal** signals | `P12_I2` (+12V, right half: x 200–290, y 90–186); `P33_I2` (+3.3V, under the MCU: x 201–241, y 114–165, cut into `P12_I2`); heater HOUT lanes `HT1/HT4_I2_HOUT`; `BATM_I2_UP` (BAT− at the bottom edge) |
| B.Cu | Overflow signals, U101 (PRC60, bottom side) | +12V under every lamp driver `LMPnn_B_12V`; heater `HTn_B_BATF/HOUT/TURN/END`; buck SW nodes `BK1_B_SW`/`BK2_B_SW`; `BATP_B_CN1S`; `VBUS_USB_BOTOM` |

| Net | How it is distributed |
|---|---|
| BAT+ / BAT− (48 V) | CN1 → F.Cu and B.Cu pours at CN1 → In1 BAT column planes → F.Cu pours in each heater channel (`HTn_F_BATP`). BAT− also runs along the bottom edge on In1 and In2. Isolation from logic: 4 mm on outer layers, 1 mm on inner layers. |
| +12V | U101 (isolated 48→12 V) → `P12_F_U101` → 1.2 mm tracks on In2 and B.Cu → `P12_I2` plane on the right half → lamp drivers via `LMPnn_B_12V` and via stitching; both bucks take their input from it. |
| +5V | IC111 buck → `+5V` pour (F.Cu and In1) → tracks; there is no +5V plane. |
| +3.3V | IC131 buck → F.Cu pour → `P33_I2` under the MCU, then tracks to the input array and the IMU. |
| GND | `GND_I1` covers the whole board; every decoupling cap has its own via to it. |
| GND1 | CAN isolated side only: `GND1_I1`. |

![F.Cu zones](img/power_F.png)
![In1.Cu zones](img/power_In1.png)
![In2.Cu zones](img/power_In2.png)
![B.Cu zones](img/power_B.png)

## Net classes and custom rules

| Class | Track (mm) | Clearance (mm) | Via (mm) | Nets |
|---|---|---|---|---|
| Default | 0.30 | 0.20 | 0.6/0.3 | everything else (signals mostly drawn at 0.25) |
| PWR_3A | 1.40 | 0.20 | 0.8/0.4 | +5V, +3.3V, buck SW nodes |
| PWR_12V | 2.80 | 0.25 | 0.9/0.45 | +12V |
| LAMP_OUT | 1.50 | 0.20 | 0.9/0.45 | lamp outputs `/*LightsControl/*OUT` |
| HEATER_10A | 3.00 | 0.50 | 1.0/0.5 | HOUT, VD, BATF, /BAT+, BAT− |
| BAT_48V | 1.00 | 0.60 | 0.9/0.45 | U101 input, C101/F101 |
| BAT_SIG | 0.40 | 0.30 | 0.8/0.4 | +VG, VGO, gate-drive nets Q1x01-B/C, D1x01-A1, U1x02-VO |
| HS_USB | 0.18 | 0.15 | 0.5/0.3 | USB_P/N (90 Ω pair) |

Custom rules in `MainBoard.kicad_dru`:
- `Allow_Neckdown_in_Breakout`: 0.15 mm inside the `Breakout` rule areas.
- The USB pair rules: 90 Ω, 0.9 mm to other nets, maximum uncoupled length.
- `IIS2MDCTR_fine_pitch`.
- `BAT_isolation_outer` (4 mm), `BAT_isolation_inner` (1 mm) and `BAT_isolation_ycap`.
- `gate_drive_HOUT`: 0.25 mm between HOUT and the gate-drive parts.

## How each block is routed

Each picture shows one layer per panel: F.Cu red, In1 orange, In2 green, B.Cu blue. Pads are grey, local pours are light, and dotted outlines are rule areas.

### Heater channel output (CH1, the same for CH2–CH4)

![Heater channel CH1](img/heater_channel_CH1.png)

- **The power path is all pours, not tracks.** HEATER_10A asks for 3 mm tracks, which don't fit between the TDSON pads; pours carry the current with less heat. The path runs:
  - `HTn_F_BATP` (BAT+ from the In1 plane through via arrays) → fuse F1n01;
  - → `HTn_F_BATF`, mirrored on B.Cu as `HTn_B_BATF` and stitched with 0.6/0.3 vias → hall U1n01 pins 1–2;
  - → `HTn_F_VD` → MOSFET Q1n03 drain pads 5–8;
  - → `HTn_F_HOUT` from source pads 1–3 → freewheel D1n02 and the connector.
- **Gate drive** on F.Cu at 0.30 mm: opto VO → R1n02 → Q1n01 → R1n03 → gate, with Q1n02 as the speed-up and D1n01 as the gate clamp. R1n04 to HOUT is allowed at 0.25 mm by `gate_drive_HOUT`.
- **+VG and VGO** are single nets shared by all four channels. They ran as vertical trunks along the BAT column on In1/In2 (0.40 mm), so the replay does not restore them. In the new rectangle, run them as one vertical trunk on the BAT side.
- **Logic side:** hall VCC/OUT/GND and opto LED pins are on the left. Their signals (`HEATn_ISENSE`, `HEATn_EN`, ENK) leave to the left only.
- **The HOUT run to the connector** used B.Cu/In2 lanes (`HTn_B_HOUT`, `HT1_I2_HOUT`), because the connectors sat on the bottom edge. With J1n01 now beside the MOSFET, extend `HTn_F_HOUT` to the connector on F.Cu, and add B.Cu with stitching if more current capacity is needed.

### Heater sensor input

The left part of the picture above.
- Protection chain on F.Cu at 0.25 mm, in three rows:
  - row 1: D1n03, D1n04, R1n06 (4R7 pulse), F1n02;
  - row 2: D1n05 (BAT54S clamp), R1n07/R1n08 (bias, 0.1 %), R1n09 (1k to `HEATn_TEMP`), C1n05;
  - row 3: C1n04, R1n05 (47R VCC_S feed), F1n03.
- GND through 0.8/0.4 vias at the TVS diodes, and +3.3V/+3.3VA on short In2 stubs.
- The connector moved next to the rows, so the old long VCC_S/DATA runs are gone. Route J1n02 → F1n02 / F1n03 by hand.

### Heater gate supply and control

![Heater column overview](img/heater_column.png)
![Heater control](img/heater_control.png)

- **U1001 (TBA 1-0512):**
  - C1003 sits on the +5V/Q1001 side and C1004 on the +VG/BAT+ side, on F.Cu.
  - The BAT+ and +VG arms were 0.40 mm on In1, moved off In2 on 2026-12-10 to free the top crossing.
  - The cluster was rotated −90° (logic pins left); the replay rotates its copper with it.
- **Gate rail VGO:** an F.Cu 0.30 mm chain R1002–R1004 → C1005 / D1002.
- **BAT bus clamp D1001/C1001/C1002:** has no own tracks; it sat on the CN1 BAT pours. Give it short wide links or pours between BAT+ and BAT− at the new place.
- **Heater control (logic):** F.Cu 0.25 mm around the LM339. The four ISENSE inputs come from the channels; `~HEAT_FAULT` is a wired-OR of all outputs into C1008, R1007 and the MCU; KILL goes to Q1002.

### Input channels (switch, PAS, analog: all 25 the same)

![Input channel 81x](img/input_channel_81x.png)
![Input array](img/input_array.png)

- One compact F.Cu cluster: FB_1 → D_1 (TVS) → R_2 series → D_2 clamp / C_1 / R_3 pull-down, with R_1 pull-up.
- GND through 0.8/0.4 or 0.9/0.45 vias at D_1 and C_1.
- The pull-up supply and the MCU signal leave through one 0.6/0.3 via each. The signal then runs In2 horizontally and In1 vertically toward U301.
- The array is two columns of 12–13 channels at about 7.5 mm pitch, with J3 on the left edge.

### Lamp drivers (VND7050, 12 identical) and their shared parts

![Lamp driver 51x](img/lamp_driver_51x.png)
![Lights overview](img/lights_overview.png)

- **Exposed pad:** stitched with a 3×4 array of 0.6/0.3 vias to the +12V pour `LMPnn_B_12V` on B.Cu.
- **Outputs:** OUT0/OUT1 go to F.Cu output pours `LMPnn_F_O0/O1`, then thick tracks (LAMP_OUT 1.5 mm) to J2. Those are inter-block and not replayed.
- **Control pins** (IN0/IN1, SEn, SEL, FaultRST, CS) fan out at 0.15 mm inside the driver's `Breakout` rule area to a row of 0.5/0.3 vias. They continue on In1, In2 or B.Cu to the shared column (50x/55x/60x: SEL resistors, sense clamp D_02, FaultRST pull-up).
- Snubbers R_4/C_4 and R_5/C_5 sit at the outputs on F.Cu.

### PSUs

![5V buck](img/psu_5v_buck.png)
![3V3 buck](img/psu_3v3_buck.png)
![12V isolated](img/psu_12v_isolated.png)

- **IC111 (5V) and IC131 (3V3)** are the two `StepDown_*` design blocks:
  - input cap → VIN → SW → inductor loop kept on F.Cu pours (`BKn_F_VIN`, `BKn_F_EP`, `BKn_F_GND*`);
  - the SW node is also on B.Cu (`BKn_B_SW`);
  - feedback at 0.25 mm on F.Cu/In1, away from SW; zone-fill keep-out rule areas inside each block;
  - +12V input comes from `P12_I2` through 0.6 mm In2 tracks; the outputs are F.Cu pours (`+5V` also on In1).
- **U101 (PRC60, bottom side):**
  - the input filter is a π of pours `IN_A_F101` → `IN_A_F` / `IN_B_F` / `IN_C_F` (BAT−);
  - the +12V output pour `P12_F_U101` leaves on 1.2 mm In2/B.Cu tracks;
  - the `YCAP` rule area covers the Y-capacitor gap.

### MCU, USB-PD, CAN, IMU and small blocks

![MCU](img/mcu.png)
![USB-PD](img/usb_pd.png)
![CAN](img/can_isolated.png)
![IMU](img/imu.png)

- **MCU U301 (LQFP144):** the largest block, 1 145 items.
  - Decoupling caps sit on F.Cu right at the VDD pins: one via to the `P33_I2` (+3.3V) plane and one to `GND_I1` per cap.
  - Signals escape on F.Cu at 0.20–0.25 mm to a via ring, then run X/Y: In2 horizontal, In1 vertical, B.Cu for overflow.
  - `Breakout` areas allow 0.15 mm next to the HSE crystal Y341 and at the bottom pin row. The crystals Y341 (HSE) and Y351 (LSE) sit on F.Cu right at their pins.
- **USB-PD:**
  - USB_P/N at 0.18 mm on F.Cu, as a 90 Ω pair kept 0.9 mm from other nets;
  - U201 (USBLC6) is flow-through, with its pins linked under the body;
  - VBUS pours on top and bottom, and a `Breakout` area at J201.
- **CAN (design block `Isolated_CAN_layout`):** the isolated side sits over `GND1_I1`, and the isolator gap stays free on all layers.
- **IMU:** three sensors on F.Cu at 0.25 mm. The IIS2MDCTR uses the fine-pitch rule. The I2C pull-ups R371/R372 belong to this group even though they are in the MCU sheet.

![Panel J1](img/panel_j1.png)
![Buzzer](img/buzzer.png)
![Drive enable](img/drive_enable.png)
![Voltage measurement](img/voltage_measurement.png)

## Per-block copper (what the replay restores)

Track length is in mm per layer, with the widths used in brackets. Counts are from `--report` on the regrouped board. Heater outputs and inputs leave out the connector and the three moved parts; see [What changed on dev02](#what-changed-on-dev02).

| Block (KiCad group) | Parts | Copper replayed: track length per layer, mm (widths) | Vias (dia/drill × n) | Local pours |
|---|---|---|---|---|
| IMU | 21: C411… | F 112 (0.19/0.20/0.25/0.30/0.50); In1 43 (0.25/0.50); In2 13 (0.25/0.50); B 6 (0.25) | 0.80/0.40×5, 0.60/0.30×22 | – |
| Input channels / Powertrain input 71x | 7: C711… | F 20 (0.25/0.30/0.50); In2 1 (0.50) | 0.80/0.40×2, 0.60/0.30×3 | – |
| Input channels / Powertrain input 72x | 7: C721… | F 19 (0.25/0.30/0.50); In1 1 (0.25/0.50) | 0.80/0.40×1, 0.60/0.30×3 | – |
| Input channels / Powertrain input 73x | C731, D731, D732, FB731, R732, R733 | F 19 (0.25/0.30/0.50); In1 3 (0.25/0.50) | 0.80/0.40×1, 0.60/0.30×4 | – |
| Input channels / Powertrain input 74x | 7: C741… | F 19 (0.25/0.30/0.50) | 0.80/0.40×2, 0.60/0.30×2 | – |
| Input channels / Powertrain input 75x | 7: C751… | F 18 (0.25/0.30/0.50) | 0.80/0.40×2, 0.60/0.30×3 | – |
| Input channels / Powertrain input 76x | C761, D761, D762, FB761, R762, R763 | F 19 (0.25/0.30) | 0.60/0.30×5 | – |
| Input channels / HMI-I input 80x | 7: C801… | F 23 (0.25/0.30/0.50/0.60); In2 6 (0.25/0.50) | 0.80/0.40×1, 0.60/0.30×4 | – |
| Input channels / HMI-I input 81x | 7: C811… | F 23 (0.25/0.30/0.50/0.60); In1 2 (0.50) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 82x | 7: C821… | F 20 (0.25/0.30/0.50/0.60) | 0.80/0.40×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 83x | 7: C831… | F 20 (0.20/0.25/0.30/0.50/0.60); In1 2 (0.60); In2 4 (0.25) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×3 | – |
| Input channels / HMI-I input 84x | 7: C841… | F 19 (0.25/0.30/0.50); In2 2 (0.25) | 0.80/0.40×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 85x | 7: C851… | F 21 (0.25/0.30/0.50/0.60); In1 5 (0.60) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 86x | 7: C861… | F 21 (0.25/0.30/0.50); In1 3 (0.50) | 0.80/0.40×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 87x | 7: C871… | F 21 (0.25/0.30/0.50/0.60); In1 1 (0.50); In2 4 (0.25) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×3 | – |
| Input channels / HMI-I input 88x | 7: C881… | F 16 (0.25/0.30/0.50) | 0.80/0.40×1, 0.60/0.30×2 | – |
| Input channels / HMI-I input 89x | 7: C891… | F 24 (0.20/0.25/0.30/0.50/0.60); In1 6 (0.60) | 0.80/0.40×1, 0.90/0.45×2, 0.60/0.30×3 | – |
| Input channels / HMI-I input 90x | 7: C901… | F 16 (0.25/0.30); In2 5 (0.25) | 0.60/0.30×3 | – |
| Input channels / HMI-II input 91x | 7: C911… | F 23 (0.25/0.30/0.50/0.60); In1 4 (0.50/0.60); In2 2 (0.25) | 0.80/0.40×1, 0.90/0.45×2, 0.60/0.30×3 | – |
| Input channels / HMI-II input 92x | 7: C921… | F 22 (0.25/0.30/0.50/0.60); In1 7 (0.50/0.60) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×2 | – |
| Input channels / HMI-II input 93x | 7: C931… | F 17 (0.25/0.30/0.50); In1 2 (0.50); In2 4 (0.25) | 0.80/0.40×1, 0.60/0.30×3 | – |
| Input channels / HMI-II input 94x | 7: C941… | F 19 (0.25/0.30/0.50/0.60); In1 3 (0.60) | 0.80/0.40×1, 0.90/0.45×1, 0.60/0.30×2 | – |
| Input channels / HMI-II input 95x | 7: C951… | F 18 (0.20/0.25/0.30/0.50); In1 1 (0.50); In2 1 (0.50) | 0.80/0.40×2, 0.60/0.30×3 | – |
| Input channels / HMI-II input 96x | 7: C961… | F 18 (0.25/0.30/0.50); In1 4 (0.50) | 0.80/0.40×3, 0.60/0.30×4 | – |
| Input channels / HMI-II input 97x | C971, D971, D972, FB971, R972, R973 | F 21 (0.25/0.30/0.50); In2 1 (0.25) | 0.80/0.40×1, 0.60/0.30×5 | – |
| Input channels / HMI-II input 98x | C981, D981, D982, FB981, R982, R983 | F 15 (0.25/0.30) | 0.60/0.30×3 | – |
| PSU 12V isolated (U101) | 12: C101… | F 8 (0.25/0.80/1.00); In2 46 (0.25/1.20); B 14 (1.20) | 0.60/0.30×9, 0.80/0.40×7 | GND_F_C105, IN_B_F, IN_C_F, P12_F_U101 |
| PSU 5V buck (IC111) | 17: C111… | F 62 (0.25/0.40/0.50/0.60/2.00/2.50); In1 39 (0.25/0.50); In2 23 (0.50/0.60); B 4 (0.60) | 0.60/0.30×28, 0.90/0.45×1, 0.80/0.40×4 | +5V, BK1_F_12V, BK1_F_EP, BK1_F_GNDC111, BK1_F_GNDC112, BK1_F_GNDOUT |
| PSU 3V3 buck (IC131) | 17: C131… | F 52 (0.25/0.40/0.60/1.50/2.00/2.50); In2 7 (0.25); B 4 (0.60) | 0.60/0.30×26, 0.90/0.45×1 | (unnamed), BK2_F_12V, BK2_F_EP, BK2_F_GNDCIN, BK2_F_GNDOUT, BK2_F_VIN |
| Voltage measurement | 7: D151… | F 22 (0.25/0.50); In1 1 (0.50); In2 2 (0.25) | 0.80/0.40×1, 0.60/0.30×2 | – |
| USB-PD | 19: C201… | F 121 (0.18/0.25/0.30/0.50); In1 63 (0.25/0.50); In2 43 (0.25/0.50); B 7 (0.20/0.25) | 0.80/0.40×4, 0.60/0.30×28, 0.50/0.30×4 | – |
| MCU | 48: C301… | F 386 (0.15/0.20/0.25/0.30/0.50); In1 378 (0.20/0.25/0.30/0.50); In2 328 (0.20/0.25); B 226 (0.20/0.25/0.50) | 0.80/0.40×32, 0.50/0.30×3, 0.60/0.30×133 | – |
| CAN isolated | 14: C701… | F 88 (0.25/0.30/0.50); In1 45 (0.25/0.50); In2 13 (0.25/0.50) | 0.60/0.30×22, 0.80/0.40×1 | – |
| Drive enable | R771, U771 | F 16 (0.25) | 0.60/0.30×4 | – |
| Lights / Front lights / Front lights shared 50x | 9: D501… | F 19 (0.20/0.25/0.30/0.50); In1 18 (0.25/0.50); In2 2 (0.20/0.25); B 16 (0.20/0.30) | 0.80/0.40×2, 0.60/0.30×6, 0.50/0.30×6 | – |
| Lights / Front lights / Lamp driver 51x | 9: C511… | F 34 (0.15/0.25/0.40/0.50/0.60); In1 3 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP51_B_12V |
| Lights / Front lights / Lamp driver 52x | 9: C521… | F 33 (0.15/0.25/0.40/0.50/0.60); In2 1 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP52_B_12V |
| Lights / Front lights / Lamp driver 53x | 9: C531… | F 37 (0.15/0.25/0.40/0.50/0.60) | 0.60/0.30×17, 0.50/0.30×5 | LMP53_B_12V |
| Lights / Front lights / Lamp driver 54x | 9: C541… | F 36 (0.15/0.25/0.40/0.50/0.60); In1 1 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP54_B_12V |
| Lights / Side lights / Side lights shared 55x | 9: D551… | F 23 (0.20/0.25/0.30/0.50); In1 20 (0.25/0.50); In2 8 (0.20/0.25/0.50); B 5 (0.20/0.30) | 0.80/0.40×2, 0.60/0.30×8, 0.50/0.30×7 | – |
| Lights / Side lights / Lamp driver 56x | 9: C561… | F 34 (0.15/0.25/0.40/0.50/0.60); In2 1 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP56_B_12V |
| Lights / Side lights / Lamp driver 57x | 9: C571… | F 35 (0.15/0.25/0.40/0.50/0.60); B 1 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP57_B_12V |
| Lights / Back lights / Back lights shared 60x | 9: D601… | F 24 (0.20/0.25/0.30/0.50); In1 2 (0.25); In2 16 (0.20/0.25/0.50); B 8 (0.20/0.30) | 0.80/0.40×2, 0.60/0.30×6, 0.50/0.30×6 | – |
| Lights / Back lights / Lamp driver 61x | 9: C611… | F 34 (0.15/0.25/0.40/0.50/0.60); In2 1 (0.25) | 0.60/0.30×16, 0.50/0.30×5 | LMP61_B_12V |
| Lights / Back lights / Lamp driver 62x | 9: C621… | F 32 (0.15/0.25/0.50/0.60); In2 3 (0.25) | 0.60/0.30×15, 0.50/0.30×5 | LMP62_B_12V |
| Lights / Back lights / Lamp driver 63x | 9: C631… | F 34 (0.15/0.25/0.40/0.50/0.60) | 0.60/0.30×15, 0.50/0.30×5 | LMP63_B_12V |
| Lights / Back lights / Lamp driver 64x | 9: C641… | F 33 (0.15/0.25/0.40/0.50/0.60); In1 7 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP64_B_12V |
| Lights / Back lights / Lamp driver 65x | 9: C651… | F 34 (0.15/0.25/0.40/0.50/0.60); In1 1 (0.25); In2 9 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP65_B_12V |
| Lights / Back lights / Lamp driver 66x | 9: C661… | F 33 (0.15/0.25/0.40/0.50/0.60); In2 2 (0.25) | 0.60/0.30×17, 0.50/0.30×5 | LMP66_B_12V |
| Panel J1 raw mode | 9: J1… | F 46 (0.25/0.50/0.60); In1 43 (0.25/0.50/0.60); In2 10 (0.60); B 6 (0.25) | 0.80/0.40×1, 0.60/0.30×7, 0.90/0.45×3 | – |
| Buzzer | BZ1, Q2, D3 | F 14 (0.25/0.50); In1 17 (0.25/0.50) | 0.60/0.30×3, 0.80/0.40×2 | – |
| Heater control (logic) | 10: U1002… | F 61 (0.20/0.25/0.50); In1 2 (0.50); In2 3 (0.20/0.25); B 4 (0.25) | 0.60/0.30×5, 0.80/0.40×1 | – |
| Heater outputs / Heater CH1 output | 16: U1101… | F 38 (0.25/0.30/0.40/0.50); In1 2 (0.50); In2 6 (0.25/0.50); B 1 (0.25) | 0.80/0.40×3, 0.60/0.30×31 | HT1_B_BATF, HT1_F_BATF, HT1_F_BATP, HT1_F_HOUT, HT1_F_VD |
| Heater outputs / Heater CH2 output | 16: U1201… | F 39 (0.25/0.30/0.40/0.50); In1 5 (0.25/0.30/0.50) | 0.80/0.40×3, 0.60/0.30×31 | HT2_B_BATF, HT2_F_BATF, HT2_F_BATP, HT2_F_HOUT, HT2_F_VD |
| Heater outputs / Heater CH3 output | 16: U1301… | F 37 (0.25/0.30/0.40/0.50); In1 35 (0.25/0.30/0.50); B 8 (0.40) | 0.80/0.40×3, 0.60/0.30×32 | HT3_B_BATF, HT3_F_BATF, HT3_F_BATP, HT3_F_HOUT, HT3_F_VD |
| Heater outputs / Heater CH4 output (from Heater CH1 output) | 16: U1401… | F 38 (0.25/0.30/0.40/0.50); In1 2 (0.50); In2 6 (0.25/0.50); B 1 (0.25) | 0.80/0.40×3, 0.60/0.30×31 | HT4_B_BATF, HT4_F_BATF, HT4_F_BATP, HT4_F_HOUT, HT4_F_VD |
| Heater outputs / Heater gate supply and bus / Gate DC-DC U1001 | U1001, C1003, C1004 | F 6 (0.30/0.40/0.50); In1 23 (0.40/0.50) | 0.60/0.30×2, 0.80/0.40×1 | – |
| Heater outputs / Heater gate supply and bus / Gate rail VGO | R1002, R1003, R1004, C1005, D1002 | F 32 (0.30/0.40) | 0.60/0.30×2 | – |
| Heater outputs / Heater gate supply and bus / BAT bus clamp | D1001, C1001, C1002 | – | – | – |
| Heater inputs / Heater CH1 sensor input | 13: J1102… | F 61 (0.20/0.25/0.50); In1 10 (0.25/0.50); In2 23 (0.25/0.50); B 10 (0.20/0.25) | 0.80/0.40×3, 0.60/0.30×12 | – |
| Heater inputs / Heater CH2 sensor input | 13: J1202… | F 41 (0.25/0.50); In1 21 (0.25); In2 11 (0.25) | 0.80/0.40×1, 0.60/0.30×13 | – |
| Heater inputs / Heater CH3 sensor input | 13: J1302… | F 38 (0.25/0.30/0.50); In1 18 (0.25/0.50); In2 27 (0.25/0.50); B 8 (0.25) | 0.80/0.40×3, 0.60/0.30×15 | – |
| Heater inputs / Heater CH4 sensor input (from Heater CH1 sensor input) | 13: J1402… | F 61 (0.20/0.25/0.50); In1 10 (0.25/0.50); In2 23 (0.25/0.50); B 10 (0.20/0.25) | 0.80/0.40×3, 0.60/0.30×12 | – |

## Known defects in the snapshot

The snapshot keeps the board exactly as it was saved at 19:17 on 2026-12-10, including errors that appeared after the last routing session. DRC on the snapshot reports:

- **7 shorts:**
  - `Meass_5V` tracks through a GND via at about (209.5–210.5, 128.3);
  - `HEAT1_TEMP` through a GND via at (199.1, 105.1);
  - a +5V track over FB721 pad 1 at (155.4, 99.0).

  The replay skips any piece of copper that shorts another net in the snapshot. Powertrain input 72x loses 12 items for this reason.
- **311 clearance and 199 track-width errors**, mostly fan-out tracks at 0.15 mm with 0.175 mm gaps, judged against a 0.2 mm board-setup minimum, plus zone-clearance contacts. They come back with the replayed fan-outs (9 track-width errors after the replay), so check the board-setup minimums before routing again.
- **12 copper-to-edge errors** (vias near the outline) and 34 dangling tracks.

## Routing method that worked, and lessons

1. **High current first:** heater power path (pours), BAT bus, +12V, lamp outputs. Use pours where a class width does not fit between pads.
2. **DC-DC next:** keep each buck's input loop and SW node on F.Cu pours, keep feedback away from SW, and use keep-outs for the copper fill.
3. **Route one instance of each repeated block, then stamp it:** heater CH1 → CH2/CH3, lamp driver 51x → the other 11, one input channel → the other 24. Nets like +VG/VGO are board-wide; never rename them when copying.
4. **Then planes**, then **logic in X/Y** on the inner layers: In2 horizontal, In1 vertical, F/B for escapes.
5. **Lessons from the old layout:**
   - the BAT column could only be crossed by logic in a 20 mm band at the top. Keep the heater rectangles at the board edge so no logic has to cross them;
   - most open nets were blocked by the MCU pin escapes, not by distance: 27 of 31 inputs sat on the left, bottom and right sides of U301;
   - before routing the inputs again, swap them to the top/upper-left pins or reserve escape vias for them first.
