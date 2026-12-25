# ÍCONES DO GOLPE ESPECIAL (usuário, 2026-12-25)
O usuário viu a primeira versão (o próprio personagem na pose do golpe) e mandou refazer: "um agente vai ter que refazer ícones de golpe especial".
Leia antes: `REGRAS.md`, `docs/ARTE.md` (regra 6: ícone de HUD pode ter contorno) e `docs/systems/ESPECIAIS.md`.

## O que fazer
Um ícone por povo, 25 no total, para a caixinha da tecla E. O ícone mostra **o golpe**, não o personagem: um símbolo só, grande, que se entende de relance e é diferente dos outros 24.
- **Tamanho:** a caixinha tem 52 px, e o ícone ocupa uns 40. Desenhe em 20x20 para dobrar certinho. Confira a área em `ui/components/ActionSlot.gd`.
- **Estilo:** o mesmo dos ícones vizinhos (punho, poção, projétil) em `images/items/icons/` e na pasta de `ItemConfig.EQUIP_ICONS`. Fundo transparente; tem de ler sobre a caixinha quase preta, inclusive os escuros (cinzento, velado, umbrali).
- **De onde vem a arte:** nunca do zero. Recorte, recolora e componha com ícones e itens do projeto, partes das folhas `especial_*` dos povos e quadros dos efeitos. Diga a origem de cada parte. Cor do golpe: a do efeito em `data/world/efeitos.json`.
- Sem a skill codixel (ícone não usa).

| Povo | Golpe | Ideia |
|---|---|---|
| dude | Soco forte | punho fechado com o estalo do soco |
| anao | Cabeçada | cabeça baixa com o estalo na testa |
| mage | Soco com Fluxo | punho envolto em Fluxo azul-claro |
| salino | Giro de cauda | cauda em meia-volta, com rastro |
| cauri | Cabeçada com o chifre | chifre apontado, com o estalo na ponta |
| ribeirino | Jato d'água | jato d'água |
| verdanos | Galhada no chão | raízes saindo do chão |
| ambaro | Cuspe de resina | gota de resina voando |
| cinzento | Salto da sombra | vulto sumindo na fumaça escura |
| glaciani | Sopro de gelo | sopro com cristais de gelo |
| ferano | Bote | três riscos de garra |
| lunari | Feixe da lua | meia-lua com o feixe |
| musgari | Nuvem de esporos | cogumelo soltando esporos |
| marechal | Pisão | bota batendo no chão, com o anel de poeira |
| ignari | Estouro da chama | chama estourando para os lados |
| ferrugem | Vapor | cano soltando vapor |
| umbrali | Cacos | cacos roxos em leque |
| pedrino | Vira rocha | pedra fechada com o cristal roxo |
| aurino | Clarão | aro de luz com raios |
| brennan | Arremesso do fardo | fardo voando |
| velados | Véu | véu vazio, em pé |
| sibilantes | Bote com as presas | duas presas com a gota de veneno |
| vultari | Mergulho | garras de ave descendo |
| fairy | Pó de encanto | pó rosa caindo das asas |
| dragon | Sopro | boca de draco de perfil soprando |

A ideia é ponto de partida: troque se outra ler melhor em 20 px.

## Etapas
1. **Prancha** com os 25 dentro da caixinha de verdade, em tamanho de jogo e ampliada 4x, ao lado de Q, X e C. Teste: cobrir o nome e ainda saber qual é. **PARE para o OK do usuário.**
2. Depois do OK: `images/items/icons/especial_<povo>.png`; o nome do arquivo no campo `icone` de `data/world/especiais.json`; `HUD.gd` lê o campo no lugar do punho. O ícone aparece também onde a tela de Equipamento falar do especial. Teste em `tests/especial_regras.gd`: todo povo tem ícone, e nenhum se repete.
