# Começos por motivo próprio (30/12)

- Proposta de Brasa em seis linhas e tabela com os 12 começos em `docs/agentes/missoes/abertura_capital.md`.
- Cada vila tem conflito, ação central e motivo diferente para chegar a Tharion; nenhum começo depende da mina, do lago ou da família real.
- Só a missão da cidade natal do personagem pode aparecer; após concluída, fica bloqueada até morte e renascimento.
- Ainda não foram criados os 11 arquivos de missão nem alterados dados de jogo. Esperar aprovação da proposta, conforme a tarefa.
- Depois da aprovação: ajustar Brasa conforme as decisões; criar os outros começos copiando `data/quests/comeco_brasa.json` e seguindo `docs/agentes/resumos/comecos_molde.md`.
- A missão da mina continua separada e pode ser descoberta por acaso depois.

## Brasa em jogo: "O peixe do morro" (01/01) — aprovada e escrita
- `data/quests/comeco_brasa.json`: rego -> conta -> cesto -> pedido -> carroca -> na_capital (Mauro; id mantido) -> verdade | jura. Quem vai direto chega a na_capital; sem começar, Mauro abre a missão.
- Mentira: `comeco_brasa_jura` + `flag_dias_min` 3 a 8 (cobrança), 9+ (volta a comprar pela metade). Sem código.
- Fatos `peixe_*` em facts.json; curiosidade `peixe_do_morro`.

### Para o agente de código ligar
- Ligar a água desenhada `images/world/agua_sobe/` (aprovada) nos pontos do córrego.
- `tests/chamada_regras.gd`: 6 linhas `brasa:` ainda esperam a mina velha; trocar por `comeco_brasa`. Testes que usem os tópicos velhos (`q_agua_nico_fica/povo/sol`) também.
- `QuestSystem.env_for`: incluir `player_village`, e então pôr `"player_village": ["brasa"]` em `chamada.quando` e no trigger (hoje só a espécie).
- `Rebirth`: apagar `world_flags` com prefixo `comeco_` (entra em `DA_PESSOA`) e as missões de começo já `done` (`_missoes` só apaga as `active`). Sem isso não recomeça na vida seguinte e a cobrança cai no personagem novo.
- Cesto na carroça: o ponto `cesto_chega` está fixo em `places.parada` (off 24,320); prender à parada real (`Carroca.parada("brasa")`) e desenhar o cesto cheio no chão (arte nova, sem item).
- Conferir posições de `places.capim` e `places.rastro` (chão livre, não testado).
