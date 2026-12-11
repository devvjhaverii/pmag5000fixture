# Goodman / fatigue check v2 – cross-pinned rod (updated 2026-12-03)

Design change: Ø3 ISO 8752 slotted roll pin pressed through each arm boss and the Ø12 rod (both arms). Collars kept as axial backup.

## Inputs
- 4140 normalized: Sut 925, Sy 725 MPa; machined (ka 0.738). Marin kb by size.
- Rod Ø12 × 227.358, arms grip 6–18 mm from each end, free span 191.358; two contacts ~92.6 / 98.8 mm from arm 1 face, load split 50/50.
- Arms: hub/web/boss all 28 wide (stadium), 12 mm thick. **Hub length = 12 mm (arm thickness; no protruding hub)** – corrected from the 28 mm first assumed.
- Hub clamp: slit ring, one M5, screw axis ~13 mm from bore axis; keyway 5 N9 × 2.0 deep; 5 mm ligament keyway-bottom to OD. Key 5×5 (Teknic GSFL-060 drawing), engaged over 12 mm.
- Arm 2 stub Ø10 × 11.5, bearing on last 7.5 mm → bearing centre 7.75 mm from arm face.
- Fatigue load: torque cap 2.97 N·m (85.3 N at rod), 0 → max each stroke. Life target 6×10⁶ strokes → infinite-life design.

## Fatigue results (Goodman)
| Location | n | Notes |
|---|---|---|
| Rod at pin hole, pin along load direction (as modelled) | 5.4 (Kf 2.5) – 6.8 (Kf 2.0) | M 3.42 N·m + twist 0.98 N·m at arm 1; net Z 97.6 mm³ |
| Rod at pin hole, pin radial (hole on neutral axis) | ~15 | Z_net 165 mm³ |
| Rod midspan | 42 | |
| Arm web | ~51 | |
| Arm 2 stub | ~58 | |
| Roll pin | τ ≈ 12 MPa | check ISO 8752 rated shear |
| Hub at keyway (12 mm hub) | see table below | clamp preload = constant mean; use constant-mean Goodman line: allowable σa = Se(1 − σm/Sut) |

### Hub keyway vs clamp-screw torque (12 mm hub, Kf 3, K = 0.2)
| Screw torque | Clamp stress | Peak at corner | Fatigue n | Peak/Sy | Friction grip (≈) |
|---|---|---|---|---|---|
| 1.5 N·m | 390 MPa | 1191 MPa | fails | 0.61 | 3.1 N·m |
| 1.0 N·m | 260 | 801 | 4.1 | 0.90 | 2.1 |
| 0.75 | 195 | 606 | 10 | 1.20 | 1.6 |
| 0.6 | ~166 | ~520 | ~12.5 | ~1.4 | ~1.3 |
| 0.5 | 130 | 411 | 16 | 1.76 | 1.1 |

Key (12 mm engaged, 424 N): shear 7.1 MPa, crushing 17.7 MPa – fine.

## Actions
1. Clamp screw torque must drop to **~0.5–0.6 N·m** for a 12 mm hub (1.5 N·m would yield the keyway corner). Key carries the torque; clamp only removes play. Use threadlocker.
2. Short hub (12 mm on Ø14 shaft) has little resistance to tilting from the rod-end moment (~3.4 N·m); consider a longer hub boss if space allows.
3. Consider drilling the cross pin radially (rod n 5.4 → ~15).
4. Open: gearbox output radial/overhung load rating; roll-pin press-fit stress; key steel grade; FEA contact study of the hub.
