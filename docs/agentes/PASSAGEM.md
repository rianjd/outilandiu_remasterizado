# Passagem para a outra sessão do Claude (23/12/2026)

Leia nesta ordem: este arquivo, `TODO.md` (seção PAROU AQUI), `CLAUDE.md`. As tarefas abaixo estão nesta pasta. Caminhos `/home/cda/...` e `/tmp/claude-1000/...` nas tarefas são da máquina do trabalho (Linux): em casa, troque pela pasta do projeto e por uma pasta temporária. `rodar.sh` e as cópias de agente não existem aí: rode o Godot direto.

## Como o usuário quer trabalhar
- Português, resposta curta, um assunto por mensagem. **Não colar relatório de agente no chat**: só 1 a 3 linhas do que entrou no jogo, ou uma imagem com uma pergunta.
- Até **2 agentes por vez**, cada um numa cópia própria do projeto; juntar os que têm o mesmo assunto. Eles leem pouco e imprimem totais.
- **Arte: prévia primeiro, jogo só depois do OK.** Animação segue `ANIMACAO.md`; a skill codixel saiu em 25/12. Cada agente tem seu modelo: `.claude/agents/`.
- "sem if, sem gambiarra, sem exceção": cada conserto é uma regra global, por dado.
- Commit e push só quando ele pedir. `git pull --ff-only` antes de começar.
- Testes sempre com `--saves-dir=<pasta temporária>`: nunca tocar nos saves dele. Não fechar o Godot dele.
- `graphify query "..."` antes de procurar no código.
- Corpo do anão é ajustado à mão: nunca gerar de novo. Nada de casa sobre rua. Telhado só em cor de material. Sem planta no subsolo. Espécie não usa cabelo nem roupa de humano.
- Mecânica nova: decidir antes o que grava em `WorldMemory` e `PlayerLog`. O mundo não anda com o jogo fechado.
- Casal só entre adultos. Ninguém entende o Fluxo.

## Estado dos agentes
| Agente | Estado | Próximo passo |
|---|---|---|
| Criaturas (ogro, minotauro, esqueletos, goblins na mina) | arte aprovada; dano no quadro do acerto; 696 testes OK e nenhuma falha na cópia | entrar no jogo (ver TODO se já entrou) |
| Relações entre espécies (`TAREFA_RELACOES.md`) | parte 1 pronta: lore e tabela | mostrar `previas/relacoes.png`, fazer as 5 perguntas do TODO, depois partes 2 (jogo) e 3 (falas) |
| Personagens | machado, goblins e queda da morte já no jogo | fazer o arco |

## Fila, nesta ordem
**Mudou em 24/12: vale a fila do `TODO.md` (seção PAROU AQUI).** A lista abaixo é a de 23/12.
1. Arco: `TAREFA_ARCO.md`. A corrida está aprovada; o tiro foi reprovado (`previas/arco_mao.png` é a versão reprovada).
2. Estilos dos 25 povos: `TAREFA_ESTILOS_25.md`, do item 2 em diante.
3. Armas, armaduras e especiais: `TAREFA_GOLPES.md`. Teclas: X magia, C cura, E especial com potencializador.
4. Interiores por casa e povo: `TAREFA_INTERIORES_2.md`.
5. Roupas, 3 por povo: `TAREFA_ROUPAS.md`.
6. Retoques no mapa: postos de guarda e barracas.
7. Missões iniciais dos 11 nascimentos que faltam (só Brasa tem) e lua cheia a cada 8 dias. Lugares a escolher por nós: ruínas de Maré, cisterna de Areal, fogueira do Vale da Lua.
8. Teaser: `TAREFA_TEASER.md`.
9. Entrar no escuro: `TAREFA_ENTRAR_NO_ESCURO.md`.
10. Revisão dos ataques com armas: `TAREFA_REVISAO_ATAQUES.md`.

Fora da fila: propor uma lista curta de consequências, mais duras a cada reencarnação (reencarnar é ilimitado); ligar `Rebirth.renasce` à morte no modo ??? (hoje ninguém chama).

## Decisões que valem
- Só a capital mistura espécies; cada outra cidade tem uma. Fada e draco jogáveis só no Arcade.
- Golpe de arma: 6 quadros; corrida: 8; ogro e minotauro: 8 a 10, com a animação humana de referência.
- Ladrilho só dentro das muralhas de Tharion; pedra só em vila; terra fora.
- Interior, muralha, 25 corpos, goblins, morte dos esqueletos, machado, ogro e minotauro: aprovados.

## Falhas conhecidas nos testes
- Intermitentes: "npcs: ao se cruzarem não tremem"; "mina 6b"; "rendição: aceita, guarda escolta" e "escolta vai até a porta do quartel" (vistas uma vez, causa não achada).
- O erro de importação de `audio/world/chop.wav` é antigo: não sobrescrever.
