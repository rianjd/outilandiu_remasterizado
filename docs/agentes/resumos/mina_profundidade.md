# Mina de Brasa: camada de profundidade (branch `mina_profunda`)
Só dados: `sombras_mina.json`, `facts.json`, `descobertas.json`. Enredo, finais, quem fez o quê e teclas: iguais.
## Entrou
- Assuntos 47 -> 141, conversas ouvidas 1 -> 15, palavras em respostas e conversas ~1.400 -> ~4.000. Chamada: 9 falas novas.
- 7 descobertas ligadas (quem fechou, dias pretos, pão, lanterna/selo, mapa velho, olho azul, semente), cada uma com pergunta.
- Gente nova na história: Nico, Mira, Bruno, Sera, estalagem, curandeiro. 7 fatos novos.
- Espécie (anão, mago) nas respostas; contar/negar/calar ao Tomé (`mina_tome_sabe`/`mina_tome_enganado`) volta na Brida e no depois.
- Depois: reação por final (4), com conversa e assunto.
- Assuntos `*_agora` repetem em toda etapa, para nenhum ator ficar mudo. Os novos têm `priority: -1` (não passam na frente do que anda a missão).
- Lugar novo `praca` (brasa, [0,56]) e agendas curtas para as conversas.
## Testes
check_dialogos 0, check_dados 0, mina 161/0, chamada 44/0, smoke-missoes 114/0.
## Falta
- Nada visto na tela: conferir se a `praca` fica livre e as duplas se encontram (até 90 px).
## A confirmar (fato novo de lore)
- O pai do Tomé ajudou a fechar a mina; um capataz pago pelo porto mandou. O registro da vila diz só "Mina fechada, por segurança".
- Nico marca no remo as manhãs de água preta (depois de terça); pescou um peixe de olho azul; 3 crianças da margem de baixo tiveram febre.
- Osvaldo: pagou cerveja ao Bruno pelo mapa velho, leva 6 pães por noite, dá semente fiada ao Tomé, adiantou semente na geada, deve a um fiador no porto.
- Depois do final do Doran: Osvaldo fica na vila sem a chave do armazém, vende miudeza; Doran abre armazém da vila na lua nova.
- Tomé tem a cabra e a galinha Dona Cota; a avó da Mira viu a luz uma vez.
