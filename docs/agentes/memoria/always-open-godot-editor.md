---
name: always-open-godot-editor
description: User wants the Godot editor opened on their screen whenever I work on the outilandiu game
metadata:
  type: feedback
---

Always open the Godot editor (GUI) for the user to watch when working on the outilandiu Godot project, not just headless runs.

**Why:** the user said "nao esquece de sempre abrir o godot para eu ver" (2026-12-14); they want to follow changes visually.

**How to apply:** check first whether it is already open (never close theirs).
- Casa (Windows, 32 GB): `Start-Process C:\Users\rianj\Godot\Godot_v4.6.3-stable_win64.exe -ArgumentList '--editor','--path','C:\Users\rianj\projects\outilandiu_remasterizado'`. No memory cap needed.
- Trabalho (Linux, 14 GB): godot in ~/.local/bin, launched through `systemd-run --user --unit=godot-editor-outilandiu` with MemoryMax=4G; headless tests with MemoryMax=3G.

See [[outilandiu-map-memory]] and [[git-two-machines]].
