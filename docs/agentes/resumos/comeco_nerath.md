# Começo de Nerath: "A batida que não soou" (escrito em 01/01/2027, não testado no jogo)

## Pronto
- `data/quests/comeco_nerath.json` (12 nós, 50 tópicos); id em `_ativas.json`; 17 fatos `nerath_*` em `facts.json`; 4 curiosidades `nerath_*` em `descobertas.json`.
- `check_dialogos.py` = 0; `check_dados.py` só os 3 avisos conhecidos. Godot e `tools/testes.py` NÃO rodados.
- Passos: bigorna | longe -> capital (Helga avisa, depois pergunta) -> aviso -> vespera -> viagem (Rurik fora 48 h) -> volta -> conta -> pago_moeda | pago_pedra; ou recusa -> ficou.
- Conta: 30 moedas com Durgan, ou 3 serviços de 8 s na pedreira. A missão só fecha pagando; `can_abandon` false para a dívida não sumir.
- Voltas: devendo, Brunna 1 dia e Marnik 3. Assinou: Brunna 1, Rurik 2, Granna e Helga 3. Ficou: Rurik e Marnik 1, Brunna e Helga 2, Granna 3.

## Para o agente de código ligar (regras gerais, por dado)
- `player_village` em `env_for`/`DialogueRules` (existe em outra cópia): sem ela a condição pode ser ignorada ou barrar tudo.
- Som da batida de noite: ponto `bigorna_noite`/`bigorna_madru` só tem `say`. Menor regra: campo opcional `"som": "<wav>"` no ponto de interação, tocado junto do `say` (e em `bigorna_bater`).
- Anéis de pó: o ponto já usa `peca`; menor regra: campo `"fx": "<efeito>"` no ponto, reaproveitando o pó existente em 2 ou 3 anéis. Hoje só o texto conta.
- `peca: "bigorna_antiga"` deve TROCAR o desenho da bigorna da praça (móvel `bigorna` de `ruas.json`, centro), não pôr outra. Ninguém lê `peca` ainda.
- Posições `places.bigorna/giz/livro/pedreira` (off de `nerath`) são chutadas: conferir em cima da bigorna real, atrás da casa `nerath_b06`, e chão livre.
- Conferir: agenda `away` no nó viagem (sai entre 4h e 5h30 sem sumir na tela); `watch` com `quest_obj` de 3 objetivos; tópico pago depois da escolha.
- `Rebirth`: limpar `comeco_*`, missão `done` e a flag `comeco_nerath_deve`. Testes: incluir em chamada/marcas/smoke-missoes.

## Propostas de fato novo (a confirmar)
- O líder Durgan guarda o livro de nomes e cobra a conta por Helga.

## Não precisa reler
`comeco_mare.json`, `comeco_brasa.json`. O JSON saiu de um script temporário: edite o JSON direto.
