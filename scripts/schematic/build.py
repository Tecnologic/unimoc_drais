#!/usr/bin/env python3
"""Writes the Drais schematic (drais.kicad_sch and its sheets) and the sheet list of drais.kicad_pro.

Run from the repository root: `python3 scripts/schematic/build.py`. The pins follow the devicetree
`boards/unimoc/drais/unimoc_drais.dts` of the unimoc repository. Change this script and run it
again rather than editing the sheets by hand; then check with `kicad-cli sch erc drais.kicad_sch`
and look at `kicad-cli sch export pdf drais.kicad_sch`.
"""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from kisch import Q, Sheet, dump, uid  # noqa: E402

DATE = "2026-11-30"
REV = "0.1"

R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
SMA = "Diode_SMD:D_SMA"
SOD323 = "Diode_SMD:D_SOD-323"
SOT23_5 = "Package_TO_SOT_SMD:SOT-23-5"


def r(s, ref, value, x, y, n1, n2, rot=0, fp=R0603):
    return s.part("Device:R", ref, value, x, y, rot, {"1": n1, "2": n2}, fp)


def c(s, ref, value, x, y, n1, n2, rot=0, fp=C0603):
    return s.part("Device:C", ref, value, x, y, rot, {"1": n1, "2": n2}, fp)


# ------------------------------------------------------------------------------------------------
def mcu_sheet():
    s = Sheet("mcu.kicad_sch", "MCU: STM32G473CBT6", "Drais pedal unit", ref_base=100)
    nets = {
        "1": "+3V3", "24": "+3V3", "36": "+3V3", "48": "+3V3",
        "23": "GND", "35": "GND", "47": "GND", "19": "GND",
        "21": "+3.3VA", "20": "+3.3VA",
        "5": "OSC_IN", "6": "OSC_OUT", "7": "H:NRST",
        "8": "H:DRIVE_PEDAL:input", "9": "H:BRAKE_PEDAL:input",
        "10": "H:DRIVE_PEDAL_5V:input", "11": "H:BRAKE_PEDAL_5V:input", "17": "H:VIN_SENSE:input",
        "41": "H:DRIVE_PEDAL_EN:output", "42": "H:BRAKE_PEDAL_EN:output",
        "26": "H:CAN_RX:input", "27": "H:CAN_TX:output", "28": "H:CAN_STB:output",
        "22": "H:LED_RUN:output", "25": "H:LED_ERROR:output", "29": "H:LED_CAN:output",
        "33": "H:USB_DM", "34": "H:USB_DP", "37": "H:SWDIO", "38": "H:SWCLK", "40": "H:SWO:output",
        "45": "BOOT0",
    }
    for unused in ("2", "3", "4", "12", "13", "14", "15", "16", "18", "30", "31", "32", "39", "43", "44",
                   "46"):
        nets[unused] = "~"
    s.part("MCU_ST_STM32G4:STM32G473CBTx", "U101", "STM32G473CBT6", 165.1, 101.6, 0, nets,
           "Package_QFP:LQFP-48_7x7mm_P0.5mm",
           fields={"Reference": (8.89, -45.72, "left"), "Value": (8.89, 44.45, "left")})

    # Supply decoupling: one 100 nF per VDD pin and VBAT, 4.7 uF bulk.
    x = 25.4
    for i, (ref, val, fp) in enumerate((("C101", "100n", C0603), ("C102", "100n", C0603),
                                         ("C103", "100n", C0603), ("C104", "100n", C0603),
                                         ("C105", "4u7", C0805))):
        c(s, ref, val, x + i * 10.16, 45.72, "+3V3", "GND", fp=fp)
    # Analog supply: ferrite from +3V3, 1 uF + 100 nF at VDDA, 100 nF at VREF+.
    s.part("Device:FerriteBead_Small", "FB101", "600R@100MHz", 88.9, 27.94, 90, {"1": "+3V3", "2": "+3.3VA"},
           "Inductor_SMD:L_0603_1608Metric")
    c(s, "C106", "1u", 83.82, 45.72, "+3.3VA", "GND")
    c(s, "C107", "100n", 93.98, 45.72, "+3.3VA", "GND")
    c(s, "C108", "100n", 104.14, 45.72, "+3.3VA", "GND")
    s.flag("+3.3VA", 116.84, 45.72)

    # 24 MHz crystal (8 pF load: 2 x 10 pF with the stray capacitance).
    s.part("Device:Crystal_GND24", "Y101", "24MHz", 45.72, 92.71, 0,
           {"1": "OSC_IN", "3": "OSC_OUT", "2": "GND", "4": "GND"}, "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
           fields={"Reference": (0, -5.08, None), "Value": (3.81, 6.35, "left")})
    c(s, "C109", "10p", 29.21, 101.6, "OSC_IN", "GND")
    c(s, "C110", "10p", 62.23, 101.6, "OSC_OUT", "GND")

    # Reset and boot: NRST to 100 nF (SWD pulls it), BOOT0 (PB8) low through 10k, the DFU button to +3V3.
    c(s, "C111", "100n", 29.21, 133.35, "NRST", "GND")
    s.part("Switch:SW_Push", "SW101", "BOOT0", 58.42, 125.73, 0, {"1": "+3V3", "2": "BOOT0"},
           "Button_Switch_SMD:SW_SPST_TL3342", fields={"Reference": (0, -3.81, None), "Value": (0, 3.81, None)})
    r(s, "R101", "10k", 73.66, 135.89, "BOOT0", "GND")

    s.note(20.32, 152.4, "MCU", [
        "STM32G473CBT6 (LQFP48, 128 KB flash, 128 KB SRAM), 170 MHz from the 24 MHz crystal.",
        "Pins as the devicetree boards/unimoc/drais/unimoc_drais.dts (unimoc repository):",
        "PA0..PA3 pedal signals and sensor supplies, PB1 the 12 V input (ADC1),",
        "PB4/PB5 sensor supply enables, PB12/PB13 FDCAN2, PB14 CAN standby,",
        "PB10/PB11/PB15 LEDs, PA11/PA12 USB (ROM DFU), PA13/PA14/PB3 SWD.",
        "PB8 is BOOT0: the firmware leaves it alone; the button starts the ROM DFU.",
        "VDDA and VREF+ from +3V3 through a ferrite (ADC reference).",
    ])
    return s


# ------------------------------------------------------------------------------------------------
def power_sheet():
    s = Sheet("power_supply.kicad_sch", "Power supply: 12 V in, 3V3", "Drais pedal unit", ref_base=200)
    y = 60.96
    s.part("Connector_Generic:Conn_01x02", "J201", "12V_IN", 20.32, y, 0, {"1": "-", "2": "GND"},
           "Connector_Molex:Molex_Micro-Fit_3.0_43650-0200_1x02_P3.00mm_Horizontal",
           fields={"Reference": (0, -5.08, None), "Value": (0, 7.62, None)}, mirror=True)
    s.part("Device:Polyfuse", "F201", "500mA", 40.64, y, 90, {}, "Fuse:Fuse_1206_3216Metric")
    s.part("Device:D_TVS", "D202", "SMAJ15CA", 53.34, y + 3.81, 90, {"1": "GND"}, SMA)
    s.part("Device:D_Schottky", "D201", "SS14", 66.04, y, 180, {}, SMA)
    s.part("Device:D_Schottky", "D203", "PMEG2010AEH", 78.74, y + 3.81, 270, {"2": "VBUS"},
           "Diode_SMD:D_SOD-123F", fields={"Reference": (-2.54, -1.27, "right"), "Value": (-2.54, 1.27, "right")})
    c(s, "C201", "10u 25V", 91.44, y + 3.81, "-", "GND", fp=C1206)
    c(s, "C202", "100n", 104.14, y + 3.81, "-", "GND")
    s.path("J201.1", "F201.1")
    s.path("F201.2", "D202.2", "D201.2", junctions=["D202.2"])
    s.path("D201.1", (72.39, y), "D203.1", "C201.1", "C202.1", (114.3, y),
           junctions=[(72.39, y), "D203.1", "C201.1", "C202.1"])
    s.power("+12V", 72.39, y, 90)

    s.part("Regulator_Switching:LMR14206", "U201", "LMR14206XMK", 127, y + 5.08, 0,
           {"5": "-", "4": "-", "2": "GND", "1": "-", "6": "-", "3": "FB"},
           "Package_TO_SOT_SMD:SOT-23-6",
           fields={"Reference": (-7.62, -10.16, "left"), "Value": (-7.62, 13.97, "left")})
    s.path((114.3, y), "U201.5", "U201.4", junctions=["U201.5"])
    c(s, "C203", "100n", 144.78, y + 1.27, "-", "-")
    s.path("U201.1", (142.24, y), (142.24, y - 2.54), "C203.1")
    s.part("Device:D_Schottky", "D204", "SS14", 152.4, y + 8.89, 270, {"2": "GND"}, SMA)
    s.part("Device:L", "L201", "10u", 165.1, y + 5.08, 90, {}, "Inductor_SMD:L_Taiyo-Yuden_NR-40xx")
    s.path("U201.6", "C203.2", "D204.1", "L201.1", junctions=["C203.2", "D204.1"])

    y3 = y + 5.08
    r(s, "R201", "33k", 185.42, y3 + 3.81, "-", "-")
    r(s, "R202", "10k", 185.42, y3 + 15.24, "-", "GND")
    c(s, "C204", "10u", 195.58, y3 + 3.81, "-", "GND", fp=C0805)
    c(s, "C205", "10u", 205.74, y3 + 3.81, "-", "GND", fp=C0805)
    r(s, "R203", "1k", 218.44, y3 + 3.81, "-", "-")
    s.part("Device:LED", "D205", "green", 218.44, y3 + 13.97, 90, {"1": "GND"}, LED0603)
    s.path("L201.2", (175.26, y3), "R201.1", "C204.1", "C205.1", "R203.1",
           junctions=[(175.26, y3), "R201.1", "C204.1", "C205.1"])
    s.power("+3V3", 175.26, y3, 90)
    node = (185.42, y3 + 8.89)
    s.path("R201.2", node, "R202.1", junctions=[node])
    s.path(node, (180.34, node[1]))
    s.label("FB", 180.34, node[1], 180)
    s.path("R203.2", "D205.2")

    # 12 V input sense for the ADC (PB1): 68k / 10k, 25.7 V full scale.
    r(s, "R204", "68k", 101.6, 104.14, "+12V", "-")
    r(s, "R205", "10k", 101.6, 115.57, "-", "GND")
    c(s, "C206", "100n", 111.76, 113.03, "-", "GND")
    node = (101.6, 109.22)
    s.path("R204.2", node, "R205.1", junctions=[node])
    s.path(node, "C206.1", (121.92, 109.22), junctions=["C206.1"])
    s.hlabel("VIN_SENSE", 121.92, 109.22, 0, "output")

    s.flag("+12V", 25.4, 96.52)
    s.flag("GND", 25.4, 106.68)
    s.flag("+3V3", 25.4, 116.84)
    for i in range(4):
        s.part("Mechanical:MountingHole", f"H20{i + 1}", "M3", 160.02 + i * 12.7, 109.22, 0, {},
               "MountingHole:MountingHole_3.2mm_M3", fields={"Reference": (0, -3.81, None),
                                                             "Value": (0, 3.81, None)})

    s.note(20.32, 134.62, "Power supply", [
        "12 V from the aux net (Micro-Fit 2-pin). Polyfuse 500 mA, TVS SMAJ15CA, SS14 against reverse polarity.",
        "USB VBUS feeds +12V through a low-drop Schottky for the DFU on the bench (the buck runs down to 4.5 V;",
        "the pedal sensors are not supplied properly then).",
        "LMR14206 buck (4.5-42 V in, 1.25 MHz, internal boot diode): 3.3 V = 0.765 V x (1 + 33k / 10k).",
        "Load: MCU about 60 mA, TCAN334 up to 70 mA, LEDs 6 mA.",
        "VIN_SENSE: 68k / 10k to PB1, 12 V reads 1.54 V.",
        "M3 mounting holes for the enclosure (positions from the layout).",
    ])
    return s


# ------------------------------------------------------------------------------------------------
def can_sheet():
    s = Sheet("can.kicad_sch", "CAN FD: TCAN334", "Drais pedal unit", ref_base=300)
    s.part("Interface_CAN_LIN:TCAN334", "U301", "TCAN334DR", 116.84, 82.55, 0,
           {"1": "TXD", "4": "RXD", "5": "SHDN", "8": "H:CAN_STB:input", "3": "+3V3", "2": "GND",
            "7": "CANH", "6": "CANL"}, "Package_TO_SOT_SMD:SOT-23-8",
           fields={"Reference": (5.08, -12.7, "left"), "Value": (5.08, 15.24, "left")})
    r(s, "R301", "11R", 63.5, 69.85, "H:CAN_TX:input", "TXD", rot=90)
    r(s, "R302", "11R", 63.5, 80.01, "H:CAN_RX:output", "RXD", rot=90)
    r(s, "R303", "10k", 76.2, 102.87, "+3V3", "CAN_STB")
    r(s, "R304", "10k", 88.9, 102.87, "SHDN", "GND")
    c(s, "C301", "100n", 139.7, 55.88, "+3V3", "GND")
    c(s, "C302", "1u", 152.4, 55.88, "+3V3", "GND")

    for ref, name, y in (("J301", "CAN_IN", 69.85), ("J302", "CAN_OUT", 95.25)):
        s.part("Connector_Generic:Conn_01x04", ref, name, 236.22, y, 0,
               {"1": "CAN_GND", "2": "CANL", "3": "CANH", "4": "CAN_PIN4"},
               "Connector_JST:JST_PH_S4B-PH-K_1x04_P2.00mm_Horizontal",
               fields={"Reference": (0, -7.62, None), "Value": (0, 8.89, None)})
    r(s, "R305", "11R", 205.74, 120.65, "CAN_GND", "GND")
    s.part("Device:D_TVS_Dual_AAC", "D301", "PESD2CANFD24V", 172.72, 76.2, 0,
           {"1": "CANH", "2": "CANL", "3": "GND"}, "Package_TO_SOT_SMD:SOT-23",
           fields={"Reference": (0, -5.08, None), "Value": (0, 7.62, None)})
    # Split termination, closed only on the node at the end of the bus.
    y = 128.27
    s.part("Jumper:SolderJumper_2_Open", "JP301", "TERM", 133.35, y, 0, {"1": "CANH", "2": "-"},
           "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
           fields={"Reference": (0, -3.81, None), "Value": (0, 3.81, None)})
    r(s, "R306", "62R", 148.59, y, "-", "-", rot=90, fp="Resistor_SMD:R_1206_3216Metric")
    s.part("Device:C", "C303", "4n7", 157.48, y + 3.81, 0, {"1": "-", "2": "GND"}, C0603,
           fields={"Reference": (-2.54, -1.27, "right"), "Value": (-2.54, 1.27, "right")})
    r(s, "R307", "62R", 166.37, y, "-", "-", rot=90, fp="Resistor_SMD:R_1206_3216Metric")
    s.part("Jumper:SolderJumper_2_Open", "JP302", "TERM", 181.61, y, 0, {"1": "-", "2": "CANL"},
           "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
           fields={"Reference": (0, -3.81, None), "Value": (0, 3.81, None)})
    s.path("JP301.2", "R306.1")
    s.path("R306.2", "C303.1", "R307.1", junctions=["C303.1"])
    s.path("R307.2", "JP302.1")

    s.note(20.32, 147.32, "CAN FD", [
        "TCAN334 at 3.3 V on FDCAN2 (PB12 RX, PB13 TX), 11R in series as on Jacobi.",
        "STB (PB14) pulled high: standby until the firmware drives it low. SHDN pulled low.",
        "CAN in and CAN out: JST PH 4-pin, the pinout of Jacobi: 1 GND through 11R, 2 CANL, 3 CANH,",
        "4 passed through. ESD: PESD2CANFD24V on CANH/CANL.",
        "Split termination 2 x 62R + 4n7 behind two solder jumpers, closed only at the end of the bus.",
    ])
    return s


# ------------------------------------------------------------------------------------------------
def interfaces_sheet():
    s = Sheet("interfaces.kicad_sch", "Interfaces: USB-C, SWD, LEDs", "Drais pedal unit", ref_base=400)
    s.part("Connector:USB_C_Receptacle_USB2.0_16P", "J401", "USB-C", 45.72, 76.2, 0,
           {"A4": "VBUS", "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM",
            "B7": "USB_DM", "A8": "~", "B8": "~", "A1": "GND", "SH": "GND"},
           "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
           fields={"Reference": (-10.16, -22.86, "left"), "Value": (2.54, 31.75, "left")})
    r(s, "R401", "5k1", 81.28, 99.06, "CC1", "GND")
    r(s, "R402", "5k1", 91.44, 99.06, "CC2", "GND")
    s.part("Power_Protection:USBLC6-2SC6", "U402", "USBLC6-2SC6", 116.84, 76.2, 0,
           {"1": "USB_DP", "3": "USB_DM", "6": "H:USB_DP", "4": "H:USB_DM", "5": "VBUS", "2": "GND"},
           "Package_TO_SOT_SMD:SOT-23-6",
           fields={"Reference": (3.81, -10.16, "left"), "Value": (3.81, 11.43, "left")})

    s.flag("VBUS", 132.08, 55.88)

    s.part("Connector_Generic:Conn_02x05_Odd_Even", "P401", "TC2050", 199.39, 64.77, 0,
           {"1": "+3V3", "3": "GND", "5": "GND", "9": "GND", "7": "~", "2": "H:SWDIO", "4": "H:SWCLK",
            "6": "H:SWO:input", "8": "~", "10": "H:NRST"},
           "Connector:Tag-Connect_TC2050-IDC-NL_2x05_P1.27mm_Vertical",
           fields={"Reference": (-2.54, -10.16, "left"), "Value": (-2.54, 10.16, "left")})

    for i, (name, colour) in enumerate((("RUN", "green"), ("ERROR", "red"), ("CAN", "yellow"))):
        y = 116.84 + i * 10.16
        r(s, f"R40{i + 3}", "510R", 182.88, y, f"H:LED_{name}:input", "-", rot=90)
        s.part("Device:LED", f"D40{i + 1}", f"{name} {colour}", 198.12, y, 180, {"1": "GND"}, LED0603,
               fields={"Reference": (0, -3.81, None), "Value": (0, 3.81, None)})
        s.path(f"R40{i + 3}.2", f"D40{i + 1}.2")

    s.note(20.32, 142.24, "Interfaces", [
        "USB-C: the DFU of the ROM bootloader (first flash, recovery); 5k1 on CC1/CC2 (sink),",
        "USBLC6-2SC6 against ESD. VBUS powers the board through the power supply sheet.",
        "SWD: Tag-Connect TC2050 (Cortex 10-pin pinout), SWO on PB3.",
        "LEDs RUN, ERROR, CAN: active high, 510R, behind the PETG window of the enclosure.",
    ])
    return s


# ------------------------------------------------------------------------------------------------
def pedal_sheet():
    s = Sheet("pedal.kicad_sch", "Pedal input", "Drais pedal unit: one instance per pedal", ref_base=500)
    # Sensor supply: switched, current-limited 5 V LDO; its output sensed through 10k / 15k.
    y = 50.8
    s.part("Device:C", "C501", "1u 25V", 88.9, y + 3.81, 0, {"1": "-", "2": "GND"}, C0603,
           fields={"Reference": (-2.54, -1.27, "right"), "Value": (-2.54, 1.27, "right")})
    s.part("Regulator_Linear:AP2204K-5.0", "U501", "AP2204K-5.0", 106.68, y + 2.54, 0,
           {"1": "-", "3": "EN", "2": "GND", "4": "~", "5": "-"}, SOT23_5,
           fields={"Reference": (-5.08, -6.35, "left"), "Value": (-5.08, 10.16, "left")})
    s.path((81.28, y), "C501.1", "U501.1", junctions=["C501.1"])
    s.power("+12V", 81.28, y, 90)
    c(s, "C502", "2u2", 124.46, y + 3.81, "-", "GND")
    r(s, "R502", "10k", 137.16, y + 3.81, "-", "-")
    r(s, "R503", "15k", 137.16, y + 15.24, "-", "GND")
    c(s, "C503", "100n", 147.32, y + 13.97, "-", "GND")
    s.path("U501.5", "C502.1", "R502.1", (154.94, y), junctions=["C502.1", "R502.1"])
    s.label("VSENSOR", 154.94, y, 0)
    node = (137.16, y + 10.16)
    s.path("R502.2", node, "R503.1", junctions=[node])
    s.path(node, "C503.1", (160.02, node[1]), junctions=["C503.1"])
    s.hlabel("SUPPLY", 160.02, node[1], 0, "output")
    r(s, "R501", "100k", 68.58, 64.77, "-", "GND")
    s.path((58.42, 60.96), "R501.1", (73.66, 60.96), junctions=["R501.1"])
    s.hlabel("EN", 58.42, 60.96, 180, "input")
    s.label("EN", 73.66, 60.96, 0)

    # Connector, ESD and the signal divider 10k / 20k with 100 nF.
    s.part("Connector_Generic:Conn_01x03", "J501", "PEDAL", 25.4, 91.44, 0, {"1": "-", "2": "GND", "3": "-"},
           "Connector_JST:JST_PH_S3B-PH-K_1x03_P2.00mm_Horizontal",
           fields={"Reference": (0, -6.35, None), "Value": (0, 7.62, None)}, mirror=True)
    s.part("Device:D_TVS", "D502", "PESD5V0S1BA", 45.72, 82.55, 90, {"1": "GND"}, SOD323)
    s.path("J501.1", (35.56, 88.9), (35.56, 78.74), "D502.2", (55.88, 78.74), junctions=["D502.2"])
    s.label("VSENSOR", 55.88, 78.74, 0)
    s.part("Device:D_TVS", "D501", "PESD5V0S1BA", 50.8, 97.79, 90, {"1": "GND"}, SOD323)
    r(s, "R504", "10k", 71.12, 93.98, "-", "-", rot=90)
    r(s, "R505", "20k", 83.82, 97.79, "-", "GND")
    c(s, "C504", "100n", 93.98, 97.79, "-", "GND")
    s.path("J501.3", "D501.2", "R504.1", junctions=["D501.2"])
    s.path("R504.2", "R505.1", "C504.1", (104.14, 93.98), junctions=["R505.1", "C504.1"])
    s.hlabel("SIG", 104.14, 93.98, 0, "output")

    s.note(20.32, 127, "Pedal input", [
        "One three-wire Hall pedal (JST PH 3-pin): 1 +5 V, 2 GND, 3 signal, about 1 V released to 4.6 V pressed.",
        "AP2204K-5.0 per pedal: switched (EN from PB4 / PB5, 100k: off at reset), current limited, thermal shutdown.",
        "SUPPLY: the sensor 5 V through 10k / 15k to the ADC (5 V reads 3.0 V): a reading counts only while its",
        "supply is in range. SIG: 10k / 20k, an open wire reads 0 V, a short to +5 V reads 3.33 V (above the",
        "4.8 V range limit). 100 nF: 0.7 ms filter. PESD5V0S1BA on the connector pins.",
        "Instances: drive pedal (PA0 signal, PA2 supply, PB4 enable), brake pedal (PA1, PA3, PB5).",
    ])
    return s


# ------------------------------------------------------------------------------------------------
def sheet_block(root, name, file, x, y, w, h, pins, page, sheet_uuid, root_uuid):
    """A sheet block; pins: (name, side 'L'/'R', shape, net on the root)."""
    el = ["sheet", ["at", x, y], ["size", w, h], ["exclude_from_sim", "no"], ["in_bom", "yes"],
          ["on_board", "yes"], ["dnp", "no"], ["fields_autoplaced", "yes"],
          ["stroke", ["width", 0.1524], ["type", "solid"]], ["fill", ["color", 0, 0, 0, 0]],
          ["uuid", sheet_uuid],
          ["property", Q("Sheetname"), Q(name), ["at", x, round(y - 0.7116, 4), 0], ["show_name", "no"],
           ["do_not_autoplace", "no"], ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "bottom"]]],
          ["property", Q("Sheetfile"), Q(file), ["at", x, round(y + h + 0.5846, 4), 0], ["show_name", "no"],
           ["do_not_autoplace", "no"],
           ["effects", ["font", ["size", 1.27, 1.27]], ["justify", "left", "top"], ["hide", "yes"]]]]
    counts = {"L": 0, "R": 0}
    for pname, side, shape, net in pins:
        counts[side] += 1
        py = round(y + 2.54 * counts[side] + 1.27, 4)
        if side == "L":
            px, ang, just, ex, lab = x, 180, "left", x - 2.54, 180
        else:
            px, ang, just, ex, lab = round(x + w, 4), 0, "right", round(x + w + 2.54, 4), 0
        el.append(["pin", Q(pname), shape, ["at", px, py, ang], ["uuid", uid("root", name, "pin", pname)],
                   ["effects", ["font", ["size", 1.27, 1.27]], ["justify", just]]])
        root.wire(px, py, ex, py)
        root.label(net, ex, py, lab)
    el.append(["instances", ["project", Q("drais"), ["path", Q("/" + root_uuid), ["page", Q(str(page))]]]])
    root.items.append(el)


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    root_uuid = str(uid("drais root"))
    root = Sheet("drais.kicad_sch", "Drais: pedal unit", "unimoc cart: drive and brake pedal on Cyphal/CAN FD")

    sheets = [
        ("mcu", mcu_sheet(), 2),
        ("power_supply", power_sheet(), 3),
        ("can", can_sheet(), 4),
        ("interfaces", interfaces_sheet(), 5),
    ]
    pedal = pedal_sheet()
    blocks = {
        "mcu": (132.08, 38.1, 40.64, 50.8, [
            ("DRIVE_PEDAL", "L", "input", "DRIVE_PEDAL"), ("DRIVE_PEDAL_5V", "L", "input", "DRIVE_PEDAL_5V"),
            ("DRIVE_PEDAL_EN", "L", "output", "DRIVE_PEDAL_EN"), ("BRAKE_PEDAL", "L", "input", "BRAKE_PEDAL"),
            ("BRAKE_PEDAL_5V", "L", "input", "BRAKE_PEDAL_5V"), ("BRAKE_PEDAL_EN", "L", "output", "BRAKE_PEDAL_EN"),
            ("VIN_SENSE", "L", "input", "VIN_SENSE"),
            ("CAN_TX", "R", "output", "CAN_TX"), ("CAN_RX", "R", "input", "CAN_RX"),
            ("CAN_STB", "R", "output", "CAN_STB"), ("USB_DP", "R", "bidirectional", "USB_DP"),
            ("USB_DM", "R", "bidirectional", "USB_DM"), ("SWDIO", "R", "bidirectional", "SWDIO"),
            ("SWCLK", "R", "bidirectional", "SWCLK"), ("SWO", "R", "output", "SWO"),
            ("NRST", "R", "bidirectional", "NRST"), ("LED_RUN", "R", "output", "LED_RUN"),
            ("LED_ERROR", "R", "output", "LED_ERROR"), ("LED_CAN", "R", "output", "LED_CAN")]),
        "power_supply": (40.64, 116.84, 35.56, 12.7, [("VIN_SENSE", "R", "output", "VIN_SENSE")]),
        "can": (215.9, 38.1, 33.02, 15.24, [
            ("CAN_TX", "L", "input", "CAN_TX"), ("CAN_RX", "L", "output", "CAN_RX"),
            ("CAN_STB", "L", "input", "CAN_STB")]),
        "interfaces": (215.9, 66.04, 33.02, 27.94, [
            ("USB_DP", "L", "bidirectional", "USB_DP"), ("USB_DM", "L", "bidirectional", "USB_DM"),
            ("SWDIO", "L", "bidirectional", "SWDIO"), ("SWCLK", "L", "bidirectional", "SWCLK"),
            ("SWO", "L", "input", "SWO"), ("NRST", "L", "bidirectional", "NRST"),
            ("LED_RUN", "L", "input", "LED_RUN"), ("LED_ERROR", "L", "input", "LED_ERROR"),
            ("LED_CAN", "L", "input", "LED_CAN")]),
    }
    pro_sheets = [[root_uuid, "drais"]]
    for name, sheet, page in sheets:
        su = str(uid("sheet", name))
        sheet.instances = [(f"/{root_uuid}/{su}", 0)]
        x, y, w, h, pins = blocks[name]
        sheet_block(root, name, sheet.file, x, y, w, h, pins, page, Q(su), root_uuid)
        pro_sheets.append([su, name])
    pedal.instances = []
    for i, (name, prefix, page) in enumerate((("pedal_drive", "DRIVE_PEDAL", 6), ("pedal_brake", "BRAKE_PEDAL", 7))):
        su = str(uid("sheet", name))
        pedal.instances.append((f"/{root_uuid}/{su}", i * 100))
        sheet_block(root, name, pedal.file, 40.64, 38.1 + i * 33.02, 35.56, 17.78, [
            ("SIG", "R", "output", prefix), ("SUPPLY", "R", "output", prefix + "_5V"),
            ("EN", "R", "input", prefix + "_EN")], page, Q(su), root_uuid)
        pro_sheets.append([su, name])

    root.note(20.32, 147.32, "Drais: pedal unit of the unimoc cart", [
        "Reads the drive and the brake pedal (three-wire Hall sensors) and publishes unimoc.cart.PedalState",
        "on Cyphal / CAN FD. Firmware: unimoc repository, board unimoc_drais (docs/zuse_plan.md, section 6).",
        "70 x 50 mm, two layers, all parts on the top side (0603 and larger), JLCPCB.",
        "Sheets: pedal_drive and pedal_brake (one file, two instances), mcu, power_supply, can, interfaces.",
        "Supply: 12 V from the aux net; 3.3 V buck; one switched 5 V LDO per pedal sensor.",
        "Pin changes are made here and in boards/unimoc/drais/unimoc_drais.dts.",
    ])

    files = [(root, root_uuid)] + [(s, None) for _, s, _ in sheets] + [(pedal, None)]
    for sheet, ru in files:
        with open(os.path.join(out_dir, sheet.file), "w", encoding="utf-8") as f:
            f.write(sheet.render(DATE, REV, None, Q(ru) if ru else None))

    pro_path = os.path.join(out_dir, "drais.kicad_pro")
    pro = {}
    if os.path.exists(pro_path):
        with open(pro_path, encoding="utf-8") as f:
            pro = json.load(f)
    pro.setdefault("meta", {"filename": "drais.kicad_pro", "version": 3})
    pro["sheets"] = pro_sheets
    pro.setdefault("schematic", {})["top_level_sheets"] = [
        {"filename": "drais.kicad_sch", "name": "drais", "uuid": root_uuid}]
    with open(pro_path, "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
