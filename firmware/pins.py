"""
pins.py - Pico 2W pin map for the ProMag fixture.

This is the ONLY file that knows which GPIO does what. If a wire moves,
change it here and nowhere else. Numbers are GPIO numbers (GPx), not
physical pin numbers; the physical pin is in the comment.

Matches the "Pico 2W pin map" table in the control system spec.
"""

# --- Solenoids (MOSFET gates, 220 ohm series + 10k pulldown) -------------
MAIN_SOLENOID_FRONT = 0     # physical pin 1  - fires the front button
MAIN_SOLENOID_BACK = 1      # physical pin 2  - fires the back button
SIDE_SOLENOID_SAFETY_ON = 2     # physical pin 4
SIDE_SOLENOID_SAFETY_OFF = 3    # physical pin 5

# --- ClearPath motor (Enable/A/B via low-side MOSFETs, HLFB via divider) -
CLEARPATH_ENABLE = 4        # physical pin 6
CLEARPATH_INPUT_A = 5       # physical pin 7
CLEARPATH_INPUT_B = 6       # physical pin 9
CLEARPATH_HLFB = 7          # physical pin 10 (input)

# --- Safety -------------------------------------------------------------
RELAY_BOX_CONTROL = 8       # physical pin 11 - feeds E-stop NC #1 -> relay box
ESTOP_SENSE = 9             # physical pin 12 - E-stop NC #2 (input)

# --- Operator controls (inputs, 10k pull-ups to 3.3 V) -------------------
GO_BUTTON = 10              # physical pin 14 - NO button
STOP_BUTTON = 11            # physical pin 15 - NC button
CYCLE_SELECT_A = 12         # physical pin 16 - 3-position switch, contact A
CYCLE_SELECT_B = 13         # physical pin 17 - 3-position switch, contact B
FIRE_SELECT = 14            # physical pin 19 - 2-position switch

# --- Buzzer -------------------------------------------------------------
BUZZER = 15                 # physical pin 20 - MOSFET gate

# --- Display + touch (shared SPI0) --------------------------------------
SPI_ID = 0
SPI_MISO = 16               # physical pin 21 - from touch T_DO only
LCD_CS = 17                 # physical pin 22
SPI_SCK = 18                # physical pin 24 - LCD SCK + touch T_CLK
SPI_MOSI = 19               # physical pin 25 - LCD SDI + touch T_DIN
LCD_DC = 20                 # physical pin 26
TOUCH_CS = 21               # physical pin 27

# --- Sensors ------------------------------------------------------------
MIC_DIGITAL = 22            # physical pin 29
MIC_ANALOG = 26             # physical pin 31 (ADC0)
IR_BEAM_1 = 27              # physical pin 32 - hub 1
IR_BEAM_2 = 28              # physical pin 34 - hub 2
