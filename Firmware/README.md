# Firmware (KMK)

`code.py` runs KMK on the Seeed XIAO under CircuitPython, for the 4×4 macropad.

## Install

1. Install CircuitPython on the XIAO from circuitpython.org. See "Chip variant" below before you pick a build.
2. Copy the KMK library from the KMK repository into `CIRCUITPY/lib/`.
3. Copy `code.py` to the root of `CIRCUITPY`.

## Chip variant (unresolved)

The files don't agree on which XIAO the board uses:

- The PCB footprint, the BOM and the README say **RP2040**.
- The schematic symbol's pin names (`PA02_A0_D0`, `PB08_A6_D6_TX`, and so on) are **SAMD21** names. The old `main.py` also used SAMD21 names such as `board.PA2`.

The D-number labels (D0–D10) are the same on both chips, so `code.py` uses those names and the board layout doesn't change. Check the chip marking on the board you have before flashing. This firmware is only written for KMK. It has not been checked for SAMD21, and KMK's RAM use there is untested.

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

## Host simulation

`sim/` runs `code.py` against the upstream KMK source on a computer, with the CircuitPython hardware modules stubbed. It checks the keymap, layer keys, LED fade and recovery, and the OLED mood line. It does not check the electrical side, the displayed pixels, or the real USB host.

```bash
git clone --depth 1 https://github.com/KMKfw/kmk_firmware /tmp/kmk
python3 Firmware/sim/test_sim.py /tmp/kmk Firmware/code.py
```

Set `KMK_DEBUG=1` to print KMK's own debug output. A clean run has no errors or dropped modules.

The simulation found these problems in the first draft, which are fixed now:

- `kmk.extensions.RGB` was imported with the wrong case. The file is `rgb.py`, and CircuitPython's flash filesystem is case-sensitive.
- `KC.MO(...)` was used before `Layers()` was registered.
- `KC.MUTE` and the other media keys were used before `MediaKeys()` was registered.
- `IdleStatus` didn't implement all the `Module` hooks. KMK's base class raises `NotImplementedError` for them and drops the module silently.

## Not verified on hardware

These checks need the real board:

1. Press each key once. Check that the 16 keys produce the expected output, and that no key shows up as two.
2. Check that all 12 LEDs light in chain order, D17 to D28, and that the fade reaches the floor after 60 seconds and recovers on a key press.
3. Check the OLED. The address `0x3C` and the 128×32 size are assumed, so check both. If the screen is 128×64, change `height`.
4. Check each layer key and its shortcuts on the host computer. Ctrl+Alt+Del in layer 2 is sent as a normal key report, and Windows may not accept it that way.
5. The OLED text is shown with the built-in terminal font. It may need a different size or layout on the real screen.
6. Confirm the chip variant (see above) and that KMK runs on it.
