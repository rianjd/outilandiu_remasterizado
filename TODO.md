# TODO
Lista viva, na ordem aprovada pelo usuário em 01/01/2027. Detalhes e decisões antigas: `docs/TODO_ANTIGO.md`. Onde o trabalho parou: `docs/agentes/resumos/coordenador.md`.

**Jogo completo =** nascer, ter um motivo, ir a Tharion, trabalhar para a guilda, achar a mina, ficar mais forte, morrer e renascer, sem buraco no caminho. Extra só entra depois das etapas 1 a 3.

## Etapa 1: o caminho principal
- [x] 1. Moradores que não surgem nem somem: no jogo desde 01/01 (`docs/systems/CONTINUIDADE.md`); falta ver na tela
- [x] 2. Começo de Brasa, "O peixe do morro": no jogo desde 01/01 (`resumos/peixe_codigo.md`); falta o usuário jogar
- [x] 3. Portões de Tharion: no jogo desde 01/01 (`docs/systems/PORTOES.md`); falta o usuário jogar e a licença da guilda
- [ ] 4. Guilda, licença e mina achada por acaso: aprovada em 01/01 (`missoes/guilda_tharion.md`, cópia `combate`); missão escrita e peças aprovadas, falta ligar (a mina vira descoberta junto com ela)
- [ ] 5. Os outros 11 começos, curtos: **os 12 escritos em 01/01**. No jogo: Brasa, Maré e Brisa. Ravendell quase ligada (cópia `peixe`). Escritos e por ligar: Nerath, Velmora, Porto do Sal, Areal, Limoeiro, Pedrafria, Forte Rubro, Vale da Lua (cópia `combate`, um resumo por vila em `resumos/comeco_*.md`, com a arte e as regras que faltam)
- [x] 6. "?" e "!" no mapa: aprovado e no jogo desde 01/01 (`resumos/mapa_marcas.md`)

## Etapa 2: o crescimento
- [ ] 7. Grimório que ensina de verdade (hoje quem não nasceu do Éter não aprende): `TAREFA_MAGIAS.md`
- [ ] 8. Itens por nível e forja: `TAREFA_QUALIDADE_E_FORJA.md`, `docs/systems/ITENS_E_FORJA.md`
- [ ] 9. Experiência das missões e acerto da dificuldade: `TAREFA_NIVEIS.md`
- [ ] 10. Morrer dentro de casa e na mina: `TAREFA_REENCARNACAO.md`

## Etapa 3: a história continua
- [ ] 11. O que vem depois da mina do lago (primeiro a ideia, para o usuário aprovar)
- [ ] 12. Rotinas, para esvaziar a praça: `TAREFA_ROTINAS.md` (depois do 1)

## Brilho: anda junto com as etapas
Pedido do usuário em 02/01/2027. Não fura a fila: cada item entra com a etapa marcada. Som e prévia de shader podem ir com o agente de fora do jogo enquanto o outro segue a fila. Tudo que aparece na tela tem prévia antes.
- [ ] B1. **Primeira hora guiada com leveza** (com o 5, etapa 1): cada começo ensina a tecla na hora do uso e deixa claro o próximo passo, sem texto de tutorial (regra em `memoria/light-direction.md`)
- [ ] B2. **Resposta das ações** (fim da etapa 1): fumaça, tremida, pausa e clarão já existem (`data/world/efeitos.json`, `scenes/effects/Efeitos.gd`). Falta ouvir os sons em jogo, conferir neve, deserto, noite e dentro de casa, e ligar os passos (os arquivos existem e ninguém usa); ver se colher, plantar, abrir porta, raspar e serrar têm som
- [ ] B3. **Som de cada lugar e hora** (etapa 2): hoje é um ambiente de dia, um de noite e uma música para o mundo todo. Por bioma e por hora, em dado: vento, água, ferraria, taverna, mina
- [ ] B4. **Luz e sombra** (etapa 2, prévia antes): R2 e R3 abaixo, mais névoa no lago e fumaça da respiração em Pedrafria
- [ ] B5. **Gente na praça**: é o 12, com a mesma tarefa
- [ ] B6. **Tecido, por último** (usuário, 02/01): só depois das três etapas e dos outros pontos de brilho. R1 abaixo, começando pela capa

### Regras de luz, sombra e tecido (detalhe em `docs/ARTE.md`)
- **R1. Tecido simulado:** capa, manto, capuz e túnica reagem à velocidade, à virada, à parada e ao vento. Hoje o movimento é desenhado na folha, igual toda vez.
- **R2. Sombras suaves:** borda que se desfaz, e a sombra acompanha a hora do dia.
- **R3. Luz volumétrica:** raios e feixes visíveis no ar (copa, janela, tocha, boca da mina), mais fortes com névoa ou poeira.

## Defeitos anotados (conferir se ainda acontecem, junto da tarefa que mexer perto)
- Julgamento de uma vila citado em outra onde o jogador nunca foi; pergunta da mina feita a quem não teria como saber (usuário, 25/12).
- Perto da carroça, moradores ainda atravessam o desenho dela.
- Testes que já falhavam antes dos moradores contínuos (lista de 01/01; ver quais são defeito do jogo e quais são teste velho, um agente de código, antes da etapa 2):
  - `itens` 2 (herança: desistir e confirmar a troca), `drops` 3 (guarda morto não larga o que vestia; caneca com água sem origem), `reencarnar` 2 (falar do morto), `smoke-conversa` 5 (história em capítulos, promessa), `smoke-reencarnacao` 1, `criaturas` 4, `smoke-memoria` 1, `colisoes` 6.
  - Não comparados com o código antigo, mas de arte ou dado, não de morador: `quedas` 2 (Amanda ajoelhada e roupas da rainha e do príncipe sem folha de queda), `smoke-povos` 1 (fala do lago da Freya, em Tharion).

## Extras, só depois
- Amanda: Orla em ronda, dormir na Casa Morna, arte da cesta e do nome no gelo (`resumos/amanda_arte.md`)
- Ruínas e muralha (`TAREFA_PES_RUINAS_2.md`, na cópia `forte_rubro`); monstros novos (verme, planta, grifo)
- Roupas, interiores por povo, golpes e armaduras, revisão dos ataques, entrar no escuro
- Cova de Ravendell, Forte Rubro e Areal como descobertas; mina velha de Brasa fechada
- O resto de `docs/TODO_ANTIGO.md`
