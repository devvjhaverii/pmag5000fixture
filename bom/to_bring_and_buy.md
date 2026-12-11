# To bring from home / buy (updated 2026-12-09)

## Buy
- [ ] **3 A rectifier diodes for D1/D2 (main solenoids)** – 1N5408 (any of 1N5400–1N5408), or 1N5822 (3 A Schottky). Rated ≥ 50 V. A few spares. No record that 1N5408 was ever ordered (checked 2026-12-09). 1N4001 can stand in meanwhile (works on the ~2 A flyback pulse but with little margin) – swap when these arrive.
- [ ] Insulated-terminal ratcheting crimper (red/blue/yellow, 22–10 AWG) – if not already on hand; also does heat-shrink butt splices.
- [ ] Heat-shrink butt splices, blue (16–14 AWG) – for the 75 V joints (F1 holder leads, IPC-5 black ↔ converter black).
- [ ] Screws for the toggle clamps (size not recorded yet – see build log).
- [ ] Mounting screws for the protoboard, terminal bars and DC-DC converter (sizes to measure – see electrical/electrical_box_requirements.md).

## Ordered / arriving
- [ ] Mini-blade inline fuse holder, 16 AWG (Gaoekoius) – due Thu 2026-12-10. Use the ANM80-3A; discard the 10 A fuses it ships with.

## Bring from home
- [ ] Female Dupont jumper wires (display done; spares useful).
- [ ] Extra 22 AWG hook-up wire, some BLACK.

## Maybe buy
- [ ] Insulated ferrules for 26–24 AWG (0.14–0.25 mm²).
- [ ] Twin-entry ferrules (2 × 22 AWG).
- [ ] 20 AWG solid wire – for T18 (Q2, 2 A); not needed if two 22 AWG in parallel are used.

## IR beam wire budget (DFRobot SEN0503 = transmitter + receiver per beam)
- Transmitter: 2 wires (red 5 V, black GND). Receiver: 3 wires (red 5 V, black GND, white OUT).
- At the sensor end, TX red + RX red → one long red; TX black + RX black → one long white (GND); RX white → one long yellow (signal).
