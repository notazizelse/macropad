"""Host-side simulation of Firmware/code.py against upstream KMK.

CircuitPython hardware modules are stubbed. Key presses are injected through a
fake keypad matrix, HID reports are recorded, and time.monotonic is controlled.
Usage: python3 harness.py <kmk_src_dir> <code_py_path>
"""
import importlib.abc
import importlib.machinery
import importlib.util
import sys
import types

KMK_SRC, CODE_PY = sys.argv[1], sys.argv[2]
sys.path.insert(0, KMK_SRC)

# ---------------------------------------------------------------- clock
class Clock:
    t = 1000.0  # seconds

clock = Clock()

# ---------------------------------------------------------------- generic stub
class Dummy:
    def __init__(self, *a, **k):
        pass

    def __call__(self, *a, **k):
        return Dummy()

    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return Dummy()

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)

    def __getitem__(self, k):
        return Dummy()

    def __setitem__(self, k, v):
        pass

    def __iter__(self):
        return iter(())

    def __len__(self):
        return 0

    def __bool__(self):
        return True

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


GENERIC = {
    'busio', 'digitalio', 'displayio', 'terminalio', 'neopixel', 'analogio',
    'pwmio', 'rotaryio', 'countio', 'bitbangio', 'touchio', 'storage',
    'microcontroller', 'usb_cdc', 'usb_midi', 'usb_host', 'audiocore',
    'adafruit_display_text', 'adafruit_displayio_ssd1306', 'adafruit_displayio_font',
    'adafruit_displayio_sh1106', 'adafruit_bitmap_font', 'adafruit_display_shapes',
    'adafruit_pixelbuf', 'adafruit_hid', 'adafruit_ble', 'adafruit_ble_hid',
    'i2cdisplaybus', 'adafruit_bus_device', 'rgbmatrix', 'framebufferio', 'ulab',
    'adafruit_ssd1306', 'ssd1306', 'gc', 'alarm', 'nvm', 'pulseio', 'sharpdisplay',
    'frequencyio', 'paralleldisplaybus', 'vectorio',
}


class _Stub(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, fullname, path, target=None):
        top = fullname.split('.')[0]
        if top in GENERIC or fullname in GENERIC:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None

    def create_module(self, spec):
        mod = types.ModuleType(spec.name)
        mod.__path__ = []
        mod.__getattr__ = lambda name: Dummy() if not name.startswith('__') else (_ for _ in ()).throw(AttributeError(name))
        return mod

    def exec_module(self, module):
        pass


sys.meta_path.insert(0, _Stub())
class _PixelBuf:
    pass


class _NeoPixel(_PixelBuf):
    def __init__(self, pin=None, n=0, **kw):
        self.n = n
        self.buf = [(0, 0, 0)] * n
        self.brightness = 1.0
        self.shows = 0

    def __setitem__(self, i, v):
        self.buf[i] = tuple(v)

    def __getitem__(self, i):
        return self.buf[i]

    def __len__(self):
        return self.n

    def fill(self, v):
        self.buf = [tuple(v)] * self.n

    def show(self):
        self.shows += 1


_np = types.ModuleType('neopixel')
_np.NeoPixel = _NeoPixel
sys.modules['neopixel'] = _np
_pb = types.ModuleType('adafruit_pixelbuf')
_pb.PixelBuf = _PixelBuf
sys.modules['adafruit_pixelbuf'] = _pb


_mp = types.ModuleType('micropython')
_mp.const = lambda x: x
_mp.schedule = lambda f, a: f(a)
sys.modules['micropython'] = _mp

# ---------------------------------------------------------------- board
board = types.ModuleType('board')
for i in range(11):
    setattr(board, f'D{i}', f'D{i}')
for n in ('SDA', 'SCL', 'MOSI', 'MISO', 'SCK', 'TX', 'RX'):
    setattr(board, n, n)
sys.modules['board'] = board

# ---------------------------------------------------------------- keypad
events_queue = []


class KeypadEvent:
    def __init__(self, key_number, pressed):
        self.key_number = key_number
        self.pressed = pressed

    def __repr__(self):
        return f'Event({self.key_number}, {self.pressed})'


class _Events:
    def get(self):
        return events_queue.pop(0) if events_queue else None


class KeyMatrix:
    def __init__(self, row_pins, column_pins, *a, **k):
        self.key_count = len(row_pins) * len(column_pins)
        self.events = _Events()

    def deinit(self):
        pass


keypad = types.ModuleType('keypad')
keypad.Event = KeypadEvent
keypad.KeyMatrix = KeyMatrix
keypad.Keys = KeyMatrix
keypad.ShiftRegisterKeys = KeyMatrix
sys.modules['keypad'] = keypad

# ---------------------------------------------------------------- usb_hid
sent = []  # (device_name, bytes)


class HIDDevice:
    def __init__(self, name, usage_page, usage):
        self.name = name
        self.usage_page = usage_page
        self.usage = usage
        self.report_id = 0

    def send_report(self, buf, report_id=None):
        sent.append((self.name, bytes(buf)))


usb_hid = types.ModuleType('usb_hid')
usb_hid.devices = [
    HIDDevice('kbd', 0x01, 0x06),
    HIDDevice('consumer', 0x0C, 0x01),
    HIDDevice('mouse', 0x01, 0x02),
    HIDDevice('sixaxis', 0x01, 0x08),
]
usb_hid.Device = HIDDevice
sys.modules['usb_hid'] = usb_hid

# ---------------------------------------------------------------- supervisor / time
supervisor = types.ModuleType('supervisor')
supervisor.ticks_ms = lambda: int(clock.t * 1000)
supervisor.reload = lambda: None
supervisor.runtime = Dummy()
sys.modules['supervisor'] = supervisor

_asy = types.ModuleType('_asyncio')


class _Task:
    def __init__(self, coro=None):
        self.coro = coro
        self.ph_key = 0


class _TaskQueue:
    def __init__(self):
        self._items = []

    def push(self, t, ph_key=None):
        t.ph_key = ph_key if ph_key is not None else int(clock.t * 1000)
        self._items = [x for x in self._items if x is not t]
        self._items.append(t)

    def peek(self):
        return min(self._items, key=lambda x: x.ph_key) if self._items else None

    def pop(self):
        t = self.peek()
        if t is not None:
            self._items.remove(t)
        return t

    def remove(self, t):
        self._items = [x for x in self._items if x is not t]


_asy.Task = _Task
_asy.TaskQueue = _TaskQueue
sys.modules['_asyncio'] = _asy

import time  # noqa: E402  (the real module; monotonic is patched)
time.monotonic = lambda: clock.t
time.sleep = lambda s: None

# ---------------------------------------------------------------- load code.py
import os
if os.environ.get('KMK_DEBUG'):
    import kmk.utils as _u
    _u._debug_enabled = True
spec = importlib.util.spec_from_file_location('macropad_code', CODE_PY)
code = importlib.util.module_from_spec(spec)
spec.loader.exec_module(code)  # runs module top level, does not call go()
kb = code.keyboard

kb._init()  # what go() does before its loop
# Let KMK's 100 ms HID setup task run before any key press, as it would on boot.
for _ in range(60):
    kb._main_loop()
    clock.t += 0.01

# Pump until the event queue is drained.
def pump(n=4):
    for _ in range(n):
        kb._main_loop()
        clock.t += 0.01


def press(key_number, hold=0.05):
    events_queue.append(KeypadEvent(key_number, True))
    pump()
    clock.t += hold
    events_queue.append(KeypadEvent(key_number, False))
    pump()


def kbd_reports():
    return [b for name, b in sent if name == 'kbd']


def consumer_reports():
    return [b for name, b in sent if name == 'consumer']


def decode_kbd(buf):
    """Modifiers (byte 0) and keycodes (bytes 2..7) of a boot-style report."""
    mods = buf[0]
    keys = [b for b in buf[2:8] if b]
    return mods, keys


def decode_consumer(buf):
    return [int.from_bytes(buf[i:i + 2], 'little') for i in range(0, len(buf), 2) if int.from_bytes(buf[i:i + 2], 'little')]
