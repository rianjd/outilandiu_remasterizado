# "?" e "!" no mapa (01/01)
Pronto, esperando o OK das fotos (`previas/mapa_marcas/perto.png` e `longe.png`); sem commit.
- Regra única: `scripts/ui/Marcas.gd` (`_de` para cabeça e mapa; `no_mapa(visto)` monta a lista ao abrir o mapa e quando a missão muda). Sem corpo no mundo, o contexto sai de um boneco.
- Ponto certo: corpo no mundo ou visto há até `mapa.visto_h` = 12 h de jogo (`data/ui/marcas.json`) em lugar revelado. Senão, círculo na casa revelada (ou onde foi visto). Nada disso: nada.
- "!": pessoa ou lugar já contado (`st.places`) = ponto; senão, no meio dos círculos de `search_areas`. Missão `unknown`: sem sinal.
- `scenes/ui/WorldMap.gd`: `_draw_sinais`, `grupos_de_sinais` (no máximo um "!" e um "?" por lugar), clique no sinal descreve; legenda de mancha desvia do sinal.
- Favor: "?" pela mesma regra de sempre (só de quem `quem_chama` vê: gente com corpo, na hora e vila dele).
- Sem minimapa no jogo. Nada novo em PlayerLog/WorldMemory (só mostra).
Testes: `python3 -B tools/testes.py mapa-marcas marcas favores amanda comeco smoke-missoes smoke-mundo`
(18, 36, 59, 292, 60, 114, 95; 0 falhas). `favores` teve 1 falha uma vez ("corre: vem até perto e para") e passou ao repetir.
Foto: `PROVA=mapa_marcas_prova` (como `tests/comeco_prova.gd`). Abrir o mapa custa ~140 ms.
Aberto: aliviar esses 140 ms se incomodar (percorre os 856 moradores).
