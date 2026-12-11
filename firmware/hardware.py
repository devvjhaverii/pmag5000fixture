"""
hardware.py - builds every driver, simulated or real.

The rest of the program only ever talks to the Hardware object this file
returns. Switching between simulation and the real fixture is one line in
config.py (SIMULATION), and nothing else changes.
"""

from util import timebase


class Hardware:
    """Holds every driver. Core code uses these attributes only."""

    def __init__(self, solenoids, motor, beams, mic, inputs, power,
                 buzzer, display, touch, net, world=None):
        self.solenoids = solenoids
        self.motor = motor
        self.beams = beams
        self.mic = mic
        self.inputs = inputs
        self.power = power
        self.buzzer = buzzer
        self.display = display
        self.touch = touch
        self.net = net
        self.world = world      # simulation only; None on real hardware

    def update(self):
        """Call once per main-loop pass, before making decisions."""
        self.inputs.update()
        self.beams.update()
        self.mic.update()
        self.solenoids.update()
        self.buzzer.update()
        self.net.update()


def build_hardware(cfg, secrets=None, faults=None, scenario=None, echo_display=None):
    if cfg.SIMULATION:
        return _build_sim(cfg, faults, scenario, echo_display)
    return _build_real(cfg, secrets)


def _build_real(cfg, secrets):
    """The real Pico 2W. Outputs that drive power are created FIRST, each
    set LOW as its pin is created, so nothing can energize during start-up."""
    import pins
    from drivers.network import NullNetwork
    from drivers.pico.power import PicoPowerRelay
    from drivers.pico.solenoids import PicoSolenoidBank
    from drivers.pico.clearpath import PicoClearPath
    from drivers.pico.buzzer import PicoBuzzer
    from drivers.pico.spibus import SpiBus
    from drivers.pico.touch import PicoTouch
    from drivers.pico.ili9488 import PicoDisplay
    from drivers.pico.beams import PicoBeams
    from drivers.pico.mic import PicoMic
    from drivers.pico.inputs import PicoInputs

    if cfg.DISPLAY_ROTATION not in (1, 3):
        raise ValueError("DISPLAY_ROTATION must be 1 or 3 (landscape) for the fixture screens")

    power = PicoPowerRelay(pins.RELAY_BOX_CONTROL)
    solenoids = PicoSolenoidBank({
        "main_front": pins.MAIN_SOLENOID_FRONT,
        "main_back": pins.MAIN_SOLENOID_BACK,
        "safety_on": pins.SIDE_SOLENOID_SAFETY_ON,
        "safety_off": pins.SIDE_SOLENOID_SAFETY_OFF,
    }, cfg.SOLENOID_MAX_ON_S)
    motor = PicoClearPath(pins.CLEARPATH_ENABLE, pins.CLEARPATH_INPUT_A,
                          pins.CLEARPATH_INPUT_B, pins.CLEARPATH_HLFB,
                          cfg.HLFB_ASSERTED_LEVEL, cfg.POSITION_INPUTS,
                          cfg.POS_REST, cfg.HLFB_SETTLE_MS)
    buzzer = PicoBuzzer(pins.BUZZER, cfg.BUZZER_TYPE, cfg.BUZZER_PWM_HZ)

    bus = SpiBus(pins.SPI_ID, pins.SPI_SCK, pins.SPI_MOSI, pins.SPI_MISO)
    touch = PicoTouch(bus, pins.TOUCH_CS, cfg.TOUCH_SPI_BAUD,       # CS high before
                      cfg.TOUCH_Z_THRESHOLD, cfg.TOUCH_SAMPLES)     # any display traffic
    display = PicoDisplay(bus, pins.LCD_CS, pins.LCD_DC, cfg.DISPLAY_SPI_BAUD,
                          cfg.DISPLAY_ROTATION, cfg.DISPLAY_BGR)

    beams = PicoBeams(pins.IR_BEAM_1, pins.IR_BEAM_2, cfg.BEAM_BROKEN_LEVEL,
                      cfg.BEAM_DEBOUNCE_MS)
    mic = PicoMic(pins.MIC_DIGITAL, pins.MIC_ANALOG, cfg.MIC_DIGITAL_ACTIVE_LEVEL,
                  cfg.MIC_MODE, cfg.MIC_ANALOG_THRESHOLD, cfg.MIC_ANALOG_BURST)
    inputs = PicoInputs(
        {"go": pins.GO_BUTTON, "stop": pins.STOP_BUTTON, "estop": pins.ESTOP_SENSE,
         "sel_a": pins.CYCLE_SELECT_A, "sel_b": pins.CYCLE_SELECT_B,
         "fire_select": pins.FIRE_SELECT},
        {"go": cfg.GO_ACTIVE_LEVEL, "stop": cfg.STOP_ACTIVE_LEVEL,
         "estop": cfg.ESTOP_ACTIVE_LEVEL, "sel_a": cfg.SELECTOR_ACTIVE_LEVEL,
         "sel_b": cfg.SELECTOR_ACTIVE_LEVEL, "fire_select": cfg.FIRE_SELECT_ACTIVE_LEVEL},
        cfg.CYCLE_TARGETS, cfg.FIRE_SELECT_ACTIVE_MEANS, cfg.BUTTON_DEBOUNCE_MS)

    if secrets is not None:
        from drivers.pico.network import PicoNetwork
        net = PicoNetwork(secrets.WIFI_SSID, secrets.WIFI_PASSWORD, cfg.WIFI_RETRY_S)
    else:
        net = NullNetwork()

    return Hardware(solenoids=solenoids, motor=motor, beams=beams, mic=mic,
                    inputs=inputs, power=power, buzzer=buzzer, display=display,
                    touch=touch, net=net)


def _build_sim(cfg, faults, scenario, echo_display):
    from sim.world import SimWorld
    from sim.solenoids import SimSolenoidBank
    from sim.clearpath import SimClearPath
    from sim.beams import SimBeams
    from sim.mic import SimMic
    from sim.inputs import SimInputs
    from sim.power import SimPowerRelay
    from sim.buzzer import SimBuzzer
    from sim.display import SimDisplay
    from sim.touch import SimTouch
    from sim.network import SimNetwork

    if cfg.SIM_FAST_TIME:
        timebase.use_virtual_clock()

    world = SimWorld(cfg, faults=faults, verbose=cfg.SIM_VERBOSE)
    if scenario:
        world.load_scenario(scenario)
    echo = cfg.SIM_VERBOSE if echo_display is None else echo_display

    return Hardware(
        solenoids=SimSolenoidBank(world, cfg.SOLENOID_MAX_ON_S),
        motor=SimClearPath(world, cfg.POSITION_INPUTS, cfg.POS_REST, cfg.HLFB_SETTLE_MS),
        beams=SimBeams(world, cfg.BEAM_DEBOUNCE_MS),
        mic=SimMic(world, cfg.MIC_MODE, cfg.MIC_ANALOG_THRESHOLD),
        inputs=SimInputs(world, cfg.CYCLE_TARGETS, cfg.FIRE_SELECT_ACTIVE_MEANS,
                         cfg.BUTTON_DEBOUNCE_MS),
        power=SimPowerRelay(world),
        buzzer=SimBuzzer(world),
        display=SimDisplay(world, echo=echo),
        touch=SimTouch(world),
        net=SimNetwork(world),
        world=world,
    )
