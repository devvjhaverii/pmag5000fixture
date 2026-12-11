# ProMag Fixture – Control Software

MicroPython code for the Raspberry Pi Pico 2W that runs the Argon ProMag
fatigue fixture. The full design is in the *ProMag Fixture – Control System
Specification* doc; this README covers the code.

## Status

| Step | Contents | Status |
| --- | --- | --- |
| 1 | Config and pin map | Done |
| 2 | Driver interfaces + full hardware simulation | Done (17 tests pass) |
| 3 | Core logic: state machine, 11-step cycle, faults, counting | Done (19 tests pass) |
| 4 | Touchscreen: screens, taps, calibration | Done (13 tests pass) |
| 5 | Logging, clock and ntfy alerts | Done (14 tests pass) |
| 6 | Real hardware drivers + bring-up scripts | Done (16 driver tests + 10 script smoke tests) |

All 79 tests and the 10 bring-up smoke tests pass on CPython 3 and on
MicroPython 1.22 (Unix port). The real drivers were checked against
stand-in hardware that records every pin change and SPI byte (and the
display byte stream was decoded back into the expected picture), but
**nothing has run on a real Pico 2W or the real parts yet**: that is what
the bring-up scripts are for.

## Folder layout

```
config.py            every tunable value (timings, polarities, positions)
pins.py              the pin map; the only file that knows GPIO numbers
fixture_secrets_example.py   template for fixture_secrets.py (WiFi, ntfy topic) - never share it
hardware.py          builds all drivers, simulated or real (config.SIMULATION)
main.py              the main loop; runs automatically on the Pico at boot

core/                the fixture's logic (no pins, no screen code)
  state_machine.py   states, operator choices, E-stop, events for logging/alerts
  sequence.py        ONE test cycle: the 11 steps, read top to bottom
  faults.py          every fault code, its text, and its menu
  waits.py           waiting without blocking (Stop/E-stop checked every pass)
  counter.py         successful-cycle count, saved safely to flash

util/timebase.py     time in ms; same code on Pico and laptop; virtual clock for sim
util/debounce.py     filters switch bounce and beam flicker

drivers/             one file per device; each holds the shared logic + safety rules
  solenoids.py       pulses + HARD max on-time limit
  clearpath.py       enable/move/ready; enable() always selects rest first
  beams.py           debounced IR beams
  mic.py             bang detection, only while armed
  inputs.py          Go (one event per press), Stop, E-stop, selectors
  power.py           relay box (IPC-5 power)
  buzzer.py          alarm patterns
  display.py         redraws only what changed
  touch.py           one tap per press
  network.py         WiFi, web requests, clock (base)
  pico/              the REAL drivers (machine.Pin, SPI, ADC, PWM):
    solenoids.py clearpath.py power.py buzzer.py beams.py inputs.py mic.py
    spibus.py ili9488.py touch.py network.py

services/            things that listen to the fixture (no fixture logic)
  logger.py          one CSV log per run; restores the exact count after a power loss
  notifier.py        ntfy alerts with a retry queue
  clock.py           UTC time from the internet (uptime until then)

ui/                  the touchscreen (no fixture logic)
  screens.py         what each screen shows - edit layouts here
  widgets.py         labels, buttons, progress bar, calibration cross
  app.py             taps, redrawing only what changed, Abort confirm, calibration
  theme.py           colors, button names, sizes
  samples.py         one example of every screen (for previews and tests)

sim/                 simulated version of every driver
  world.py           physics model of the fixture + ProMag, fault injection, scenarios
  scenarios.py       ready-made operator scripts

tools/bringup/       one script per component, run on the Pico at the bench
tools/run_sim.py     run the whole program in simulation and watch it
tools/preview_screens.py   draw every screen into ui_preview.html
tests/test_sim.py    17 checks of the simulated hardware
tests/test_core.py   19 checks of the core logic
tests/test_ui.py     13 checks of the touchscreen (incl. "no text is cut off")
tests/test_services.py   14 checks of logging, clock and alerts
tests/test_pico_drivers.py   16 checks of the real drivers on stand-in hardware
tests/test_bringup_smoke.py  runs every bring-up script on stand-in hardware
tests/fake_pico.py   the stand-in machine/network/requests modules
```

## How the core works

`main.py` loops every `LOOP_PERIOD_MS`: read the hardware, then run one pass
of the state machine. A test cycle is written as a generator in
`core/sequence.py`: each step waits by handing control back to the loop,
so Stop and E-stop are checked on every pass and nothing ever blocks.

The core never draws the screen or sends alerts itself. The screen reads
`fixture.status()` and passes the operator's taps to `fixture.choose()`;
logging and alerts subscribe with `fixture.add_listener()`. Events:
`run_started`, `cycle_passed`, `fault`, `stopped`, `estop`, `resumed`,
`run_complete`, `run_aborted`.

## Putting it on the Pico

1. Flash MicroPython for the **Raspberry Pi Pico 2 W** (the firmware must
   match the board; get it from micropython.org or raspberrypi.com).
2. Copy the project to the Pico (e.g. Thonny: upload the folders and files).
   **Leave `main.py` off at first**: it starts the fixture program at every
   power-on.
3. Do the bring-up below, writing each suggested value into `config.py`.
4. Set `SIMULATION = False` in `config.py`, create `fixture_secrets.py`,
   copy `main.py`, and power-cycle. The screen asks for touch calibration
   (3 crosses), then "Clear the fixture, press GO to home".
5. Do a 1-cycle run with the selector on LEFT before anything longer.

**Maintenance mode:** hold **GO while powering on** and the program (and
its watchdog) does not start, leaving the Pico at its prompt for bring-up
scripts and file changes. Needed because the watchdog cannot be stopped
once running: stopping the program with Ctrl-C makes everything safe, then
the Pico resets a few seconds later.

**Watchdog:** if the program freezes for 8 s, the Pico resets; every output
goes off (external pulldowns), and the fixture comes back as after a power
cut, offering to resume. An unexpected error does the same and writes
`crash.txt` with the details.

## Bring-up (one component at a time)

Run each script from the Pico prompt, e.g.
`from tools.bringup import pins_check; pins_check.run()`, or open it in
Thonny and press Run. Each one tells you what to look for and prints the
`config.py` value to set.

| Order | Script | Checks | Sets |
| --- | --- | --- | --- |
| 1 | `pins_check` | every input live: buttons, switches, E-stop, beams, HLFB, mic | all `*_LEVEL` polarities |
| 2 | `display` | picks the upright landscape rotation; color order; text | `DISPLAY_ROTATION`, `DISPLAY_BGR` |
| 3 | `touch` | pressure readings, smooth x/y | `TOUCH_Z_THRESHOLD` |
| 4 | `buzzer` | each alarm pattern, loudness | - |
| 5 | `relay_estop` | Pico switches the IPC-5; E-stop cuts it; sense input works | - |
| 6 | `solenoids` | fires each solenoid once (needs the IPC-5) | - |
| 7 | `beams` | broken vs clear level; flicker (alignment) | `BEAM_BROKEN_LEVEL` |
| 8 | `clearpath` | homing and each position (after MSP setup); times them | `HOMING_TIMEOUT_S`, `MOVE_TIMEOUT_S` |
| 9 | `mic` | quiet room vs a real shot; digital vs analog | `MIC_MODE`, `MIC_ANALOG_THRESHOLD` |
| 10 | `network` | WiFi, internet clock, a test ntfy alert | - |

If the screen stays blank: check VCC (5 V only if its U1 regulator is
fitted), the SPI wiring, and try a lower `DISPLAY_SPI_BAUD`.

## Logs

One CSV per run in `logs/`: `run_0001.csv`, `run_0002.csv`, ... Copy them
off the Pico over USB (e.g. with Thonny). Columns:

| Column | Example |
| --- | --- |
| run | 3 |
| cycle | 1287 (blank on run-level rows) |
| time_utc | 2026-11-12T14:03:27Z, or uptime+123.4s before the clock is set |
| result | RUN_START, PASS, FAIL, STOPPED, ESTOP, RESUMED, RUN_COMPLETE, RUN_ABORTED |
| detail | fault code and text, and for interruptions the step reached (step=7) |

**True number of ProMag actuations** = PASS rows + FAIL/STOPPED/ESTOP rows
with step >= 10 (step 9 is the shot itself). An interrupted cycle is not
counted, but the log shows whether it had already fired.

Each row is written to flash as it happens (`LOG_FLUSH_EVERY_N = 1`), so
after a power cut the fixture restores the exact count from the log. If
flash wear is a concern, raise that value (the count may then lag after a
power cut). At the start of a run the oldest logs are deleted if free
space is below `LOG_MIN_FREE_KB`; the current run's log is never deleted.

## Alerts (ntfy)

1. Copy `fixture_secrets_example.py` to `fixture_secrets.py` and fill in the
   WiFi name/password and a long random `NTFY_TOPIC`.
2. Each recipient installs the free ntfy app and subscribes to that topic.

Alerts go out on: fault (high priority), E-stop (urgent), run complete and
run aborted. Not on Stop. If WiFi or ntfy is down, alerts wait in a queue
and are retried every `ALERT_RETRY_S`. Sending blocks the Pico for a moment,
so nothing is sent while a cycle is running; alerts are created when the
fixture pauses or finishes, so they normally go out at once. Without
`fixture_secrets.py` the fixture runs normally with alerts off (a warning is
printed). To cut off a previous study owner, change `NTFY_TOPIC`.

Times are UTC in the log; the ntfy app shows alerts in the phone's local
time.

## The touchscreen

Each screen is a short function in `ui/screens.py` that lists its labels
and buttons; there is no drawing code in it. To change a layout, edit that
function, then run `python3 -m tools.preview_screens` and open
`ui_preview.html` in a browser to see every screen (layout and colors
match the real 480 x 320 display; letter shapes are approximate).
`tests/test_ui.py` fails if any text is cut off, widgets overlap, or a
button is too small for the stylus.

- **Abort asks for confirmation** ("Abort this run?") before ending a run.
- **Touch calibration:** three crosses, forced at first boot, available any
  time from the CAL button on the home and setup screens. Saved in
  `touch_cal.json`; handles any rotation or flipped axes.
- **WiFi dot** in the header (from step 5): green = connected, amber = not.
- **Time left** is re-estimated once per cycle from the average so far.
- The display driver only needs `fill_rect()` and `text()` (8x8 font,
  scaled); widgets redraw only when what they show changes.

## Watching a simulated run

```
python3 -m tools.run_sim                       # list scenarios
python3 -m tools.run_sim fault_retract_resume  # 100 cycles, fault on attempt 3
python3 -m tools.run_sim estop_mid_run
```

**Design rule:** every driver has a base class in `drivers/` holding the
logic and safety rules, and a thin subclass that only touches pins. The
simulated subclasses live in `sim/`; the real ones arrive in step 6. Because
both share the base class, the simulation enforces exactly the same safety
rules as the real fixture.

## Running the tests

**Laptop** (Python 3, no extra libraries), from this folder:

```
python3 -m tests.test_sim
python3 -m tests.test_core
python3 -m tests.test_ui
python3 -m tests.test_services
python3 -m tests.test_pico_drivers
python3 -m tests.test_bringup_smoke
```

**Pico:** copy the whole folder to the Pico (for example with Thonny), then
at the MicroPython prompt:

```
import tests.test_sim as t; t.run_all()
import tests.test_core as t; t.run_all()
import tests.test_ui as t; t.run_all()
import tests.test_services as t; t.run_all()
```

With `SIM_FAST_TIME = True` the simulation runs on a virtual clock, so the
tests finish in seconds.

## Changing settings

Edit `config.py` only. Times are in seconds unless the name ends in `_MS`.
Values marked **VERIFY** are placeholders until the matching bench test in
the spec is done.

Things set in the ClearPath's MSP software (cock angles, speed, homing) are
**not** in this code. If you change the position mapping or homing mode in
MSP, update `POSITION_INPUTS` and `HOME_ON_EVERY_ENABLE` to match.

## Simulating faults

`build_hardware(config, faults={...})` injects a fault on a chosen cycle
attempt (counted each time the safety-on solenoid fires). Available faults:
`hub1_no_latch`, `hub1_drops_early`, `hub2_no_latch`, `hub2_drops_early`,
`no_fire`, `partial_fire`, `no_bang`, `phantom_bang`, `motor_fault`.

Operator actions (Go, Stop, E-stop, switch changes, taps) are scripted with
a scenario list; see the top of `sim/world.py`.

Set `SIM_VERBOSE = True` in `config.py` to watch the simulated fixture.

## Safety rules built into the drivers

- No solenoid can stay on past `SOLENOID_MAX_ON_S`; a forced shut-off is
  recorded in `solenoids.limit_trips`.
- `motor.enable()` selects the rest position before turning Enable on, so
  re-enabling can never launch a move to a cock position.
- `motor.is_ready()` ignores HLFB for `HLFB_SETTLE_MS` after any command,
  so a stale "done" is never mistaken for a finished move.
- The mic only listens between `arm()` and `disarm()`.
- E-stop is hardware: the Pico can turn motor power off, never override it.
  On release nothing re-powers until the operator confirms on screen.
- The buzzer never sounds while a cycle runs.

## Known behaviors to be aware of

- **Stop mid-move:** in the ClearPath's 4-position mode a move cannot be
  halted partway, so the arm finishes its current move (under a second)
  and then holds.
- **Interrupted cycles are not counted:** an E-stop or Stop after the shot
  but before counting means the ProMag fired once more than the count
  shows. The step 5 log records every attempt, so the true number of
  actuations can be recovered.
- **Saved count can lag:** the count is saved every `COUNT_SAVE_EVERY_N`
  cycles and on every pause, so after a sudden power loss it may be up to
  N-1 cycles low (never high).
