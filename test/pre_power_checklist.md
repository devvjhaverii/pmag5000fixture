# Pre-power checklist (2026-12-02)

Board letters (Section 1 rows t–k, Section 2 rows j–a). Meter in beep (continuity) mode unless a resistance is given. Pico OUT, nothing plugged in, no off-board wiring (solenoids, 12 V, ClearPath) connected.

## 0. Confirm these are done (they were open in the log)
- [ ] C1 fitted: + leg i2, stripe leg i3, legs sleeved.
- [ ] 3.3 V link i5 → bottom rail + col 22.
- [ ] Top rail feeds: g40 → top rail + col 44; middle rail − col 58 → top rail − col 58.
- [ ] GP15 wire a20 → q41 put back.
- [ ] T1 ferrule problem solved (supply wires fit T1 properly).

## 1. Look before you measure
- [ ] No solder bridges between neighbouring pads – especially the Pico socket rows (c and h, cols 1–20) and the Phase 8 area.
- [ ] No solder splashes, no cut leads lying loose, no bare metal showing.
- [ ] D6 (1N5819) band at j2. D5 band at q57. C1 stripe at i3.
- [ ] All 8 MOSFETs (Q1–Q7 row o, Q8 row p): printed face toward the bottom of the board, tab toward the top.

## 2. Rail shorts (most important – all must be SILENT)
- [ ] +5 V (middle rail +) ↔ GND (middle rail −). In Ω mode expect roughly 35 kΩ (R17 + R18 + R19 in series), not a short.
- [ ] 3.3 V (bottom rail +) ↔ GND.
- [ ] +5 V ↔ 3.3 V.
- [ ] Top rail + ↔ top rail −.
- [ ] Top rail + ↔ +5 V.
- A brief chirp that stops is a capacitor charging; a steady beep is a short.

## 3. Rails that SHOULD be joined (beep)
- [ ] Top rail − ↔ middle rail − ↔ bottom rail − (all GND).
- [ ] Bottom rail + ↔ top rail + ↔ j5 ↔ h40 (all 3.3 V).
- [ ] T1 j60 ↔ middle rail +; T1 j62 ↔ middle rail −.
- [ ] D6 in diode mode: red on middle rail +, black on j2 → about 0.15–0.45 V; reversed → OL.

## 4. Pico sockets
- [ ] One probe on +5 V rail, touch every socket hole (c1–c20, h1–h20): NO beeps. 5 V on a GPIO pin would damage the Pico.
- [ ] One probe on GND: only c3, c8, c13, c18, h3, h8, h13, h18 beep (the Pico's GND pins).
- [ ] h4 (3V3_EN) must NOT beep to GND.
- [ ] h1 (VBUS) beeps to nothing.
- [ ] Neighbouring socket holes don't beep to each other (apart from GND pins).

## 5. Phase 3 – operator inputs
- [ ] e30 ↔ c19, e32 ↔ c17, e34 ↔ c16, e36 ↔ c15, e38 ↔ c14, e40 ↔ c12: beep.
- [ ] Each of those screws ↔ 3.3 V rail: about 560 Ω.
- [ ] e42, e44 ↔ GND: beep.
- [ ] Added 2026-12-05: T28 e46/e48 and T29 e54/e56 (panel GND, links a46/a48/a54/a56 → bottom rail − same column): each ↔ GND beep; each ↔ +5 V and 3.3 V silent.
- [ ] Neighbouring screws: silent.

## 6. Phase 4 – display
- [ ] j28 ↔ h20, j30 ↔ h19, j32 ↔ h17, j34 ↔ h16, j36 ↔ h15, j38 ↔ h14: beep.
- [ ] j24 (VCC) ↔ 3.3 V: beep. j24 ↔ +5 V: silent.
- [ ] j26 ↔ GND: beep. j40 ↔ 3.3 V: beep.

## 7. Phase 5 – buzzer
- [ ] a20 ↔ r41: beep (GP15 wire).
- [ ] a20 ↔ p47 (Q8 gate): about 220 Ω (R8).
- [ ] p47 ↔ GND: about 10 kΩ (R16).
- [ ] t49 (Q8 source) ↔ GND: beep.
- [ ] t53 ↔ p48 (Q8 drain): beep. t55 ↔ 3.3 V: beep.
- [ ] D5 diode mode: red q53, black q57 → about 0.5–0.7 V; reversed → OL.
- [ ] Q8 diode mode: red t49, black t53 → about 0.4–0.7 V; reversed → OL.

## 8. Phase 6 – beams and mic
- [ ] t1 ↔ j7, t3 ↔ j9, t10 ↔ j10, t12 ↔ j12: beep.
- [ ] t1 ↔ 3.3 V and t3 ↔ 3.3 V: about 10 kΩ each (R27, R26).
- [ ] t14 ↔ 3.3 V: beep. t16 ↔ GND: beep.
- [ ] t18, t20 ↔ GND: beep. t22, t24 ↔ +5 V: beep.

## 9. Phase 8 – driver channels

| Ch | Terminal | DRAIN screw | SOURCE/GND screw | Gate | GPIO hole |
|---|---|---|---|---|---|
| Q1 | T17 | k4 | k6 (source) | o3 | b1 |
| Q2 | T18 | t26 | t28 (source) | o9 | b2 |
| Q3 | T19 | t30 | t32 (source) | o15 | b4 |
| Q4 | T20 | t34 | t36 (source) | o21 | b5 |
| Q5 | T21 | t38 | t40 (GND) | o27 | b6 |
| Q6 | T22 | t60 | t62 (GND) | o33 | b7 |
| Q7 | T23 | k40 | k42 (GND) | o39 | b9 |

For each channel:
- [ ] MOSFET's metal tab (the flat metal plate with the hole, at the top of the MOSFET) ↔ that channel's DRAIN screw (table above, e.g. Q1: k4; Q2: t26): beep. The tab is wired inside the MOSFET to its middle leg (drain), so this proves the drain is reaching its screw.
- [ ] Meter check only – do NOT add any wire. MOSFET's right leg (source, gate column + 2) ↔ that channel's SOURCE/GND screw: beep. Pairs: Q1 o5 ↔ k6, Q2 o11 ↔ t28, Q3 o17 ↔ t32, Q4 o23 ↔ t36, Q5 o29 ↔ t40, Q6 o35 ↔ t62, Q7 o41 ↔ k42. This proves the back jumpers (and moved-terminal wires) carry the source to its screw.
- [ ] Gate ↔ GPIO hole: about 220 Ω.
- [ ] Gate ↔ source leg: about 10 kΩ.
- [ ] Diode mode, red on source leg, black on drain: about 0.4–0.7 V; reversed → OL.
- [ ] Q5–Q7 GND screws ↔ GND rail: beep.
- [ ] Q1–Q4 SOURCE screws ↔ GND rail: SILENT for now (they reach GND through the off-board star ground later).
- [ ] DRAIN screws ↔ anything else: silent. Neighbouring screws: silent.

## 10. Phase 8 – HLFB and ClearPath +5 V
- [ ] k49 ↔ +5 V: about 4.7 kΩ (R17).
- [ ] k51 ↔ GND: beep.
- [ ] k49 ↔ n53: about 10 kΩ (R18). n53 ↔ GND: about 20 kΩ (R19).
- [ ] n53 ↔ b10 (GP7): beep.
- [ ] T26 k55, k57 and T27 k59, k61 ↔ +5 V: beep.

## 11. Phase 9 – relay / E-stop output
- [ ] T16 (moved 2026-12-05 to e50/e52): e50 ↔ c11 (GP8): beep. e52 ↔ GND: beep. e50 ↔ GND and e50 ↔ e52: silent.
- [ ] Old holes e46 / e48: no longer connected to anything (old GP8 wire and GND link removed).

## 12. First power-on, Pico OUT
1. Connect the supply to T1: red → j60, black → j62.
2. Switch on. Measure:
   - T1: 5.0–5.25 V.
   - Middle rail +: same.
   - j2 (VSYS): about 4.6–4.8 V.
   - 3.3 V rails: about 0 V (the Pico makes the 3.3 V, and it's not in yet).
3. Feel for anything warm, smell for burning. If anything is wrong, unplug at once.
4. Switch off. Wait until j2 reads about 0 V.

## 13. Insert the Pico, then power on again
1. Power off. Push the Pico in once, USB end at column 1, every pin in its socket.
2. Power on. Measure:
   - 3.3 V rails: 3.2–3.4 V.
   - j2 (VSYS): about 4.6–4.8 V.
3. Nothing warm. Then go on to Gate 2.
