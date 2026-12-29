# Chamada das missões iniciais (branch `chamada`, tarefa TAREFA_CHAMADA.md)

## Pronto
- Dado: `"chamada"` no JSON da missão: `fato`, `vila`, `tipo`, `sobre`, `onde` (lugares da missão), `quando` (lugar ainda
  não achado) e `falas` [{`quem`, `puxa` ou `topico`}]; a fala sem `quem` é a do morador qualquer (vai por último).
- Regra: `DialogueFlow._m_chamada`. Quem nasceu na vila ouve até a 2ª conversa; depois, e visitante, é acaso
  (metade de quem tem `quem`, uma vez cada). `QuestSystem.chamadas` / `manchas_de_chamada` (mapa).
- Grava: `GameData.knows` (NpcManager.learn), `world_flags.chamada` (conversas por missão e vida),
  `flags.chamou` do NPC. Sem reação própria da vila. Save antigo abre (nada obrigatório).
- Diário: anotação `cova_falada` (descobertas.json); `luz_morro` só some com a missão começada.
- Xícara: sem as três pedras é sempre "primeiro ele desce"; 3 variantes mortas apagadas.
  `cova_sem_nome` (assunto) se cala depois que a pedra é posta.
- `tools/check_dialogos.py` `sem_chamada`: missão ligada sem chamada, fato, diário ou lugar é erro.

## Missão inicial nova
Pôr o bloco `chamada`, o fato em facts.json e uma anotação em `curiosidade` com `vem.knows` = fato.

## Testes
`python3 tools/testes.py chamada` (tests/ChamadaRegras.tscn: 22 OK). Sementes: Ravendell 2 na 1ª e 8 na 2ª;
Brasa 1 e 9.

## Falta
Não visto na tela (mapa e diário só por teste). `vida` do tag `viu:cova_aberta` não é separada por reencarnação.
