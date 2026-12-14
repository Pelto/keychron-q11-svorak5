"""Render docs/keymap/*.svg from keymap.c with keymap-drawer.

Run through `make draw`, which supplies the inputs:
  argv[1]  keymap JSON from `qmk c2json --no-cpp` (macro names kept, e.g. U_LCBR)
  argv[2]  `qmk info -f json` for the keyboard (physical key positions)
  argv[3]  output directory

Labels show what the key *types* with a Swedish input source on the host
(e.g. KC_LBRC = Å), not the US keycode name. Symbol macros (U_* / UW_*) are
labelled from their trailing `// x` comment in keymap.c, so adding a symbol
there needs no change here.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
KEYMAP_C = ROOT / "keymap.c"
DRAWER = Path(sys.executable).parent / "keymap"

LAYER_NAMES = [
    "MAC_SVORAK", "MAC_QWERTY", "MAC_SPECIAL", "WIN_SVORAK", "WIN_QWERTY",
    "WIN_SPECIAL", "NUMPAD", "MAC_FN", "WIN_FN", "MAC_MOD_L", "MAC_MOD_R",
    "WIN_MOD_L", "WIN_MOD_R", "MOUSE",
]

# What each keycode types on a Swedish (ISO) host layout.
LABELS = {
    # Swedish letters and punctuation
    "KC_LBRC": "Å", "KC_QUOT": "Ä", "KC_SCLN": "Ö", "KC_RBRC": "¨",
    "KC_COMM": ",", "KC_DOT": ".", "KC_SLSH": "-", "KC_MINS": "+",
    "KC_EQL": "´", "SE_ACUT": "`", "KC_GRV": "§", "KC_NUHS": "'",
    "KC_NUBS": "<",
    # Editing and navigation
    "KC_ESC": "Esc", "KC_TAB": "⇥", "KC_ENT": "↵", "KC_BSPC": "⌫",
    "KC_DEL": "Del", "KC_INS": "Ins", "KC_HOME": "Home", "KC_END": "End",
    "KC_PGUP": "PgUp", "KC_PGDN": "PgDn", "KC_CAPS": "Caps", "KC_SPC": "␣",
    "KC_UP": "↑", "KC_DOWN": "↓", "KC_LEFT": "←", "KC_RGHT": "→",
    "KC_PSCR": "PrtSc", "KC_CALC": "Calc",
    # Modifiers
    "KC_LSFT": "⇧", "KC_RSFT": "⇧", "KC_LCTL": "Ctrl", "KC_RCTL": "Ctrl",
    "KC_LOPT": "⌥", "KC_LALT": "Alt", "KC_RALT": "Alt", "KC_LCMD": "⌘",
    "KC_LGUI": "⌘ / Win", "KC_RGUI": "⌘ / Win", "KC_LWIN": "Win",
    # Media and system
    "KC_BRID": "Bri-", "KC_BRIU": "Bri+", "KC_MCTL": "MCtl", "KC_LPAD": "LPad",
    "RM_VALD": "RGB-", "RM_VALU": "RGB+", "KC_MPRV": "⏮", "KC_MPLY": "⏯",
    "KC_MNXT": "⏭", "KC_MUTE": "Mute", "KC_VOLD": "Vol-", "KC_VOLU": "Vol+",
    # Numpad
    "KC_PSLS": "/", "KC_PAST": "*", "KC_PMNS": "-", "KC_PPLS": "+",
    "KC_PDOT": ".", "KC_PENT": "Enter",
    # Shortcuts (Mac / Win)
    "LGUI(KC_Z)": "Undo", "LCTL(KC_Z)": "Undo",
    "SGUI(KC_Z)": "Redo", "LCTL(KC_Y)": "Redo",
    "LGUI(KC_C)": "Copy", "LCTL(KC_C)": "Copy",
    "LGUI(KC_V)": "Paste", "LCTL(KC_V)": "Paste",
    "LGUI(KC_X)": "Cut", "LCTL(KC_X)": "Cut",
    "LGUI(KC_A)": "Sel All", "LCTL(KC_A)": "Sel All",
    "LGUI(KC_R)": "Reload", "LCTL(KC_R)": "Reload",
    "LALT(KC_LEFT)": "Word ←", "LCTL(KC_LEFT)": "Word ←",
    "LALT(KC_RGHT)": "Word →", "LCTL(KC_RGHT)": "Word →",
    "LSG(KC_4)": "Shot",
    # Layers, tap dances and custom keys
    "TG(MAC_QWERTY)": "QWERTY", "TG(WIN_QWERTY)": "QWERTY",
    "MO(MAC_SPECIAL)": "Sym", "MO(WIN_SPECIAL)": "Sym",
    "MO(MAC_FN)": "Fn", "MO(WIN_FN)": "Fn",
    "MO(MOUSE)": "Mouse",
    "LT(MAC_MOD_L, KC_SPC)": {"t": "␣", "h": "Mods"},
    "LT(MAC_MOD_R, KC_SPC)": {"t": "␣", "h": "Mods"},
    "LT(WIN_MOD_L, KC_SPC)": {"t": "␣", "h": "Mods"},
    "LT(WIN_MOD_R, KC_SPC)": {"t": "␣", "h": "Mods"},
    "TD(TD_LSFT)": {"t": "⇧", "s": "Caps ×2/×3"},
    "TD(TD_RSFT)": {"t": "⇧", "s": "Caps ×2/×3"},
    "TD(TD_NUMPAD)": {"t": "Num", "s": "×2 lock"},
    "TD(TD_LOCK)": {"t": "Lock", "s": "Zz ×2/×3"},
    "SOCDTOG": "Snap Tap",
    # Mouse (Orbital Mouse)
    "MS_BTN1": "L Click", "MS_BTN2": "R Click",
    "OM_U": "Fwd", "OM_D": "Back", "OM_L": "↺ Turn", "OM_R": "Turn ↻",
    "OM_W_U": "Wheel ↑", "OM_W_D": "Wheel ↓", "OM_SLOW": "Slow",
    "OM_FAST": "Fast", "OM_DBLS": "Dbl Click", "OM_HLDS": "Drag",
    "OM_RELS": "Drop",
}

# Layers that sit on top of others, in activation order (base first). Used to
# mark the held activator keys and to resolve keys that fall through.
PARENTS = {
    "MAC_QWERTY": ["MAC_SVORAK"], "MAC_SPECIAL": ["MAC_SVORAK"],
    "MAC_FN": ["MAC_SVORAK"], "MAC_MOD_L": ["MAC_SVORAK"], "MAC_MOD_R": ["MAC_SVORAK"],
    "WIN_QWERTY": ["WIN_SVORAK"], "WIN_SPECIAL": ["WIN_SVORAK"],
    "WIN_FN": ["WIN_SVORAK"], "WIN_MOD_L": ["WIN_SVORAK"], "WIN_MOD_R": ["WIN_SVORAK"],
    "NUMPAD": ["MAC_SVORAK"], "MOUSE": ["MAC_SVORAK", "MAC_FN"],
}

# Transparent keys that still do something worth drawing on an upper layer.
FALL_THROUGH = {"MS_BTN1", "MS_BTN2"}


def activates(keycode, layer):
    """True if pressing keycode turns on layer (MO/LT/TD)."""
    if keycode == "TD(TD_NUMPAD)":
        return layer == "NUMPAD"
    return re.fullmatch(rf"(MO|LT)\({layer}(,.*)?\)", keycode) is not None


# Mod layers: Mac sends Cmd/Opt on keys that Win uses for Ctrl/Win/Alt.
MAC_MODS = {"KC_LGUI": "⌘", "KC_RGUI": "⌘", "KC_LALT": "⌥", "KC_RALT": "⌥"}
WIN_MODS = {"KC_LGUI": "Win", "KC_RGUI": "Win"}


def symbol_labels():
    """U_LCBR -> '{' etc., from `#define U_LCBR ...  // {` in keymap.c."""
    labels = {}
    for m in re.finditer(r"^#define\s+(UW?_\w+)\s+.*?//\s*(\S+)", KEYMAP_C.read_text(), re.M):
        name, sym = m.groups()
        labels[name] = "\\" if sym == "backslash" else sym
    return labels


def render(keymap_json, info_json, out_dir):
    out_dir.mkdir(parents=True, exist_ok=True)
    layers = json.loads(keymap_json.read_text())["layers"]
    if len(layers) != len(LAYER_NAMES):
        sys.exit(f"keymap.c has {len(layers)} layers, LAYER_NAMES lists {len(LAYER_NAMES)}: update scripts/draw_keymap.py")

    labels = {**LABELS, **symbol_labels()}
    unknown = sorted({k for l in layers for k in l if k != "KC_TRNS" and k not in labels
                      and not re.fullmatch(r"KC_([A-Z0-9]|F\d+|P\d)", k)})
    if unknown:
        sys.exit("No label for: " + " ".join(unknown) + " (add to LABELS in scripts/draw_keymap.py)")

    by_name = dict(zip(LAYER_NAMES, layers))

    def label(k):
        if k in labels:
            return labels[k]
        if re.fullmatch(r"KC_P\d", k):
            return k[4:]
        return k.removeprefix("KC_")

    # Turn each key into the label keymap-drawer draws, per layer.
    drawn = {}
    for name, keys in zip(LAYER_NAMES, layers):
        chain = PARENTS.get(name, [])
        targets = chain[1:] + [name]  # layers whose activators are held here
        held, through = {}, {}
        for pos, k in enumerate(keys):
            if k != "KC_TRNS":
                continue
            # What the key resolves to: the nearest layer below that isn't transparent.
            parent, pk = next(((p, by_name[p][pos]) for p in reversed(chain)
                               if by_name[p][pos] != "KC_TRNS"), (None, None))
            if pk and any(activates(pk, t) for t in targets):
                held[pos] = pk
            elif pk in FALL_THROUGH and parent != chain[0]:
                through[pos] = pk
        mods = MAC_MODS if name.startswith("MAC_MOD") else WIN_MODS if name.startswith("WIN_MOD") else {}
        row = []
        for pos, k in enumerate(keys):
            if pos in held:
                lab = label(held[pos])
                row.append({**(lab if isinstance(lab, dict) else {"t": lab}), "type": "held"})
            elif pos in through:
                row.append(label(through[pos]))
            elif k == "KC_TRNS":
                row.append({"t": "", "type": "trans"})
            elif k in mods:
                row.append(mods[k])
            else:
                row.append(label(k))
        drawn[name] = row

    keymap = {"layout": {"qmk_info_json": str(info_json), "layout_name": "LAYOUT_92_iso"},
              "layers": drawn}
    config = {"draw_config": {"dark_mode": "auto", "key_h": 52, "key_w": 56,
                              "append_colon_to_layer_header": False}}
    # Intermediate files sit next to the c2json input (in .build/), overwritten each run.
    keymap_yaml = keymap_json.with_name("keymap-drawer.yaml")
    config_yaml = keymap_json.with_name("keymap-drawer-config.yaml")
    keymap_yaml.write_text(yaml.safe_dump(keymap, allow_unicode=True, sort_keys=False))
    config_yaml.write_text(yaml.safe_dump(config))
    for name in LAYER_NAMES:
        svg = subprocess.run([str(DRAWER), "-c", str(config_yaml), "draw", str(keymap_yaml),
                              "-s", name], check=True, capture_output=True, text=True).stdout
        (out_dir / f"{name.lower()}.svg").write_text(svg)
    stale = [p.name for p in out_dir.glob("*.svg") if p.stem.upper() not in LAYER_NAMES]
    if stale:
        print("Not a layer any more, delete by hand:", " ".join(stale), file=sys.stderr)


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
