---
name: outilandiu-map-memory
description: The 500x500 Tiled map blows up Godot editor memory; keep it out of World.tscn
metadata:
  type: project
---

The outilandiu map (images/TilesetGrass/map1.tmj, 500x500, 7 layers, imported by YATI) made the Godot editor exceed 4 GB and crashed a session on 2026-12-14. The game at runtime only uses ~290 MB.

**Why:** the editor loads/draws the whole map when a scene containing it is open.

**How to apply:** never instance the map directly in World.tscn — World.gd loads it at runtime. Avoid reimporting the .tmj unless necessary (heavy). YATI stores Tiled properties without the `data_` prefix as tile metadata (`get_meta("collides")`, `get_meta("type")`), not custom data. Related: [[always-open-godot-editor]].
