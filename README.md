⚠️ Note: This patch is 100% vibecoded ⚠️

# Street Fighter III 3rd Strike - QOL improvements patch

A quality-of-life patch for the **Dreamcast prototype of Street Fighter III
3rd Strike** (T1213N, V1.000, 2000-08-15). It makes button mapping fully
flexible and reachable from everywhere, adds USB keyboard support for
hitbox-style play, lowers input lag, starts the game in 240p, fixes VGA
slowdown, turns TRAINING into a full training mode (hitboxes, frame data,
input display, recording per character, frame-by-frame freeze, position
reset), makes the character data consistent with the arcade version, and
removes menu friction for long versus sessions. Tested on a real PAL Dreamcast
(ODE, RGB to a CRT, and VGA) and in the Deecy emulator.

Current version: **v158**

## Changes

### Button config
- BUTTON CONFIG has one row per action: L.PUNCH, M.PUNCH, H.PUNCH, L.KICK,
  M.KICK, H.KICK, L.P+L.K, M.P+M.K, H.P+H.K, PUNCH×3 and KICK×3. Each row
  shows the buttons assigned to it.
- To assign a button, put the cursor on a row and press the button (X, Y, L,
  A, B, R on a pad; X, Y, Z, A, B, C on an arcade stick). The action that
  button had before goes to the buttons of this row, so the two swap.
- **Extra buttons**: a controller that has them can also use **Z, C and D**
  (pad) or **L, R and D** (arcade stick). They start unassigned and are
  assigned like the others. This is meant for USB adapters that send these
  buttons (for example L1 / R1 / Select of a modern pad).
- To clear a row, hold **RIGHT** for about 1 second.
- **START** leaves the screen and keeps the settings. The VIBRATE, DEFAULT
  SETTING and EXIT rows are removed.
- The same screen is used everywhere:
  - OPTION → BUTTON CONFIG,
  - the ARCADE and **VERSUS** pause menus (CONTINUE / BUTTON CONFIG. /
    CHARACTER CHANGE / EXIT in VERSUS),
  - the TRAINING menu,
  - the **character select** screen in ARCADE, VERSUS and TRAINING: hold
    **START** for 1 second (a line at the top of the screen says so). Press
    START again to return to character select.
- On the character select screen the colour follows the **action** assigned to
  the button you press, not the physical button. For example, the button set
  to L.PUNCH always picks the L.PUNCH colour.
- The settings (extra buttons included) are saved on the VMU, and they are
  used in TRAINING right after loading too.

### USB keyboard (hitbox style)
A keyboard can be used as a full controller, like a hitbox. It needs a
Dreamcast keyboard, or a USB keyboard on an adapter that presents itself to
the console as a Dreamcast keyboard (tested with a Brook Wingman SD2). It works
on either port, for one or both players, and you can swap between a pad and a
keyboard at any time.
- Default layout:

  | Action | Key | Action | Key |
  |---|---|---|---|
  | L.PUNCH | U | L.KICK | J |
  | M.PUNCH | I | M.KICK | K |
  | H.PUNCH | O | H.KICK | L |
  | UP | Space | DOWN | S |
  | LEFT | A | RIGHT | D |

  The arrow keys also work as directions as long as they are not assigned to
  an action.
- **Enter** is START. In menus it confirms. **Esc** goes back. Neither of them
  can be assigned to an action. On the character select screen Enter never
  picks a character or a super art.
- Opposite directions are cleaned up (SOCD): LEFT+RIGHT = neutral, UP+DOWN =
  UP.
- **BUTTON CONFIG** for a keyboard player has 15 rows: the 11 actions and
  UP, DOWN, LEFT, RIGHT. Every row is set to its own key:
  - The arrow keys move the cursor.
  - **Enter**: the row blinks PRESS KEY. Press the key you want. Any key works,
    including the arrows, Shift, Ctrl and Alt. If another row had that key, the
    two rows swap.
  - **Esc** cancels the wait. Pressed again, it leaves the screen.
  - **Backspace** or **Delete** clears the row.
- The in-fight pause message says PRESS LK BUTTON for a keyboard player.
- The key layouts of both keyboards are saved on the VMU in the game's system
  file. The file keeps its size, and older saves still load. Changing keys
  triggers the autosave when you leave OPTION, the same as other changes.

### Pause and menus
- **Hold START** (about 1/3 second) to pause, in every mode. The pause menu
  opens at once, without the PRESS A BUTTON prompt. CONTINUE, B and START close
  it, and the fight resumes only after the attack buttons are released. X hides
  and shows the menu, so you can look at the screen.
- YES / NO dialogs and "press any button" messages also take START / Enter.
- In TRAINING, either player can open and use the menus.
- The CAPCOM logo appears right after the VMU auto-load instead of about 4
  seconds later.

### TRAINING
- TRAINING in the main menu goes straight to character select. The NORMAL /
  PARRYING choice is skipped.
- **Hold START** opens the TRAINING MENU. It can be used while the characters
  are still doing their entrance animations. Leaving it continues the fight
  where it was (positions and life are kept); only RECORDING MODE restarts.
- The TRAINING MENU main page:
  - **FREE PRACTICE**.
  - **RECORDING MODE 1P / 2P**: LEFT / RIGHT chooses the character to record.
    After A you choose the **start position** (centre, either side, you or the
    dummy in a corner). The rest of the menu is greyed out while you choose.
    Each character has its own recording, both characters can be recorded, and
    the recording is cleared every time you enter TRAINING.
  - **REPLAY**: plays the newest recording; you play the character you did not
    record.
  - **FREEZE FRAME 1P / 2P**: see below.
  - DUMMY SETTING, TRAINING OPTION, BUTTON CONFIG. and the rest as before.
- **Short START press**:
  - in FREE PRACTICE: switches the character you control (the bottom line
    says NOW PLAYING AS 1P / 2P). Gauges and dummy settings carry over.
  - in RECORDING: restarts the recording from the chosen start position.
  - in REPLAY: restarts the replay.
  - "RECORDING" / "REPLAY" is shown at the top of the screen while it runs.
- **Position reset** (FREE PRACTICE): START + a direction.
  - DOWN: middle of the stage.
  - LEFT / RIGHT: the dummy in that corner, you next to it.
  - DOWN+LEFT / DOWN+RIGHT: you in that corner.
  - UP: middle, sides swapped.
  - A line on screen says which reset was done. The held direction is ignored
    after the reset until you release it.
- **FREEZE FRAME** stops the fight: START = next frame, hold START = play,
  LK+MP+HK+START together = resume. All other buttons and directions go to the
  game, so you can input moves frame by frame.
- Shown in the fight:
  - **hitboxes** (attack, hurt, throw, throwable, push boxes, projectiles
    included, and the attack box on the frame it hits),
  - a **frame data** line for your attacks: STARTUP / ACTIVE / RECOVERY / ADV
    (on hit or block), LANDING for air attacks,
  - an **input display** for both players (1P on the left, 2P on the right;
    newest input on top, icons for the assigned action),
  - ATTACK DATA (damage, total damage, max combo) in the regular font,
  - **life as numbers** next to the life bars.
- TRAINING OPTION: ATTACK DATA, HITBOX DISPLAY, FRAME DATA, INPUT DISPLAY,
  REPLAY HITSTOP and S.A.GAUGE. The ON / OFF options start ON. DIFFICULTY and
  DAMAGE are removed (game defaults). S.A.GAUGE INFINITY keeps the gauge always full.
- **REPLAY HITSTOP** (ON): the replay follows hitstop and parry freezes, so a
  recorded combo still connects when the timing of the fight shifts.
- The training timer is infinite. Life refills right after a combo ends.
- DUMMY SETTING → ACTION offers only STAND / CROUCH / JUMP. The second pad can
  always control the dummy. Neither character ever runs the CPU AI, also when
  TRAINING was started with one pad.

### Character data (arcade consistency)
- The attack data and hitbox frames of all 19 characters were compared with
  the arcade version (CPS3, run in MAME) and changed where the prototype
  differed: per-move attack data, animation frame timing and box sets, Yang /
  Yun jump normals, Akuma and Ibuki follow-ups, Hugo Neck Hanging Three (first
  damage hit restored), Yang Zenpou Tenshin. Every move that could be
  reproduced was checked against arcade logs in a simulator on whiff, hit and
  block.
- Already identical before, so unchanged: super art gauge gain, corner and
  screen-edge positions, and command inputs. The only known difference left is
  the input window of Hugo's 360 motion.

### Input lag and video
- Up to **2 frames less input lag**:
  - The game reads the controller after the newest poll instead of one frame
    late.
  - Each picture starts rendering as soon as the game has finished it,
    instead of waiting for the next vertical blank.
  - Heavy frames, such as super art animations, fall back to the original
    timing. This prevents slowdown.
- The game starts in **240p** from the first frame instead of 480i. The
  original START+X / START+Y boot choices still work.
- **VGA**: the game renders 240 lines and the video hardware doubles them
  (like the 240p mode), instead of rendering 480 lines. This removes the VGA
  slowdown during super arts and big effects.
- The VMU warning screen at boot is skipped.

### VERSUS
- The HANDICAP screen is skipped, and the default handicap is used.
- **Both players** can move the stage cursor. The first player to confirm
  picks the stage.
- A side set to CPU in GAME OPTION (PLAYER1 / PLAYER2 (VS)) is picked by the
  other player's pad, so VERSUS against the CPU works with **one pad**.
- In the round that decides the match, holding or pressing an attack button
  ends the win pose and the PERFECT banner early.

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
2. Apply `patch/Street Fighter III 3rd Strike (track03) - QOL v158.bps` to
   `track03.bin` in the copy, using one of:
   - [Rom Patcher JS](https://www.marcrobledo.com/RomPatcher.js/) (in a browser),
   - [Floating IPS (Flips)](https://github.com/Alcaro/Flips),
   - the script in this repository (Python 3, no extra packages):
     `python tools/bps.py apply "<original track03.bin>" "<patch.bps>" "<output track03.bin>"`
3. Save the result as `track03.bin` so `disc.gdi` still finds it. Load the
   .gdi in an emulator or put the folder on an ODE.

The patched track03 should be: CRC32 `A5070463`, MD5
`039a9073fe5e5742b42e794dfa526d00`, SHA-1
`aeb893f346771dbb6f5daea6338955a81686bd79`.

BPS checks the CRC32 of the input, so a wrong or modified track is refused
instead of being patched incorrectly.

Older versions (v37, v47) are still available on the
[releases](../../releases) page.

## Bugs and feedback

Please open an [issue](../../issues) if something does not work as described.
Say whether you played on real hardware (which ODE, video cable, PAL or NTSC
console) or in an emulator (which one and which version), and what you did
right before the problem.

## Source

- `src/make_patch_vN.py`: the patch builder for each version, with the
  changed addresses in the docstrings. Later versions import earlier ones;
  `src/v*_src.py` and the `SRC` strings in the builders hold the SH-4 assembly
  of the new code. From v63 on, new code goes into a payload that is copied to
  free RAM at boot (`src/pay.py`). Rebuild the release with
  `python src/make_patch_v158.py "<original track03.bin>" "<output track03.bin>"`
  (needs `pip install numpy`). The output is byte-identical to the released
  patch. The builder also writes the original and patched `1ST_READ.BIN` into
  `src/files/`.
- `src/pl_fix3/PLxx.bps`: the character data changes, as BPS patches of the
  original `/PLAYER/PLxx.BIN` files; the builder applies them.
- Diagnostic builds used during development are kept for reference: v5, v7–v11
  and v18–v23 (input lag and render timing logs, on-screen statistics), v38
  diag (raw controller readout) and v41 diag (raw keyboard readout). v42, the
  first keyboard build with a fixed layout, was replaced by v43. None of these
  are part of the release.
- `src/sim_v*.py`: SH-4 simulation tests of the earlier versions. They need
  RAM dumps from emulator save states, which are not included.
- `tools/`: helpers used during development: an SH-4 assembler and simulator,
  an SH-4 disassembler (`sh4dis.py`, needs `pip install capstone`),
  cross-reference and dead-code search, a Deecy save state reader and the BPS
  tool.

No game data is included in this repository.

## Disclaimer

This is an unofficial fan patch. It is not affiliated with or endorsed by
Capcom or Sega. Street Fighter is a trademark of Capcom.
