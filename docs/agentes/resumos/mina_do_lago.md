# Mina do lago (branch `capital`): missão principal, DESLIGADA
`data/quests/mina_do_lago.json` ("O que o lago bebe"), fora de `_ativas.json`. Ficha: `missoes/abertura_capital.md`. Base: `sombras_mina`.

## Quem é quem (papel de Brasa -> Tharion)
guarda=Maga (`guard_0030`); lavrador=Ala (`villager_0053`); pescador=Delo (`villager_0055`); curandeiro=Koa (`healer_0018`); líder=Nai (`innkeeper_0001`); mapa velho=Marnik (`villager_0089`); transportadora=Lona (`merchant_0021`).
Visitantes novos: `visit_baltar` (some no final tarde), `visit_rapaz_capa` (o príncipe sem nome), `visit_teodoro` (depois do livro), `visit_isaura` (só no depois).

## Nós e finais
lago_achado -> ouvir_ala -> investigar_lago (suspeita 4) -> combate_lago -> passagem_lago -> decidir_lago -> fechar_porta | ir_praca.
| final | marcas |
|---|---|
| lago_fechado | lago_mina_fechada, lago_rainha_piora |
| lago_praca | lago_mina_fechada, lago_principe_caiu, lago_rainha_piora |
| lago_vendido (100 moedas) | lago_vendido, lago_principe_deve |
| lago_tarde | lago_culpa_vultari (Ala), lago_baltar_sumiu |
Todos ligam `lago_fim`; o depois muda em 0, 3 e 8 dias. Selo real: `lago_selo_visto` / fato `lago_selo`.
Os 12 começos: tópicos `q_lago_nasc_*`, por `player_species`, um morador da capital cada.

## Falta de código
- Interior e fachada próprios: os dados usam o prédio `mina_lago` (MineInterior/MineSite só conhecem `mina_velha` e as marcas `mina_*`). Marcas novas: `lago_portao_aberto`, `lago_tocha_pega`, `lago_mina_fechada`. Laje, fio e morcego (MineLaje) também. Sem isso, ligada, a missão para em combate_lago.
- Conferir no jogo (nada rodado no Godot): visitante como ator com agenda e conversa; visitante com `when` de missão; `world_flag` de final ligando o dia em `flag_dias_min`; interação dentro de `tharion_b01` (paço).

## Falta de arte e posições (tudo ESTIMADO, `at: tharion` + `off`)
- Entrada da mina e morro: [3000,-262] (gatilho [3000,-252], raio 200); bilhete [2954,-254].
- Lago: [2760,120]. Córrego: [2900,-80]. Praça: [0,56] (conferir se está livre; falta o caixote).
- Visitantes: Baltar [-140,40], rapaz [180,90], Teodoro [60,-220], Isaura [-20,-240].
- Retratos/roupa de Baltar, Teodoro, Isaura (hoje visual genérico). Totem, caixas e sacos reaproveitam a arte de Brasa.

## Lore a confirmar (propostas)
- O pó é o que o Éter deixa na laje: "segura o corpo, não cura". O velho rei já usou e fecharam a mina depois.
- A rainha não sabe de onde vem o remédio; Baltar avisou o príncipe sobre o lago e ouviu "continue".
- No final tarde a culpa cai na Ala e nos vultaris.

## Fora desta tarefa
Os 12 começos, a carroça das 18h e os favores.
