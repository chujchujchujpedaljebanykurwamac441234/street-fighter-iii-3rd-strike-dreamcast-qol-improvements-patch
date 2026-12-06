⚠️ Note: This patch is 100% vibecoded ⚠️

# Street Fighter III 3rd Strike - QOL improvements patch

A quality-of-life patch for the **Dreamcast prototype of Street Fighter III
3rd Strike** (T1213N, V1.000, 2000-08-15). It makes button mapping fully
flexible and reachable from everywhere, lowers input lag, starts the game in
240p, and removes menu friction for long versus sessions. Tested on a real PAL
Dreamcast (ODE, RGB to a CRT) and in the Deecy emulator.

Current version: **v37**

## Changes

### Button config
- BUTTON CONFIG has one row per action: L.PUNCH, M.PUNCH, H.PUNCH, L.KICK,
  M.KICK, H.KICK, L.P+L.K, M.P+M.K, H.P+H.K, PUNCH×3 and KICK×3. Each row
  shows the buttons assigned to it.
- To assign a button, put the cursor on a row and press the button (X, Y, L,
  A, B, R on a pad; X, Y, Z, A, B, C on an arcade stick). The action that
  button had before goes to the buttons of this row, so the two swap.
- To clear a row, hold **RIGHT** for about 1 second.
- **START** leaves the screen and keeps the settings. The VIBRATE, DEFAULT
  SETTING and EXIT rows are removed.
- The same screen is used everywhere:
  - OPTION → BUTTON CONFIG,
  - the ARCADE pause menu,
  - the **VERSUS** pause menu (new item: CONTINUE / BUTTON CONFIG. /
    CHARACTER CHANGE / EXIT),
  - the **TRAINING** pause menu (new item: CONTINUE / BUTTON CONFIG. /
    TRAINING MENU / EXIT) and the TRAINING menu,
  - the **character select** screen in VERSUS and TRAINING: hold **START** for
    1 second. Press START again to return to character select.

### Input lag and video
- Up to **2 frames less input lag**:
  - The game reads the controller after the newest poll instead of one frame
    late.
  - Each picture starts rendering as soon as the game has finished it,
    instead of waiting for the next vertical blank.
  - Heavy frames, such as super art animations, fall back to the original
    timing. This prevents slowdown.
- The game starts in **240p** from the first frame instead of 480i. The
  original START+X / START+Y boot choices still work. VGA is unchanged.
- The VMU warning screen at boot is skipped.

### VERSUS
- The HANDICAP screen is skipped, and the default handicap is used.
- **Both players** can move the stage cursor. The first player to confirm
  picks the stage.

### Character select
- There is no time limit on the character select screen.

### OPTION
- GAME OPTION: the HANDICAP(VS) row is removed.
- SYSTEM DIRECTION: the values NORMAL / ORIGINAL are renamed **DEFAULT** /
  **CUSTOM**.
- Values that differ from the factory default are shown in **red** in GAME
  OPTION, SYSTEM DIRECTION and all 7 pages of DIRECTION.

## How to apply

You need your own dump of the prototype as a GDI (`disc.gdi`, `track01.bin`,
`track02.raw`, `track03.bin`). Only **track03.bin** changes. The other files
stay as they are.

The original track03 must match:

| File | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| `track03.bin` | 1185760800 | `7F81EA88` | `bcb9c0f5ef76f7aa25d30397ee4108a0` | `130f3a0cc9d88112eff5a3f0c81763e9456b22dd` |

1. Make a copy of the whole game folder. Keep the original untouched.
2. Apply `patch/Street Fighter III 3rd Strike (track03) - QOL v37.bps` to
   `track03.bin` in the copy, using one of:
   - [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) (in a browser),
   - [Floating IPS (Flips)](https://github.com/Alcaro/Flips),
   - the script in this repository (Python 3, no extra packages):
     `python tools/bps.py apply "<original track03.bin>" "<patch.bps>" "<output track03.bin>"`
3. Save the result as `track03.bin` so `disc.gdi` still finds it. Load the
   .gdi in an emulator or put the folder on an ODE.

The patched track03 should be: CRC32 `8DC4A181`, MD5
`d7f45cf4afd94352bcb18e441832210a`, SHA-1
`086caf1a4b47f1cfc3e72f200461dd7f689acad0`.

BPS checks the CRC32 of the input, so a wrong or modified track is refused
instead of being patched incorrectly.

## Bugs and feedback

Please open an [issue](../../issues) if something does not work as described.
Say whether you played on real hardware (which ODE, video cable, PAL or NTSC
console) or in an emulator (which one and which version), and what you did
right before the problem.

## Source

- `src/make_patch_vN.py`: the patch builder for each version, with the
  changed addresses in the docstrings. Later versions import earlier ones;
  `src/v*_src.py` hold the SH-4 assembly of the larger additions. Rebuild the
  release with
  `python src/make_patch_v37.py "<original track03.bin>" "<output track03.bin>"`.
  The output is byte-identical to the released patch. The builder also writes
  the original and patched `1ST_READ.BIN` into `src/files/`.
- Diagnostic builds used during development are kept for reference: v5, v7–v11
  and v18–v23 (input lag and render timing logs, on-screen statistics) and v38
  diag (raw controller readout). They are not part of the release.
- `src/sim_v*.py`: SH-4 simulation tests run on the new code during
  development. Most of them need RAM dumps from emulator save states, which are
  not included.
- `tools/`: helpers used during development: an SH-4 assembler and simulator,
  an SH-4 disassembler (`sh4dis.py`, needs `pip install capstone`),
  cross-reference and dead-code search, a Deecy save state reader and the BPS
  tool.

No game data is included in this repository.

## Disclaimer

This is an unofficial fan patch. It is not affiliated with or endorsed by
Capcom or Sega. Street Fighter is a trademark of Capcom.
