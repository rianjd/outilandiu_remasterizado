---
name: pack-art-direction
description: World art is being remade in the "Resurrected RPG" 32x32 pack style (no outlines); characters keep their original art
metadata:
  type: project
---

On 2026-12-15 the user supplied ~/Downloads/Resurrected RPG 1.1.zip (32x32 pastel, outline-free pixel art: trees, stone ruins, props, grass). They want the WHOLE world remade to look like the pack, including things the pack lacks (houses, etc.), drawn in the same style. Grass/ground may be improved toward the pack too. This replaces an earlier "never change the ground" rule.

Constraints:
- **Characters:** on 2026-12-15 the user said "os bonecos tavam bonitinhos" and wanted them untouched. On 2026-12-16 they asked to adapt them (not redo 100%) to the style of a reference girl sprite: no black outline, soft shading. Same day they rejected that as "muito contorno, muito redondo, boneco de massinha" and named the goblin pack (assets_src/goblin) as the great reference. Now: flat colors, no outline ring (dark edge inside each part, bottom/right only, purple-shifted shadow), lit top edge, smaller squarer head, longer body (PROPORTION/SQUARE in chibi.py), no blush. Draco = half dragon half elf, sinister; fairy = mysterious; a real dragon will be a future legendary creature.
- **Map scale:** camera zoom 2; world units stay 16 per tile; HD atlases are in images/hd (tools/tiles/hd.py).
- **Pack art density:** draw pack art 1:1 in world units (1 art px = 1 world px), the same density as the characters. Trees at half size looked too small next to the ~30 px characters; the user compared with a reference where the character is ~40 px and the trees ~190 px.
- **Trees:** use the pack's tall, leafy trees. Every tree must be interactive (choppable).

**Why:** the user finds the pack's style the most beautiful one, and the old tiles have thick outlines.

**How to apply:** use the pack PNGs directly where they fit; paint the rest in the same palette and shading; keep character proportions and rig; style changes only when asked. Related: [[outilandiu-character-scale]]

**State as of 2026-12-15:**
- Grass is made from the pack's 3 tones by tools/tiles/grass_texture.py.
- Houses are new art drawn by tools/world/pack_houses.py; the old houses are replaced by objects in tools/world/houses.py.
- Statues are pack props, via tools/world/props.py (add more rules to its RULES list).
- Pavement is recolored by tools/tiles/hd_art.py.
- The game draws all of these with scenes/world/PackSprite.gd. Collision comes from solid chunk cells.
- **Palette recolor of the old house tiles was rejected.** Remapping them to the pack palette still looked like the old style, so the houses were redrawn instead.

**Ground and props (also 2026-12-15):**
- **Snow ground:** hd_art.py turns snow tiles into SNOW_KEY, and the shader draws snow_world.png in its place. grass_texture.py also builds snow_world.png. Snowy coasts use snow.bin: compacted snow and ice instead of sand.
- **Paths:** drawn by the shader as Voronoi stones, using path.bin built by build_world.py. The user asked for small, irregular, unaligned stones, because straight blocks looked wrong.
- **Village props:** lamp post, barrel and bench are drawn in pack_houses.py. Old tiles are swapped for them through props.py RULES, using "houses:<id>" ids.
- **Night lights:** house windows and lamp posts light up at night. Each variant's "lights" field is registered through NightLights.register_node.

**Scale should feel grandiose (user, 2026-12-15):** "o jogo tem dimensão aumentada, tudo tem que parecer grandioso, tipo a masmorra do pack". The ~72–168 px houses looked tiny. Houses are now 176–336 px wide, two stories, with a stone ground floor, stone-arch doors and big roofs. houses.py drops any house that would overlap another one. Size new structures generously, relative to a ~30 px character.
- **Buildings need visible depth.** A facade alone was rejected ("só fachada"). Draw roofs in 3/4 top-down view: front-gabled houses show the ridge running back, with a lit and a shaded slope; side-gabled ones show the back slope above the ridge. Overlap between houses is checked on the ground footprint only.
- **No flat triangles on a roof.** Two gable triangles pasted onto a side-gabled roof looked wrong ("não é assim que o telhado se comporta"). Big houses are L/T compounds instead (draw_compound in pack_houses.py): a side-gabled main body plus a front wing with its own two-slope roof whose ridge runs back into the main roof. Collision uses one "feet" rectangle per part.
- **The main body of a compound house has a hip roof** (draw_hip_roof: front and back trapezoids, two side triangles). The flat lighter back-slope band looked like a concrete slab ("parece uma laje").

- Telhado de quatro águas (casas compostas): a parte de trás AFUNILA PARA DENTRO (beiral de trás mais curto, laterais convergindo). O usuário recusou deixar a parte de trás mais alta ou inclinada: "angulo pra dentro".
- Vento na grama do chão (deslocar a textura no shader + faixas claras de rajada) foi recusado em 2026-12-15: "parece mais um bug do que movimento". Se voltar ao tema, propor outro jeito (ex.: tufos como sprites que balançam) antes de implementar.
- Luz à noite (2026-12-15): janelas = vidro aceso desenhado (houses_night.png), NUNCA halo redondo/PointLight por janela ("parece vagalume"); a luz do jogador só acende com item "light" equipado (tocha ainda não existe); nada nasce à vista da câmera (+96 px de margem).
