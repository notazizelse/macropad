# Firmware (KMK)

`code.py` runs KMK on the Seeed XIAO under CircuitPython, for the 4×4 macropad.

## Install

1. Install CircuitPython on the XIAO from circuitpython.org.
2. Copy the KMK library from the KMK repository into `CIRCUITPY/lib/`.
3. Copy `code.py` to the root of `CIRCUITPY`.

## Pin map

From the KiCad netlist (`PCB/production/netlist.ipc`), using the XIAO's silkscreen labels:

| Net | XIAO label |
|---|---|
| COLUMN0–3 | D0–D3 (inputs, pull-ups) |
| ROW0 / ROW1 / ROW2 / ROW3 | D6 / D7 / D9 / D10 (driven) |
| LEDDATA (12× SK6812MINI-E) | D8 |
| SDA / SCL (OLED) | D4 / D5 |

The diodes point from the switch to the row, so the matrix is `COL2ROW`.

## What it does

- A 4×4 keymap on three layers. Hold the bottom-right key (row 2 column 3) for layer 1 (media) and the key below it (row 3 column 3) for layer 2 (Windows shortcuts).
- The OLED shows a mood line (Happy, Idle, zzzz) and the active layer.
- The LEDs fade to a 10% floor after 60 seconds with no key press.

## Changes from the earlier `main.py`

- Pin map and LED count are updated to match the current schematic (12 LEDs, not 16).
- Uses the current KMK API. The old file imported `kmk.keyboard` and `kmk.modules.neopixel`, which the bundled KMK copy doesn't have.
- The idle and fade logic runs as a KMK module hook. The old file put it after `kb.go()`, which blocks, so that code never ran.
- The macros are plain key combinations, so they need no macro module.

## Not verified on hardware

These checks need the real board:

1. Press each key once. Check that the 16 keys produce the expected output, and that no key shows up as two.
2. Check that all 12 LEDs light in chain order, D17 to D28, and that the fade reaches the floor after 60 seconds and recovers on a key press.
3. Check the OLED. The address `0x3C` and the 128×32 size are assumed, so check both. If the screen is 128×64, change `height`.
4. Check each layer key and its shortcuts on the host computer.
5. The OLED text is shown with the built-in terminal font. It may need a different size or layout on the real screen.
