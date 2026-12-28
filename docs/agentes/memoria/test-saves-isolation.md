---
name: test-saves-isolation
description: Automated Godot test runs must use an isolated saves dir — a test once overwrote the user's real save
metadata:
  type: feedback
---

Always run outilandiu automated/screenshot tests with `-- --saves-dir=/tmp/.../test_saves` (SaveManager reads it from OS.get_cmdline_user_args()). Never let a test touch user://saves.

**Why:** on 2026-12-14 a screenshot tour started a new game in slot 0 while the user was playing in the editor, overwriting their character. The loss was unrecoverable.

**How to apply:** pass the flag on every godot run of tests/; the user may be playing at the same time (editor stays open, see [[always-open-godot-editor]]).
