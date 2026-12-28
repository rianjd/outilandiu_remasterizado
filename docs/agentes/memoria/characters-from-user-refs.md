---
name: characters-from-user-refs
description: Characters now come literally from user reference images (pixels), not hand-authored letter maps; draco done via draco_ref.py
metadata:
  type: feedback
---
Since 2026-12-16 characters are built from the user's reference images: take the reference pixels literally (downsample to native grid, clean palette, remove weapons), derive other views by editing those pixels. No outline ("SEM CONTORNO" for redrawn work).

**Why:** my hand-drawn letter-map human (ref_human.py) was judged "horrível, tremendamente feio"; side walk must be 3/4 ("meio de frente, igual em qualquer rpg").

**How to apply:** refs in assets_src/{draco,fada,mago,humano}_ref; draco done (tools/sprites/draco_ref.py). Show reference side by side before claiming quality. Related: [[pack-art-direction]], [[outilandiu-character-scale]].
