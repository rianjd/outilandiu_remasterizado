---
name: outilandiu-species-design
description: "outilandiu species rules (evolution, weapons, magic, elements, reincarnation lore) and the lego sprite-layer system decisions"
metadata:
  type: project
---

Species design the user decided (2026-12-14), implemented the same day.

- **Lore:** you can't choose where you reincarnate. You're born a baby (cutscene planned) of a random species, with the element of your village. Character creation = name + random roll (VillageConfig).
- **Humano:** no evolution; uses weapons; learns magic.
- **Anão:** uses weapons; no magic; no evolution.
- **Mago:** equips, evolves, learns magic. Stage count (3) and cosmetic-only stages were MY assumption.
- **Dragão:** evolves linearly through 3 stages; only its element's magic; equips nothing.
- **Fada:** base + 2 evolutions; only its element's magic; equips nothing.
- Mystic beings (dragão, fada) equip nothing: "normalmente só magia e evolução".
- **Elements:** "os padrão por enquanto". I used fogo, água, terra, ar.
- **Weapon types**, each with its own body attack animation: arco, espada, adaga, bastão (+ unarmed punch). Equipment is decoupled but drawn per species.

Assumptions of mine the user hasn't confirmed:
- Evolution happens at levels 5 and 10 (an XP system I added).
- Bow blocks the shield.
- Machado is a sword-type item.
- Mage starts with a wizard hat.

**Why:** the user rejected pre-baked per-combo sheets. Items have many variants, each with its own color, style and trail, and each species needs its own sequence per item, "like lego pieces".

**How to apply:**
- tools/sprites/chibi.py renders the body, then each piece as a diff layer over it.
- Cells are shared per species.
- Hair is a separate layer, hidden by helmets.
- Godot stacks the layers via SpriteLibrary.set_layers.
- New items go in chibi.py ITEMS and in configs/ItemConfig.gd.

Related: [[godot-import-memory-peak]].
