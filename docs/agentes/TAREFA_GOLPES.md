# Armas, armaduras e ataque especial por espécie. SÓ COMEÇA quando as 25 raças tiverem corpo, cores e estilos aprovados (usuário, 2026-12-23)
**Quem faz (25/12):** `codigo`: tabela de armas preferidas e armaduras, números, loja e testes. `arte`: toda arma e armadura, no corpo de cada povo e em movimento. Coordenador: equilíbrio e encaixe.
**24/12: teclas e especiais saíram daqui para `TAREFA_ESPECIAIS.md`. Aqui ficam armas preferidas e armaduras; a tabela abaixo continua valendo para as duas.**
Pedido: armadura condizente com espécie e bioma (cauri nem precisa); armas preferidas por espécie (salino: lâminas e tridentes); especial próprio com um melhorante.
Teclas: X continua magia (um feitiço só, escolhido no Equipamento) · C vira cura · E sai da cura e vira o especial. Clique/Z/Q = golpe comum.
| Espécie | Especial (E) | Melhorante | Armas preferidas (+15%) | Armadura |
|---|---|---|---|---|
| Humano* | soco forte | atordoa 0,6 s | espada, qualquer | gibão ou ferro |
| Anão* | cabeçada | derruba 1 s, alcance bem curto | machado, martelo (novo) | placas de Nerath |
| Mago* | soco com Fluxo | empurra longe; próximo feitiço custa metade | cajado, adaga | manto de Fluxo |
| Ribeirino | jato d'água com a palma | leque, empurra, lento 2 s | lança de pesca (novo), arco | couro de peixe |
| Salino* | giro de cauda | em volta, sangra 3 s | tridente (novo), lâmina de coral | couraça de conchas |
| Cauri* | cabeçada com o chifre | provoca 0,8 s e recebe metade do dano nesse tempo | cimitarra | nenhuma |
| Verdanos | galhada no chão | raízes prendem 1,2 s | arco, adaga de espinho | casca trançada |
| Âmbaro | cuspe de resina | metade da velocidade 2,5 s | foice de ervas, cajado | nenhuma |
| Cinzento | salto da sombra | surge atrás; alvo perde de vista 1 s | adagas, arco | couro negro |
| Glaciani | sopro de gelo | congela 1 s | lança de gelo, machado | placas de gelo e pele |
| Ferano | bote | salta até o alvo, sangra 3 s | garras de osso (novo tipo) | colete de caça |
| Lunari | feixe da lua | cura parte do dano, mais forte à noite | cajado lunar, adaga crescente | manto estrelado |
| Fada | pó de encanto | adormece em volta 1,2 s | - | - |
| Draco | sopro do elemento | queima 3 s | - | - |
(* definido pelo usuário; o resto proposto por mim, ele pediu "você cria o resto de maneira condizente".) As outras 11 raças: mesma análise, com o corpo delas na mão, antes de codificar.
Código: tudo em dado (data/world/especies.json: `especial`, `prefere`), efeitos genéricos no Enemy/NPC (atordoa, provoca, lento, prende, sangra, dorme), sem if por espécie. Antes: definir o que grava em PlayerLog/WorldMemory (ex.: usar especial na vila) e como NPC reage. NPCs usam o especial e a arma preferida da raça; lojas vendem o do bioma.
Pontos lidos: Player.gd STRIKES, _handle_actions, SPELL2_ACTION/SPELL_BUTTON_ACTIONS; SpellConfig.BUTTONS 2->1; HUD spell2_slot e PotionSlot (key E); EquipmentPanel ["X","C"]; ActivityLogger 191; Enemy.take_damage.

**Anão, freada do dash (25/12):** armadura e gibão passam por cima da barba nos quadros `freia_*`; nas outras ações a barba os cobre. O conserto já está pronto e visto em prévia: função `sob_a_mao` em `C:/Users/rianj/.cache/outilandiu-agentes/previas/efeitos/rascunho/linha_nova_com_armadura.py`.
