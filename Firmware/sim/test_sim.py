"""Run: python3 test_sim.py <kmk_src_dir> <code.py>"""
import sys

sys.argv = [sys.argv[0]] + sys.argv[1:]
import harness as h  # noqa: E402

kb = h.kb
code = h.code
failures = []


def settle():
    """Let the 0.2 s status throttle in IdleStatus expire, then run a loop."""
    h.clock.t += 0.3
    h.pump(2)


def check(name, cond, detail=''):
    status = 'PASS' if cond else 'FAIL'
    print(f'{status}: {name}' + (f'  [{detail}]' if detail and not cond else ''))
    if not cond:
        failures.append(name)


# HID codes (KMK / USB usage IDs)
HID = {
    'S': 0x16, 'M': 0x10, 'R': 0x15, 'C': 0x06, 'V': 0x19, 'TAB': 0x2B,
    'N1': 0x1E, 'N2': 0x1F, 'N5': 0x22, 'DEL': 0x4C, 'PSCR': 0x46,
    'ESC': 0x29, 'D': 0x07, 'E': 0x08, 'X': 0x1B, 'I': 0x0C, 'L': 0x0F,
    'F4': 0x3D,
}
MOD = {'LCTL': 0x01, 'LSHIFT': 0x02, 'LALT': 0x04, 'LWIN': 0x08}
CONS = {'MUTE': 0xE2, 'VOLD': 0xEA, 'VOLU': 0xE9, 'BRIU': 0x6F, 'BRID': 0x70,
        'MPLY': 0xCD, 'MPRV': 0xB6, 'MNXT': 0xB5}


def mods_of(*names):
    v = 0
    for n in names:
        v |= MOD[n]
    return v


def last_kbd_report_before(mark):
    """Keyboard reports sent after index `mark`, decoded."""
    out = []
    for name, buf in h.sent[mark:]:
        if name == 'kbd':
            out.append(h.decode_kbd(buf))
    return out


def run_key(k, expect_mods, expect_keys, label):
    mark = len(h.sent)
    h.press(k)
    reports = last_kbd_report_before(mark)
    pressed = [r for r in reports if r[1]]
    ok = any(m == expect_mods and sorted(keys) == sorted(expect_keys) for m, keys in pressed)
    check(label, ok, f'reports={reports}')


print('--- boot ---')
check('keymap has 3 layers of 16 keys',
      len(kb.keymap) == 3 and all(len(layer) == 16 for layer in kb.keymap),
      str([len(x) for x in kb.keymap]))
check('RGB configured for 12 pixels', code.rgb.num_pixels == 12, str(code.rgb.num_pixels))
check('IdleStatus module registered', any(isinstance(m, code.IdleStatus) for m in kb.modules))

print('--- layer 0, all 16 keys (the matrix keys, press each once) ---')
run_key(0, 0, [HID['PSCR']], 'key 0 Print Screen')
run_key(1, mods_of('LWIN', 'LSHIFT'), [HID['S']], 'key 1 Win+Shift+S')
run_key(2, 0, [HID['N1']], 'key 2 "1"')
run_key(3, 0, [HID['N2']], 'key 3 "2"')
run_key(4, mods_of('LCTL', 'LSHIFT'), [HID['M']], 'key 4 Discord mute Ctrl+Shift+M')
run_key(5, mods_of('LCTL', 'LALT'), [HID['R']], 'key 5 OBS record Ctrl+Alt+R')
run_key(6, mods_of('LCTL'), [HID['C']], 'key 6 Copy Ctrl+C')
run_key(7, mods_of('LCTL'), [HID['V']], 'key 7 Paste Ctrl+V')
run_key(8, mods_of('LALT'), [HID['TAB']], 'key 8 Alt+Tab')
run_key(9, mods_of('LSHIFT'), [HID['N5']], 'key 9 "%"')
run_key(10, 0, [HID['DEL']], 'key 10 Delete')
run_key(12, mods_of('LWIN'), [HID['D']], 'key 12 Show desktop Win+D')
run_key(13, mods_of('LCTL', 'LSHIFT'), [HID['ESC']], 'key 13 Task manager Ctrl+Shift+Esc')
run_key(14, mods_of('LWIN'), [HID['E']], 'key 14 Explorer Win+E')

print('--- layer keys ---')
mark = len(h.sent)
h.events_queue.append(h.KeypadEvent(11, True))
h.pump()
settle()
check('holding key 11 activates layer 1', kb.active_layers[0] == 1, str(kb.active_layers))
check('OLED shows Layer 1 while held', code.layer_entry.text == 'Layer 1', code.layer_entry.text)

h.sent.clear()
h.events_queue.append(h.KeypadEvent(0, True))
h.pump()
h.events_queue.append(h.KeypadEvent(0, False))
h.pump()
cons = [h.decode_consumer(b) for n, b in h.sent if n == 'consumer']
check('layer 1 key 0 sends MUTE', any(CONS['MUTE'] in c for c in cons), str(cons))

h.sent.clear()
h.events_queue.append(h.KeypadEvent(8, True))
h.pump()
h.events_queue.append(h.KeypadEvent(8, False))
h.pump()
cons = [h.decode_consumer(b) for n, b in h.sent if n == 'consumer']
check('layer 1 key 8 sends BRIGHTNESS_DOWN', any(CONS['BRID'] in c for c in cons), str(cons))

h.events_queue.append(h.KeypadEvent(11, False))
h.pump()
settle()
check('releasing key 11 returns to layer 0', kb.active_layers[0] == 0, str(kb.active_layers))
check('OLED shows Layer 0 after release', code.layer_entry.text == 'Layer 0', code.layer_entry.text)

h.events_queue.append(h.KeypadEvent(15, True))
h.pump()
check('holding key 15 activates layer 2', kb.active_layers[0] == 2, str(kb.active_layers))
run_key(0, mods_of('LWIN'), [HID['X']], 'layer 2 key 0 Win+X')
run_key(2, mods_of('LWIN'), [HID['V']], 'layer 2 key 2 Win+V')
run_key(5, mods_of('LALT'), [HID['F4']], 'layer 2 key 5 Alt+F4')
h.events_queue.append(h.KeypadEvent(15, False))
h.pump()
check('releasing key 15 returns to layer 0', kb.active_layers[0] == 0, str(kb.active_layers))

print('--- idle fade and recovery ---')
code.rgb.val_limit  # noqa
h.clock.t += 100.0  # 100 s idle: fade should be partial
h.pump()
check('100 s idle shows "Idle..."', code.status_entry.text == 'Idle...', code.status_entry.text)
expected = int(255 * (1.0 - (100 - 60) / 240))
check('100 s idle fades LEDs', code.rgb.val_limit == max(26, expected),
      f'val_limit={code.rgb.val_limit} expected={expected}')

h.clock.t += 400.0  # 500 s idle: floor and sleeping
h.pump()
check('500 s idle shows "zzzzz"', code.status_entry.text == 'zzzzz', code.status_entry.text)
check('500 s idle sits at brightness floor', code.rgb.val_limit == 26, str(code.rgb.val_limit))

run_key(2, 0, [HID['N1']], 'key press after idle still works')
settle()
check('key press recovers to "Happy!"', code.status_entry.text == 'Happy!', code.status_entry.text)
check('key press restores full brightness', code.rgb.val_limit == 255, str(code.rgb.val_limit))

print()
print(f'{len(failures)} failure(s)' if failures else 'ALL CHECKS PASSED')
sys.exit(1 if failures else 0)
