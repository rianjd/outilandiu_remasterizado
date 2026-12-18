# Prompt para a IA de NPCs: reduzir a quantidade de NPCs

Hoje existem 6988 NPCs em `data/npcs/`. Vilas pequenas têm mais de 700 moradores, e o jogo não comporta isso. As casas agora são construções de verdade, com vagas: chalé para 4 moradores e casarão para 6. Brasa tem 12 casas, ou seja, 52 vagas, e mesmo assim tem 506 NPCs.

## Meta por vila

| Vila | Hoje | Meta |
|---|---|---|
| brasa (cidade inicial, já tem casas) | 506 | **48 a 52** |
| mare, pedrafria, raiz, brisa, areal, limoeiro, forjapreta | cerca de 720 cada | **30 a 40** cada |
| vale, porto | 500 cada | **30 a 40** cada |
| porto_sal, vale_lua | 220 cada | **25 a 35** cada |

O total deve ficar em cerca de 400 NPCs. Quando as outras vilas ganharem casas, eu aviso as vagas de cada uma.

## Como cortar

1. **Nunca remova** os NPCs feitos à mão. Por exemplo, os 3 de `brasa.json`: `brasa_tome` e os outros do arquivo.
2. **Nunca remova** NPC citado em missão (`data/quests`), em tópico, em fala (`requires`, `npc`, `about`) ou em vínculo (`bonds`) de outro NPC que vai ficar. Se precisar remover, ajuste a referência.
3. Mantenha a variedade de papéis. Para cerca de 50 moradores em Brasa:

   | Papel | Quantidade |
   |---|---|
   | guarda | 6 |
   | mercador | 5 |
   | estalajadeiro | 3 |
   | ferreiro | 3 |
   | curandeiro | 3 |
   | lavrador | 8 |
   | pescador | 5 |
   | vidente | 1 |
   | aldeão | o resto |

   Nas vilas menores, mantenha a mesma proporção.
4. Prefira manter quem tem nome **único** na vila, e corte os nomes repetidos primeiro (hoje "Bramo" aparece 48 vezes).
5. Mantenha a variedade de espécies de cada vila.
6. Não mude o formato dos arquivos nem os campos dos NPCs que ficam (`id`, `places`, `look`…). O `id` de quem fica não pode mudar.
7. Atualize o `data/npcs/index.json`, se ele tiver contagens.

## Por que isso importa

- Cada NPC morto pelo jogador fica morto para sempre. Com poucos moradores, cada morte pesa.
- Cada NPC mora numa casa de verdade e entra pela porta. Com 500 moradores para 12 casas, dezenas entram na mesma porta.
- Com menos NPCs, você pode dar história, segredo e falas próprias para cada um (ver `ia_correcao_geral.md`, seção 7).

## Checklist

- [ ] Cada vila dentro da meta da tabela.
- [ ] Nenhum NPC feito à mão removido, e nenhuma referência quebrada (missões, tópicos, vínculos).
- [ ] Todo JSON válido.
