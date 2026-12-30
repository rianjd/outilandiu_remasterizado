# Marcas "?" e "!" e favores que não chegavam (branch `marcas`)

Pronto. Regras: `docs/systems/FAVORES.md`. Nó `scripts/ui/Marcas.gd` + `data/ui/marcas.json`; a fala abre o
favor em `Favores.puxa` (chamado por `NpcManager.talk`). Opção "Marcas nos moradores" (`Settings.marcas`).

Comandos:
- `python3 -B tools/testes.py marcas favores chamada amanda mina teclas smoke-missoes smoke-npcs`
- Medida (jogo novo, 5 sementes, ~4 min): `res://tests/Marcas.tscn -- --saves-dir=<pasta> --medir`
- Foto (com janela): `... -- --saves-dir=<pasta> --foto=<arquivo.png>`

Sabido:
- Tomé vive na roça, a ~840 px da praça: o canteiro só se oferece a quem passa perto (dado, não erro).
- "Antes da chuva" só se oferece depois de o canteiro ter chegado uma vez.
- Carga de rua em espera segura as marcas "?" até ser atendida ou desistir; largada no chão não segura mais.
- A fala de abertura de quem mostra "?" é a `chama` do favor. Se soar mal parado, é texto do agente `historia`.
- Erro de script num teste corta a função sem falhar: `tests/marcas.gd` confere o total de checagens.

Falta: ver em jogo a corrida de longe e a conversa aberta pela marca; altura em ogro e chapéu alto.
