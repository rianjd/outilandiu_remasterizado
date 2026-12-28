---
name: outilandiu-character-scale
description: "2026-12-16 evening: all character sprites reverted to the 2026-12-16 11:07 backup (yesterday's look), except draco; user will adjust pixel art himself"
metadata:
  type: project
---

On 2026-12-16 (evening) the user said "vamos esquecer de tudo, reverter pras animações de ontem mesmo, ai vou ajustando as pixel art" — "menos o draco".

Done: chibi.py, images/sprites/** (except dragon_*) and images/items/equip restored from the 11:07 backup (the 2026-12-15 state, RES=1.5, ~28 px humans, with outline). ogre/wolf "flat"/deline removed from build_sprites.py. Draco keeps its drawn walk (draco_ref.py).

All of today's experiments were dropped: flat/RES 2.1/KZ/HEAD_SQ, the 4-view human mold animation, the codixel bone/skin tries, the medieval human. Their previews remain in assets_src/humano_ref/preview/.

**Why:** many automated animation attempts (bone rotation, skinning, procedural poses) looked stiff or broken; the user prefers to hand-adjust pixel art.

**How to apply:** don't regenerate the chibi species unless asked (it would overwrite the user's hand edits). [[characters-from-user-refs]]

Later on 2026-12-16 the user approved a human (dude) restyle, done in chibi.py human(): pack palette (pack_farm.py tones), no outline (rig.o flat), fringe+topete (rig.o fringe), and side rows = the down_left diagonal with both eyes on one row 1 px inward, right = mirror of left (rig.o side_diag). User rejected shorter legs / narrower shoulders / square head ("o antigo ta melhor") and a turned 3/4 front idle.
