# GD&T decisions and reasoning (v5 arms, Rev A draft, 2026-12-04)

Labels: **Derived** = follows from the hand-estimate budget (sheet 4). **Standard** = common practice or standard I'm fairly sure of. **Judgement** = my choice, adjust freely. **Verify** = I'm not certain; check a primary source.

## Wall arm datum scheme (A = back face, B = Ø14 boss, C = bottom hole)
- **A = back face (your choice).** Largest flat face, so a stable plane. A primary datum removes 3 degrees of freedom (movement along the pivot axis and tilt). [Standard]
- **B = Ø14 boss axis (your choice), RFS.** Removes the 2 sideways translations. The stub is built on the boss, so B is the pivot axis. The stub is then a controlled feature checked against B (position Ø0.010), not its own datum. [Judgement in how I tied the stub to B]
- **C = Ø12 hole axis (your choice), RFS.** The last degree of freedom is rotation about B. The hole is 34.8 mm from B, the farthest feature, so it fixes rotation with the best angular resolution. C orients the outline only, because a hole cannot reference itself. [Standard]
- **Order A | B | C.** Orientation first, then location, then clocking. [Standard]
- **RFS (no MMC) on B and C.** The size bands are tiny (0.018 to 0.027 mm), so an MMC bonus would be small, and RFS inspects more repeatably. [Judgement]

## Wall arm features
- **Back face flatness 0.02.** It is the datum plane. A milled face holds this routinely, and tighter costs more for no gain. [Judgement]
- **Front face parallelism 0.03 | A.** Keeps thickness uniform so the arm does not wedge. Looser than flatness because it only sets spacing. [Judgement]
- **Boss Ø14 h8 (14.000 / 13.973), perpendicular Ø0.02 | A.** The boss is a datum, not a fit, so h8 is easy to make. A datum feature gets its own orientation control so the datum axis is not leaning. [Standard practice; values Judgement]
- **Bearing seat face perpendicular 0.01 | B.** A cocked inner ring runs out of square with the pivot. 0.01 is a typical shoulder squareness; I have no verified source for it. [Judgement, Verify]
- **Stub Ø10 k5 (10.001 / 10.007).** The inner ring rotates with the arm, which calls for an interference fit; k5 is a usual choice. Check against the bearing maker's fit table. [Standard, Verify]
- **Stub position Ø0.010 | A | B and cylindricity 0.003.** Position keeps the pivot on the boss axis and square to A. Cylindricity 0.003 is about half the 6 µm k5 band so form does not eat the fit. [Judgement]
- **Hole Ø12 H7 (12.000 / 12.018).** H7 is the standard reamed hole; the shaft then sets clearance or transition. [Standard]
- **Hole composite position Ø0.10 | A | B over Ø0.02 | A.** Location Ø0.10 (0.05 radial) is the share used in the budget. [Derived] The Ø0.02 orientation is NOT in the budget. [Judgement, see open issue 1]
- **Outline profile 0.30 | A | B | C, basic 26, R13, 34.8.** The outline is clearance only, so 0.30 is easy for any process and does not drive cost. The 26 and R13 come from my earlier drawing and STEP, not your current CAD. [Judgement, Verify]

## Motor arm (sheet 1)
- **A = inboard face, B = Ø14 H7 bore.** The collar seats on the face and it sets shaft tilt; the bore is the motor axis. [Functional]
- **Face-to-bore perpendicularity Ø0.015 | A.** Dominates the budget: 0.015 over a Ø30 face is 0.0005 rad, which is about 0.11 mm at 219 mm. [Derived]
- **Bore cylindricity 0.008.** Under half the 0.018 H7 band. [Judgement]
- **Keyway 5 JS9 (±0.015), depth 16.3 +0.1/0, symmetry 0.05 | B, parallel 0.03 | B.** JS9 is the usual hub keyway width. 16.3 is the 14 mm bore plus 2.3 mm, which I recall as the DIN 6885 value for a 5x5 key. [Standard, Verify against your gearbox key]
- **Ø12 shaft hole:** same composite as the wall arm. [Derived for location]
- **M4 clamp holes Ø0.30 | A | B.** Non-critical clearance and thread positions. [Judgement]
- **Slit 1.0 ±0.1.** Wide enough to close when the clamp screw tightens. [Judgement]
- **Clamp screw about 1.5 N·m.** My estimate to avoid distorting the bore; not a verified figure. [Verify]

## General
- **ASME Y14.5-2018 with Rule #1.** Standard for US shops, and Rule #1 stated explicitly. [Standard]
- **±0.2 linear, ±0.5°, Ra 3.2, break edges 0.3, all at 20 °C.** Typical shop defaults for non-critical features. [Judgement]
- **Ra 0.4 stub, 0.8 bores, 1.6 seat face.** Typical for press and sliding fits. [Judgement, Verify]
- **CNC or finish-reamed arms.** SendCutSend lists ±0.005" (±0.13 mm) for laser, looser than H7, k5 and the 0.015 perpendicularity. [From their published figure]
- **Budget:** RSS of 0.05, 0.05, 0.11 and 0.05 mm gives 0.14 mm, about 8 N and 11 MPa. [Derived, hand estimate, not FEA]
- **Placeholders left blank, not invented:** T2, boss height, stub length and material.

## Open issues found while writing this
1. **Wall-arm hole orientation (Ø0.02) is not in the budget.** The tilt it allows is 0.02 divided by the bore length; with a 12 mm bore that is about 0.0017 rad, or about 0.37 mm at the far end of a 219 mm shaft if the shaft followed the hole. Whether it matters depends on whether the shaft is clamped or slides in the wall arm. Decide that, then set this value from the allowed tilt.
2. **Stub length** should be at least the 8 mm bearing width (6000-2RS, to verify).
3. **k5 correction:** the earlier 10.001 / 10.010 was the k6 band. Verify 10.001 / 10.007 against ISO 286.
