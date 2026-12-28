# Lote 3 no jogo (28/12): troll e espectro dentro; faltam verme, grifo e planta

## Feito
- Folhas: images/sprites/{troll,troll_gelo,espectro,espectro_sombrio}; efeitos deitados/raio em images/sprites/fx/bichos_lote3 (já tem raio e marca_raio do grifo).
- criaturas.json: troll (montanha), troll_gelo (neve), espectro (cursed, 19h-6h). Regras novas por dado: `cura`, `some`, `luz`; travessia `cruza`; perigo `rente`.
- efeitos.json: veu_frio. drops.json: `falta` tirado; RUNA_TROLL e VEU sem ícone (não caem).
- Falta texto (agente historia/usuário): descobertas.json de troll e espectro.

## Caminho para os outros três
1. Gerar: `.venv/bin/python` chamando `monstros_anim.folha(esp, rende(pool, esp, sub), pasta, sub)` (renomear para nome sem acento e acertar `id` no json). Efeitos: `monstros_fx.py <pasta>` -> fx_lote3 = bichos_lote3 (já copiado).
2. Copiar folhas, `flock /tmp/claude-1000/godot.lock godot --headless --path . --import` (só os novos são importados).
3. Entrada + bioma em criaturas.json; linha em drops.json sem `falta`, com `desenhos` para a segunda cor; partículas de monstros_fx.PARTICULAS em efeitos.json (penas_raio, estalo_raio, areia_jorra).
4. attack_range: o soco do jogador não alcança criatura estreita acima de ~35 px na vertical (parte golpes acusa): usar 30 a 35.
5. Teste: parte criaturas (golpes, especiais pegam a nova sozinhos). Quem teme o dia: `_hora_de` em tests/criaturas_regras.gd.

## Ainda por criar para eles
Verme: `some`/`sai` antes de andar/atacar (não é o `some` daqui: é animação). Grifo: decola/freia e folha de ~50 MB. Planta: sem walk/run, arma/desarma.

## Fechamento (28/12)
- Imagem: previas/monstros/lote3/no_jogo_troll_espectro.png. Folhas novas exigem `res://tools/sprites/BakeBreath.tscn` (com `--saves-dir`) e `--import`.
- criaturas 241/3: 2 conhecidas + a da luz, corrigida no teste e conferida só com os jeitos (6/6). smoke-corpos 303/0, combate 38/0, drops 40/0, especial 329/0, efeitos 36/0.
