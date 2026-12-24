# KMK firmware for the 4x4 macropad: Seeed XIAO (CircuitPython), KMK upstream API.
#
# Ported from the earlier Firmware/main.py, which used a different pin map and
# 16 LEDs, and imported kmk.keyboard and kmk.modules.neopixel, neither of which
# exists in the KMK copy in that folder. This version follows the current
# schematic (PCB/macro_pad.kicad_sch, netlist in PCB/production/netlist.ipc).
#
# Pin map, by the XIAO's silkscreen labels:
#   D0..D3   COLUMN0..COLUMN3   (inputs, pull-ups)
#   D6,D7,D9,D10  ROW0..ROW3    (driven outputs)
#   D8       LEDDATA            (12x SK6812MINI-E, GRB, chain order D17..D28)
#   D4 SDA, D5 SCL              (SSD1306 OLED, address 0x3C)
#
# Diodes point switch -> row, so DiodeOrientation.COL2ROW is correct.
#
# NOT VERIFIED ON HARDWARE. See Firmware/README.md for what to test.

import time

import board
import busio

from kmk.extensions.display import Display, TextEntry
from kmk.extensions.display.ssd1306 import SSD1306
from kmk.extensions.media_keys import MediaKeys
from kmk.extensions.rgb import RGB, AnimationModes
from kmk.keys import KC
from kmk.kmk_keyboard import KMKKeyboard
from kmk.modules import Module
from kmk.modules.layers import Layers
from kmk.scanners import DiodeOrientation

# Idle thresholds, in seconds.
IDLE_AFTER = 30
SLEEP_AFTER = 300
FADE_START = 60   # LEDs start fading after this long with no key press
FADE_FLOOR = 26   # brightness floor, out of 255

keyboard = KMKKeyboard()

keyboard.col_pins = (board.D0, board.D1, board.D2, board.D3)
keyboard.row_pins = (board.D6, board.D7, board.D9, board.D10)
keyboard.diode_orientation = DiodeOrientation.COL2ROW

# Layers must be registered before KC.MO(...) is used in the keymap below.
keyboard.modules.append(Layers())
# MediaKeys defines KC.MUTE, KC.VOLU and the rest, so it must be added before the keymap.
keyboard.extensions.append(MediaKeys())

# Layer 0 has layer keys in the bottom-right, at (row 2, col 3) and (row 3, col 3).
# Layers 1 and 2 are momentary, held from layer 0.
layer_0 = [
    KC.PSCR,                              KC.LWIN(KC.LSHIFT(KC.S)), KC.N1,                    KC.N2,
    KC.LCTL(KC.LSHIFT(KC.M)),             KC.LCTL(KC.LALT(KC.R)),   KC.LCTL(KC.C),            KC.LCTL(KC.V),
    KC.LALT(KC.TAB),                      KC.LSHIFT(KC.N5),         KC.DEL,                   KC.MO(1),
    KC.LWIN(KC.D),                        KC.LCTL(KC.LSHIFT(KC.ESC)), KC.LWIN(KC.E),          KC.MO(2),
]
layer_1 = [
    KC.MUTE, KC.VOLD, KC.VOLU, KC.TRNS,
    KC.MPRV, KC.MPLY, KC.MNXT, KC.TRNS,
    KC.BRID, KC.BRIU, KC.TRNS, KC.TRNS,
    KC.TRNS, KC.TRNS, KC.TRNS, KC.TRNS,
]
layer_2 = [
    KC.LWIN(KC.X), KC.LWIN(KC.I), KC.LWIN(KC.V), KC.TRNS,
    KC.LCTL(KC.LALT(KC.DEL)), KC.LALT(KC.F4), KC.TRNS, KC.TRNS,
    KC.LWIN(KC.D), KC.LWIN(KC.E), KC.LWIN(KC.L), KC.TRNS,
    KC.TRNS, KC.TRNS, KC.TRNS, KC.TRNS,
]
keyboard.keymap = [layer_0, layer_1, layer_2]


# 12 SK6812MINI-E on one chain. Upstream brightness is val_limit (0-255).
rgb = RGB(
    pixel_pin=board.D8,
    num_pixels=12,
    animation_mode=AnimationModes.STATIC,
    val_default=255,
    val_limit=255,
)
keyboard.extensions.append(rgb)

# OLED: two text lines, status and layer.
status_entry = TextEntry(text='Macropad', x=0, y=0)
layer_entry = TextEntry(text='Layer 0', x=0, y=16)
display = Display(
    display=SSD1306(i2c=busio.I2C(board.D5, board.D4), device_address=0x3C),
    entries=[status_entry, layer_entry],
    width=128,
    height=32,
    brightness=0.6,
    dim_time=60,
    dim_target=0.2,
    off_time=600,
)
keyboard.extensions.append(display)


class IdleStatus(Module):
    """Tracks the last key press, drives the OLED status line and fades the LEDs.

    This is a module hook, not a loop after kb.go(). In the old main.py, the code
    after kb.go() never ran, because go() blocks.
    """

    def __init__(self):
        self.last_press = time.monotonic()
        self.last_update = 0.0
        self.last_text = None
        self.last_layer = None
        self.last_brightness = None

    # KMK's Module base raises NotImplementedError for these hooks, and KMK
    # silently drops any module whose during_bootup raises. Implement them all.
    def during_bootup(self, keyboard):
        pass

    def before_matrix_scan(self, keyboard):
        pass

    def before_hid_send(self, keyboard):
        pass

    def after_hid_send(self, keyboard):
        pass

    def on_powersave_enable(self, keyboard):
        pass

    def on_powersave_disable(self, keyboard):
        pass

    def process_key(self, keyboard, key, is_pressed, int_coord):
        if is_pressed:
            self.last_press = time.monotonic()
        return key

    def _pet_state(self, idle_for):
        if idle_for < IDLE_AFTER:
            return 'Happy!'
        if idle_for < SLEEP_AFTER:
            return 'Idle...'
        return 'zzzzz'

    def _brightness(self, idle_for):
        if idle_for < FADE_START:
            return 255
        if idle_for >= SLEEP_AFTER:
            return FADE_FLOOR
        fade = 1.0 - (idle_for - FADE_START) / (SLEEP_AFTER - FADE_START)
        return max(FADE_FLOOR, int(255 * fade))

    def after_matrix_scan(self, keyboard):
        now = time.monotonic()
        if now - self.last_update < 0.2:
            return
        self.last_update = now

        idle_for = now - self.last_press
        text = self._pet_state(idle_for)
        layer = keyboard.active_layers[0]

        if text != self.last_text or layer != self.last_layer:
            status_entry.text = text
            layer_entry.text = 'Layer %d' % layer
            display.render(layer)
            self.last_text = text
            self.last_layer = layer

        brightness = self._brightness(idle_for)
        if brightness != self.last_brightness:
            rgb.val_limit = brightness
            rgb.set_hsv_fill(rgb.hue, rgb.sat, brightness)
            rgb.show()
            self.last_brightness = brightness


keyboard.modules.append(IdleStatus())

if __name__ == '__main__':
    keyboard.go()
