# Datasheets

One PDF per non-trivial part on the VCU main board. Plain resistors, capacitors and
generic pin headers are not included. File names are `<part>_<references>.pdf`.

| File | Part | Refs | Source |
|---|---|---|---|
| Phoenix_PCV-5-GF-7.62_family_CN1.pdf | Phoenix Contact PCV 5/..-G(F)-7,62 family sheet (DE, 2025; ratings, derating, 1.3 mm drill). CN1 is PCV 5/2-G-7,62, 1720576, Mouser 651-1720576 | CN1 | RS |
| Phoenix_PC-5-plugs-7.62_catalog_CN1-plug.pdf | Phoenix POWER COMBICON 7.62 mm plug catalog; mating plug PC 5/2-ST1-7,62, 1777723, Mouser 651-1777723 | CN1 plug | RS |
| Phoenix_MCV-1.5-7-GF-3.5_1843279_CN2.pdf | Phoenix Contact MCV 1,5/7-GF-3,5, 1843279, Mouser 651-1843279 | CN2 | Bürklin |
| Phoenix_MC-1.5-7-STF-3.5_1847107_CN2-plug.pdf | Phoenix Contact MC 1,5/7-STF-3,5 mating plug, 1847107, Mouser 651-1847107 | CN2 plug | Bürklin |
| Phoenix_MCV-1.5-4-GF-3.5_1843240_J1.pdf | Phoenix Contact MCV 1,5/4-GF-3,5, 1843240, Mouser 651-1843240 | J1 | Bürklin |
| Phoenix_MC-1.5-4-STF-3.5_1847071_J1-plug.pdf | Phoenix Contact MC 1,5/4-STF-3,5 mating plug, 1847071, Mouser 651-1847071 | J1 plug | Bürklin |
| CUI_PRC60_U17.pdf | CUI / Bel PRC60-48-S12 DC-DC | U17 | CUI (Bel Fuse) |
| RT8293B_IC3-IC4.pdf | Richtek RT8293BHZSP | IC3, IC4 | LCSC C193379 |
| TDK_NLCV32T-EF_L24.pdf | TDK NLCV32T-100K-EF | L24 | LCSC C250231 |
| STM32H723ZG_U1.pdf | ST STM32H723ZGT6 | U1 | LCSC C730146 |
| 24AA02_U51.pdf | Microchip 24AA02T-I/OT | U51 | Microchip |
| Abracon_ABM8G_Y5.pdf | Abracon ABM8G-12.000MHZ-B4Y-T | Y5 | Abracon |
| Abracon_ABS07_Y6.pdf | Abracon ABS07-32.768KHZ-1-T | Y6 | Abracon |
| BAT54S_HJC_C7420333.pdf | BAT54S (LCSC C7420333) | D3, D14, D31, D32, D44, D45 … | LCSC |
| 1N4148W_C81598.pdf | 1N4148W (LCSC C81598) | D4, D15, D16-D26, D33-D43 … | LCSC |
| VND7050AJ_U3-U15.pdf | ST VND7050AJTR | U3, U5-U15 | LCSC C443997 |
| Vishay_SMF_series_SMF13A_SMF6V0A.pdf | Vishay SMF13A / SMF6V0A | input TVS | Vishay |
| PESD2CAN_D5.pdf | Nexperia PESD2CAN | D5 | LCSC C75176 |
| CA-IS2062_U4.pdf | Chipanalog CA-IS2062W | U4 | Chipanalog |
| AQY210SX_U16.pdf | Panasonic AQY210SX | U16 | LCSC C126989 |
| ROHM_DTC123YCA_Q1.pdf | ROHM DTC123Y (SOT-23: DTC123YCA) | Q1 | LCSC C3588669 |
| ESDA25W_D28.pdf | ST ESDA25W | D28 | LCSC C2935152 |
| P4SMAJ28A_D29-D30.pdf | Diotec P4SMAJ28A | D29, D30 | LCSC C3699160 |
| STUSB4500L_IC2.pdf | ST STUSB4500LQTR | IC2 | LCSC C506650 |
| GCT_USB4110-GF-A_J15.pdf | GCT USB4110-GF-A | J15 | GCT |
| STL9P3LLH6_Q6-Q7.pdf | ST STL9P3LLH6 | Q6, Q7 | LCSC C2969828 |
| USBLC6-2_U27.pdf | ST USBLC6-2P6 | U27 | LCSC C15999 |
| ASM330LHH_IC1.pdf | ST ASM330LHHTR | IC1 | LCSC C459826 |
| IIS2MDC_IC5.pdf | ST IIS2MDCTR | IC5 | LCSC C2655002 |
| BMP581_U2.pdf | Bosch BMP581 | U2 | Bosch Sensortec |
| Connfly_DS1031-08_J4.pdf | Connfly DS1031-08 (1.27 mm pitch!) | J4 | TME |

## Missing

| Part | Refs | Why |
|---|---|---|
| Pulse PA4341.682ANLT | L12, L14 | Pulse/Mouser downloads time out for scripts: download by hand |
| Pulse BMCA000606304R7MD1 | L13 | same |
| Pulse BMRA000505151R0MA1 | L15, L16 | same |
| 100R ferrite beads | FB1-FB28 | no MPN in the schematic |
| L_Ferrite 1210 | L3 | no MPN in the schematic |
| ??V/0.5W diode | D27 | part not chosen yet |
| YUEXIN YX-SMD9650 passive buzzer (LCSC C781888) | BZ1 | LCSC serves the PDF only to browsers: download by hand |
| Phoenix Contact PCV 5/2-G-7,62 (1720576), exact-part sheet | CN1 | phoenixcontact.com blocks scripts: download by hand (family sheet is above) |
