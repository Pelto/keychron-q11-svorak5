# Keychron Q11 ISO Dvorak — Build System
#
# Usage:
#   make              build firmware
#   make flash        build and flash to keyboard
#   make compiledb    generate compile_commands.json for editor LSP
#   make draw         redraw the layer diagrams in docs/keymap/ (keymap-drawer)
#   make clean        remove build artifacts
#
# First run will clone qmk_firmware and set up the qmk CLI venv (~2 min).
# Subsequent builds are fast.
# Override KEYBOARD if your Q11 variant differs.
#
# CI (.github/workflows/build.yml) builds by running `make compile`, so the
# pins below are the single source of truth for local *and* CI firmware.

KEYBOARD ?= keychron/q11/iso_encoder
KEYMAP   ?= custom
QMK_HOME ?= $(CURDIR)/.build/qmk_firmware

# Pinned sources. Bump these to upgrade — `make` re-syncs an existing checkout
# on the next build, no `make clean` required.
QMK_VERSION ?= 0.34.8
# getreuer/qmk-modules publishes no tags, so pin the commit.
MODULES_VERSION ?= 8c55ac1c5d547d1ff324ae2834b26f2075222c97
# The `qmk` CLI (PyPI package "qmk"), pinned into a local venv rather than
# relying on whatever `qmk` is on PATH — a stale Homebrew/pyenv install
# breaks silently (e.g. after a Python upgrade removes its venv's interpreter).
QMK_CLI_VERSION ?= 1.2.0

# The getreuer/qmk-modules repo structure mirrors QMK's expected module path:
#   repo/socd_cleaner/ -> modules/getreuer/socd_cleaner/
MODULES_DIR ?= $(QMK_HOME)/modules/getreuer

QMK_VENV ?= $(CURDIR)/.build/venv
QMK_BIN  ?= $(QMK_VENV)/bin/qmk

# keymap-drawer (PyPI) for `make draw`, in its own venv so its dependencies
# can't clash with the qmk CLI's.
KEYMAP_DRAWER_VERSION ?= 0.23.0
DRAWER_VENV ?= $(CURDIR)/.build/drawer-venv

# Point the qmk CLI (compiledb, lint) at this pinned tree rather than whatever
# checkout `qmk config` names globally.
export QMK_HOME

# Parallel build jobs. getconf works on both macOS and Linux.
JOBS ?= $(shell getconf _NPROCESSORS_ONLN 2>/dev/null || echo 4)

# Homebrew arm-none-eabi-gcc 15.x is missing newlib headers.
# Use gcc@8 and ensure binutils is in PATH.
ARM_GCC8   := $(wildcard /opt/homebrew/Cellar/arm-none-eabi-gcc@8/*/bin)
ARM_BINUTILS := $(wildcard /opt/homebrew/Cellar/arm-none-eabi-binutils/*/bin)
ifneq ($(ARM_GCC8),)
  export PATH := $(ARM_GCC8):$(ARM_BINUTILS):$(PATH)
endif

KEYMAP_DIR := $(QMK_HOME)/keyboards/$(KEYBOARD)/keymaps/$(KEYMAP)
SRC_FILES  := keymap.c keymap.json config.h rules.mk

.PHONY: all compile flash compiledb lint link sync draw clean

all: compile

# Clone QMK firmware pinned to $(QMK_VERSION) (shallow — submodules are fetched
# on demand by QMK's own make).
$(QMK_HOME):
	git clone --depth 1 --branch $(QMK_VERSION) https://github.com/qmk/qmk_firmware.git $@

# Clone community modules (getreuer — includes socd_cleaner and other modules,
# only socd_cleaner is used). Cloned with full history (~1.5 MB) so `sync` can
# check out any pinned commit without a second fetch. Order-only dependency on
# $(QMK_HOME): this lives inside it, and cloning it first would leave the
# directory non-empty and break QMK's clone.
$(MODULES_DIR): | $(QMK_HOME)
	git clone https://github.com/getreuer/qmk-modules.git $@
	git -C $@ checkout --detach --quiet $(MODULES_VERSION)

# Re-sync existing checkouts to the pins above. Without this a version bump is
# silently ignored until `make clean` — which is exactly how a local build
# drifts away from what CI produces.
#
# `sync` also creates and repairs the isolated qmk CLI venv. That isn't a file
# target on $(QMK_BIN): a file target only fires when the venv is missing, not
# when it's still there but its interpreter is gone.
sync: | $(QMK_HOME) $(MODULES_DIR)
	@if [ "$$(git -C $(QMK_HOME) describe --tags --exact-match 2>/dev/null)" != "$(QMK_VERSION)" ]; then \
	  echo "==> qmk_firmware -> $(QMK_VERSION)"; \
	  git -C $(QMK_HOME) fetch --depth 1 origin tag $(QMK_VERSION); \
	  git -C $(QMK_HOME) checkout --detach --quiet $(QMK_VERSION); \
	  rm -rf $(QMK_HOME)/.build; \
	fi
	@if [ "$$(git -C $(MODULES_DIR) rev-parse HEAD)" != "$(MODULES_VERSION)" ]; then \
	  echo "==> qmk-modules -> $(MODULES_VERSION)"; \
	  git -C $(MODULES_DIR) fetch --quiet origin; \
	  git -C $(MODULES_DIR) checkout --detach --quiet $(MODULES_VERSION); \
	  rm -rf $(QMK_HOME)/.build; \
	fi
	@# A venv links to the python3 that created it. When that interpreter goes
	@# away (e.g. Homebrew upgrades python@3.14 -> 3.15), every script in the
	@# venv fails with "bad interpreter", pip included. Rebuild it from the
	@# current python3 instead of reinstalling into it. Also covers first run.
	@if ! $(QMK_VENV)/bin/python -c '' 2>/dev/null; then \
	  echo "==> qmk venv -> $$(python3 --version)"; \
	  rm -rf $(QMK_VENV) && \
	  python3 -m venv $(QMK_VENV) && \
	  $(QMK_VENV)/bin/pip install --quiet --upgrade pip; \
	fi
	@if [ "$$($(QMK_BIN) --version 2>/dev/null)" != "$(QMK_CLI_VERSION)" ]; then \
	  echo "==> qmk cli -> $(QMK_CLI_VERSION)"; \
	  $(QMK_VENV)/bin/pip install --quiet qmk==$(QMK_CLI_VERSION); \
	fi
	@# Pin submodules to the commits recorded by the checked-out QMK_VERSION tag
	@# (not their branch tips — `qmk git-submodule` tracks branches and drifts).
	@# Scoped to what this ChibiOS/STM32 board actually needs.
	git -C $(QMK_HOME) submodule sync --quiet -- lib/chibios lib/chibios-contrib
	git -C $(QMK_HOME) submodule update --init --quiet --depth 1 -- lib/chibios lib/chibios-contrib

# Symlink keymap files into the QMK tree
link: sync
	@mkdir -p $(KEYMAP_DIR)
	@$(foreach f,$(SRC_FILES),ln -snf $(CURDIR)/$(f) $(KEYMAP_DIR)/$(f);)

compile: link
	$(MAKE) -C $(QMK_HOME) QMK_BIN=$(QMK_BIN) $(KEYBOARD):$(KEYMAP) -j $(JOBS)

flash: link
	$(MAKE) -C $(QMK_HOME) QMK_BIN=$(QMK_BIN) $(KEYBOARD):$(KEYMAP):flash

lint: link
	cd $(QMK_HOME) && $(QMK_BIN) lint -kb $(KEYBOARD) -km $(KEYMAP)

# Generate compile_commands.json for clangd / LSP
# QMK's --compiledb omits the user's keymap.c because the build uses a
# generated wrapper; append an entry cloned from default_keyboard.c so
# clangd can resolve community module symbols in keymap.c.
compiledb: link
	$(QMK_BIN) compile -kb $(KEYBOARD) -km $(KEYMAP) --compiledb
	ln -snf $(QMK_HOME)/compile_commands.json compile_commands.json
	@# Clone a neighbouring entry's flags and force-include
	@# community_modules_introspection.h so clangd can resolve symbols
	@# (e.g. socd_cleaner_t) that are only in scope because QMK's build
	@# wraps keymap.c inside keymap_introspection.c.
	@python3 -c "import json, pathlib; \
db_path = pathlib.Path('$(QMK_HOME)/compile_commands.json'); \
user_keymap = str(pathlib.Path.cwd() / 'keymap.c'); \
db = json.loads(db_path.read_text()); \
template = next(e for e in db if e['file'].endswith('src/default_keyboard.c')); \
db = [e for e in db if e['file'] != user_keymap]; \
args = list(template['arguments']) + ['-include', 'community_modules_introspection.h']; \
db.append({'arguments': args, 'directory': template['directory'], 'file': user_keymap}); \
db_path.write_text(json.dumps(db, indent=2))"

# Draw every layer to docs/keymap/<layer>.svg. c2json runs with --no-cpp so
# symbol macros keep their names (U_LCBR), which the script labels from their
# `// {` comments in keymap.c. `qmk info` supplies the physical key positions
# from the pinned QMK tree, so no network lookup is needed.
draw: link
	@if [ "$$($(DRAWER_VENV)/bin/python -m pip show keymap-drawer 2>/dev/null | sed -n 's/^Version: //p')" != "$(KEYMAP_DRAWER_VERSION)" ]; then \
	  echo "==> keymap-drawer -> $(KEYMAP_DRAWER_VERSION)"; \
	  python3 -m venv $(DRAWER_VENV) && \
	  $(DRAWER_VENV)/bin/python -m pip install --quiet keymap-drawer==$(KEYMAP_DRAWER_VERSION); \
	fi
	$(QMK_BIN) c2json --no-cpp -kb $(KEYBOARD) -km $(KEYMAP) $(KEYMAP_DIR)/keymap.c -o $(CURDIR)/.build/keymap-c2json.json
	$(QMK_BIN) info -kb $(KEYBOARD) -f json > $(CURDIR)/.build/keyboard-info.json
	@mkdir -p docs/keymap
	$(DRAWER_VENV)/bin/python scripts/draw_keymap.py .build/keymap-c2json.json .build/keyboard-info.json docs/keymap

clean:
	rm -rf .build compile_commands.json
