# Cruis'n USA (N64) arcade restoration

Tools that build a patch for the Nintendo 64 version of *Cruis'n USA* which puts back content the home
version removed or toned down from the 1994 arcade game.

![The Cruise the USA ending: arcade on the left, Nintendo 64 with this patch on the right](docs/ending-comparison.png)

*The Cruise the USA ending. Left: the arcade game. Right: the Nintendo 64 version with this patch.*

**This repository contains no game data.** It has no ROMs, no patch files and no extracted artwork; the
only image is the comparison screenshot above. The patch is
built on your own machine from two things you must supply yourself: your own dump of the N64 cartridge
and your own dump of the arcade board. The reason is simple: the restored graphics are the arcade
game's artwork, so a ready-made patch would be redistributing it.

Not affiliated with or endorsed by Midway, Nintendo or any rights holder.

## What it restores

| Part | What changes |
|---|---|
| 01 trophy girl | The bikini trophy girl after a race win (the N64 version dressed her in a shirt and shorts). |
| 02 roadkill | Cows wander onto the road on Iowa and Indiana and can be hit, with the moo. The N64 code for this is still in the game but switched off and broken. |
| 03 gore debris | A hit animal breaks into the arcade's meat chunks instead of straw. |
| 04 deer | Deer, with their four-frame walk and their own break-apart pieces, alternate with the cows. |
| 05 hot-tub ending | The Cruise the USA ending: the player's car is replaced by the orange pickup with the presidential seal, the hot tub in its bed, the president and the bikini women, animated, with dancers in the background. |

Cows and deer only appear on Iowa and Indiana, which are the only two tracks where the arcade game
loads them. Every other race plays as it shipped.

## What you need

- **N64 ROM:** *Cruis'n USA* (USA) v1.0, big-endian `.z64`, 8 MB,
  SHA-1 `aefe77a5518fe74519908b6cbc97cb81b8570897`. Other revisions and regions will not work: the
  patch edits code at fixed addresses and the build checks the hash.
- **Arcade set:** the MAME set `crusnusa41` (v4.1), from your own board.
- **MAME** (0.289 was used) to run the arcade game and dump its texture and palette memory.
- **Python 3** with `pip install -r requirements.txt` (Pillow, NumPy, Capstone).
- Optional, for testing: **mupen64plus** 2.6.

## Building

1. Put the N64 ROM at `roms/n64/Cruis'n USA (USA).z64` and the arcade set where MAME can find it
   under `mame/roms/`.
2. Calibrate the arcade game's steering and pedals once in its service menu and keep the resulting
   NVRAM in `mame/nvram/` (the scripts copy it for each run).
3. Produce the three memory dumps the build reads. Each is a pair of files,
   `<name>_textureram.bin` and `<name>_paletteram.bin`, written to `mame/dump/` by `mame/play.lua`:
   - `0110`: the attract mode, 110 seconds after power-on (trophy girl art).
   - `w80_0078`: a race on Iowa (cows, deer, gore). `mame/scan.sh` produces this along with every
     other track.
   - `dcc_0240`: the Cruise the USA ending (hot tub, truck, figures, dancers):
     ```bash
     cd mame && TAG=dcc WHEEL=128 POKES="62:216:e604:60;62:300:e607:1;62:300:db6c:0" DUMP_AT=240 STOP_AT=256 ./dc.sh
     ```
     That run freezes the race timer and forces first place so the unattended car reaches the ending.
4. Build:
   ```bash
   python -I tools/build_all.py
   ```
   This writes, into `patch/`, one IPS file per part, a combined
   `cruisn-usa-arcade-restoration.ips`, and the fully patched ROM.

The per-part IPS files are a chain: each applies on top of the ones before it, in order. The combined
IPS takes a clean ROM straight to the finished one.

## How it works

The interesting finding is how much of the arcade content is still inside the N64 ROM.

- **Assets.** The ROM holds one asset file at `0x80590`: a table of about 12,500 entries (palettes,
  textures, models, scene lists), each addressed by id. Textures are 8-bit indexed with a 16-bit
  palette. `tools/assets.py` and `tools/models.py` decode them.
- **Trophy girl.** Her frames are stored as 64-pixel-wide strips. The arcade art is scaled and
  registered onto each N64 frame, a new shared palette is built, and the strips are rewritten in place.
- **Roadkill.** The race code contains a complete system for animals that spawn on the road, animate,
  get hit, and break apart, with its master switch hard-wired to off. Switching it on crashed, because
  its model loader passed an asset *id* where the model builder wants a *pointer*. The loader is
  rewritten to fetch each asset through the game's own loader first, and to turn the system on only
  for Iowa and Indiana.
- **Deer.** The system has a second, animated object type whose data had been replaced with hay bales.
  It is pointed at new deer models using the arcade walk frames.
- **New art needs asset ids, and there are none spare.** Asset table entries can be retargeted to new
  data placed in unused ROM space, so the new art takes over ids that nothing in the game references.
  `tools/orphans.py` is the audit that finds them (not in any scene list, not referenced from code).
- **Ending.** The N64 ending still loads the arcade's roof-top scene, including the tub; only the
  figures were removed and the car parked on top. The scene has a small animated-object system (it
  turns the agents' heads). The patch adds the truck, figures and dancers as new models in that
  system. Its object table and handle array were too small, so both are moved into memory that is
  otherwise used only by the crash-report screen.
- **Checksum.** Edits in the first megabyte change the boot checksum; `tools/n64crc.py` recomputes it.

### Known compromises

- The ending is painted back to front with no depth sorting, so everything is ordered by hand.
- The N64 camera looks level where the arcade's looks down into the truck bed. The bed floor and water
  are tilted towards the viewer to show their tops the same way.
- The game's crash-report screen no longer prints its register dump, because that memory is reused.
- The second thumbs-up woman, the truck's exact shape and some head frames differ from the arcade.

## Testing status

Tested in mupen64plus 2.6 only. Nothing here has been run on real hardware or a flash cart.

- Trophy girl, cows, gore, deer and the ending were each checked by eye in the emulator.
- The Iowa/Indiana restriction was checked by forcing the game's track number in memory, not by racing
  those two tracks.
- The ending was reached with a test build that jumps to it after any Cruise the USA race, not by
  winning the whole tour.

`tools/m64.py` is the scripted test harness (it drives mupen64plus with timed button presses, reads
and writes game memory, and takes screenshots); `emu/race.sh` and `emu/ending.sh` are the two test
scripts used.

## Layout

```
tools/part_*.py     one module per part; apply(rom, clean) edits the ROM in place
tools/build_all.py  applies the parts in order, writes the IPS files and the patched ROM
tools/assets.py     N64 asset table, texture and palette decoding
tools/models.py     N64 model format
tools/arcpal.py     arcade texture/palette dump helpers
tools/orphans.py    audit for asset ids nothing references
tools/disasm.py     MIPS disassembly of the boot segment and overlays
tools/m64.py        scripted mupen64plus harness
mame/               MAME Lua and shell scripts that play the arcade game and dump its memory
emu/                N64 test scripts
```
