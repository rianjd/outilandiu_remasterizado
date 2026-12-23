# Teaser: passo a passo para refazer ou ajustar

Aprovado em 2026-12-23 ("teaser ficou legal"). São 29,6 s, gravados do jogo de verdade e montados na batida da música.

| arquivo | o que faz |
|---|---|
| `tests/teaser.gd` | as tomadas: lugar, espécie, arma, hora, golpe, câmera, tremida, câmera lenta |
| `tests/Teaser.tscn` | a cena que o Godot abre para gravar (só carrega o `teaser.gd`) |
| `tests/teaser.py` | os comandos (gravar, montar, conferir) e a montagem: ordem, textos, clarão, varrida, zoom, música, título |

O vídeo e as gravações **não vão para o git** (são grandes). Na máquina onde ele foi feito, o aprovado está em
`C:/Users/rianj/.cache/outilandiu-agentes/previas/teaser/versoes/teaser_aprovado.mp4` e as gravações em `previas/teaser/tomadas/` (uns 900 MB).
Em outra máquina, sem essa pasta, grave tudo de novo pela seção 1.

## 1. Refazer do zero
Rode na raiz do projeto. Os tempos são os medidos num notebook com RTX 3070 Ti.

**Antes de tudo, uma vez por máquina:**
- Python 3 com `numpy` e `pillow`; Godot 4.6.3; qualquer ffmpeg.
- Diga onde estão os programas. No Git Bash:
  ```bash
  export GODOT="C:/Users/rianj/Godot/Godot_v4.6.3-stable_win64_console.exe"
  export FFMPEG="C:/Program Files/Virtual Desktop Streamer/ffmpeg.exe"
  ```
  No PowerShell é `$env:GODOT = "..."`. Também dá para passar em cada comando: `--godot`, `--ffmpeg`. Se `godot` e `ffmpeg` já estão no PATH, não precisa de nada.
- Cópia nova do projeto (sem a pasta `.godot`): importe uma vez com `"$GODOT" --headless --path . --import`. Demora; não foi medido.

**Os três passos** (`<pasta>` é qualquer pasta fora do projeto, por exemplo `../previas/teaser/tomadas`):

| passo | comando | tempo |
|---|---|---|
| 1. gravar | `python tests/teaser.py grava <pasta>` | 1 min |
| 2. montar | `python tests/teaser.py monta <pasta> teste.mp4` | 3 min |
| 3. conferir | `python tests/teaser.py confere teste.mp4 teaser_aprovado.mp4` | 10 s |

1. **Gravar** abre 3 Godot ao mesmo tempo (`--processos 1` numa máquina fraca), em janelas fora da tela que não roubam o foco. No fim lista as tomadas e o quadro de cada golpe, e avisa `FORA DA BATIDA` ou `FALHOU`.
2. **Montar** diz qual encoder usou. A escolha é automática: placa NVIDIA (`h264_nvenc`), depois `libx264`, depois o do Windows (`h264_mf`). Para forçar um: `--encoder libx264`.
3. **Conferir** mede duração, atraso do som e em que quadro cada corte caiu. O segundo vídeo é opcional: compara os dois e dá uma nota de diferença por tomada (`<<<` = olhe essa; é o esperado na que você mudou). Sem mudar nada, `conversa` e `fim` já dão 5 e 7: o balão fica uns px mais alto e o arco da lua atrás do título sai mais apagado. Gera duas folhas ao lado do vídeo, que têm de ser **olhadas**:
   - `teste_quadros.jpg`: um quadro a cada 0,5 s;
   - `teste_cortes.jpg`: os quadros vizinhos de cada corte da abertura (o jogador não pode pular).

**Sobre o `override.cfg`:** o filme do Godot sai do tamanho da janela do projeto (900x700), então a gravação precisa de um `override.cfg` com 2560x1440. O `teaser.py` cria e apaga esse arquivo sozinho, também se a gravação falhar ou levar Ctrl+C. Só sobra se o computador desligar ou o Python for morto à força: nesse caso apague, ou grave de novo que ele limpa. Um `override.cfg` seu nunca é tocado: o comando para e avisa. Não rode o jogo pelo editor na mesma cópia durante a gravação, porque a janela abriria fora da tela.

## 2. Quero mudar X → mexa aqui
Tudo é contado em **batidas**: 1 batida = 0,8 s = 48 quadros.

"Regravar" quer dizer: gravar só aquela tomada (seção 3) e montar. Sem isso, basta montar.

| quero mudar | arquivo e lista | regravar? |
|---|---|---|
| lugar da abertura | `teaser.gd`, `ABRE`, campo `em` | sim |
| espécie | `ABRE`, campo `quem` (nome da pasta da espécie: `dude`, `cauri`, `lunari`...); `nivel` muda o estágio | sim |
| arma e escudo | `ABRE`, campo `usa` (números de `ItemConfig`) | sim |
| hora do dia | `hora` em `ABRE` ou `TOMADAS`; sem ele são 11h | sim |
| lugar, espécie e arma das outras tomadas | `teaser.gd`, função `_arma_<tomada>` e a constante logo acima dela (`CLAREIRA`, `DUNA`, `ARENA`, `LAGO`...) | sim |
| câmera de uma tomada | `teaser.gd`, função `_<tomada>`, linha `_olha(..., _zoom(de, até, k))` | sim |
| tremida | número no fim de `_rampa(i, [48, 96], 5.0)` ou `_treme = 7.0` | sim |
| câmera lenta depois do golpe | último número de `_rampa(i, [48], 10.0, 0.9)`: 0,25 é o normal, 1 é sem | sim |
| quadro do golpe | `if i in [40, 88]: _golpe()`: o acerto vem 8 quadros depois e tem de dar 48, 96... | sim |
| ordem e duração | `teaser.py`, `ORDEM`: `("goblins", 3)` são 3 batidas | só se ficar mais longa que `dura` no `teaser.gd` |
| texto | `teaser.py`, `TEXTOS`: `batida: "FRASE"`; cada uma fica 1 batida | não |
| texto mais baixo | `BAIXO`: `batida: px abaixo do centro` | não |
| empurrão de zoom | `EMPURRA`: `batida: força` (0,05 leve, 0,12 forte) | não |
| varrida com borrão | `VARRE`: `batida do corte: 1` (ou `-1`, para o outro lado) | não |
| clarão | `CLARAO`: `batida: força` de 0 a 1 | não |
| escurecida antes do momento forte | `ESCURECE`: lista de batidas | não |
| silêncio | `CALA`: `(da batida, até a batida)` | não |
| tomada escura demais | `GANHO`: `"mina": 1.45` clareia 45% | não |
| barras de cinema | `BARRA` (px) | não |
| música e trecho | `MUSICA, INICIO` (o segundo em que o vídeo começa) | só se o andamento mudar |
| grave nas entradas | última lista de `mistura()`: `(batida, força)` | não |
| título | `NOME` e a função `nome_final`; o fundo é a tomada `fim` | não |
| duração total | a soma de `ORDEM` × 0,8 s. Hoje são 37 batidas; **38 já passa de 30 s** | conforme a ordem |

**Exemplo de linha da abertura** (praia à noite, cauri com machado e tocha):
```gdscript
"abre_02": {"em_t": 1.0, "dura": 1.0, "em": Vector2(38953, 29324), "quem": "cauri", "usa": [102, 120], "hora": 19.5},
```
- `em_t` é a batida do vídeo em que ela entra. É por ele que o passo continua no corte. Se mudar a ordem ou a duração, acerte o `em_t` das seguintes e regrave essas; o `teaser.py` para e avisa se não casar com `ORDEM`.
- Itens usados: 101 espada de ferro, 102 machado, 103 cajado de carvalho, 106 espada de brasa, 110 armadura, 112 escudo de ferro, 114 cajado de cristal, 115 gibão, 119 escudo de madeira, 120 tocha (vai na mão do escudo e ilumina). **109 e 113 são arcos: não usar.**

**Achar lugar novo:** dê um ponto do mapa e o jogo procura em volta onde dá para correr livre, e fotografa de dia e de noite:
```bash
python tests/teaser.py lugares ../previas/teaser/lugares "mata,6424,12648;praia,32664,26280,m"
```
O `,m` no fim pede água por perto. Olhe `lugares.jpg` e copie o `Vector2(...)` da linha `LUGAR` para o campo `em`. Às vezes uma copa ou uma barraca ainda tapa o jogador: descarte pela foto.

**Trocar a música:** `python tests/teaser.py pulso <arquivo>` mostra o andamento e a primeira batida. `INICIO` = primeira batida + um número inteiro de batidas. Se o andamento não for 75 bpm, mude `BATIDA` **nos dois arquivos**, acerte os quadros dos golpes e regrave tudo.

## 3. Refazer uma tomada só
```bash
# 1. mude a linha dela em tests/teaser.gd
python tests/teaser.py grava <pasta> ogro            # ou várias: abre_02,ogro (uns 10 s)
python tests/teaser.py monta <pasta> teste.mp4
python tests/teaser.py confere teste.mp4 teaser_aprovado.mp4
```
- Use a **mesma pasta** da gravação completa. Cada gravação é um par `.avi` + `.log` novo, e vale a última de cada tomada; o resto não é regravado.
- **Desfazer:** apague o par mais novo e monte de novo.
- Monte sempre num arquivo de teste. Só troque o aprovado depois do sim do usuário, e guarde o antigo em `versoes/`.

## 4. Roteiro aprovado
Abertura: o jogador fica no centro, sempre para a direita; anda até 3,2 s e depois corre.

| tempo | tomada | lugar (x, y) e hora | quem e arma | texto |
|---|---|---|---|---|
| 0,0 | abre_01 | mata em flor (24909, 22668), 11h | humano, espada | |
| 0,8 | abre_02 | praia (38953, 29324), 19h30 | cauri, machado e tocha | |
| 1,6 | abre_03 | neve na beira da água (57505, 7060), 11h | glaciani, espada | |
| 2,4 | abre_04 | cogumelos acesos, Eterna (8957, 8572), 19h12 | musgari, cajado e tocha | |
| 3,2 | abre_05 | mata de outono (26269, 35172), 11h | verdanos, espada de brasa | |
| 4,0 | abre_06 | neve (51905, 3340), 19h30 | lunari, cajado de cristal e tocha | |
| 4,4 | abre_07 | praia (32809, 26284), 11h | salino, espada | |
| 4,8 | abre_08 | lava (57405, 28104), 19h12 | ignari, espada de brasa e tocha | |
| 5,2 | abre_09 | mata fechada na beira da água (7845, 13412), 11h | pedrino, espada | |
| 5,6 | abre_10 | ruína em flor (28189, 26484), 19h30 | maga, cajado de cristal e tocha | |
| 6,0 | abre_11 | terra vermelha (76157, 32844), 11h | marechal, machado | |
| 6,4 | tela preta | | | VOCÊ NÃO ESCOLHE (6,4), ONDE NASCE (7,2), e a música some |
| 8,0 | capital | Tharion (37090, 27806), 11h; a câmera sobe | humano | clarão; 25 POVOS (8,8), 21 CIDADES (9,6) |
| 10,4 | noite | Velmora (14440, 41464), 19h36 | ninguém | UM MUNDO (10,4), QUE LEMBRA DE VOCÊ (11,2) |
| 12,0 | conversa | Eterna (9195, 8846), 11h | humano e a fada Ambarina | balão: "Devo a vida a você. Isso eu não esqueço." |
| 13,6 | nado | lago (40925, 26176), 12h | ribeirino | |
| 14,4 | arvore | pomar (27630, 26367), 9h | brennan, machado; o tombo é em 15,2 | |
| 16,0 | goblins | acampamento (48690, 17422), 10h | humano, espada de brasa; acertos em 16,8 e 17,6 | |
| 18,4 | esqueleto | santuário (14216, 25140), 12h | aurino, espada; acerto em 19,2 | |
| 20,0 | ogro | duna (41110, 37930), 11h | maga, bola de fogo; explode em 20,8 | |
| 21,6 | minotauro | arena (71870, 24965), 12h | anão, machado; machado dele em 22,4, revide em 23,2 | |
| 24,0 | mapa | mapa a pena, abrindo a partir de Tharion | | |
| 24,8 | mina | dentro da mina velha, seguindo os trilhos (`GALERIA`) | humano com tocha | NEM TUDO QUE BRILHA (24,8), É FOGO (25,6) |
| 26,4 | tela preta | | | silêncio |
| 27,2 | fim | cidade da lua (31832, 17096), 21h | ninguém | OUTILANDIU, e apaga em 29,6 |

## 5. O que foi aprendido
**Música (`audio/ambient/song.mp3`)**
- 75 bpm exatos: batida a cada 0,8 s, a primeira em 0,32 s, sem escorregar na faixa inteira.
- O trecho começa em 107,52 s porque a música abre em 115,52 s (batida 10, a capital), reforça em 128,32 s (batida 26, a explosão) e de novo em 134,72 s (batida 34, o título).
- No vídeo aprovado todos os cortes e textos caem no quadro da batida (erro de 3 ms; o limite combinado é 33 ms). O AAC não atrasou o som.
- O clarão branco dos golpes aparece 1 quadro depois da batida; a tremida e a parada caem nela.

**Personagem centralizado e passo contínuo**
- A câmera segue o jogador, então ele fica no mesmo ponto da tela em todos os quadros. A montagem imprime isso (`jogador na tela em ...`): tem de dar **um ponto só**.
- O quadro do passo não vem da animação do jogo, e sim do tempo do vídeo (`_passo`). Por isso o pé continua de onde estava em cada corte.
- O zoom da abertura é inteiro (`PERTO = 4.0`) e não leva empurrão nem tremida, senão o pixel treme.

**Como escolher lugar**
- Vizinhos contrastantes: dia e noite alternados, cores bem diferentes.
- No máximo um terço da abertura em cidade. Pelo menos 3 florestas diferentes, 1 praia com o mar aparecendo e 3 noites.
- Nada na frente do jogador e nada em que ele bata durante 130 px. Fotografe vários e escolha no olho.
- Noite boa fica entre 19h12 e 19h30, com tocha. Às 20h o fundo some na tela do celular.
- O corpo da espécie tem de contrastar com o chão; confira a arma na mão no quadro ampliado.

**Armadilhas**
- **Corte certo não prova imagem certa.** Num teste da receita os cortes e a duração bateram, mas o jogador tinha sumido em 4 tomadas, porque o estado de uma passava para a seguinte. Isso foi corrigido no `_grava` (cada tomada começa do zero), mas olhe sempre a folha de quadros. Se criar uma tomada que esconda o jogador ou mexa em algo do mundo, desfaça em `_solta_<tomada>`.
- `--resolution` não muda o tamanho do filme (ver o `override.cfg` na seção 1). E não grave com `--headless`: não sai imagem.
- O jogo refaz o `visible` dos nomes dos NPCs; o que esconde é `self_modulate.a = 0` (`_cala`).
- Painel de missão, balões e itens caídos aparecem sozinhos: o script já esconde ou desliga.
- A fala da conversa é sorteada. O script tenta sementes até sair a frase que contém "Isso eu não esqueço"; para outra fala, troque esse trecho em `_arma_conversa`. O "Oi. Voltou." antes dela pode variar.
- NPC só "lembra" no dia seguinte: o script salva a moça, avança um dia e aí conversa.
- O golpe do minotauro depende de quando ele é solto (`i == 1`): se mexer no começo da tomada, confira o machado no quadro 48.
- O erro `Slice step is positive, but bounds are decreasing` nos logs é antigo do jogo e não atrapalha. `SCRIPT ERROR` atrapalha.

**Gosto do usuário**
- Tudo na batida: corte, golpe, texto, título.
- Tremida de câmera, velocidade, "coisas cinemáticas".
- Textos tipo trailer: poucas palavras, letra grande, entrando com pancada.
- Abertura com noite, florestas bonitas e praia, "não só cidade".
- Sem arco e flecha.
- Até 30 s, contando o título.
- Só prometer o que existe no jogo. Se mudar o número de povos ou de cidades, mude o texto.

## 6. Pontos fracos conhecidos
- A explosão da bola de fogo é um disco chapado por uns 0,2 s (é a arte do jogo).
- A vila à noite passa inteira debaixo de texto.
- Na fonte do jogo (Jersey 10) o U lembra um V, e isso aparece no título.
- As opções de resposta da conversa ficam pequenas no celular; a fala dela está grande.
- Sem placa NVIDIA o encoder é outro: o tamanho e a nitidez podem mudar um pouco.
