# Agent rules for this repository

Drais is a KiCad 10 project (`drais.kicad_pro`, root sheet `drais.kicad_sch`), with the rules of
unimoc_jacobi.
These rules apply to every schematic change, by humans and by agents.

## Schematic sheet rules

1. **Every sheet is A4.** No A3 or larger. If a sheet does not fit on A4, split it
   into more sheets (new sheets are welcome).
2. **Hierarchy follows the functions.** `drais` -> pedal_drive and pedal_brake (two
   instances of `pedal.kicad_sch`), mcu, power_supply, can, interfaces (USB-C, SWD, LEDs).
   A sheet is either an overview (only sheet blocks and notes) or a leaf (only parts).
3. **Every sheet has a title block and notes.** Fill in `title`, `date`, `rev`,
   `company` and add a bold heading plus short text notes on the sheet itself:
   what the sheet does, key parts and values, what connects to it. Put notes in free
   space, never over parts or wires.
4. **One function per sheet.** Keep a sheet readable at a glance: one stage or
   one connector group. Repeated circuits use one file with
   several sheet instances.
5. **Signals leave a sheet through hierarchical labels**, named the same as the net
   on the parent sheet. Supplies use power symbols (`+12V`, `+5V`, `+3V3`, `GND`, ...).
   Do not use global labels for signals.
6. **Overview sheets** connect sheet pins with a short wire stub and a net label
   (same name on both ends). No long cross-sheet wire spaghetti.
7. **Wiring style.** Everything on the 1.27 mm grid. Wire directly to pins where it
   is short and clear. Use a net label or a power symbol where a wire would cross
   others. Flow left to right: inputs left, outputs right, supply up, ground down.
   Put a junction on every T connection, including at the end of a bus.
8. **ERC clean.** Every supply net has a `PWR_FLAG` once. No new ERC warnings or
   errors compared to the commit before.
9. **The pins follow the devicetree** `boards/unimoc/drais/unimoc_drais.dts` in the unimoc
   repository. A pin change is made in both places.

## The schematic is generated

`scripts/schematic/build.py` writes every sheet and the sheet list of `drais.kicad_pro` from
the KiCad 10 standard symbol libraries (`KICAD10_SYMBOL_DIR`, default
`/usr/share/kicad/symbols`). Change the script and run it again
(`python3 scripts/schematic/build.py` from the repository root) rather than editing the
sheets by hand; the UUIDs are derived from names, so a rebuild keeps them. Then run the ERC
and look at the PDF as below.

## Rules for refactors

- A refactor must not change the netlist. Export it before and after with
  `kicad-cli sch export netlist --format kicadsexpr` and compare the pin sets of
  every net (net names may change because of the hierarchy path, pin sets may not).
- Keep reference designators and sheet UUIDs of existing sheets (the PCB and the
  project sheet list depend on them). Add new sheets to `sheets` in `drais.kicad_pro`.
- Number pages in reading order, the root first.
- Check the result visually: `kicad-cli sch export pdf drais.kicad_sch`, then look
  at every changed page.
- Run `kicad-cli sch erc drais.kicad_sch` and compare with the baseline.

## PCB rules

- 70 × 50 mm. The pedal connectors on the short sides (drive pedal left,
  brake pedal right), CAN in, CAN out and the 12 V supply on the inner long side.
- All parts on the top side, 0603 and larger (JLCPCB assembly).
- The status LEDs where a window of transparent PETG in the enclosure shows them.
- Check with `kicad-cli pcb drc --schematic-parity` (no errors, no unconnected
  items).

## Other

- Datasheets go to `datasheets/`, footprints to `footprints/drais.pretty`.
- Commit messages: short imperative subject, then a line or two of why.
