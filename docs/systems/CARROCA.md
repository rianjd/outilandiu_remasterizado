# Carroça das 18h

Dado: `data/world/carroca.json`. Código: `scenes/world/Carroca.gd` (nó criado pelo `NpcManager`).
Teste: `python3 -B tools/testes.py carroca`.

- Das 17h às 18h há carroça na saída da vila (as 12 de nascimento e a capital), só na vila do jogador.
  Parada = último ponto da estrada (world.json `roads`) ainda dentro da vila, na área segura.
- Carroceiro: o morador de um ofício do dado que estiver mais perto; fora da tela já aparece ao lado.
- Conversa: para onde vai, quanto custa, subir, seguir a pé. Na capital, escolhe entre as 12 vilas.
- De carroceiro, a pessoa só fala da viagem: a conversa abre com destino, hora e preço, e o 1º menu é
  subir, seguir a pé e sair (na capital, as 12 vilas).
- Subir direto pela carroça (`subir_px` da caixa), parada ou na estrada: tela `TelaCarroca` confirma, pausa o
  jogo e diz o motivo se não dá. Na estrada, o relógio anda só o trecho que falta.
- Preço = `base` + `por_mil_px` x comprimento. A primeira viagem embarcada é grátis.
- Embarcar: escurece, o relógio vai às 18h e soma a estrada (`px_por_hora`), a fome anda junto, ele desce
  na parada de lá. Não embarca em combate, com criatura a `perigo_px` ou carregando carga.
- A pé: a carroça anda pela estrada (`vel_a_pe`), espera quem fica para trás, para com bicho na frente,
  salta pela rota quando fora da vista e some ao chegar. Desiste depois de um prazo.
- Às 18h, sem escolha, parte sozinha e leva o carroceiro até `volta_horas`.
- Grava: `PlayerLog` "carroca" {como: embarcou/seguiu/chegou, de, para, npc}; mesma coisa na matriz
  (quieta, alcance "perto"; o carroceiro lembra). `world_flags.carroca` e `carroca_viajou`.
- Desenho: carroça de boi (`peca.folha`, gerada por `tools/sprites/carroca_boi.py`): sombra, folha,
  carroceiro no assento (só na estrada; o morador sai da vila enquanto está lá) e `frente_`.
  Direção pelo rumo `olha_px` adiante, com folga na diagonal (`vira`). Caixa sólida do json; ela espera se o
  jogador está onde ia pôr o corpo. Passo do boi no ritmo de `vel_a_pe`. Em pé, o carroceiro fica em `carroceiro.lado`.
- F1, aba Mundo: "Carroça agora" (põe o relógio nas 17h).
