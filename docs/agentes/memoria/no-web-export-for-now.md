---
name: no-web-export-for-now
description: Stop re-exporting the Web build after each change in outilandiu; user will ask when they want it again
metadata:
  type: feedback
---

Don't run the Godot Web export (`--export-release "Web" build/web/index.html`) as a routine verification step anymore.

**Why:** user said on 2026-12-15 "nao precisa mais versao web, depois fazemos isso" — they'll return to the web build later.

**How to apply:** after changes, still run import + smoke + screenshots + `graphify update .`, but skip the web export until the user asks for it again.
