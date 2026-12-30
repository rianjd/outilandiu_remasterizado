# Rotinas de morador: acabar com o amontoado na praça (código e dados)

Usuário, 30/12, foto de Brasa com mais de 20 pessoas em volta do poço: "aglomeração sem sentido no centro, parece que poucos NPCs têm rotinas".

## Causa medida
- `data/world/routines.json` tem uma rotina só para todo `villager` (22 dos 61 de Brasa): das 7h às 12h e das 14h às 18h, `village`.
- Fora da capital, os pontos `village` do manifesto ficam todos na praça (97 em Brasa, colados ao poço). Só Tharion tem `passeio`.
- Todos saem e voltam na mesma hora, e cada um fica no mesmo ponto o bloco inteiro (`NpcDef.ponto`).

## O que fazer (em todas as vilas, por dado, sem if por vila)
1. **Afazeres variados por pessoa**: cada morador recebe um jeito de passar o dia, fixo por ele (semente do id) e coerente com idade e
   personalidade, com 2 a 4 paradas por período e horário próprio (até ~1 h de diferença entre pessoas). Exemplos: varrer a porta de casa, cuidar do quintal,
   buscar água no poço e voltar, lavar roupa na beira d'água, comprar na feira, visitar vizinho ou parente (laços já existem), ajudar na
   roça, rachar lenha, passear na estrada perto da vila, sentar no banco (velhos), brincar (crianças), estalagem à noite.
2. **Lugares novos tirados do que existe no mapa** (portas, quintais, ruas, roças, margens, bancos, feira): calculados no carregamento ou no
   manifesto, sempre em chão livre, nunca no meio da passagem de porta.
3. **Praça com limite**: no máximo ~6 ao mesmo tempo em vila comum (dado, proporcional ao tamanho), em grupinhos de 2 ou 3 conversando, espaçados.
   Quem ficaria a mais segue para outro afazer. Mais gente só com motivo: feira, chegada da carroça, cena de missão, festa do calendário.
4. Quem tem ofício também varia um pouco (pausa, almoço em horários diferentes); guardas em postos separados, não juntos.
5. Chuva e noite: quem está à toa vai para casa ou estalagem, se o jogo já tiver esse dado.

## Não quebrar
Missões acham os atores (agenda de missão continua mandando), favores chegam (Mira e Sera a até 420 px em parte do dia; Tomé, Lia, Bruno,
Nico, Osvaldo na rua), lojas abertas no horário, memória e testemunhas, desempenho (nada por quadro; vila cheia sem travar) e gente que já está andando.

## Medir antes e depois
Por script ou teste sem janela, em Brasa, Pedrafria, Areal e Tharion, de hora em hora: gente a até 130 px do centro, gente na rua fora dali,
gente dentro. Meta em vila comum: até ~6 na praça, e na rua gente espalhada por várias partes. Parte nova de teste `rotinas` com esse limite.
Foto do jogo às 10h e às 16h em Brasa: `~/.cache/outilandiu-agentes/previas/rotinas/antes_depois.png`.
Rodar junto: `favores marcas chamada mina amanda carroca smoke-npcs smoke-missoes smoke-povos-vida`.
Documento curto `docs/systems/ROTINAS.md`; resumo `docs/agentes/resumos/rotinas.md`.
