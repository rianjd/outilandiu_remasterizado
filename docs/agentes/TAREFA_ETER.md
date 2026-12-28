# ÉTER E CAOS no lugar de "Fluxo" (usuário, 2026-12-28)
**Quem faz:** `historia` (textos do jogo e bíblia), depois `apoio` (documentos técnicos). **Quando:** depois de juntar Ravendell (os dois mexem em `assuntos.json` e `descobertas.json`).

## O que é dele
- "éter, magia originária (quintessência)"; usar é a **canalização do éter**.
- "alguns chamam de energia mágica, magia, bruxaria".
- "caos: magia corrompida que surgiu na ruptura".
- "caos é arte das trevas, está presente dentro do éter, uma criatura não preparada para receber o éter pode acabar incorporando o caos (é o que acontece com os animais)".

## Como aplicar (proposta do coordenador, ajustada ao que ele disse)
1. **Éter**: a força de origem. Magos, fadas, elementos, feitiços, lugares calmos, "do Éter" nos itens. Usar feitiço = canalizar.
2. **Quem diz o quê:** gente comum diz "magia", "energia mágica"; desconfiado ou com medo diz "bruxaria"; estudioso, mago e povo antigo dizem "Éter". O jogador só passa a dizer Éter depois de descobrir o nome (a trilha de hoje, sem mudar a mecânica). "Caos" é nome mais raro e dito baixo.
3. **Caos**: a arte das trevas. Não é outra força: está dentro do Éter. Quem recebe o Éter sem estar preparado pode incorporar o Caos; foi assim que animais viraram as criaturas estranhas (sapo de fogo, escorpião de vidro, urso de cristal). Povos que nascem com o Éter (magos, fadas) estão preparados; feiticeiro que abusa ou aprendiz sem preparo corre o risco (febre e fissuras do draco). A trevas proibida de `TAREFA_MAGIAS.md` é magia do Caos. Fendas e a mancha no rio de Brasa: lugar onde ele aparece.
4. Isso é a verdade do mundo, para quem escreve. **No jogo ninguém sabe tudo**: cada um conta um pedaço, muitas vezes errado, e o jogador junta. De onde veio a Ruptura continua sem resposta.

## Fazer
- Não é troca cega de palavra: cada frase vira Éter, Caos ou "magia/bruxaria" conforme quem fala e do que fala. Reescrever as que brincam com correr ou fluir. "A Fenda do Fluxo" pede título novo.
- Texto do jogo: 15 arquivos em `data/` (quase tudo em `data/dialogue/fluxo.json`) e 2 textos em `.gd`. Bíblia: `docs/lore/`.
- **Não mudar** id, nome de arquivo, chave ou flag (`fluxo_descoberto`, `main_fenda_fluxo`, `medo.fluxo`...): save antigo e código dependem deles. Uma linha em `docs/lore` explica que `fluxo` no código = Éter/Caos.
- `tools/check_dialogos.py` ganha a conferência: nenhum texto que o jogador lê contém "Fluxo".
- Entregar 12 frases antes e depois, para ele aprovar.
