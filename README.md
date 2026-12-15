# Keychron Q11 ISO Nordic — Svorak Firmware

Custom QMK keymap for the Keychron Q11 (ISO encoder) with Swedish Dvorak (Svorak) layout and a special character layer for programming symbols. Both Mac and Windows use native Swedish keyboard combos.

**Hardware:** STM32L432 — 256 KB flash, 64 KB RAM. The STM32 DFU bootloader lives in system ROM (not flash). QMK reserves 4 KB for EEPROM wear-leveling, leaving **252 KB** for firmware. Current build: ~62 KB (~25%).

## Flashing

### Prerequisites

**macOS:**

```bash
brew install arm-none-eabi-gcc@8 arm-none-eabi-binutils dfu-util
```

> The build uses `arm-none-eabi-gcc@8` automatically. Newer GCC versions (15.x) have broken newlib headers.

> The `qmk` CLI itself is *not* a prerequisite — `make` installs its own pinned
> copy into `.build/venv` (see [Pinned versions](#pinned-versions)) so builds
> don't depend on a system-wide install that can drift or break (e.g. a stale
> Homebrew venv left behind by a Python upgrade). Only `python3` needs to be
> on `PATH` to create that venv; macOS already has one. Every `make` checks
> that the venv's Python still runs. If an upgrade has removed it (e.g.
> `python@3.14` → `3.15`), `make` rebuilds the venv from the current `python3`.

**macOS keyboard setup:**

System Settings → Keyboard → Input Sources → select **Swedish** (or **Swedish – Pro**) as the active input source.

> The firmware sends native Swedish keycodes.

**Windows keyboard setup:**

Control Panel → Region → Language → add **Swedish** as the active input language.

### Build and flash

The Q11 is a split keyboard — each half has its own MCU. Flash both halves with the same firmware:

```bash
make              # build firmware
make flash        # build and flash (repeat for each half)
```

**Flash the left half (primary/USB side):**

1. Unplug USB from the left half
2. Hold **Escape** while plugging USB back in — this enters DFU mode
3. Run `make flash`

**Flash the right half:**

1. Unplug USB from the left half, plug it into the right half
2. Press the **reset button** on the bottom of the right half (small pinhole — use a paperclip) to enter DFU mode
3. Run `make flash`
4. Unplug, reconnect normally (USB to left half, TRRS cable between halves)

### Other commands

| Command          | Description                                     |
|------------------|-------------------------------------------------|
| `make compiledb` | Generate `compile_commands.json` for editor LSP |
| `make draw`      | Redraw the layer diagrams in `docs/keymap/` (keymap-drawer) |
| `make lint`      | Run QMK lint on the keymap                      |
| `make clean`     | Remove `.build/` directory and generated files  |

### Pinned versions

The QMK tag, the community-module commit, and the `qmk` CLI version are all
pinned in the `Makefile`:

| Pin                | Value                                               |
|--------------------|------------------------------------------------------|
| `QMK_VERSION`      | `0.34.8`                                            |
| `MODULES_VERSION`  | `8c55ac1` — `getreuer/qmk-modules` (`socd_cleaner`, `orbital_mouse`) |
| `QMK_CLI_VERSION`  | `1.2.0` — installed into `.build/venv`              |
| `KEYMAP_DRAWER_VERSION` | `0.23.0` — installed into `.build/drawer-venv` (`make draw` only) |

CI builds by running `make compile`, so GitHub Actions and a local build use the
same sources and steps. Bump a pin and the next `make` re-syncs `.build/`
automatically — no `make clean` needed. `sync` also pins `lib/chibios` and
`lib/chibios-contrib` (QMK's ChibiOS submodules) to the exact commits recorded
by `QMK_VERSION`, shallow-fetched — not whatever their branch tips currently
point to.

> CI pins `arm-none-eabi-gcc` to `13.2.Rel1` while macOS builds use the Homebrew
> `@8` formula, so output is not byte-identical between the two.

## Layer overview

The keyboard auto-detects the host OS (Mac or Windows) on USB connection and selects the matching base layer. The hardware slider still works as a manual override — flipping it switches layers immediately. On Linux or if detection is uncertain, the slider position is used.

Detection happens ~1 second after connection via USB descriptor fingerprinting.

| Layer | Name | Activation | RGB |
|-------|------|-----------|-----|
| 0 | MAC_SVORAK | Default (Mac switch) | Blue |
| 1 | MAC_QWERTY | Toggle MC_1 | Cyan |
| 2 | MAC_SPECIAL | Hold Right Cmd | Purple (symbol keys only, rest off) |
| 3 | WIN_SVORAK | Default (Win switch) | Blue |
| 4 | WIN_QWERTY | Toggle MC_1 | Cyan |
| 5 | WIN_SPECIAL | Hold Right Alt | Purple (symbol keys only, rest off) |
| 6 | NUMPAD | Hold NUMPAD key (double-tap to lock; tap or double-tap to unlock) | Yellow (numpad keys only, rest off) |
| 7 | MAC_FN | Hold FN (Mac mode) | Off + red F keys, yellow nav/arrows, red edit/shortcuts, green undo/redo/word-nav, cyan mouse clicks, dim cyan Left Space (mouse) |
| 8 | WIN_FN | Hold FN (Win mode) | Off + red media keys, yellow nav/arrows, red edit/shortcuts, green undo/redo/word-nav, cyan mouse clicks, dim cyan Left Space (mouse) |
| 9 | MAC_MOD_L | Hold Left Space (Mac) | Off + colored home row mods |
| 10 | MAC_MOD_R | Hold Right Space (Mac) | Off + colored home row mods |
| 11 | WIN_MOD_L | Hold Left Space (Win) | Off + colored home row mods |
| 12 | WIN_MOD_R | Hold Right Space (Win) | Off + colored home row mods |
| 13 | MOUSE | Hold FN, then hold Left Space | Off + cyan steering/clicks, green scroll, yellow slow/fast, magenta double-click/drag |

The physical arrow keys in the bottom-right corner always show the OS mode:
**purple** = Mac, **red** = Windows. This indicator is visible on every layer.

**Keypress fade effect**: When any key is pressed, its LED flashes white and
smoothly fades back to the layer's base color over ~400 ms. Persistent status
indicators (Caps Lock, OS arrows, SOCD) are not affected by the fade.

## Layout

See `docs/layout.json` for the full machine-readable layout definition.

The diagrams in this section are drawn from `keymap.c` by
[keymap-drawer](https://github.com/caksoylar/keymap-drawer) (`make draw`), one
SVG per layer in `docs/keymap/`. Highlighted keys are the ones you hold to reach
the layer; blank keys fall through to the layer below. The Mac layers are shown;
each Win layer has the same layout (all 14 are in `docs/keymap/`).

### Svorak base layer (Swedish ISO)

![Svorak base layer](docs/keymap/mac_svorak.svg)

```
 §  1  2  3  4  5  6  7  8  9  0  +  `
 ⇥  Å  Ä  Ö  P  Y  F  G  C  R  L  ,  ¨
 ↵  A  O  E  U  I  D  H  T  N  S  -  '
 ⇧  ▲  .  Q  J  K  X  B  M  W  V  Z  ⇧
```

### Key behaviors

| Key | Behavior |
|-----|----------|
| Physical Caps Lock | Enter (remapped in Svorak base layers) |
| Shift (tap or hold) | Shift modifier |
| Shift × 2 | Caps Word on (or turn off all caps modes if any active) |
| Shift × 3 | Caps Lock on (or turn off all caps modes if any active) |
| RGB | Both Shift keys red when Caps Lock or Caps Word is active (Svorak/Mac QWERTY); Caps Lock key red in Win QWERTY |

### SPECIAL layer (hold Right Cmd / Right Alt)

![SPECIAL layer](docs/keymap/mac_special.svg)

Programming symbols via native Swedish keyboard combos (same layout on Mac and Win):

```
       {  }  [  ]  $  "  ?  &  <  >     ~
       ;  /  (  )  |     ^  #  "  ~
          :  =  @  !  \  %
```

### NUMPAD layer (hold NUMPAD key or `<>` key)

![NUMPAD layer](docs/keymap/numpad.svg)

```
               /  *  -
               7  8  9  /
               4  5  6  -        Enter
               1  2  3  +
         0  .
```

**Activation:**
- **Hold** NUMPAD key (bottom-left corner or `<>` key) — momentary while held
- **Double-tap** NUMPAD key — lock layer on; keep typing numbers with both hands free
- **Tap or double-tap** NUMPAD key while locked — unlock

OS-slider flip or auto-detected OS change also clears the lock.

While the key is held, the right knob also switches from volume to zoom — see [Encoders](#encoders).

### FN layer (hold FN)

![FN layer (Mac)](docs/keymap/mac_fn.svg)

On Windows the top row has the media keys instead of F1–F12:

![FN layer (Win)](docs/keymap/win_fn.svg)

Mac and Win have separate layers with identical layout but OS-specific shortcuts.

On **Mac**, the base layer uses media/system keys in the top row (brightness, Mission Control, etc.). Holding FN overrides these with actual F keys:

```
F1  F2  F3  F4  F5  F6  F7  F8  F9  F10  F11  F12
```

On **Win**, the base layer already has F1–F12. Holding FN overrides these with the same media/system keys as the Mac base layer:

```
BriDn BriUp MCtl LPad RGB- RGB+ Prev Play Next Mute Vol- Vol+
```

Left hand — navigation cluster and shortcuts:

```
 Ins Home PgUp Refresh
 Del End  PgDn SelAll
Undo Redo Copy Paste Cut
```

Right hand — arrows, edit, and word navigation:

```
Bspc  ↑  Del
 ←    ↓   →
 W←  W→
```

| Key | Mac | Windows |
|-----|-----|---------|
| Q | Insert | Insert |
| W | Home | Home |
| E | Page Up | Page Up |
| R | Cmd+R (Refresh) | Ctrl+R |
| A | Delete | Delete |
| S | End | End |
| D | Page Down | Page Down |
| F | Cmd+A (Select All) | Ctrl+A |
| Z | Cmd+Z (Undo) | Ctrl+Z |
| X | Cmd+Shift+Z (Redo) | Ctrl+Y |
| C | Cmd+C (Copy) | Ctrl+C |
| V | Cmd+V (Paste) | Ctrl+V |
| B | Cmd+X (Cut) | Ctrl+X |
| N | Word Left (Opt+←) | Word Left (Ctrl+←) |
| M | Word Right (Opt+→) | Word Right (Ctrl+→) |
| U | Backspace | Backspace |
| I | ↑ | ↑ |
| O | Delete | Delete |
| J | ← | ← |
| K | ↓ | ↓ |
| L | → | → |
| Right Cmd / Right Alt (SPECIAL key) | Left click | Left click |
| Right FN | Right click | Right click |
| Left Space | Hold for the [MOUSE layer](#mouse-layer-hold-fn--left-space) | Same |
| Left Shift | Plain Shift (hold with the arrows to select text) | Same |

**Mouse clicks:** hold the left FN key with your left thumb, and the two right
thumb keys next to the right space bar become left click (SPECIAL key) and
right click (right FN key), so you can click under the mouse pointer without
leaving the keyboard. Both light up cyan. Because the clicks live on the FN
layer, holding the *right* FN key and pressing the SPECIAL key also gives a
left click. Left Space glows dim cyan as a hint that holding it opens the mouse layer.

### MOUSE layer (hold FN + Left Space)

![MOUSE layer](docs/keymap/mouse.svg)

Move the mouse pointer from the keyboard with
[Orbital Mouse](https://getreuer.info/posts/keyboards/orbital-mouse). Hold FN,
then hold Left Space: the IJKL keys that are arrows on the FN layer now steer
the pointer. Same on Mac and Windows.

The pointer has a *heading* (the direction it faces). I and K move it forward
and backward along that heading; J and L turn it left and right. Hold I and tap
J/L to curve, or hold J/L to spin in place and then press I to go.

```
 Y=Dbl  U=Wh↑  I=Fwd  O=Wh↓
 H=Slow J=←turn K=Back L=turn→ Ö=Fast
        N=Hold M=Release
```

| Key | Action |
|-----|--------|
| I | Move forward |
| K | Move backward |
| J / L | Steer left / right |
| U / O | Scroll up / down |
| H | Slow mode while held (precise aiming) |
| Ö | Fast mode while held |
| Y | Double click |
| N | Hold mouse button down (start a drag) |
| M | Release mouse button (end the drag) |
| SPECIAL key / Right FN | Left click / Right click (from the FN layer) |

Order matters: hold **FN first, then Left Space**. Left Shift on the FN layer
is a plain Shift, so FN + Shift + arrows selects text in either order.

### Thumb modifier layers (hold Left or Right Space)

![Left Space mods (Mac)](docs/keymap/mac_mod_l.svg)

![Right Space mods (Mac)](docs/keymap/mac_mod_r.svg)

Home row modifier layers for one-handed shortcuts. Hold a space key to activate modifiers on that side, then press a key with the other hand.

**Cmd (Mac) and Ctrl (Win) are on the same physical finger (index)**, and **Opt (Mac) and Alt (Win) are on the same finger (ring)** — matching standard keyboard conventions and preserving muscle memory across platforms.

| Physical key | Svorak | Mac | Windows | RGB |
|---|---|---|---|---|
| A / Ö | A / S | Shift | Shift | Blue |
| S / L | O / N | Opt | Alt | Magenta |
| D / K | E / T | Ctrl | Win | Green |
| F / J | U / H | Cmd | Ctrl | Yellow |

- **Left Space** activates left side (A S D F) — press the shortcut key with your right hand
- **Right Space** activates right side (J K L Ö) — press the shortcut key with your left hand

Tap either space as normal to type a space character.

### QWERTY layer (toggle MC_1)

![QWERTY layer](docs/keymap/mac_qwerty.svg)

Standard QWERTY overlay for gaming. Toggle again to return to Svorak.

On **both platforms**, the space keys are plain `KC_SPC` in QWERTY — the thumb
modifier layers / home row mods are disabled so a held space never turns into a
modifier layer while gaming.

On **Windows**, the QWERTY layer is further gaming-optimized:
- Shift keys are plain (no tap dance) for instant response
- Physical Caps Lock key works as Caps Lock (lights red when active)

On **Mac**, tap dance shift is preserved.

#### Snap Tap (SOCD filtering)

Both QWERTY layers include Snap Tap (Simultaneous Opposing Cardinal Directions filtering) on the WASD keys. When two opposing directional keys are held at the same time (W+S or A+D), the last pressed key wins — releasing it reactivates the previously held key.

- **Auto-enables** when entering a QWERTY layer; auto-disables when leaving
- **Toggle**: press the left encoder knob while in QWERTY mode
- **Visual indicator**: WASD keys glow red when Snap Tap is active (over the cyan base color)

## Macro keys

| Key | Mac | Windows |
|-----|-----|---------|
| MC_1 | Toggle QWERTY | Toggle QWERTY |
| MC_2 | Screenshot (Cmd+Shift+4) | Print Screen |
| MC_3 × 1 | Lock screen (Ctrl+Cmd+Q) | Lock screen (Win+L) |
| MC_3 × 2 | Sleep (Opt+Cmd+Eject) | Sleep (USB HID System Sleep) |
| MC_3 × 3 | Shut down (Ctrl+Opt+Cmd+Eject) | Shut down (USB HID System Power) |
| MC_4 | Calculator | Calculator |
| NUMPAD key (bottom-left) | Hold = momentary NUMPAD + right knob zooms; double-tap = lock; tap or double-tap = unlock | Same |
| `<>` key (Svorak only) | Hold = momentary NUMPAD + right knob zooms; double-tap = lock; tap or double-tap = unlock | Same |

## Encoders

| Knob | Rotate | Press |
|------|--------|-------|
| Left | Previous / Next track | Play/Pause (Svorak layers) / Toggle Snap Tap (QWERTY layers) |
| Right | Volume down / up | Mute |
| Right, while a NUMPAD key is held | Zoom out / in (Cmd+- / Cmd++ on Mac, Ctrl+- / Ctrl++ on Win) | Mute |

The zoom override is tied to the NUMPAD key being **physically held**, not to the NUMPAD layer being active — so a locked numpad leaves the knob on volume.
