# "?" e "!" no mapa (codigo)
Pedido do usuário (30/12): mostrar no mapa as interrogações e exclamações; sem posição exata, em círculo.
- Mesma regra das marcas sobre os moradores (`scripts/ui/Marcas.gd`, `memoria/npc-marks.md`): "?" só onde a missão começa com aquela pessoa; "!" no passo de agora de missão ativa. Uma regra só, usada pelos dois lugares: nada de cópia.
- Posição exata = o jogador já viu a pessoa ou o ponto (última posição conhecida, `Paradeiro`), ou o lugar é fixo e conhecido. Senão, círculo: aproveitar as manchas que já existem (`QuestSystem.search_areas`, `SearchArea`, `WorldMap._draw_area`), com o sinal no meio.
- Não revelar: "?" só de quem está em lugar já visto no mapa. Mapa desenhado a pena (`memoria/hand-drawn-map-style.md`): sinal a tinta, não ícone de jogo moderno.
- Segue a opção "Marcas nos moradores". Legenda ao passar o mouse, se o mapa já tiver isso.
- Testar: exata, círculo, lugar não visto, desligada, duas missões no mesmo lugar. Foto do mapa. Entra depois da branch `continuidade`.
