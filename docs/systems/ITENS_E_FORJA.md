# Itens, troca e forja (desenho aprovado em 28/12/2026)
Só desenho: nada disto está no jogo. Números são ponto de partida, ajustáveis por dado. Depende do nível do mundo (`TAREFA_NIVEIS.md`).
## 1. O ciclo
1. **Caçar:** o bicho solta o que tem no corpo; mais forte, coisa melhor.
2. **Juntar:** comum se acumula; peça especial aparece de vez em quando.
3. **Trocar:** vender o que sobra, buscar o que falta com quem tem.
4. **Forjar:** levar as peças ao ferreiro certo, que sabe o que os outros não sabem.
5. **Caçar mais longe:** com a peça nova, encarar o que antes matava.
## 2. Famílias e variações
Cinco tipos: **comum** (cai), **trabalhada** (só se faz), **do Éter** e **perfeita** (só se acham), **do Caos** (criatura corrompida).

| Família (item de hoje) | Comum | Trabalhada | Do Éter | Perfeita | Do Caos |
|---|---|---|---|---|---|
| Couro | Couro | Couro curtido | Couro de orvalho | Couro sem furo | Couro encruado |
| Chifre | Chifre | Chifre refinado | Chifre do Éter | Chifre perfeito | Chifre retorcido |
| Osso | Osso | Osso alvejado | Osso que canta | Osso maciço | Osso preto |
| Ferro (minério) | Minério de ferro | Ferro batido | Ferro sereno | Veio puro | Ferro azedo |
| Madeira | Madeira | Madeira curada | Madeira que brota | Cerne | Lenha-breu |
| Lã (tecido) | Lã | Fio fiado | Lã de névoa | Velo inteiro | (ainda sem bicho) |
| Pena | Pena | Pena aparada | Pena que não assenta | Pena-mestra | (ainda sem bicho) |
| Gosma (veneno) | Gosma | Peçonha coada | Gosma clara | Bolsa inteira | Fel |

Sem variação: comida, sementes, moedas, pedra, carvão. Partes próprias de criatura (espinho, cristal de urso, fio de luz...) seguem como itens únicos e entram na forja como **tempero** (um efeito a mais).
## 3. O que cada uma faz
A peça **principal** do equipamento decide o efeito; o resto é material comum. Uma principal e no máximo um tempero.
Regra geral: **trabalhada** dá mais do que o item já dá (+30%); **perfeita** dá muito (+60%) e não cobra nada; **Éter** e **Caos** mudam o jeito de usar.

| Família | Do Éter faz | Do Caos faz | Preço do Caos |
|---|---|---|---|
| Couro | o frio e o veneno pegam menos | apara muito mais | você anda mais devagar |
| Chifre | o golpe empurra mais longe | bate muito mais forte | cada golpe recebido também dói mais |
| Osso | o feitiço volta mais cedo | devolve um pouco de vida ao matar | a comida enche a metade |
| Ferro | peça pesada vira leve | fura defesa | às vezes corta a sua própria mão |
| Madeira | cajado e arco ganham magia | magia muito mais forte | canalizar gasta vida |
| Lã | recupera vida parado | - | - |
| Pena | flecha vai mais longe, passo mais leve | - | - |
| Gosma | a arma deixa o alvo lento | veneno forte na lâmina | morador nota o cheiro e cobra mais |

Ninguém explica por quê. O jogador vê o efeito e, no Caos, só descobre o preço usando.
## 4. De onde vem
Chance **por peça que já cairia** (a tabela de `drops.json` continua valendo; fogo ainda queima o couro).

| Variação | Quem solta | Chance | Peças que caem até sair uma |
|---|---|---|---|
| Comum | qualquer um | o resto | 1 |
| Trabalhada | ninguém: ferreiro, 4 comuns + trabalho | - | 4 comuns |
| Do Éter | bicho nv 10+ em lugar calmo (longe de fenda); árvore de lá | 3%; nv 25+ 6% | ~33; ~17 |
| Perfeita | bicho ou árvore nv 20+ | 1%; nv 35+ 2% | ~100; ~50 |
| Do Caos | criatura corrompida; árvore maldita; besouro (ferro) | nv 1-14 10%; 15-34 20%; 35+ 30% | ~10; ~5; ~3 |

Corrompidos de hoje: javali, urso, jacaré (couro), sapo e aranha (fel). Osso preto de esqueleto e chifre retorcido de minotauro são proposta.
Sem azar infinito: depois do dobro da média sem sair, a próxima peça sai na variação (só Éter e perfeita).
## 5. A forja
1. **Falar:** o ferreiro diz o que faz por alto, nunca a lista. "Couro? Curto. Não hoje, que a tina tá cheia."
2. **Mostrar:** o jogador põe a peça principal (e o tempero) no balcão. Ele reage: faz, não sabe, não quer, ou dá uma pista de quem sabe.
3. **Acertar:** ele diz o que falta e o preço em moedas. Relação boa baixa o preço; ruim, ele recusa o Caos e a perfeita.
4. **Esperar:** trabalhada fica pronta na hora; equipamento, no dia seguinte do jogo.
5. **Buscar:** quase sempre sai certo. Pode sair **falhada** (receita tentada no escuro, ou ferreiro que não gosta de você): perdem-se os materiais comuns e metade das moedas. Do Éter, perfeita, do Caos e tempero **sempre voltam**.

**Exemplo nv 5, gibão de couro curtido (Vila Brasa)**
- Caça: javalis e veados comuns; 8 couros saem em uns 10 bichos.
- Balcão: "Cru desse jeito não visto nem em porco. Traz quatro, eu curto um." Faz 2 curtidos (4 moedas cada).
- Gibão: 2 couros curtidos + 20 moedas. "Amanhã. Não mexe enquanto tá úmido."
- Resultado: Gibão de couro curtido, defesa 4 em vez de 3.

**Exemplo nv 30, gibão de couro encruado (Forte Rubro, Brak)**
- Caça: ursos de cristal nv 30; 2 couros encruados em uns 10 ursos, e o cristal sai junto. 8 couros comuns viram 2 curtidos.
- Balcão: "Isso aí ainda tá duro de um jeito que couro não fica. Eu costuro. Vestir é com você."
- Gibão: 2 encruados (principal) + 1 cristal de urso (tempero) + 2 curtidos + 90 moedas.
- Resultado: defesa 7; o cristal dá um brilho fraco no escuro; o passo fica mais lento. Ninguém avisou.
- Se tivesse ido a um ferreiro de Brasa: "Nessa bigorna, não." e a indicação de Forte Rubro, se ele gostar de você.
## 6. O que só cada ferreiro sabe
Todos fazem o básico (trabalhar couro e ferro, itens de loja). Cada um tem **uma** coisa só dele.

| Cidade (povo) | Só ali | Cidade (povo) | Só ali |
|---|---|---|---|
| Vila Brasa (humanos) | consertar peça falhada, devolvendo metade dos comuns | Limoeiro (âmbaros) | gosma em lâmina sem estragar o fio |
| Nerath (anões) | veio puro em armadura pesada | Porto do Sal (salinos) | ferro que não enferruja; compra Caos de navio |
| Velmora (magos) | pôr tempero em cajado e chapéu | Ravendell (cinzentos) | osso: alvejar, encaixar |
| Coração da Floresta (fadas) | madeira que brota; não aceita ferro | Cidade das Cinzas (ignaris) | ferro azedo |
| Drakthar (dracos) | forjar com brasa viva | Pedrafria (glacianis) | forro de lã contra o frio |
| Tharion (três forjas) | trocar o tempero de uma peça pronta | Vale da Lua (lunaris) | couro de orvalho e ferro sereno, só de noite |
| Vila Maré (ribeirinhos) | couro de jacaré que não encharca | Vila Brisa (verdanos) | fio fiado e roupa leve |
| Fortaleza Boreal (vultaris) | pena em arco e flecha | Forjapreta (ferrugens) | ferro batido com menos material (3 em vez de 4) |
| Vila Raiz (musgaris) | madeira curada e raiz viva | Kragdor (marechais) | escudo e elmo de duas principais iguais |
| Areal (cauris) | vidro de escorpião em lâmina | Azhara (sibilantes) | fel e peçonha coada |
| Forte Rubro (feranos) | couro encruado e chifre retorcido |  |  |
## 7. Troca
Preço sobre o da peça comum: trabalhada 6x, Éter 10x, perfeita 25x, Caos 8x. Vende pelo valor, compram pela metade, como hoje.
- **Mercador:** leva tudo que é comum; paga mal pelo resto ("não sei o que é isso").
- **Ferreiro:** ferro, carvão, osso, couro. **Alfaiate:** couro, lã, pena. **Curandeira:** peçonha coada.
- **Loja de magia:** peças do Éter e, às escondidas, do Caos. **Gente comum:** recusa o Caos.
- **Viajantes (Brennans):** trocam peça por peça, sem moeda; o que trazem muda a cada dia de jogo. É o caminho para quem não quer viajar ou teve azar.
- **Morador com precisão:** pede uma variação certa e paga em favor, pista ou relação.
## 8. Descobrir receita
Três jeitos: **conversa** (um comentário de passagem), **tentativa** (pôr no balcão) e **ver** (peça em guarda, viajante, casa abandonada).
Fica anotado no diário, sem lista nem lacunas: só o que o jogador já fez ou ouviu, do jeito que ouviu. "Brak costurou couro duro com cristal." O que só se ouviu pode estar errado.
## 9. O que o mundo lembra
- `PlayerLog`: achou variação (qual, onde, nível); troca (com quem, o quê); forja (ferreiro, peça, deu certo ou não); receita aprendida.
- `WorldMemory`: primeira peça perfeita de cada família; quem forjou o quê; vila que viu o jogador vestido de Caos.
- **Reações ao Caos:** um comenta baixo, mãe puxa a criança, guarda pergunta onde arranjou, curandeira olha a pele; vendedor desconfiado cobra mais; fadas se afastam. Feranos e Salinos ligam menos. Tirar a peça encerra, mas quem viu lembra uns dias.
## 10. O que há e o que falta
**Há:** drops por criatura, fogo que queima couro, preços e lojas, equipamento em 4 espaços, ferreiro nas cidades, relação, `PlayerLog` e `WorldMemory`.
Mochila e save guardam só `{número do item: quantidade}`; a chave passa a aceitar `tipo:variação`, e save antigo vira "comum".
Etapas, uma por agente:
1. Variação na mochila, no equipado e no save (`codigo`).
2. Tabela de variações por item, em dado, com nome e preço (`codigo`).
3. Queda por nível, lugar e corrupção, com teste das médias (`codigo`).
4. Ícones das variações (`arte`, com prévia).
5. Forja: peça trabalhada (`codigo`). 6. Forja: equipamento, tempero e efeitos (`codigo`). 7. Preços do Caos (`codigo`).
8. O que cada cidade sabe e as falas dos ferreiros (`historia`). 9. Troca com viajantes e pedidos (`codigo` + `historia`).
10. Diário, registro e reações (`codigo` + `historia`).
## 11. Decidido (o usuário aprovou as cinco recomendações)
1. **Fada e outros que não vestem nada: o que fazem com a forja?** Recomendo: na primeira versão caçam e trocam; peça própria deles fica para depois.
2. **Peça especial pode se perder na forja?** Recomendo: nunca; só os comuns e as moedas.
3. **Dá para desmontar equipamento?** Recomendo: sim, volta a principal; comuns e moedas se perdem.
4. **O preço do Caos piora com o tempo?** Recomendo: não nesta versão; preço fixo mais a reação das pessoas.
5. **Proteção contra azar (seção 4)?** Recomendo: sim, sem avisar o jogador.
