# MAGIAS: criar e animar (usuário, 2026-12-25)
**Quem faz (25/12):** `codigo`: a lista completa, a base no jogo (dados, formas, tela, save antigo), aprender e evoluir, testes. `arte`: prancha de estilo, conjurações, todo feitiço e seu GIF. `historia`: nomes e textos de grimório. Coordenador: revisa a lista, o equilíbrio e o save antigo.
"criar e animar as MAGIAS, vão ser muitas mesmo, então prepare um agente bem completo, com espécies com fluxo forte com algumas animações e magias exclusivas."

**Na fila:** depois do lote 1 dos monstros no jogo (há em quem testar) e antes de armas e armaduras (o cajado depende daqui). Precisa na `main`: teclas e especiais (`TAREFA_ESPECIAIS.md`), que trazem os estados do alvo.
Leia antes: `REGRAS.md`, `docs/ARTE.md`, no `docs/TODO_ANTIGO.md` a seção "Magias", `docs/lore/RACAS_E_POVOS.md` e a Bíblia do Mundo, volume I (magia e magos). Efeitos e poses: `ANIMACAO.md`, sem a skill codixel.

## Como está (conferido em 25/12)
- Sete feitiços em `configs/SpellConfig.gd`: bola de fogo, bola d'água, pedrada, sopro, descarga, feixe de luz, feixe de sombra. Quatro formas: projétil, cone, descarga, feixe.
- Uma tecla só, X: segura para carregar, solta para lançar; o feitiço é escolhido no Equipamento. O cajado sobe um nível.
- Quem usa: mago, fada e draco nascem com a do elemento; os outros aprendem; anão e ferano não usam (e quem `SpeciesConfig.magic` disser).
- Grimório e 3 runas existem só como espaço na tela. Nível de feitiço ainda não existe.
- Todos conjuram com a mesma pose (`cast`, `cast_staff`). Sopro, raio e feixe são desenhados em código (`SpellFx`), sem arte final.
- Os efeitos vêm de `Efeitos.gd` e `data/world/efeitos.json`; os estados do alvo, de `scripts/world/Estados.gd` e `data/world/especiais.json`.

## O que criar
**1. Tudo por dado.** `SpellConfig.SPELLS` sai do código para `data/world/magias.json`: elemento, forma, números, cor, estado que deixa, pose de quem lança, efeito por fase, quem pode aprender, como evolui. Feitiço novo = linha nova. Save antigo continua valendo (os 7 ids não mudam).

**2. Formas, peças genéricas** (nenhum `if` por feitiço): projétil, cone, descarga e feixe (existem); mais **chuva** numa área marcada, **onda** pelo chão, **muralha** que bloqueia, **escudo** em quem lança, **armadilha** no chão, **orbe** que gira em volta, **corrente** que pula de alvo, **salto** curto, **invocação** breve, **cura** e **marca** que estoura depois.

**3. O acervo comum (elementos e quantidades em "Elementos novos", mais abaixo).** Em cada elemento: o básico, um de área, um de defesa, um que controla, um de movimento ou apoio, e um grande (carga longa, raro). O elemento tem de se reconhecer pela forma e pelo movimento, não só pela cor: fogo sobe e pega, água empurra e escorre, terra pesa e fica, ar desloca, raio pula, luz revela e cura, sombra esconde e drena.

**4. Povos de Fluxo forte: conjuração própria e magias só deles.** Pela lore, estes quatro:
| Povo | Por que | Jeito de conjurar | Só dele (3 ou 4 cada) |
|---|---|---|---|
| Mago | nasce com o Fluxo no organismo | desenha o sinal no ar com as duas mãos; os sinais ficam acesos em volta | Fluxo puro, sem elemento: juntar dois feitiços, repetir o último, desfazer a magia do outro |
| Fada | ligação forte com natureza e Fluxo | rodopia no ar, o pó das asas vira o feitiço | encantar, fazer brotar, enxame de luz, trocar de lugar com a própria luz |
| Draco | linhagem mudada pelo Fluxo | pela boca, veios da pele acesos | sopro que muda com o estágio, rugido que quebra feitiço, chão do elemento |
| Aurino | nasce onde o Fluxo é intenso | parado, o aro de luz cresce e gira | luz que julga o ferido, aro que protege aliado, clarão que mostra o escondido |

Segundo grupo, conferir na lore e propor 1 ou 2 magias exclusivas e uma pose própria: umbrali, lunari, velados, ignari, glaciani, verdanos, musgari. Os demais usam o acervo comum com a pose comum. Quem não usa magia continua sem usar.

**5. Animação de cada feitiço, em quatro fases:** carregar (cresce com a carga e nunca para), soltar, viagem, impacto; e o que fica (chão molhado, brasa, gelo) some aos poucos. Fumaça como nuvem: mesclada, some encolhendo. Luz do feitiço ilumina à noite. O alvo reage ao elemento. Som só do que já existe no projeto.

**6. Evolução e aprendizado.** Três níveis por feitiço, com mudança de desenho e não só de tamanho; subir por uso. Grimório e runas passam a valer: o grimório dá feitiços, a runa muda um traço (alcance, carga, estado). Aprende com mestre, grimório achado, missão e evolução do povo. O estágio de mago, fada e draco abre magias (pedido de 21/12).

**7. O mundo sente.** Antes do código, escreva em `docs/systems/MAGIAS.md` o que cada uso grava em `PlayerLog` e `WorldMemory`, quem vê e como reage: feitiço dentro da cidade ofende mago; fogo perto de casa e plantação assusta; cura em ferido é lembrada; magia exclusiva vista por gente de outro povo vira boato. NPC e monstro usam as mesmas peças, com aviso antes do golpe. Ninguém explica o Fluxo.

## Quem tem elemento (usuário, 25/12)
"muitas espécies não têm escolha de elemento, basicamente só draco, fada, humano, mago e outros que você achar". Está em `data/world/nascimentos.json` (`elementos`): livre = humano, mago, fada e draco; fixo do corpo = aurino (luz), verdanos, musgari e âmbaro (natureza), ribeirino, salino e glaciani (água), ignari (fogo), pedrino (terra), vultari (ar); os outros não têm elemento. Quem tem elemento fixo só aprende fácil o dele; quem não tem aprende devagar, por mestre ou grimório.

## Elementos novos (usuário, 25/12)
"eu queria outros elementos, natureza, luz, trevas e elementos especiais, só funcionam em magia, tipo raio, tempo, tóxico" / "luz e trevas são exclusivos dos celestiais, a espécie de aura lá usa luz e alguns magos usam trevas fora das cidades, magia proibida"

| Elemento | De quem | Situação |
|---|---|---|
| Fogo, água, terra, ar | personagem e magia | no jogo |
| Natureza | povos da floresta: verdanos, musgari e âmbaro nascem com ela | no jogo sem feitiço: falta o básico. **A fada também pode ser de natureza (usuário, 25/12)**, com cor de corpo nova: cor B aprovada em 25/12, cabelo de flor com folhas. A opção só abre na criação quando existir o feitiço básico de natureza |
| Luz | só o aurino nasce com ela (os celestiais, "anjos dourados"). Outros aprendem por **grimório** | aurino pronto; falta o grimório da luz |
| Trevas | ninguém nasce com ela. Alguns magos usam fora das cidades: **magia proibida**. Aprende-se por **grimório** | o feitiço é o `feixe_sombra` e o item é `GRIMORIO_SOMBRA`: muda o nome para trevas e guarda os ids |
| Raio, tempo, tóxico | **só magia**: ninguém nasce com eles, aprende-se | raio existe (descarga); faltam tempo e tóxico |

- **Trevas proibida:** só se aprende por grimório, achado escondido ou com mago renegado, longe das cidades (nunca à venda às claras, nunca em escola). Usar à vista de morador é crime que ele denuncia; guarda ataca; mago comum repudia e vira boato. Os renegados são hostis ou desconfiados até ganhar confiança. Ninguém explica por que é proibida.
- **Tempo:** raro. Deixa lento, para um projétil no ar, volta o alvo para onde estava. Nunca mexe na hora do mundo.
- **Tóxico:** veneno e nuvem que fica; suja água e planta, e morador reclama. O estado `veneno` já existe.
- O acervo comum passa a ter 6 feitiços para fogo, água, terra, ar, natureza e raio; tempo e tóxico com 3 ou 4; luz e trevas ficam fora do acervo comum.
- Resposta do usuário (25/12): "luz e trevas não dá pra nascer, os únicos são os anjos dourados; dá pra aprender essas magias com grimórios; natureza, povos da floresta". Está na lore, em `RACAS_E_POVOS.md`.

## Não repetir
O especial (tecla E) é do corpo do povo; a magia (X) é aprendida e escolhida. Magia exclusiva não pode ser o especial de novo. Veja os monstros do Fluxo em `TAREFA_MONSTROS_20.md` para não dar o mesmo efeito aos dois.

## Etapas (PARE em cada uma)
1. **Lista completa** em uma tabela: nome, elemento, forma, o que faz, estado, quem aprende, como evolui. Nomes curtos e simples. **PARE para o usuário cortar e trocar.**
2. **Prancha de estilo:** um feitiço de cada elemento nas quatro fases, mais a conjuração dos 4 povos fortes. **PARE para o OK.**
3. **Base no jogo:** dados, formas, tela de escolha, save antigo, com os 7 atuais refeitos no estilo aprovado.
4. **Lotes de 6 a 8 feitiços**, um elemento por vez, com um GIF por feitiço no jogo real. OK antes de cada lote entrar.
5. **Lotes exclusivos:** mago, fada, draco, aurino; depois o segundo grupo.
6. **Aprender e evoluir:** grimório, runas, níveis, mestres.

## Conferir
Por feitiço: acerta, aplica o estado, o estado acaba, não atravessa parede, custo e carga certos, funciona de noite, na água e dentro de casa. Tabela de dano por segundo: nenhum passa do dobro do mais fraco da mesma categoria. Tempo de quadro com 10 feitiços na tela. Save antigo. Smoke sem FAIL.
Regras de sempre: `ANIMACAO.md`, prévia antes, sem contorno, sem commit, testes com `--saves-dir`, não tocar nos saves do usuário, corpo do anão nunca é gerado de novo.
