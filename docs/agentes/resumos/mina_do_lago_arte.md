# Arte da mina do lago (30/12, branch `capital`): lugar e pessoas APROVADOS; por dentro ESPERA O OK; nada ligado no jogo
Prévias: `previas/mina_lago/pessoas.png` e `lugar.png` (fotos do próprio jogo, com a arte posta por `tests/mina_lago_prova.gd`).
## Gente
- `look` de `visit_baltar`, `visit_rapaz_capa`, `visit_teodoro` e `visit_isaura` já em `data/world/events.json`. Rapaz e Teodoro têm o mesmo corpo, cabelo, pele e olhos: só mudam a capa e a cor da camisa.
- Camadas novas em `images/sprites/equip/` (célula do humano, todas as ações vivas; sem folha de queda em `morte/`): `capa_simples_dude`, `capa_principe_dude`, `xale_rainha_dude`, `aro_rainha_dude`. Refazer (~15 s): `.venv/bin/python -B tools/sprites/lago_gente.py [nome]`; prancha: `... previa <png>`.
- A camada é recortada para o cabelo do `look` (capas: `longo_m`; xale e aro: `longo`, com `vestido`). Trocou o cabelo, refazer.
- **Para `codigo`:** criar em `ItemConfig` as peças de arte `capa_simples`, `capa_principe`, `xale_rainha` (vaga armor, leve) e `aro_rainha` (vaga helmet, que não esconde o cabelo), fora da mochila, das lojas e do que cai; depois pôr `"equip"` no `look`. Baltar usa o que já existe: `"equip": {"armor": 115}` (gibão de couro). Sem isso, eles aparecem com a roupa de baixo. É o mesmo pedido do `xale_vermelho` da Amanda.
## Por dentro (prévia `previas/mina_lago/dentro.png`) e ajustes (`ajustes.png`)
- `tools/world/mina_lago_dentro.py` (subclasse de `mina_dentro.py`, ~2 min; Brasa não muda) grava `images/interior/mina_lago_*`; `previa <png>` monta a prancha. Sacos: `tools/world/mina_lago_sacos.py` (também na frente da mina); o carimbo do paço virou redondo, porque a torre solta parecia peça de xadrez.
- Rainha: pele pálida e olheira vão na folha `aro_rainha_dude` (a de cima de todas; `palidez()` em `lago_gente.py`), então ela precisa do aro vestido. Cabelo mais opaco no `look`.
- **Para `codigo`:** `MineInterior` e `MineLaje` têm o caminho fixo: receber o prefixo (`mina_` ou `mina_lago_`). Mesmo formato, 2560 x 1664, `mouth` [64, 51]. Nomes: `mina_lago_interior.json/.png`, `_brilho`, `_brilho_tocado`, `_pecas`, `_pecas_brilho`, `_pecas_tocado`, `_laje.json/.png`, `_laje_brilho`, `_fio`, `_fio_brilho`. Também trocar por mina: `BID`, `TOUCH_TAG` (aqui `totem_lago`), a flag da tocha. A laje fecha com `lago_mina_fechada`; o morcego marca `viu:mina_lago_morcego`.
- Pontos: os 12 dos dados (entrada, caixas, curva, ponte, descida, canto_no, galeria, corredor, topo, poco_leste, poco_oeste, fundo) mais `laje` e `represa`. A pé da boca a todos, conferido por script com o corpo do jogador. O totem usa `monolito.png` de Brasa no `fundo`.
- Volta opcional: depósito, poço leste, galeria (baú), topo, curva. Canal, represa e riacho barram o passo; passa-se na ponte de pedra (`ponte`) e na de tábua (poço oeste). A água é parada (sem animação).
- Dados (`historia`): `sacos_lago` pode usar `res://images/world/mina_lago/saco.png`; livro-caixa está na mesa em [2150, 944], ao lado do ponto `caixas`; a laje tem a coroa do velho rei talhada.
## Lugar
- `tools/world/mina_lago.py` (subclasse da mina de Brasa, `mina_fora.py`): sem argumento grava `images/world/mina_lago/` no mesmo formato de `images/world/mina` (`mina_chao.png`, `pecas_aberta/selada`, `mina.json` com `origin`, `hole`, `clear`, `solid`, `lamp`, `stain_rect`, `corrego`); `<png> [selada]` só mostra. Em `mina_fora.py` só entrou `faixa` (o desenho de Brasa não muda).
- Os 326 pedaços de cada versão (`pecas_*`) NÃO estão no commit: rodar `mina_lago.py` (5 s) e `--import` depois do OK.
- Carga (caixotes, sacos, carroça) é parte da mesma arte, com o selo da torre do paço. Marcas de roda e pó são véus com alfa: pegam a cor do chão.
- Mancha: `mancha_lago.png` é a máscara do shader do chão. Novo em `ground.gdshaderinc`: `stain_cinza` (0 = Brasa, padrão; 1 = pó cinza).
- `mina_lago.py mundo` escreve o córrego em `world_data/continent/water.bin` SÓ para a foto; depois, `git checkout -- world_data`.
- **Para `codigo`:** (1) `gen_continent.py` grava o córrego (`corrego`, meia largura 11 a 44 px), a colisão `solid` e limpa árvores em `clear` e a 60 px do córrego; (2) `MineSite` hoje só conhece uma mina: receber a pasta; (3) o shader tem uma mancha só: trocar máscara, `stain_rect` e `stain_cinza` pela mina mais perto (ficam a ~10 mil px uma da outra); (4) `lago_mina_fechada`: peças `selada` e mancha a zero.
## Posições conferidas no mapa (offset de Tharion [37448, 27688])
As estimadas da mina e do córrego caíam **no meio do lago**. Trocar em `mina_do_lago.json` (agente `historia`) e em `events.json`:
| o quê | estimada | certa |
|---|---|---|
| boca da mina | [3000, -262] | [4330, -540], margem leste; parar em [4330, -510] |
| gatilho | [3000, -252] | [4330, -500], raio 200 |
| bilhete | [2954, -254] | [4270, -500] |
| córrego (foz) | [2900, -80] | água [3888, -411]; em pé, ao sul, [3928, -331] |
| lago | [2760, 120] (beira) | [2760, 140], margem sul; a mancha chega fraca aqui |
| praça | [0, 56] | serve |
| Baltar | [-140, 40] (parede) | [-330, 130], na frente do paço |
| rapaz | [180, 90] (encostado) | [180, 110] |
| Teodoro | [60, -220] (parede) | [40, -344], jardim do paço |
| Isaura | [-20, -240] (beco) | [-80, -344], jardim |
- Terra livre e alcançável a pé desde a praça, por script (`world_data`, sem contar móveis e plantas). Não há encosta no relevo a leste: o morro é da própria arte.
## Não deu certo
- Cabelo `grisalho` do jogo no humano: o brilho sai esverdeado. Os dois usam `hair` em RGB.
- `cacheado` no príncipe parecia turbante; coque com aro parecia chapéu.
- `mina_fora.py` sozinho quebra hoje em `batido` (`gasto` começa em None desde uma mudança em `pontos.py`); aqui usa o de `Ponto`.
