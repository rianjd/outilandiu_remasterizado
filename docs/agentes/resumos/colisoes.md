# Colisões (28/12)
Feito: y-sort das ruínas em fileiras de 4 px (ruinas.ORDEM = pegada.PASSO; pontos.py e rocha.py usam a mesma);
`ruinas._fatias` conta a pedra que acaba até uma fiada acima; `tharion._fatias` não junta pés com degrau maior que o corpo.
`SO=` de tests/colisoes.gd aceita folha ou peça (`SO=tharion:`, `SO=ruinas/fazenda_34`).
Resultado: colisoes 40 -> 6 (coberto 5, parede 1); na rodada via testes.py saiu também 1 `preso`, na direta não.
Sobram:
- ruinas fazenda_06, fazenda_34, ruina_102 (coberto): vão entre duas pedras, a de trás cobre com razão; o teste
  liga a parte da fileira de trás à pedra da frente porque o fundo do desenho coincide (±6 px).
- tharion wall_00, wall_48 (coberto, 2 pontos) e wall_53 (parede): não investigados a fundo.
Pendente: decidir o `parede` quando o pé da fatia está escondido por outra peça (teste descarta o desenho: |base - sort| > 16).
Não deu certo: fileira de 16 ou 8 px (sempre troca coberto por por_cima); baixar o sort até o fim do desenho
na muralha (20 `atravessa` novos).
Atenção: gen_continent.py apaga os .import das ruínas e acrescenta 4 peças de cova_ravendell em pegadas.json
(já faltavam antes): `git checkout` nos dois. Mais sprites por ruína (partes ~6 mil -> ~24 mil no total); FPS não medido.
