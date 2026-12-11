# ProMag Fixture
 
Automated cycle-test fixture for the Argon ProMag biopsy device. It cocks and fires the device unattended, confirms every shot with sensors, logs every cycle, and stops and alerts on any fault.
 
It replaces an older fixture that damaged devices on its own (lever slam, over-stroke, slip and a loose housing), so its results could not be trusted.
 
> **Status (as of 2026-12-11):** bench bring-up passed through Gate 8c. The ClearPath motor (Gate 8d) has not been set up or moved yet, nothing has been run with a ProMag fitted, and no full test cycle has been run. See [Current status](#current-status).
 
---
 
## Project goals
 
1. **Recreate real use.** Move the lever and hold the device the way a hand does, so any failure seen is the device's, not the fixture's.
2. **Run reliably on its own for trustworthy evidence.** Complete 5,000 cycles unattended, detect every failed shot, log every cycle, and stop and alert on any fault, so quality can close the CAPA on its data.
3. **Easy to hand off and scale.** Leave a complete record (drawings, BOM, wiring, code, test results and decisions) so the engineers who follow can build more fixtures and put them into the manufacturing plants.
 
The full requirements list is in `docs/system_requirements.md`.
 
---
 
## How it works
 
**Mechanism.** A ClearPath servo (CPM-MCPV-2341P-RLN) drives a 10:1 gearbox (GSFL-060-010) that swings the arm to cock the levers. Four 12 V solenoids press the safety (on / off) and the front and back fire buttons.
 
**Controller.** A Raspberry Pi Pico 2 W running MicroPython.
 
**Sensing.**
- IR beams confirm each hub latches and stays latched.
- A KY-037 microphone hears the shot.
- A cycle counts only when both beams clear **and** the mic hears the bang.
 
**Operator panel.** GO and STOP buttons, a cycle selector (1 / 100 / 5,000), a front/back fire selector, a touch display and a buzzer.
 
**Safety.** The E-stop cuts the relay (and so all actuator power) in hardware. The software only reports it. All outputs are off at boot, the solenoids have a 2 s hard limit, and there is no auto-restart after an E-stop.
 
**Power.** 120 V AC → IoT relay box → Teknic IPC-5 (75 V DC) → ClearPath, and → DC-DC converter (12 V) → solenoids. The 5 V logic supply is on the relay box's always-on outlet.
 
**Alerts.** Fault alerts go to a phone through ntfy over WiFi, queued if WiFi drops. A network failure never stops a run.
 
---
 
## Repository layout
 
```
promag-fixture/
├── README.md
├── firmware/            Pico 2 W MicroPython code (see below)
├── electrical/
│   ├── schematics/      sch_A … sch_E (power, solenoids, ClearPath, E-stop/relay, sensors/display)
│   ├── treedix_board_phases_2-9.pdf   protoboard build diagrams
│   └── electrical_box_requirements.md
├── mechanical/
│   ├── cad/             SolidWorks parts and assemblies
│   ├── drawings/        PDF drawings
│   ├── gdt_decisions.md
│   └── goodman_v2_crosspin.md         arm / cross-pin fatigue check
├── docs/
│   ├── system_requirements.md
│   ├── decision_matrix  (export)
│   ├── build_and_test_plan  (export)
│   └── build_log.md     running log, as-built wiring, decisions
├── test/
│   ├── pre_power_checklist.md
│   └── results/         cycle logs (run_XXXX.csv)
├── bom/
└── reference/           ClearPath manual, original redesign brief
```
 
### Firmware layout
 
| Path | What it is |
|---|---|
| `main.py` | Starts the fixture program on every power-up. Upload it **last**. |
| `config.py` | Timings, polarities and settings. Bench tuning happens here, not in the logic. |
| `pins.py` | Pico pin map |
| `hardware.py` | Builds the hardware objects |
| `core/` | State machine and cycle logic |
| `drivers/`, `drivers/pico/` | Hardware drivers |
| `services/` | Logging and alerts |
| `ui/` | Display screens |
| `util/` | Shared helpers, including `timebase` |
| `tools/bringup/` | One bring-up script per hardware phase |
| `sim/`, `tests/` | Simulation mode and automated tests (run on a laptop or the Pico) |
| `fixture_secrets_example.py` | Template for WiFi and ntfy settings |
 
---
 
## Getting the firmware onto the Pico
 
1. **Flash MicroPython.** Download the **Raspberry Pi Pico 2 W** build (`RPI_PICO2_W`) from micropython.org. Not the Pico W or plain Pico 2 build. Hold BOOTSEL while plugging in USB, then drag the `.uf2` onto the drive that appears. Use a data USB cable.
2. **Create your secrets file.** Copy `fixture_secrets_example.py` to `fixture_secrets.py` and fill in the WiFi details and ntfy topic. **Never commit this file** (it's in `.gitignore`).
3. **Upload** everything in `firmware/` except `main.py`, using Thonny (View → Files → "Upload to /") or the MicroPico extension or `mpremote` in VS Code. Keep every folder's `__init__.py`.
4. **Run the bring-up scripts** for each phase from the REPL. Before every bring-up script, run:
   ```python
   from util import timebase; timebase._virtual = False
   ```
5. **First run.** Set `SIMULATION = False` in `config.py`, upload `main.py`, and do a **1-cycle** run before trying 100 or 5,000.
 
- **Maintenance mode:** hold GO while powering on to get back to the prompt.
- **Logs:** each run writes `logs/run_XXXX.csv` on the Pico.
- **Crashes:** after an unexpected restart, read `crash.txt`.
 
---
 
## Current status
 
**Passed on the bench** (dry runs, no ProMag fitted):
 
| Gate | What | Date |
|---|---|---|
| 2–6 | Panel inputs, display and touch, buzzer, IR beams, mic | 2026-12-05 to 12-07 |
| 8a | Relay box and E-stop cut-off | 2026-12-08 |
| 8b | 75 V → 12 V supply | 2026-12-10 |
| 8c | All four solenoids fire and return | 2026-12-10 |
 
**Next:** Gate 8d (ClearPath setup in Teknic's MSP software, then `clearpath.run()`), then Gate 8e (full dry run). 8d is waiting on IT approval to install MSP on a Windows PC.
 
**Open questions and known issues** (details in `docs/build_log.md`):
- Are the cock angles (52.21° and 53.21°) measured from rest or from vertical? The motor target positions depend on it.
- The side solenoids may not be firing fully because of a mechanical stop at the housing. Not yet confirmed.
- ProMag holder: back dimensions slightly off.
- Motor plate "back bridge" was cut off to fit the motor. CAD needs updating and rigidity checking.
- The main solenoids' coil resistance hasn't been recorded.
- Panel, mic and buzzer mounting holes aren't finalised.
 
---
 
## Safety
 
- Power off and wait before touching the 75 V joints.
- Test the E-stop before any motor or solenoid work, and keep a hand on it whenever the motor can move.
- Remove the ProMag and keep clear of the arm during motor setup. Homing drives into a hard stop, so test it slowly first.
- Reversed DC polarity permanently damages the ClearPath. Use Teknic's MS120 cable for IPC-5 output 1.
- Don't put a personal corporate login on the device.
 
---
 
## Contact
 
Original designer: Dev Jhaveri (intern, 2026). Reach out to devvjhaveri@gmail.com or +1(773)6717765
 
