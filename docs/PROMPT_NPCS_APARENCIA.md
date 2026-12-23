# Prompt para a IA dos NPCs: gênero, cabelo e roupa

Copie o bloco abaixo e mande para a IA que cuida de `data/npcs`.

---

Atualize todos os NPCs em `data/npcs/*.json` com a aparência nova.
Mude só os campos listados aqui. Falas, história, lugares, vínculos e o resto ficam como estão.

## Campos

Em cada NPC:

- `sex`: `"m"` ou `"f"`, só para `look.body` igual a `"dude"`, `"mage"` ou `"anao"`.
  Fadas (`"fairy"`) e dracos (`"dragon"`) não têm gênero: use `"sex": null`.
- `look.hair_style`: o estilo de cabelo (lista abaixo), escolhido conforme o `sex`.
- `look.outfit`: a roupa (lista abaixo), conforme `look.body` e `sex`. `""` é a roupa padrão.
- `look.hair`: a cor do cabelo, que já existe: `[r, g, b]` de 0 a 1.
  Use tons escuros e naturais, entre 0.1 e 0.45: o jogo clareia a cor.
  - Castanho: `[0.25, 0.18, 0.14]`
  - Preto: `[0.12, 0.11, 0.12]`
  - Ruivo: `[0.42, 0.2, 0.12]`
  - Loiro: `[0.45, 0.38, 0.22]`
  - Grisalho (idosos): `[0.4, 0.4, 0.42]`

Fadas e dracos não levam `hair_style` nem `outfit`.

## Pele, olhos e cor da roupa (opcionais)

O jogo já sorteia os três, fixo por pessoa e com a pele parecida entre quem mora junto (`mora_com`).
Escreva `look.pele`, `look.olhos` ou `look.cor_roupa` só quando a história ou a fala citar a cor.
Fada e draco mudam de tom, nunca de cor.

| `body` | `pele` | `olhos` | `cor_roupa` |
|---|---|---|---|
| `dude` | `rosada`, `clara`, `dourada`, `morena`, `parda`, `escura`, `retinta` | `preto`, `castanho`, `verde`, `azul`, `cinza`, `ambar` | `verde_agua`, `vinho`, `azul`, `ocre`, `marrom`, `cinza`, `oliva`, `roxo`, `cru`, `ferrugem` |
| `mage` | `rosada`, `clara`, `dourada`, `morena`, `parda`, `escura`, `retinta` | `preto`, `castanho`, `verde`, `azul`, `cinza`, `ambar` | `azul_cinza`, `verde_agua`, `vinho`, `azul`, `ocre`, `marrom`, `cinza`, `oliva`, `roxo`, `cru` |
| `anao` | `rosada`, `clara`, `bronze`, `terra` | `preto`, `castanho`, `azul`, `cinza` | `couro`, `verde_agua`, `vinho`, `azul`, `ocre`, `marrom`, `cinza`, `oliva`, `roxo`, `cru` |
| `fairy` | `natural`, `escuro`, `claro`, `acinzentado`, `vivo` | `preto`, `verde`, `ambar` | `natural`, `escuro`, `claro`, `acinzentado`, `vivo` |
| `dragon` | `natural`, `escuro`, `claro`, `acinzentado`, `vivo` | `rubro`, `ambar`, `verde` | `natural`, `escuro`, `claro`, `acinzentado`, `vivo` |

A lista que vale é a de `data/world/especies.json`.

## Cabelos

- **Masculinos:** `curto`, `raspado`, `careca`, `moicano`, `cacheado`, `espetado`, `longo_m`, `rabo`, `coque`
- **Femininos:** `curto`, `longo`, `chanel`, `rabo`, `coque`, `trancas`

## Roupas

| body | m | f |
|---|---|---|
| `dude` | `""`, `"tunica"` | `""`, `"tunica"`, `"vestido"`, `"saia"` |
| `mage` | `""`, `"capuz"`, `"gorro"` | `""`, `"capuz"`, `"gorro"` |
| `anao` | `""` | `""` |

- **Gorro (`"gorro"`):** cobre a cabeça, então o cabelo não aparece. Mesmo assim, escolha um `hair_style`.
- **Capacete:** quem usa capacete em `look.equip.helmet` também esconde o cabelo, conforme o item.
- **Vestido e saia:** use em quem não é guarda nem trabalha pesado. Para guardas e ferreiras, prefira `""` ou `"tunica"`.

## Distribuição

- **Gênero:** perto de metade homens e metade mulheres em cada vila, entre `dude`, `mage` e `anao`.
- **Coerência:** a aparência deve combinar com a idade, o papel e a personalidade.
  - Idosos: mais `careca`, `raspado`, `coque` e cabelo grisalho.
  - Guardas: cabelo curto ou preso.
  - Pessoas extrovertidas: `moicano`, `espetado`, `trancas`.
- **Variedade:** não repita a mesma combinação de cabelo, cor e roupa em NPCs vizinhos da mesma vila.
- **Nomes:** se mudar o `sex` de alguém, ajuste o nome e os pronomes da história e das falas, para manter a coerência.

## Exemplo

```json
"sex": "f",
"look": {
  "body": "dude",
  "outfit": "vestido",
  "hair_style": "trancas",
  "hair": [0.42, 0.2, 0.12],
  "equip": {}
}
```

O JSON tem que continuar válido. Não crie outros campos de aparência além destes.
