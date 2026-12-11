# Electrical box and power box: requirements (started 2026-12-09)

Living doc. Requirements are written down as the user said them (voice), in order. Open questions are collected at the end; nothing here is final until confirmed. Part names follow docs/build_log.md.

## Layout concept (user's choice)
- Two separate enclosures, kept apart on purpose ("better practice"): a **power box** and an **electrical box**.
- Reason given: the IoT relay box and the Teknic IPC-5 are the big power items, and their wires are long and need space, so they stay out of the box that holds the protoboard and connecting equipment.

## Mains and power box
- Mains cable goes from the wall to the **power box**.
- Inside the power box: the **IoT relay box** and the **Teknic IPC-5 power supply**.
- The IoT relay box has **two control wires to the E-stop**, so the power box must sit close enough that those wires reach the E-stop.

## Outputs from the power box
- Two separate output areas (two cable exits):
  1. One area of output to the **electrical box**.
  2. One area of output to the **motor** itself (motor needs a power cable and a control/data cable).
- A **thick wire** runs from the IPC-5 to the **DC-DC converter**.

## Electrical box enclosure (user, 2026-12-09 16:19)
- **Removable front / side panel**, screwed on (not glued or fixed), so the inside can be opened for wiring and service.
- **Removable top panel** carrying **all the buttons and the screen**, also screwed on, so it can be taken off with the parts still mounted on it.
- Implication: the panel wires (E-stop, STOP, GO, two selectors, screen) need **enough slack** to lift the top panel off and set it beside the box, or a disconnect point. Not decided which.

## Inside the electrical box
- Contains the protoboard and the connecting equipment.
- The protoboard will be mounted **inverted**.
- Because of that, the **DC-DC converter** and the **12 V screw-terminal blocks** (barrier strip) are to be **screwed down to the base of the electrical box**.
  - DC-DC converter: **two screw holes and four slots** for mounting.
  - 12 V terminal blocks: mounting screws at **both ends** (two per block, as stated).

## Ground-floor layout (user, 2026-12-09)
- Order on the ground floor (the base of the electrical box), as power comes in from the power box: **the two screw-terminal bars first, then the DC-DC converter to the right of them.**
- Note: electrically the 75 V thick cable feeds the converter first and the 12 V then goes to the terminal bars. With the bars placed first, the 75 V cable has to run past them to reach the converter. Keep it routed clear of the 12 V bars and insulated. Decided (question 7).

## Levels inside the electrical box (user, 2026-12-09)
- **Ground floor:** terminal bars, then DC-DC converter.
- **First floor:** the protoboard, on an **elevated surface** above the ground floor; also the **buzzer** (in front of the protoboard) and the **microphone** (facing the ProMag).
- **Second floor (top panel), facing north:** the **screen and the five push buttons / switches**.
- Wires from the **IoT relay box** (power and E-stop wires) go to the protoboard on the first floor.

## Panel layout decision (user, 2026-12-09)
- Protoboard sits with its **screw terminals facing north**.
- Second floor / top panel, facing north: screen + E-stop, STOP, GO and the two selector switches (1/100/5000 and front/back) – "five" to confirm.
- First floor: buzzer and microphone, mic facing the ProMag.
- 22 mm switch holes: IDEC HW sheet (p. 41) panel cut about Ø22.3 mm with anti-rotation notch, panel 0.8–6.0 mm thick, locking-ring torque 2.0 N·m (read from a scanned drawing – verify). APIELE and TWTADE switches: check their hole size on the parts. Each switch is held by its own locking ring (supplied with the switch).

## Action items
- [ ] **Find the mounting screw size and length** for (a) the two 12 V screw-terminal bars and (b) the DC-DC converter (two holes and four slots), plus (c) the protoboard on its elevated surface. Measure hole diameters (a 3.2–3.5 mm hole suggests M3, 4.3–4.5 mm suggests M4 – verify).
- [ ] Screw size / method for the removable front-side panel and top panel (e.g. heat-set inserts or nuts in printed parts – not decided).
- [ ] Also look up the requirements for the power box (what goes in it, space for the long IPC-5 and relay-box wires).

## Open questions (to confirm before building)
1. ~~Microcontroller supply~~ **Answered: the 5 V adapter** on the relay box always-on outlet.
2. ~~F1 location~~ **Answered: F1 sits at the converter**, inside the electrical box. The thick 75 V cable from the IPC-5 is therefore unfused up to F1.
3. ~~"Base" of the box~~ **Answered: the base is the floor.**
4. **Terminal blocks.** Assumed to be the 12 V barrier strip (TB1 slots 1–5, TB2 slots 7–12). Confirm, and measure its mounting-hole spacing and the converter's hole and slot spacing.
5. **Cable exits.** Sizes of the two output exits (to the electrical box, to the motor) and strain relief are not yet specified.
6. Box sizes, material and ventilation not yet discussed. The converter is 300 W rated, so heat and airflow need a look.
7. ~~Layout order vs power path~~ **Decided: terminal bars first, converter second.** Route the 75 V cable clear of the 12 V bars.
8. ~~Wires to the protoboard~~ **Answered: yes, the E-stop wires** also go to the protoboard.
9. ~~Microphone height~~ **Answered: first floor.**
10. **Top panel removal:** slack loops in the panel / screen wires, or plug-in disconnects? Not decided.

## Related
- docs/build_log.md: power wiring (IPC-5 outputs, converter, TB1/TB2, W24 star ground, relay control wires).
