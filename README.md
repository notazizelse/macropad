<!-- boardrepo-badge:v1 -->
[![View on BoardRepo](https://boardrepo.com/badge/github.svg?v=2)](https://boardrepo.com/b/68f0ac23-8440-4abf-8a52-b29ac317bd84?ref=github-readme)
<!-- /boardrepo-badge:v1 -->

# Macropad

![3D render of the macropad PCB](PCB/Pictures/image4.png)

A 16-key macropad I designed for Hack Club's Hackpad challenge. It's a 4 × 4 matrix of Cherry MX switches with a diode per key, 12 SK6812MINI-E RGB LEDs under the keys, and an I²C OLED, all run by a Seeed XIAO RP2040. The firmware is meant to be KMK (CircuitPython).

![PCB layout](PCB/Pictures/image2.png)

## What's in this repo

| Path | What it is |
|---|---|
| `PCB/macro_pad.kicad_*` | The KiCad project: schematic and 2-layer board |
| `PCB/Pictures/` | Schematic, layout and 3D renders |
| `PCB/Deps/` | STEP models of the switch, keycap, XIAO and OLED used for the renders |
| `PCB/production/`, `Production/fabrication_pcb.zip` | Gerbers, BOM and pick-and-place files for ordering the board |

The case and firmware aren't in this repo yet.

## Parts

| Part | Qty |
|---|---|
| Seeed XIAO RP2040 | 1 |
| Cherry MX-compatible switch + keycap | 16 |
| Signal diode, DO-35 through-hole (e.g. 1N4148) | 16 |
| SK6812MINI-E RGB LED | 12 |
| I²C OLED module (4-pin) | 1 |
| Resistor: 500 Ω (LED data line) | 1 |
| Resistor: 2.2 kΩ (I²C pull-ups) | 2 |
| M3 screw | 4 |

## Ordering the board

Upload `Production/fabrication_pcb.zip` to JLCPCB, PCBWay or similar as a standard 2-layer board.

MIT licensed.
