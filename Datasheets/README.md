# Datasheets

One PDF per non-trivial part on the VCU main board. Plain resistors, capacitors and
generic pin headers are not included. File names are `<part>_<references>.pdf`.

| File | Part | Refs | Source |
|---|---|---|---|
| Phoenix_PCV-5-GF-7.62_family_CN1.pdf | Phoenix Contact PCV 5/..-G(F)-7,62 family sheet (DE, 2025; ratings, derating, 1.3 mm drill). CN1 is PCV 5/2-G-7,62, 1720576, Mouser 651-1720576 | CN1 | RS |
| Phoenix_PC-5-plugs-7.62_catalog_CN1-plug.pdf | Phoenix POWER COMBICON 7.62 mm plug catalog; mating plug PC 5/2-ST1-7,62, 1777723, Mouser 651-1777723 | CN1 plug | RS |
| Phoenix_MCV-1.5-7-G-3.81_1803471_CN2.pdf | Phoenix Contact MCV 1,5/7-G-3,81, 1803471, Mouser 651-1803471 | CN2 | LCSC C3580473 |
| Phoenix_MC-1.5-7-ST-3.81_1803620_CN2-plug.pdf | Phoenix Contact MC 1,5/7-ST-3,81 mating plug, 1803620, Mouser 651-1803620 | CN2 plug | LCSC C480582 |
| Phoenix_MCV-1.5-4-G-3.81_1803442_J1-J1102.pdf | Phoenix Contact MCV 1,5/4-G-3,81, 1803442, Mouser 651-1803442. Same series as the 3-pos MCV 1,5/3-G-3,81 (1803439, Mouser 651-1803439) used for the heater sensor connectors | J1 (J1102, J1202, J1302, J1402: 3-pos) | LCSC C480518 |
| Phoenix_MC-1.5-4-ST-3.81_1803594_J1-J1102-plug.pdf | Phoenix Contact MC 1,5/4-ST-3,81 mating plug, 1803594, Mouser 651-1803594. 3-pos plug for the sensor connectors: MC 1,5/3-ST-3,81 (1803581, Mouser 651-1803581) | J1 plug (J1102-J1402 plug: 3-pos) | LCSC C480512 |
| Phoenix_MSTBVA-2.5-2-G-5.08_1755736_J1101.pdf | Phoenix Contact MSTBVA 2,5/2-G-5,08 (heater output), 1755736, Mouser 651-1755736 | J1101, J1201, J1301, J1401 | LCSC C480503 |
| Phoenix_MSTB-2.5-2-ST-5.08_1757019_J1101-plug.pdf | Phoenix Contact MSTB 2,5/2-ST-5,08 mating plug, 1757019, Mouser 651-1757019 | J1101-J1401 plug | LCSC C90073 |
| CrossChip_CC6920B_U1101-U1401.pdf | CrossChip CC6920BSO-10A isolated hall current sensor (+/-10 A, 132 mV/A at 3.3 V, 3.5 kVrms) | U1101, U1201, U1301, U1401 | LCSC C2880431 |
| Toshiba_TLP2361_U1102-U1402.pdf | Toshiba TLP2361(TPL,E) logic-output photocoupler, Japanese edition (English: toshiba.semicon-storage.com docget did=61170) | U1102, U1202, U1302, U1402 | LCSC C107626, Mouser 757-TLP2361TPLE |
| Traco_TBA1-0512_U1001.pdf | Traco Power TBA 1-0512, 1 W 5 V -> 12 V isolated DC-DC, 1500 VDC, industry SIP-4 (replaces MORNSUN B0512S-1WR3, NRND at distributors). Drop-in alternate: YLPTEC B0512S-1WR3 LCSC C3031179 | U1001 | Mouser 495-TBA1-0512 |
| Littelfuse_448_F1101-F1401.pdf | Littelfuse 0448012.MR NANO2 very fast-acting fuse, 12 A, 85 VDC, 200 A interrupting | F1101, F1201, F1301, F1401 | LCSC C187550, Mouser 576-0448012.MR |
| CUI_PRC60_U17.pdf | CUI / Bel PRC60-48-S12 DC-DC | U17 | CUI (Bel Fuse) |
| RT8293B_IC3-IC4.pdf | Richtek RT8293BHZSP | IC3, IC4 | LCSC C193379 |
| TDK_NLCV32T-EF_L24.pdf | TDK NLCV32T-100K-EF | L24 | LCSC C250231 |
| STM32H723ZG_U1.pdf | ST STM32H723ZGT6 | U1 | LCSC C730146 |
| 24AA02_U51.pdf | Microchip 24AA02T-I/OT | U51 | Microchip |
| Abracon_ABM8G_Y5.pdf | Abracon ABM8G-12.000MHZ-B4Y-T | Y5 | Abracon |
| Abracon_ABS07_Y6.pdf | Abracon ABS07-32.768KHZ-1-T | Y6 | Abracon |
| BAT54S_HJC_C7420333.pdf | BAT54S (LCSC C7420333) | D3, D14, D31, D32, D44, D45 … | LCSC |
| 1N4148W_C81598.pdf | 1N4148W (LCSC C81598) | D4, D15, D16-D26, D33-D43 … | LCSC |
| Diodes_SD103AW_D501-D551-D601.pdf | Diodes Inc SD103AW-7-F Schottky, 40 V, 350 mA, SOD-123, VF 0.37 V max @ 20 mA (DS11013). VND7050 GND-network diodes (replaced 1N4148W, 2026-12-13) | D501, D551, D601 | LCSC C124207 |
| VND7050AJ_U3-U15.pdf | ST VND7050AJTR | U3, U5-U15 | LCSC C443997 |
| Vishay_SMF_series_SMF13A_SMF6V0A.pdf | Vishay SMF13A / SMF6V0A | input TVS; D29, D30 (USB VBUS and +5V, 6 V since PD was dropped) | Vishay |
| PESD2CAN_D5.pdf | Nexperia PESD2CAN | D5 | LCSC C75176 |
| CA-IS2062W_U4.pdf | Chipanalog CA-IS2062W, SOIC-16W variant (the earlier file was the LGA "A" variant with a different pinout) | U4 | Chipanalog |
| AQY210SX_U16.pdf | Panasonic AQY210SX | U16 | LCSC C126989 |
| ROHM_DTC123YCA_Q1.pdf | ROHM DTC123Y (SOT-23: DTC123YCA) | Q1 | LCSC C3588669 |
| ESDA25W_D28.pdf | ST ESDA25W | D28 | LCSC C2935152 |
| GCT_USB4110-GF-A_J15.pdf | GCT USB4110-GF-A | J15 | GCT |
| STL9P3LLH6_Q6-Q7.pdf | ST STL9P3LLH6 | Q6, Q7 | LCSC C2969828 |
| USBLC6-2_U27.pdf | ST USBLC6-2P6 | U27 | LCSC C15999 |
| YUEXIN_YX-SMD9650_BZ1.pdf | YUEXIN YX-9650 (YX-SMD9650) SMD passive buzzer: 3 Vo-p rated, 2-5 V, <= 30 mA, 2700 Hz; replaces the wrong FUET-9650B 12 V active-buzzer sheet | BZ1 | LCSC C781888 |
| ASM330LHH_IC1.pdf | ST ASM330LHHTR | IC1 | LCSC C459826 |
| IIS2MDC_IC5.pdf | ST IIS2MDCTR | IC5 | LCSC C2655002 |
| BMP581_U2.pdf | Bosch BMP581 | U2 | Bosch Sensortec |
| Connfly_DS1031-08_J4.pdf | Connfly DS1031-08 (1.27 mm pitch!) | J4 | TME |
| AMS_AMS1117_U52.pdf | Advanced Monolithic Systems AMS1117-3.3, 1 A SOT-223 LDO (USB-powered 3.3 V for programming; output cap >= 22 uF) | U52 | advanced-monolithic.com, LCSC C6186 |
| Littelfuse_452_F1.pdf | Littelfuse NANO2 Slo-Blo 452/454 series sheet (2008 revision; current 2024 revision on littelfuse.com). F1 is 0452003.MRL, 3 A 125 V | F1 | Farnell, Mouser 576-0452003.MRL |
| Pulse_PA4341_L12-L14.pdf | Pulse PA4341.XXXANLT SMT power inductor series (P820.D). L12, L14 MPN PA4341.682ANLT, 6.8 uH | L12, L14 | Farnell, Mouser 673-PA4341.682ANLT |
| TI_LM339_U1002.pdf | TI LM339 quad comparator (heater kill path) | U1002 | ti.com |
| onsemi_MMBT5401_Q1x01-Q1x02.pdf | onsemi MMBT5401 PNP 150 V (heater gate drive and speed-up) | Q1101-Q1102, Q1201-Q1202, Q1301-Q1302, Q1401-Q1402 | onsemi.com |
| AOS_AO3400A_Q1001-Q1002.pdf | Alpha & Omega AO3400A N-MOSFET 30 V (HEAT_ARM, KILL) | Q1001, Q1002 | aosmd.com |
| Diodes_BZT52C_D1002.pdf | Diodes BZT52C2V0-C51 zener series; D1002 is BZT52C5V1 (VGO rail) | D1002 | diodes.com |
| ST_STPS3H100_D1x02-D73.pdf | ST STPS3H100U 3 A 100 V Schottky (heater freewheel, USB 3.3 V OR-ing) | D1102, D1202, D1302, D1402, D73 | st.com |
| Phoenix_PCV-5-2-G-7.62_1720576_CN1.pdf | Phoenix Contact PCV 5/2-G-7,62, 1720576 exact-part sheet, Mouser 651-1720576 | CN1 | phoenixcontact.com |
| Phoenix_MCV-1.5-3-G-3.81_1803439_J1102-J1402.pdf | Phoenix Contact MCV 1,5/3-G-3,81, 1803439 exact-part sheet (heater sensor connectors), Mouser 651-1803439 | J1102, J1202, J1302, J1402 | phoenixcontact.com |
| Pulse_BMCx_BMCA000606304R7MD1_L13.pdf | Pulse BMCx molding power inductor series (BMCX.A 6/22); L13 is BMCA000606304R7MD1, 4.7 uH | L13 | Pulse, Mouser 603-BMCA0606304R7MD1 |
| Pulse_BMRx_BMRA000505151R0MA1_L15-L16.pdf | Pulse BMRx molding power inductor series; L15, L16 are BMRA000505151R0MA1, 1 uH | L15, L16 | Pulse, Mouser 603-BMRA0505151R0MA1 |
| Z209BM C 04 00 0000_F02FTA177-B000_X1.pdf | Higo 209BM panel, 2-pin, red housing, F02FTA177-B000. Drawing gives no contact positions | not placed yet | Higo (email) |
| Z309BM C 04 00 0000_F03FTA149-B000_X1.pdf | Higo 309BM panel, 3-pin, yellow housing. Drawing gives no contact positions | not placed yet | Higo (email) |
| Z409BM C 04 00 0000_F04FTA088-00_X1.pdf | Higo 409BM panel, 4-pin, blue housing. Drawing gives no contact positions | not placed yet | Higo (email) |
| Z509BM C 04 00 0000_F05FTA222-B000_X1.pdf | Higo 509BM panel, 5-pin, green housing. Drawing gives no contact positions | not placed yet | Higo (email) |
| Z609BM C 04 00 0000.pdf | Higo 609BM panel, 6-pin, purple housing. Drawing gives no contact positions | not placed yet | Higo (email) |
| Higo_Z209BM..Z609BM_contact-positions_redline.pdf | Higo drawings with contact positions added in blue by scaling (PCD 4.00, 60 deg pitch), for confirmation by Higo (2026-12-17) | not placed yet | own |

## Missing

| Part | Refs | Why |
|---|---|---|
| 100R ferrite beads | FB1-FB28 | no MPN in the schematic |
| L_Ferrite 1210 | L3 | no MPN in the schematic |
| ??V/0.5W diode | D27 | part not chosen yet |
| SMBJ60A | D1001 | generic part; datasheet link is in the symbol field |
