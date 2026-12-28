# Resumo para quem escreve missão dúvida (ler só isto, a ficha da cidade e a sinopse)
Fichas: docs/agentes/missoes/ficha_<brasa|ravendell|areal|brisa|forte_rubro>.md. Sinopses: docs/agentes/missoes/sinopses.md (o "Primeiro lote" do fim dela NÃO vale: é Ravendell, Areal, Brisa, Forte Rubro). Modelo de ficha: ficha_sapo.md.

## Formato dos dados
- Anotação = registro `curiosidade` em data/world/descobertas.json:
  `"id": {"nome", "ver": {"bicho": "escorpiao"} ou {"at": "areal", "off": [x,y], "raio": 140, "hora": [19,5]}, "vem": {"tag": ["viu:id"]} e/ou {"knows": ["fato"]}, "depois_nao": ["outra_id"], "aviso": "Descobriu: X" (vazio = não avisa), "texto": voz do jogador, termina em dúvida}`
- Pergunta = assunto em data/dialogue/assuntos.json (inserir no fim do arquivo, uma linha por assunto, sem reformatar o resto):
  `{"id", "base": {"intriga": ["id da anotação"]}, "parte": 0.25, "sobre": [...], "tipo", "puxa": [], "camadas": [{"pergunta", "r": [{"when": {"village","role","species"}, "text", "tipo", "leigo": true}, ..., {"text"}]}]}`
  Resposta com `when` sem `leigo` = quem sabe; `leigo: true` ou sem `when` = quem não sabe. `fx: {"learn": "fato"}` abre a anotação seguinte (fato em data/dialogue/facts.json). `retoma` = NPC puxa por acaso.
- Missão: data/quests/<id>.json, modelo agua_acesa.json (desligada em _ativas.json): `triggers` com `reach {at, off, radius}` e `silent`, nós, `interact`, finais, `world_flag`.
- Ligação: ver/ouvir -> `curiosidade` -> assunto (`intriga`) -> `learn` -> próxima anotação -> `reach` do lugar começa a missão. Ordem livre; `depois_nao` pula o que ficou para trás.

## Já no jogo (cópia missoes)
14 descobertas de bichos (escorpiao_vidro, besouro_fornalha, salamandra_brasa, aranha_luz, morcego_fumaca, esqueleto_andante, caranguejo_ruina, javali_espinhos, jacare_brejo, ogro_caminho, lobo_noite, goblin_bando, goblin_chefe, urso_cristal), só boa resposta. Sapo/rio já existiam. Nenhuma é passo de ficha.

## Falta existir (por cidade, conferido)
- Brasa: nada de arte. Dados prontos (28/12), ver "Brasa feita".
- Ravendell: cova aberta, ponto do cemitério, objetos do morto, fala do brennan.
- Areal: cisterna antiga, rastro de vassoura, ponto no deserto.
- Brisa: anões (nenhum em brisa.json), laço, mudas, pegadas.
- Forte Rubro: velho vultari visitante (nenhum vultari lá), lança, cena do prato.

## Brasa feita (dados, 28/12)
- `q_mina_chamada` (Brida, só `npc_id brasa_brida`) não inicia mais: ensina `luz_mina_velha` e some (`not_knows`). A missão começa no `reach` -> `mina_encontrada`.
- `mina_encontrada`: interação nova `porta_entrada` (objetivo `porta`, `complete: any`) -> `investigar_mina`; `descobrir` ficou opcional. `q_mina_encontrada` segue como atalho. `summary` em dúvida.
- 3 `curiosidade` (`luz_morro`, `rio_escuro`, `roda_na_lama`); fato `marcas_carroca`; assunto `marcas_carroca` (Tomé conta, retoma de mercador de fora).
## Brasa pronta no codigo (28/12)
- `depois_nao` aceita `"missao:<id>"` (missão já começou, qualquer uma): Discovery.gd `_ficou_para_tras`. Brasa usa nas 3 anotações.
- `luz_morro` NÃO tem mais `ver`: o raio de ver (200) = o do `reach` que começa a missão, que vence antes das 2 olhadas, e `depois_nao` missão bloquearia a anotação. Nasce só por ouvir `luz_mina_velha`. Tela: meia largura 281 px, meia altura 219 px (zoom 1,6): raio acima de ~215 só vale de lado.
- `porta_entrada` está em `on_enter.interact` de `mina_encontrada` e leva a `investigar_mina` (testado, inclusive com Brida morta).
- Teste novo `tests/MinaProva.tscn` (mina_prova.gd): caminho inteiro, pulando, Brida morta, saves em `ouvir_brida`/`investigar_mina`/`mina_encontrada`, `q_mina_chamada` não inicia, save antigo calado, e as 14 descobertas de bicho (ver anota; assunto com quem sabe e quem não sabe). Rodar: `res://tests/MinaProva.tscn -- --saves-dir=<nova>`.
- `CuriosidadeProva` agora faz `QuestDB.reload_all(true)`: `agua_acesa` continua fora de `_ativas.json`.
- check_dados.py: 3 avisos em actions.json (campos distance, mood_shift, flee_from, emit_event, set_flag nunca lidos pelo código; tags/effects de tipo errado). actions.json não mudou desde 23/12; o "TOTAL 0" das 09:11 não se reproduz (provável arquivo temporário em tools/ ou tests/ citando as palavras). Sem ação.

## Falta para o `codigo` (outras cidades)
NPC visitante; pontos `at`+`off` fora de lugares.json (Ravendell, Forte Rubro); interações: pertences, laço, servir prato; teste por missão no mesmo molde de mina_prova.gd. `calado()` (save antigo) anota na ordem do arquivo, então com os 3 fatos entram as 3 mesmo com `depois_nao` entre elas: inofensivo, sem aviso.

## Não reler
PLANO_DESCOBERTAS.md, TAREFA_DESCOBERTAS.md, GUIA_MISSOES.md, criaturas.json, sombras_mina.json inteiro (só os tópicos citados na ficha de Brasa).

## Reaproveitar (de Ravendell, 28/12)
- Peça no mapa que muda com a história: uma linha em `data/world/cenario.json` (folha, at+off, estados com `when` de world_flags, `chao`, `solido`). Sem código.
- Pessoa de fora certa (ex.: velho vultari de Forte Rubro): uma linha em "visitantes" no `data/world/events.json` (vila, species, flags, when); a fala pede `{"flag": {...}}`. Chegada é sorteada.
- Ponto `ver` sobre peça sólida: se for `chao`, não tapa a vista; peça em pé tapa, ponha o `ver` fora dela.
- Teste no molde de tests/pedra_missao.gd (finais, saves, sem ouvir nada, NPC morto, visitante).
