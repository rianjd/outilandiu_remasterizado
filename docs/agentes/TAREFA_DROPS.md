# DROPS LÓGICOS EM TUDO NO JOGO (usuário, 2026-12-25)
**Quem faz (25/12):** `codigo`: levantamento, proposta com a prancha montada de ícones prontos, tabela, itens e testes. `arte`: só os ícones das partes do Fluxo, se faltarem. `historia`: comentários de NPC. Coordenador: confere se cada drop faz sentido antes de mostrar.
Pedido: "criar agente para drops, para melhorar o drop de tudo no jogo para ser mais lógico".
Leia antes: `REGRAS.md`, `docs/ARTE.md`, `docs/systems/CRIATURAS.md`, `data/world/carga.json` (peso dos itens) e o fim de `scenes/world/World.gd` (parte "Drops").

## Como está hoje
- Cada inimigo solta sempre **um** item fixo (`drop_item_id` em `data/world/criaturas.json`): quase todos soltam couro, até escorpião de vidro, sapo e salamandra.
- 15% das vezes cai junto um equipamento **sorteado de uma lista geral** (`GEAR_DROPS`), que o jogador ainda não tem: um goblin pode soltar um cajado de cristal.
- Toda árvore solta 2 madeiras, seja qual for a espécie.
- Não existe carne. O jogo só tem uns 25 itens comuns, mas há dezenas de ícones prontos e sem uso em `images/items/icons/` (carne, coxa, bife, frango, cada um cru e assado; chifres, pena, lã, ovo, gosma, cristal, pedra, minérios, lingotes, graveto, pinha, bolota, maçã, folha seca, fungo, crânio, corda, tecido, moedas...).

## A lógica
**Cai o que a coisa tinha.** Quem olha para o bicho, a pessoa ou a planta adivinha o que vai sair.
1. **Corpo:** bicho dá carne, couro, osso, pena, chifre, presa, conforme o corpo e o tamanho (urso dá mais que javali). Esqueleto dá osso, nunca carne.
2. **Equipamento:** só cai arma ou armadura que aquele inimigo **usa ou carregaria** (goblin, adaga velha e bugiganga; esqueleto guerreiro, a espada dele). Bicho não solta equipamento. Acaba o "sorteia o que falta ao jogador".
3. **Criatura do Fluxo:** além do comum, uma parte marcada pelo Fluxo que só ela tem (espinho do javali, vidro do escorpião, cristal do urso, brasa da salamandra, bolha do sapo). É material para a tarefa futura de armas e armaduras; não crie receitas agora.
4. **Como morreu** pode mudar o que sobra, se ficar simples: queimado dá carne já assada e estraga o couro.
5. **Plantas e pedras:** cada árvore dá a sua madeira em quantidade do tamanho dela, e às vezes o que é dela (pinha, bolota, maçã, resina, graveto). Olhe tudo que já se quebra, corta ou colhe no mundo.
6. **Gente:** o que um morador, guarda ou ladrão morto deixa segue o que ele tinha (o jogo já sabe ofício e itens). Pegar de morto é visto e comentado: veja como a matriz trata roubo e túmulo hoje, e não invente punição nova.
7. **Raridade honesta:** o comum sai sempre ou quase; o raro é parte do corpo, não prêmio aleatório. Menos lixo no chão: dois ou três itens por vez, no máximo.

## Regras
- **Dado, não código:** uma tabela só (`data/world/drops.json`: quem, item, chance, quantidade de/até, condição). `drop_item_id`, `GEAR_DROPS` e `WOOD_DROPS` saem do código. `tools/check_dados.py` confere que todo item e todo dono existem e que nada ficou sem linha.
- **Carne:** crua e assada. Comer, assar na fogueira, vender e pesar seguem o caminho que o peixe já faz (`PEIXE`, `PEIXE_ASSADO`). Crua enche pouco.
- **Nada pode travar:** todo item pedido por missão, pedido de morador, plantio ou loja continua conseguível. Liste quais dependem de drop e de onde passam a vir. Equipamento que só caía na lista geral precisa de outra origem lógica.
- **Saves antigos** continuam abrindo; número de item existente não muda.
- **Log e matriz primeiro:** antes de fazer, escreva o que cada mecânica grava em `PlayerLog` e `WorldMemory` e como os NPCs reagem (caça em terra ferana já existe).
- Falas novas são da outra IA: deixe o gancho e a lista do que falta, não escreva banco de falas.
- Ícone: use os prontos. Só desenhe se faltar mesmo (partes do Fluxo), recortando da folha do próprio bicho, em `images/items/icons/`. Skill codixel não entra em ícone.

## APROVADO em 25/12 ("drops está ótimo")
Tabela: `C:/Users/rianj/.cache/outilandiu-agentes/previas/drops/drops_proposta.json`, com as duas pranchas ao lado. Entra junto: **comer** (enche a fome) e **assar na fogueira**; **saquear morador morto** (até 2 coisas; é roubo se alguém vê, sem punição nova). Fica para depois: leite, ovo e lã com o bicho vivo, junto dos animais de fazenda. Faltam 15 ícones (leite e partes do Fluxo), do agente `arte`; até lá, o item sem ícone não cai.
Pontos da proposta: goblin e esqueleto soltam conforme o desenho sorteado; material novo precisa de preço e de quem compre (`ShopConfig`); queimado depende de o golpe final dizer que foi fogo.

## Etapas
1. **Proposta, sem mexer no jogo:** uma prancha PNG que o usuário entenda de relance: cada dono (bicho, monstro, árvore, pedra, gente) com o desenho dele e os ícones do que solta, chance e quantidade em português simples. Junto, um arquivo curto com o que muda, o que depende de drop e as dúvidas de verdade (no máximo 3). **PARE para o OK do usuário.**
2. Depois do OK: tabela, itens, carne, código e testes (`tests/DropsRegras.tscn`): todo dono solta só o que está na tabela, as chances batem em muitas rodadas, nada pedido por missão ficou sem origem. GIF curto do jogo real: caçar, cortar e saquear. **PARE de novo.**

## Etapa 2 na `main` em 25/12 (feitos os itens 1 e 2)
Revisada pelo coordenador; GIF `previas/drops/drops_jogo.gif`, esperando o OK do usuário. Falta, para o `codigo`:
1. **Coisa de morador morto não se pega só de encostar.** Hoje o item no chão entra na mochila ao passar por cima, e isso conta como roubo sem querer. Com `de` preenchido, só pega com Espaço ("Pegar"), com teste.
2. Trazer a `main` para a branch, rodar de novo `DropsRegras`, `CriaturasRegras` (falha antiga: "caçar não é matar monstro" só passa com `QUAL=caca`, porque o diário das partes anteriores não é limpo; limpar no teste) e Smoke.
3. Os 15 ícones (`arte`): leite e as 14 partes do Fluxo. Sem ícone, o item não cai.
4. Falas (`historia`), sem pressa: quem vê o saque de um morto, o parente que descobre, o comerciante que compra parte do Fluxo, quem vê o jogador assar na casa dos outros.
5. Peso de item não existe no jogo e não foi inventado. Falta pôr fogueiras no mapa: ao ar livre só há a do clã.
