# Quem participou lembra que participou (28/12, branch `guarda`)

## Pronto
- Fatos `surrender`, `judged`, `escort_fled`, `expulso`, `crime_reported` gravam `data.papeis` = {id: vitima|escolta|juiz} (`NpcManager.papeis_de`, `Justice.gd`, `Forasteiros.gd`).
- Quem tem papel não repete o fato como notícia (`_deeds`, `_village_event`). `lembra` em `boatos.json` diz quais papéis guardam lembrança própria.
- Lembrança de hoje sai se peso >= `mesmo_dia` (3) e sem briga/escolta (`lembranca_de`). `caso` junta o episódio numa fala só; `magoa` = cumprimento frio no dia; `quita` = pena encerrada.
- Rival também diz o que viveu (`DialogueFlow._m_proprio`). Respostas de `acusacao` marcadas `guarda`.
- 7 falas `lemb_escolta_01`, `lemb_juiz_01`, `lemb_fuga_01`, `lemb_expulso_01`, `lemb_pago_01..03` em `bank_lembranca.json` (esperam OK do usuário).
- Crime de fora: ofício 1 em N por vila, arredondando para cima, ordem do hash do id (`WorldMemory._official`).
- Testes: `participou` e `crime_de_fora` em `tests/memoria_regras.gd` (parte `smoke-memoria`).

## A ver
- Não conferido jogando na tela. Save antigo: fatos sem `papeis` seguem como antes (a lembrança antiga de golpe já funciona).

## Testes (28/12)
`python3 -B tools/testes.py smoke-memoria smoke-npcs smoke-conversa smoke-missoes smoke-lacos smoke-povos smoke-povos-vida memoria`: 73/80/37/108/23/82/158 OK, 0 falhas. check_dialogos e check_dados TOTAL 0.
Armadilha: erro de sintaxe no teste aparece no testes.py só como "0 OK"; rodar a cena direto para ver a linha.
