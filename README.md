# Drais

Pedal unit of the [unimoc](https://github.com/Tecnologic/unimoc) cart: reads
the drive and the brake pedal and publishes the pedal state on the Cyphal/CAN
FD bus. The firmware lives in the unimoc repository.

| | |
|---|---|
| Board directory (firmware) | `boards/unimoc/drais/` |
| Board name | `unimoc_drais` |
| Cyphal node name | `org.unimoc.drais` |
| Plan | `docs/zuse_plan.md`, section 6, in the unimoc repository |

Karl Drais built the Laufmaschine (1817), the first two-wheeler moved by
the rider's feet: this board reads the rider's feet.

## Board

- STM32G473CBT6 (LQFP48, 128 KB flash, 128 KB SRAM), 24 MHz crystal.
- **70 × 50 mm**, two layers, all parts on the top side, 0603 and larger,
  made and assembled at JLCPCB.
- Mounted at the front of the cart between the pedals, in a 3D-printed
  enclosure (ABS or ASA, still to be drawn, `mechanical/enclosure/`).
- Supply: 12 V from the aux net (reverse polarity protection, TVS, fuse),
  5 V and 3.3 V on board.

## Connectors

| Where | Connector | Signals |
|---|---|---|
| Left short side | JST PH 3-pin | Drive pedal: +5 V (switched, current limited), GND, signal |
| Right short side | JST PH 3-pin | Brake pedal: +5 V (switched, current limited), GND, signal |
| Inner long side | JST PH 4-pin horizontal (S4B-PH-K), ×2 | CAN in, CAN out, the pinout of Jacobi: 1 GND (through 11 Ω), 2 CANL, 3 CANH, 4 not connected |
| Inner long side | Molex Micro-Fit 3.0, 2-pin | +12 V, GND |
| Outer long side | USB-C | DFU of the ROM bootloader (first flash, recovery) |
| On the board | Tag-Connect TC2050 | SWD, SWO, NRST |
| On the board | Button | BOOT0 (PB8) for the DFU |

The pedals are bought three-wire Hall sensors (+5 V, GND, signal about 1 V
released to 4.6 V pressed). Each signal goes through a 10k / 20k divider
with a pull-down (an open wire reads 0 V) and an RC filter to the ADC.

## LEDs

RUN, ERROR and CAN, placed so that they shine through a window of
transparent PETG in the enclosure (at the board edge, or under a light
pipe).

## Pins

The pin assignment is the devicetree `boards/unimoc/drais/unimoc_drais.dts`
in the unimoc repository (written before the schematic, built by twister);
the schematic follows it, or changes it there too.

| Pin | Function |
|---|---|
| PA0 | Drive pedal signal (ADC1_IN1) |
| PA1 | Brake pedal signal (ADC1_IN2) |
| PA2 | Drive pedal 5 V sense (ADC1_IN3) |
| PA3 | Brake pedal 5 V sense (ADC1_IN4) |
| PB1 | 12 V supply sense (ADC1_IN12) |
| PB4 | Drive pedal 5 V enable |
| PB5 | Brake pedal 5 V enable |
| PB12, PB13 | FDCAN2 RX, TX |
| PB14 | CAN transceiver standby |
| PB10, PB11, PB15 | LED RUN, ERROR, CAN |
| PA11, PA12 | USB DM, DP |
| PA13, PA14, PB3 | SWDIO, SWCLK, SWO |
| PB8 | BOOT0 |
| PF0, PF1 | 24 MHz crystal |

## Repository

KiCad 10. Own footprints in `footprints/drais.pretty`, everything else from
the KiCad standard libraries, as in
[unimoc_jacobi](https://github.com/Tecnologic/unimoc_jacobi). Datasheets in
`datasheets/`, the enclosure in `mechanical/enclosure/`, the JLCPCB data in
`production/jlcpcb/`. The rules for schematics and layout are in
`AGENTS.md`.

## License

The hardware design (schematics, layout, footprints, production data and
the enclosure) is released under the CERN Open Hardware Licence Version 2 -
Permissive (CERN-OHL-P-2.0), see `LICENSE`. The firmware in the unimoc
repository is Apache-2.0. Datasheets in `datasheets/` belong to their
manufacturers and are not covered.

### Why permissive

Use it, copy it, build it into your own product, commercial or not: that is
what the licence is for, and you owe nothing back. The design is not secret
know-how; much of it was made together with AI tools, and protecting it is
worth less than making it easy to use.

If you improve the board or fix a mistake, a pull request is very welcome,
even a rough one. If you would rather not share it, that is fine too: a good
idea we see in use gets rebuilt here, and maybe better. Either way the
project gains, so just open a pull request.
