# ProMag fixture – build log and open items

## ⚠ First thing next session
- [ ] **Stage 8d: blocked on IT approval to install MSP on the Windows PC** (2026-12-10). Once installed, follow the 8d steps (Part A MSP setup with the control cable unplugged from the motor; Part B `clearpath.run()`).
- [ ] **Still to answer before the target counts can be set:** are the cock angles 52.21° / 53.21° measured from rest (10° left of vertical) or from vertical?
- [ ] **Before every bring-up script:** run `from util import timebase; timebase._virtual = False`.
- [ ] **Buy new screws for the toggle clamps** (added 2026-12-09). Size not recorded yet.
- [ ] Record the main solenoids' coil resistances (not yet given).
- [ ] **Side solenoids may not be firing fully because of a mechanical stop from the housing** (noted 2026-12-10, user). Not yet checked: look at where the plunger or lever hits the housing and whether the full stroke is available, before blaming the electronics.
- [ ] ProMag holder (reported 2026-12-07): back dimensions a bit off; measure where it binds before changing the CAD.
- [ ] Motor under-wall / motor plate (reported 2026-12-09): "back bridge" cut off because the motor is longer than expected; update CAD, check rigidity.
- [ ] Re-run `beams.run()` (flicker check) and `mic.run()` with the real clock on the assembled fixture, incl. a real ProMag shot and solenoid noise.
- [ ] Optional: lower TOUCH_Z_THRESHOLD from 300 to ~150. Make sure the computer copy of config.py matches the Pico (BEAM_BROKEN_LEVEL = 0).
- Shopping / bring-from-home list: claude/to_bring_and_buy.md.

## Stage 8d prep: ClearPath facts (2026-12-10)
- Motor per BOM: **CPM-MCPV-2341P-RLN** (MC series, MCPV; NEMA 23, 140 mm body; **R = 800 counts per motor rev**). Gearbox **GSFL-060-010 (10:1)**. Check the label on the motor matches.
- At the arm: 1 motor rev = 36°; **22.22 counts per arm degree** (1 count = 0.045°). Gearbox backlash not known – check Teknic's gearbox spec.
- Hard stop for homing: user confirms one exists. Windows PC: available, MSP install needs IT approval.
- Target angles (user): cock 1 = **52.21°**, cock 2 = **53.21°** (reference still to confirm). If from rest: cock 1 = rest + 1160 counts, cock 2 = rest + 1182 counts (direction sign found by test).
- **Physical Home Clearance defaults to 1 motor rev = 36° at the arm** – set it small (suggested starting point about 44 counts ≈ 2°, not verified).
- MSP plan: mode 4-Position (Home to Hard Stop), homing on every enable, slow homing with low homing torque, Max Travel From Home just past cock 2 (Lockdown), position 1 = rest, 2 = cock 1, 3 = cock 2, 4 = rest (spare); HLFB = ASG-Position (no Measured Torque variant); Auto-Tune only after checking its travel is safe; save a config backup to the PC.

## Gate 8c PASSED (2026-12-10 21:02): solenoids
- `solenoids.run()` (real clock): relay switched on, 2 s wait for the IPC-5, then each fired for 1.0 s in turn. **SAFETY ON OK, SAFETY OFF OK, FRONT OK, BACK OK** – all moved and returned. Relay switched off at the end.
- Dry fire (no ProMag in the fixture). Heat / drain-voltage-under-load readings not reported.
- **Note (2026-12-10, user):** the side solenoids may not be firing fully because of a mechanical stop from the housing. Cause not confirmed.

## Gate 8b PASSED (2026-12-10): 12 V supply
- Solenoids re-routed through the mechanical housing with flyback diodes fitted at the joints.
- F1: ANM80-3A in the mini-blade inline holder; IPC-5 red → holder lead A, lead B → converter red (insulated splices). Polarity checked before connecting the converter: lead B → TB1 slot 1 = **+74.6 V**. Residual after power-off 0.164 V.
- Power test, no firing: **all 12.4 V** – TB1 slot 3 → TB2; TB1 slot 3 → j62; k4, t26, t30, t34 → TB2.
- The relay (and so the IPC-5) only turns on after `r.on()` runs.

## 12 V side AS BUILT (user, 2026-12-10)
- **TB1:** slot 1 = converter black (VIN−) + IPC-5 output-2 black (common negative); slot 2 = gap; slots 3–7 linked = +12 V: **3 converter yellow**, **4 BACK +**, **5 FRONT +**, **6 / 7 SAFETY ON / OFF +**.
- **TB2 (all linked):** slot 1 converter blue; slots 2–5 source wires (k6, t28, t32, t36); slot 6 W24 → T23 k42.
- Board drain / source: FRONT k4 / k6, BACK t26 / t28, SAFETY ON t30 / t32, SAFETY OFF t34 / t36.
- Converter (48–96 V in, 12 V out, 25 A / 300 W, non-isolated): red VIN+, black VIN−, yellow +12 V, blue −12 V.
- Side solenoids 15 Ω (≈ 0.8 A), 22 AWG; main 18 AWG.

## Status (2026-12-10)
- **Gate 8a PASSED (2026-12-08): relay box + E-stop cut-off.** e50 → E-stop NC #1 → relay +; relay − → e52. NC #2 stays e40 / e42.
- **ClearPath control cable (2026-12-10):** wired to the board. Teknic CPM-CABLE-CTRL-MU120 (manual p. 173 – verify): pin 1 green HLFB+ → k49; 2 black B+ → k59; 3 white A+ → k57; 4 blue Enable+ → k55; 5 red B− → k40; 6 yellow A− → t60; 7 brown Enable− → t38; 8 orange HLFB− → k51. Overmolded end kept for the motor; k61 empty.
- **IR beams (2026-12-10):** wires re-routed through the housing back to T11/T12/T13.
- Gates 2, 3, 4, 5, 6 PASSED (2026-12-05 to 12-07). Board wiring complete; Pico inserted – do not remove.

## Build plan
- Done: Gates 2, 3, 4, 5, 6, 8a, 8b, 8c.
- Next: 8d ClearPath (MSP setup, HLFB, `clearpath.run()`), then 8e full dry run.

## Off-board power and drive wiring
- Mains: wall → IoT relay box (12 A). Normally-OFF outlet → IPC-5. Always-ON outlet → 5 V logic adapter → T1 (j60 +, j62 −).
- IPC-5 output 1 → MS120 → ClearPath. IPC-5 output 2 → cut MS120: red → F1 → converter red; black → TB1 slot 1.
- Converter yellow → TB1 slot 3; blue → TB2 slot 1; W24 TB2 slot 6 → k42.
- Solenoid rule: TB1 → solenoid (+ / band side) → DRAIN; SOURCE → TB2; flyback diode across the coil at the solenoid.

## Wiring-side rule (from 2026-11-23)
- Screw terminals on the FRONT; jumpers next to a terminal on the BACK. Insulated wire only – no exposed bare metal.

## Terminal maps (board side)
- Phase 3: T2 e30 fire select / e32 SEL B; T3 e34 SEL A / e36 STOP; T4 e38 GO / e40 E-stop sense; GND T5 e42/e44, T28 e46/e48, T29 e54/e56. e52 reserved for the relay.
- Phase 4: T6 j24/j26, T7 j28/j30, T8 j32/j34, T9 j36/j38, T10 j40/j42.
- Phase 5: GP15 a20 → col 41; R8 r41 → r47; R16 s42 → s47; Q8 p47/48/49; T24 t53 / t55; D5 q53 → q57 (band).
- Phase 6: T11 t1 BEAM2 / t3 BEAM1; T14 t10 AO / t12 DO; T15 t14 3V3 / t16 GND; T13 t18/t20 IR GND; T12 t22/t24 IR +5 V.
- Phase 8: Q1..Q7 at c = 3 + 6k. Terminals T17 k4/k6; T18 t26/t28; T19 t30/t32; T20 t34/t36; T21 t38/t40 GND; T22 t60/t62 GND; T23 k40/k42 GND (k42 = W24). HLFB T25 k49/k51; T26 k55/k57 and T27 k59/k61 = +5 V.
- Phase 9: T16 e50 GP8 / e52 GND.

## Open items
- [ ] Side solenoids possibly not firing fully due to a mechanical stop from the housing (noted 2026-12-10): inspect stroke.
- [ ] ProMag holder clearance at the back.
- [ ] Motor under-wall / motor plate rigidity after the back bridge was cut; update CAD.
- [ ] Motor + U-clamp polyurethane supports – hardness / thickness / location open.
- [ ] Mounting screws for the protoboard, terminal bars and DC-DC converter (see claude/electrical_box_requirements.md).
- [ ] Microphone mounting: first floor, facing the ProMag; measure the KY-037 hole.
- [ ] Panel holes for E-stop / STOP / GO / selectors (~Ø22.3 mm per IDEC sheet; check APIELE / TWTADE parts).
- [ ] Buzzer mounting: first floor, in front of the protoboard; measure hole.
- [ ] Update docs (6 V buck removed; main.py; 560 Ω pull-ups; display 3.3 V; layouts; GO button; T28/T29; BEAM_BROKEN_LEVEL = 0; simulated-clock reset; F1 holder change; two-strip 12 V layout; W24 on k42; side solenoids 15 Ω / 0.8 A).
- [ ] T18 wires: record what was used.
- [ ] Software fix to consider: bring-up scripts switch the simulated clock off themselves.
- [ ] Process note: when a wiring step needs an in-line part (diode, fuse), list it at the joint-making step, not after.

## Decisions
- 2026-11-23 – R20–R25 = 560 Ω. D6 = 1N5819. Terminals front, jumpers back.
- 2026-11-24 – Pico in once. Display VCC 3.3 V.
- 2026-11-25 – Phase 8 re-laid, resistors flat.
- 2026-11-29 – Insulated back jumpers. T11 → t1/t3.
- 2026-12-02 – T18–T22 moved to row t.
- 2026-12-05 – T16 → e50/e52. GO = APIELE mushroom. T28/T29 added.
- 2026-12-06 – STOP push-to-latch kept. Fire select left = BACK. BEAM_BROKEN_LEVEL = 0.
- 2026-12-07 – Display RESET + LED on j24, VCC on j40.
- 2026-12-08 – Relay box driven directly from GP8. Converter non-isolated. F1 → mini-blade holder + ANM80-3A. W24 on T23 k42. Side 22 AWG; main 18 AWG.
- 2026-12-09 – Motor plate "back bridge" cut off.
- 2026-12-10 – 12 V side as built on two strips. Flyback diodes at a joint near each solenoid. +75 V joints as insulated splices.

## Board letter mapping
- Diagrams' Section 1 rows J..A = board rows t..k; Section 2 rows J..A = board rows j..a. Front = side with "Treedix Solderable Breadboard" readable at the top.
