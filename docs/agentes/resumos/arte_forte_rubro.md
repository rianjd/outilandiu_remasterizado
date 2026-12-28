# Arte de Forte Rubro (28/12): aprovada pelo usuário; tigela refeita
- Script: `cd tools/world && python3 pecas_forte_rubro.py ../../images/pack [previa.png]` (usar o `.venv`), gera `images/pack/roda_rubro.png/_night.png/.json`.
- Modelo: `pecas_ravendell.py`. A roda e a panela saem de `fogueira_cla` (sangue) e `caldeirao` (velmora) de `ruas_modelos.json`.
- `roda_fogo` e `roda_partida` trazem `anim` (6 quadros, 7 fps), que o `PackSprite._flame` já toca; chama já recortada atrás da panela e das pedras.
- `M.raiz` deitada sai com a luz embaixo: usar `tora()` deste script. `assenta` com `denso` > 0 põe mato em volta: aqui é 0.
- Tigela: `emborcada()` (rodelas de barro); a primeira parecia saco. Prévia nova: `previas/forte_rubro/tigela.png`. As outras 8 peças saíram iguais pixel a pixel.
- Falta: ligar em `cenario.json` (agente codigo); conferir no Godot, onde nada foi aberto.
