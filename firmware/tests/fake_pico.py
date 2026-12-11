"""
tests/fake_pico.py - stand-ins for the Pico's `machine` (and, on a laptop,
`framebuf`) modules, so the REAL drivers in drivers/pico/ can be tested
without a Pico. Every pin change and every SPI byte is recorded.

install() must run before anything imports drivers.pico.*
"""

import sys


class FakePin:
    IN = 0
    OUT = 1
    PULL_UP = 1
    PULL_DOWN = 2
    IRQ_RISING = 4
    IRQ_FALLING = 8

    registry = {}       # gpio number -> latest FakePin made for it
    levels = {}         # gpio number -> input level the "wiring" provides

    def __init__(self, gpio, mode=None, pull=None, value=None):
        self.gpio = gpio
        self.mode = mode
        self._out = 0 if value is None else value
        self.history = [] if value is None else [value]
        self.handler = None
        FakePin.registry[gpio] = self

    def value(self, v=None):
        if v is None:
            if self.mode == FakePin.OUT:
                return self._out
            return FakePin.levels.get(self.gpio, 0)
        self._out = 1 if v else 0
        self.history.append(self._out)
        return None

    def __call__(self, v=None):
        return self.value(v)

    def irq(self, trigger=None, handler=None):
        self.trigger = trigger
        self.handler = handler

    def fire(self):
        """Simulate the interrupt edge."""
        if self.handler:
            self.handler(self)


class FakeSPI:
    instances = []
    log = []            # (dc_level, bytes) for every write while CS is low
    responder = None    # fn(tx_bytes) -> rx_bytes for write_readinto
    dc_gpio = 20

    def __init__(self, spi_id, baudrate=1000000, polarity=0, phase=0, sck=None,
                 mosi=None, miso=None):
        self.baudrate = baudrate
        FakeSPI.instances.append(self)

    def write(self, buf):
        dc = FakePin.registry.get(FakeSPI.dc_gpio)
        FakeSPI.log.append((dc._out if dc else None, bytes(buf)))

    def write_readinto(self, tx, rx):
        out = FakeSPI.responder(bytes(tx)) if FakeSPI.responder else bytes(len(rx))
        for i in range(len(rx)):
            rx[i] = out[i]


class FakeADC:
    readings = {}       # gpio -> list of values (popped) or a single value

    def __init__(self, gpio):
        self.gpio = gpio

    def read_u16(self):
        v = FakeADC.readings.get(self.gpio, 32768)
        if isinstance(v, list):
            return v.pop(0) if len(v) > 1 else v[0]
        return v


class FakePWM:
    def __init__(self, pin):
        self.pin = pin
        self.duty = 0
        self.hz = None

    def freq(self, hz):
        self.hz = hz

    def duty_u16(self, d):
        self.duty = d


class FakeWDT:
    def __init__(self, timeout=8000):
        self.timeout = timeout
        self.feeds = 0

    def feed(self):
        self.feeds += 1


class _Module:
    pass


class FakeFrameBuffer:
    """Laptop-only stand-in for framebuf: each non-space character is drawn
    as a hollow 8x8 box (MicroPython's real font is used under MicroPython)."""

    def __init__(self, buf, w, h, fmt):
        self.w, self.h = w, h
        self.px = [[0] * w for _ in range(h)]

    def fill(self, c):
        for row in self.px:
            for i in range(self.w):
                row[i] = c

    def text(self, s, x, y, c):
        for i, ch in enumerate(s):
            if ch == " ":
                continue
            for d in range(8):
                for (px, py) in ((x + i * 8 + d, y), (x + i * 8 + d, y + 7),
                                 (x + i * 8, y + d), (x + i * 8 + 7, y + d)):
                    if 0 <= px < self.w and 0 <= py < self.h:
                        self.px[py][px] = c

    def pixel(self, x, y):
        return self.px[y][x]


class FakeWLAN:
    connected = True

    def __init__(self, iface):
        self.connects = 0

    def active(self, on=None):
        return True

    def connect(self, ssid, password):
        self.connects += 1

    def isconnected(self):
        return FakeWLAN.connected


class FakeResponse:
    def __init__(self, status):
        self.status_code = status

    def close(self):
        pass


class FakeRequests:
    posts = []
    status = 200

    @staticmethod
    def post(url, data=None, headers=None):
        FakeRequests.posts.append((url, data, headers))
        return FakeResponse(FakeRequests.status)


def reset():
    FakePin.registry = {}
    FakePin.levels = {}
    FakeSPI.instances = []
    FakeSPI.log = []
    FakeSPI.responder = None
    FakeADC.readings = {}
    FakeRequests.posts = []
    FakeRequests.status = 200
    FakeWLAN.connected = True


def install():
    m = _Module()
    m.Pin = FakePin
    m.SPI = FakeSPI
    m.ADC = FakeADC
    m.PWM = FakePWM
    m.WDT = FakeWDT
    sys.modules["machine"] = m
    net = _Module()
    net.WLAN = FakeWLAN
    net.STA_IF = 0
    sys.modules["network"] = net
    req = _Module()
    req.post = FakeRequests.post
    sys.modules["requests"] = req
    ntp = _Module()
    ntp.settime = lambda: None
    sys.modules["ntptime"] = ntp
    try:
        import framebuf     # noqa: F401  (MicroPython has the real one)
    except ImportError:
        fb = _Module()
        fb.FrameBuffer = FakeFrameBuffer
        fb.MONO_HLSB = 0
        sys.modules["framebuf"] = fb
    reset()
