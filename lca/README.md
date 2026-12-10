# Carbon footprint of the VELION main board: three LCA methods compared

Screening LCA, **climate change only (GWP100, kg CO₂e), cradle-to-gate** (materials, parts and board manufacture; no use phase, transport or end of life). One functional unit is one fitted main board.

The goal is to compare three levels of modelling on the same board, following the approach in *LCA data for printed circuit boards and integrated circuits* (30 Nov 2026):

| | Method | Board | Chips | Other parts |
|---|---|---|---|---|
| **A** | Naive, by mass | total populated mass × one per-kg factor for populated boards | (included in the mass) | (included in the mass) |
| **B** | Area-based | PCBnCO: area × copper-layer count, plus SMT mounting per m² | die area = 0.218 × package body area (fixed OSSDA ratio) × generic per-cm² intensity, plus package | type-specific per-kg factors |
| **C** | Detailed, per chip | as B | per-chip die area (measured proxy or OSSDA regression) × process-class intensity ÷ die yield, plus package | as B, plus power-MOSFET dies and a part-by-part model of the DC/DC brick |

## Board data (from `MainBoard.kicad_pcb`, read-only)

* 170 × 120 mm = 204 cm², 4 copper layers, 1.6 mm FR-4
* 628 footprints, of which **591 are fitted** (DNP, test points, fiducials, holes and jumpers excluded)
* Estimated fitted mass: **146.6 g**:
  * bare laminate 63.2 g (3.1 kg/m²)
  * PRC60 DC/DC brick 37.6 g (datasheet)
  * connectors 25.7 g (Phoenix datasheets)
  * all ICs 3.8 g
  * solder 1.5 g

## Results

| Method | Central | Monte Carlo 5 % – 95 % | Width |
|---|---|---|---|
| A, naive (mass) | **23.6 kg CO₂e** | 2.8 – 37.2 | ×13 |
| B, area-based | **17.1 kg CO₂e** | 8.7 – 23.6 | ×2.7 |
| C, detailed | **9.6 kg CO₂e** | 7.0 – 11.1 | ×1.6 |

Breakdown of each central value (kg CO₂e):

| Group | A | B | C |
|---|---|---|---|
| ICs | 0.61 | 7.29 | 3.76 |
| Bare PCB + assembly | 10.43 | 1.92 | 1.92 |
| Discrete semiconductors | 0.37 | 0.41 | 1.14 |
| Passives | 1.75 | 0.57 | 0.57 |
| Power modules (PRC60, TBA 1-0512) | 6.32 | 6.32 | 1.66 |
| Connectors | 4.15 | 0.56 | 0.56 |
| **Total** | **23.6** | **17.1** | **9.6** |

![Method comparison](figures/fig1_methods_breakdown.png)

### What the comparison shows

1. **Method A sends the footprint to the wrong place.** It applies an electronics intensity (161 kg CO₂e/kg) to every gram on the board. The bare laminate (44 % of the mass) then comes out at 10.4 kg, against 1.9 kg from PCBnCO. The Phoenix terminals and the potted brick get the same inflated intensity. The chips, the parts that actually concentrate the carbon, are only 3 % of the mass, so A gives them almost nothing.
   ![Mass vs impact](figures/fig2_mass_vs_impact.png)
2. **A's total is mostly a choice of factor.** With the three populated-board per-kg factors found, the same 146.6 g gives 1.4, 4.6 or 23.6 kg CO₂e (▼ marks in figure 5).
3. **Method B moves the impact onto the chips but overshoots on large packages.** A fixed 0.218 die/package ratio turns the 20 × 20 mm LQFP-144 into an 87 mm² die. The closest measured part, an STM32F215 in the same package, has a 14.5 mm² die. The ratio over-predicts almost every leaded package, as figure 4 shows. B also has no way to open a black-box module, so the 37.6 g brick still counts as a populated board (6.1 kg).
   ![Die area](figures/fig4_die_area.png)
4. **Method C mainly changes four items.** The MCU drops from 2.9 to 0.8 kg. The PRC60 brick drops from 6.1 to 1.5 kg: most of its mass is metal case and silicone potting. The 12 × VND7050AJ high-side drivers stay large (1.5 kg) because their power die is big. The 4 heater MOSFETs rise from 0.07 to 0.8 kg once their dies are counted. In C, the largest items are the bare board, the brick and the VND7050AJ array.
   ![Top contributors](figures/fig3_top_contributors.png)
5. **Uncertainty falls with detail.** The 5–95 % band is 34 kg wide for A, 15 kg for B and 4 kg for C. C's remaining spread comes mainly from the die intensity (0.6 – 6.6 kg/cm² across sources) and from the assumed PRC60 breakdown.
   ![Uncertainty](figures/fig5_uncertainty.png)

**Recommended figure:** about **10 kg CO₂e per board (7 – 11 kg)**. For a design review, the levers are:

* the number and size of power dies (VND7050AJ count, MOSFET choice)
* the DC/DC brick against a discrete converter
* board area and layer count: each extra 2 layers adds about 0.32 kg on this outline

## Factors and sources

All factors are GWP100. "UVEK" factors are BAFU:2025 background datasets characterised with EF 3.1. I derived them from public CLIC inventories (score ÷ amount); spot-checked: IC logic 580.107 kg CO₂e ÷ 0.96286 kg = 602.5.

| Factor | Central (low – high) | Unit | Source |
|---|---|---|---|
| Populated PWB, SMD, Pb-free (method A) | 161.1 (9.24 – 376) | kg CO₂e/kg | UVEK via [CLIC charger dataset](https://clic.psi.ch/datasets/charger-production-road-vehicle-onboard/versions/1.0.0/). Low: [CLIC TI battery-control board](https://clic.psi.ch/datasets/printed-circuit-board-production-battery-central-control-mounted/), 9.24. High: ecoinvent 3.11 range top ([MDPI Aerospace 13(1):10](https://www.mdpi.com/2226-4310/13/1/10)) |
| Bare FR-4 board, 4 layers | 89.21 (49.7 – 200.5) | kg CO₂e/m² | PCBnCO, (7.81·n + 57.97), [paper](https://hal.science/hal-05054490), [KiCad plugin](https://gitlab.insa-rennes.fr/esos/pcbnco-kicad-plugin). Low: PCBnCO 25 % quantile scaling. High: UVEK bare PWB 200.5 |
| SMT mounting, Pb-free | 5.09 (×/÷2) | kg CO₂e/m² | UVEK via [CLIC LiS logic board](https://clic.psi.ch/datasets/board-components-and-panel-input-to-logic-board-for-lis-battery/versions/1.0.0/) |
| Resistor SMD / capacitor SMD | 158.1 / 50.32 (×/÷1.5) | kg CO₂e/kg | UVEK, same CLIC dataset |
| Diode SMD / transistor SMD | 188.0 / 151.2 (×/÷1.5) | kg CO₂e/kg | UVEK, same CLIC dataset |
| Chip inductor (LMCI) / ring-core choke | 79.77 / 38.50 (×/÷1.5) | kg CO₂e/kg | UVEK, CLIC datasets |
| Connector, clamp / PCI-bus type | 6.69 / 50.11 (×/÷1.5) | kg CO₂e/kg | UVEK, CLIC datasets (terminal blocks / headers, USB-C) |
| IC package (proxy) | 151.2 (×/÷2) | kg CO₂e per kg of package | proxy: UVEK transistor SMD (package plus a small die) |
| Die intensity, generic (B) | 3.12 (1.10 – 5.44) | kg CO₂e/cm² | median (p10–p90) of the 54 *Literature* rows of the UCLouvain [IC footprint workbook](https://github.com/ThibaultPirson/environmental-footprint-IC) |
| Die intensity, 28–65 nm (STM32H723, 40 nm) | 3.12 (0.59 – 5.49) | kg CO₂e/cm² | workbook median 28–65 nm. Low: ST fab average 2020 (Scope 1+2), same workbook |
| Die intensity, ≥130 nm (analog, sensors, interface) | 3.34 (0.59 – 6.60) | kg CO₂e/cm² | workbook median 130–350 nm |
| Die intensity, power (VIPower, MOSFET) | 2.89 (0.84 – 4.0) | kg CO₂e/cm² | [PELCA](https://github.com/merce-fra/PELCA), IGBT die 200 mm ([paper](https://www.mdpi.com/2071-1050/18/5/2663)). Low: Wang 2023 Scope 1+2 |
| Die/package ratio (B) | 0.218 (×/÷2.75) | – | OSSDA training-set median, typical error from the [OSSDA paper](https://link.springer.com/article/10.1007/s11367-026-02754-6) |
| Die areas (C) | per chip, see `ICS` in `lca_model.py` | mm² | [OSSDA dataset](https://zenodo.org/records/18739861), [die-area regressor](https://anncollin.github.io/DieAreaPrediction/), TI LM139 die drawing (SNAO100), ST AN4891 (STM32H7 = 40 nm) |
| Die yield (C) | Murphy, D₀ = 0.1 cm⁻² | – | PELCA base case |

## Assumptions to know about

* **Part masses** come from datasheets for the PRC60, TBA 1-0512, BZT52 and all Phoenix connectors. Everything else uses typical package masses, varied ×/÷1.3 in the Monte Carlo.
* **Die areas**: no STM32H7, VND7050AJ, MEMS-sensor or MOSFET die size was found published.
  * STM32H723: geometric mean of a measured same-package STM32F215 (14.5 mm²) and the OSSDA regression (27 mm²).
  * VND7050AJ: between the regression (1.7 mm²) and its exposed-pad area (9 mm²).
  * BSC070N10LS5: QFN regression (6.3 mm²), outside the model's scope.
  * Opto, PhotoMOS and ESD parts are assumed.
* **The PRC60 brick (method C) is an assumed breakdown**, not a teardown:
  * internal 4-layer board of about 11 cm²
  * controller die of about 3 mm²
  * 4 MOSFETs of about 6 mm² each
  * about 8 g of magnetics
  * about 60 passives
  * 6 g steel case and 15 g silicone potting

  The steel (2 kg/kg) and silicone (5 kg/kg) factors are generic values from memory, not from the sources above. The result is 1.5 kg (range about 0.8 – 3 kg). A CUI declaration or a real teardown would tighten it.
* **Packaging** has no public per-package factor in the UCLouvain, OSSDA or PELCA sources. The transistor-SMD proxy is a placeholder. For the LQFP-144 it gives 0.2 kg.
* **Database mix.** PCBnCO is anchored on ecoinvent 3.10. The UVEK factors are mostly ecoinvent-v2-era Empa inventories with EF 3.1 characterisation; UVEK's bare board (200.5/m²) is twice ecoinvent 3.10's (104.8/m²). The CLIC numbers are screening results that CLIC recalculated on 2026-12-08. Do not quote these numbers as an EPD.
* **Monte Carlo:** each factor is drawn log-triangular between its low, central and high values, 20 000 draws. The factors are independent of each other, but every part of the same class shares one draw. Method A's spread is driven almost entirely by which per-kg dataset you believe, and that range is arbitrary.
* **Not done:** the other 15 EF 3.1 categories (CLIC exposes them, so the same structure would extend to them), imec.netzero (needs registration; its Scope 1+2 N28 value of about 0.9 kg/cm² sits inside the low tail used here), and the Sphera and EIME trials.

## Re-running

```sh
# 1. board data (KiCad 10 python, reads MainBoard.kicad_pcb)
"C:/Program Files/KiCad/10.0/bin/python.exe" lca/extract_board.py MainBoard.kicad_pcb lca/data/board.json
# 2. model + Monte Carlo (~2 min; needs numpy, openpyxl)
python lca/lca_model.py
# 3. figures (matplotlib)
python lca/plot.py
```

`parts_db.py` maps each footprint to a category, package body area and mass. A new footprint must be added there, or the model stops with a KeyError.
