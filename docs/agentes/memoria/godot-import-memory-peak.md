---
name: godot-import-memory-peak
description: "headless `godot --import` of outilandiu peaks ~4.4 GB and gets OOM-killed under the usual 3G cap"
metadata:
  type: project
---

`godot --headless --import` on outilandiu peaked at 4.4 GB RSS on 2026-12-14 while importing ~80 newly generated sprite sheets (tools/sprites/chibi.py). Under the usual `MemoryMax=3G` scope it was OOM-killed partway through every time, leaving some PNGs with no `.import` file. At runtime that shows up as "No loader found for resource".

The sheets themselves are small and use lossless import with no mipmaps. The cost is the importer loading the whole project, including the YATI map. Running tests or `--export-release` afterwards stays around 750 MB.

**Why:** the editor runs with a 4G cap (see [[always-open-godot-editor]]). If it has to import many new textures itself, it can die. Importing headless first, with enough memory, keeps the editor safe.

**How to apply:** after generating sprites, run the import with `MemoryMax=5G` (only when RAM allows) or repeat it until every PNG has a `.import` file. Check with `ls images/sprites/*.png.import | wc -l`. Use `chibi.py --icons` to rebuild only the item icons without rewriting sheets. Related: [[outilandiu-map-memory]].

Isso vale para a máquina do trabalho. Em casa (Windows, 32 GB, [[git-two-machines]]) o import completo rodou sem limite em 1m15s em 2026-12-23.
