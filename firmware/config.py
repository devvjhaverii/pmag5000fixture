"""
config.py - every tunable setting for the ProMag fixture, in one place.

Rules for this file:
  * Change a value here, never in the code that uses it.
  * Times are in SECONDS unless the name ends in _MS.
  * Values marked VERIFY are placeholders until the bench test listed in
    the spec's "Open items and bench verification" section is done.
"""

# =========================================================================
# 1. RUN MODE
# =========================================================================

# True  = use simulated hardware (runs on a laptop or a bare Pico).
# False = use the real hardware drivers (added in step 6).
SIMULATION = True

# Simulation only: True runs on a virtual clock, so a 5,000-cycle run
# finishes in seconds. False runs in real time.
SIM_FAST_TIME = True

# Simulation only: print what the simulated fixture is doing.
SIM_VERBOSE = False


# =========================================================================
# 2. CYCLE TARGETS (3-position selector)
# =========================================================================

CYCLE_TARGETS = {
    "left": 1,
    "center": 100,
    "right": 5000,
}


# =========================================================================
# 3. CYCLE TIMINGS (see "Test cycle sequence" in the spec)
# =========================================================================

SAFETY_PULSE_S = 1.0        # side solenoid on-time (safety on / off)
FIRE_PULSE_S = 1.0          # main solenoid on-time (front / back fire)
SOLENOID_MAX_ON_S = 2.0     # HARD LIMIT: no solenoid may stay on longer
SETTLE_S = 0.2              # pause between steps

POWER_UP_S = 2.0            # VERIFY: wait after relay box ON before enabling the motor
MOVE_TIMEOUT_S = 5.0        # VERIFY: max time for one motor move (from MSP move time)
HOMING_TIMEOUT_S = 20.0     # VERIFY: max time for homing (from MSP homing time)

BEAM_BREAK_TIMEOUT_S = 2.0  # beam must break within this time after the release
BEAM_HOLD_S = 2.0           # beam must then stay broken this long
BEAMS_CLEAR_WINDOW_S = 0.5  # "Y": both beams must clear this soon after firing
BANG_WINDOW_S = 0.5         # mic must hear the bang this soon after firing


# =========================================================================
# 4. CLEARPATH MOTOR (must match the MSP configuration)
# =========================================================================

# Position numbers, as set up in MSP (4-Position, Home to Hard Stop mode).
POS_REST = 1        # 10 deg left of vertical; also where homing parks the arm
POS_COCK_1 = 2      # first cock angle
POS_COCK_2 = 3      # second cock angle (different from cock 1)
POS_SPARE = 4       # unused

# Input A / Input B levels (1 = asserted) that select each position.
# From the ClearPath manual's 4-position table. VERIFY in MSP.
POSITION_INPUTS = {
    1: (0, 0),
    2: (1, 0),
    3: (0, 1),
    4: (1, 1),
}

# Must match the MSP homing setting. True = homes on every Enable.
HOME_ON_EVERY_ENABLE = True

# HLFB through the divider: conducting ("move done, no fault") reads LOW.
HLFB_ASSERTED_LEVEL = 0     # VERIFY on the bench

# After any command, ignore HLFB for this long, so a stale "done" from
# the previous move is never mistaken for the new one finishing.
HLFB_SETTLE_MS = 50

# How long Enable stays off when toggling it to clear a motor fault.
# The manual lists a 10 ms disable time; this adds margin.
ENABLE_TOGGLE_MS = 100


# =========================================================================
# 5. SENSORS
# =========================================================================

# A sensor or switch reading must hold steady this long to be trusted.
BEAM_DEBOUNCE_MS = 5
BUTTON_DEBOUNCE_MS = 20

# IR receivers (open-collector, 10k pull-up to 3.3 V).
# Pin level that means "beam broken". VERIFY with a finger in the beam.
BEAM_BROKEN_LEVEL = 1

# Microphone. "digital" uses the KY-037 comparator output (threshold set by
# its potentiometer); "analog" compares the ADC reading to a baseline.
MIC_MODE = "digital"            # VERIFY which works better on the bench
MIC_DIGITAL_ACTIVE_LEVEL = 1    # VERIFY: DO level during a loud sound
MIC_ANALOG_THRESHOLD = 8000     # VERIFY: ADC counts (0-65535) above baseline
MIC_ANALOG_BURST = 32           # analog mode: ADC reads per loop pass while listening


# =========================================================================
# 6. OPERATOR CONTROLS
# =========================================================================

# Pin level when each control is "active". Switches pull to GND when
# closed (LOW). Stop and E-stop are normally-closed, so they read HIGH
# when pressed or when a wire breaks (fail-safe).
GO_ACTIVE_LEVEL = 0
STOP_ACTIVE_LEVEL = 1
ESTOP_ACTIVE_LEVEL = 1
SELECTOR_ACTIVE_LEVEL = 0
FIRE_SELECT_ACTIVE_LEVEL = 0

# Which fire side the 2-position switch selects when its contact is
# closed. VERIFY against the panel labels.
FIRE_SELECT_ACTIVE_MEANS = "front"


# =========================================================================
# 7. DISPLAY AND TOUCH
# =========================================================================

DISPLAY_WIDTH = 480         # landscape
DISPLAY_HEIGHT = 320
DISPLAY_ROTATION = 1        # VERIFY: 1 or 3 is landscape; pick with tools/bringup/display.py
DISPLAY_BGR = True          # VERIFY: flip if red and blue look swapped
DISPLAY_SPI_BAUD = 20000000 # VERIFY: lower it if the screen shows garbage
TOUCH_SPI_BAUD = 2000000    # VERIFY: touch controllers need a slower clock
TOUCH_CAL_FILE = "touch_cal.json"   # saved by the on-screen calibration
TOUCH_Z_THRESHOLD = 300     # VERIFY: pressure reading that counts as a touch
TOUCH_SAMPLES = 5           # readings per touch; the median is used
UI_REFRESH_MS = 100         # how often the screen is checked for changes


# =========================================================================
# 8. BUZZER
# =========================================================================

# "active" = PK-26N04W-03VQ (makes its own tone; on/off only).
# "passive" = Adafruit 1739 (needs a PWM tone at BUZZER_PWM_HZ).
BUZZER_TYPE = "active"
BUZZER_PWM_HZ = 2650


# =========================================================================
# 9. NETWORK AND ALERTS (WiFi password and topic live in fixture_secrets.py)
# =========================================================================

FIXTURE_NAME = "ProMag fixture"
NTFY_SERVER = "https://ntfy.sh"
WIFI_RETRY_S = 30           # try to reconnect WiFi this often while disconnected
ALERT_RETRY_S = 60          # retry a failed alert this often
ALERT_QUEUE_MAX = 20        # oldest alerts are dropped beyond this
CLOCK_RETRY_S = 300         # retry setting the clock from the internet this often


# =========================================================================
# 10. LOGGING AND COUNT
# =========================================================================

LOG_DIR = "logs"            # one CSV per run: logs/run_0001.csv, ...
LOG_FLUSH_EVERY_N = 1       # write log rows to flash every N rows (1 = every cycle)
LOG_MIN_FREE_KB = 256       # at run start, delete oldest logs if free space is lower
COUNT_FILE = "count.json"
COUNT_SAVE_EVERY_N = 10     # also saved on every pause; the log fills any gap


# =========================================================================
# 11. MAIN LOOP
# =========================================================================

LOOP_PERIOD_MS = 5          # how often the main loop runs

# Watchdog (real hardware only): if the program freezes for this long, the
# Pico resets, which turns every output off (external pulldowns). The RP2350
# maximum is about 8.3 s, and once started it cannot be stopped, so hold GO
# while powering on to skip the program (maintenance mode).
WATCHDOG_ENABLED = True
WATCHDOG_MS = 8000


# =========================================================================
# 12. SIMULATION MODEL (ignored on real hardware)
# =========================================================================

SIM_HOMING_S = 3.0          # how long simulated homing takes
SIM_MOVE_S = 0.8            # how long one simulated move takes
SIM_FIRE_DELAY_MS = 20      # solenoid hit -> hubs fly forward
SIM_BANG_MS = 30            # how long the simulated bang lasts
SIM_HUB_DROP_S = 2.0        # "drops_early" faults: slip-out time after latching (lands inside the hold check)
