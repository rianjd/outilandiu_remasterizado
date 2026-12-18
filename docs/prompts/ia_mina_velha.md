# Mina velha (sombras_mina): o local agora existe no mapa

O código e a arte já estão prontos. Falta ajustar os dados da missão e escrever o conteúdo. Não mexa em código.

## 1. Posições (data/quests/sombras_mina.json)
O ponto antigo (16476, 8364) cai em cima do rio. A mina fica na margem leste:

| Lugar | x | y |
|---|---|---|
| Boca da mina (entrada) | 16756 | 8584 |
| Centro do monte | 16754 | 8480 |

Troque para a boca da mina (16756, 8584) em quatro lugares:
- `triggers[0].reach`;
- `facts[0].map`;
- `nodes.investigar_mina.places.mina`;
- os `place` dos goblins e do `portao_mina`.

Para lugares dentro da mina, use places dentro do interior. O interior ainda vai ser feito; vou passar as coordenadas.

## 2. Mancha no rio (já funciona no jogo)
Da mina sai uma sujeira escura e fina que desce o rio até Brasa e some aos poucos lá dentro.
- O jogo some com a mancha **só** se a missão terminar no nó `mina_selada`.
- Se terminar em `mina_vendida` (seguiu com Osvaldo) ou em qualquer outro fim, a mancha fica para sempre.
- Use isso na história: é a prova visível de que algo sai da mina pelo rio.

Falta criar na missão uma ação de **fechar a mina** que leve a `mina_selada`. Pode ser um `interact` no lugar `mina`, com o rótulo "Fechar a entrada", disponível em `decidir_mina` ou depois de entregar a prova a Doran. Quando a missão termina em `mina_selada`, o jogo troca sozinho a entrada pela versão tapada de entulho.

## 3. Falas (data/dialogue)
Nova chave de contexto: `river_stained` (bool). Vale `true` para moradores de Brasa enquanto a mina não for fechada.
- Escreva falas com a condição `river_stained`: água escura no rio, peixe sumindo, roupa lavada saindo cinza, criança proibida de nadar, e quem desconfia da mina.
- Escreva também falas com `!river_stained`, para depois que a mina for fechada: alívio, a água clareando.
- Se a mina foi vendida a Osvaldo, a mancha fica, e as falas de `river_stained` continuam valendo para sempre. Algumas podem culpar quem deixou isso acontecer, sem saber que foi o jogador.

## 4. Enredo (mínimo de 15 minutos), no formato novo: docs/prompts/ia_formato_v3.md
Veja também docs/prompts/ia_missoes_v2.md.

### Caminho aberto
- Brida diz para ficar de olho em Osvaldo **se eu quiser**. Ela não manda seguir.
- O objetivo é só **"Investigue a mina e Osvaldo"**, sem passo a passo.

### Osvaldo tem agenda (`schedules`)
- De dia fica na loja.
- À noite (por exemplo das 21h às 24h, `secret: true`) vai à boca da mina, entra e encontra um **mercador desconhecido, meio pirata**. Crie esse NPC em data/npcs; ele fica `away` fora da cena.
- Lá dentro eles conversam em balões (`convos`): o acordo, o pó, o rio, o porto.
- O jogador pode:
  - **intervir**: falar com eles ou atacar;
  - **esperar** os dois saírem e explorar a mina vazia;
  - ser **notado**: o `on_spotted` leva a um ramo próprio, em que Osvaldo nega, foge ou ameaça.

### Outros caminhos para descobrir a mesma coisa
- **Notas**:
  - o caderno de Osvaldo dentro da casa dele (`building: "home:contrabandista"`), com horários e encontros. Se ele não estiver em casa, o jogador entra e lê;
  - um recibo ou carta do pirata dentro da mina;
  - um diário antigo de quem cavou a passagem.
- **Pensamentos** (`notices`):
  - a luz na boca da mina à noite: "Parece que tem uma luz vindo daqui...";
  - pegadas recentes;
  - o cheiro do pó perto do rio.
- **Fofoca**: NPCs que viram Osvaldo saindo à noite.

### Dentro da mina
- Explorar por dentro. Eu passo as coordenadas do interior quando ele estiver pronto; até lá, deixe `place` com nomes, por exemplo `galeria`, `camara`, `veio`.
- Um NPC lá dentro conta a história: quem cavou a passagem, para que serve, e a ligação dela com o rio e o porto.

### Fins
Todos os fins continuam valendo. `mina_selada` limpa o rio.
