# Fama: crime só pesa na vila onde foi (28/12, branch `fama`)

## Pronto
- Causa (medida no save do usuário, cópia, dia 67): crimes de Brasa eram sabidos por todo mundo em 16 das 21 vilas. A afeição quase não mudava por isso (só Tharion); o que aparecia eram as falas.
- `data/world/boatos.json`: fato com `"crime": true` + bloco `crime_fora` (ofícios 1 em N, peso na afeição 0).
- `scripts/world/WorldMemory.gd`: `crime_town`, `foreign_crime`, `_official`; `heard()` não leva a praça de outra vila nem deixa gente de fora espalhar.
- `scripts/npc/Relacoes.gd` `noticia()`: crime de fora não pesa. `NpcManager` (`_deed_must`, `deed_line`, `_deed_text`): tag `deed_fora`.
- 4 falas `deed_fora_*` em `bank_deed_remark.json` (esperam OK do usuário).
- Teste `crime_de_fora` em `tests/memoria_regras.gd` (parte `smoke-memoria`).

## Fica como está / a ver
- Em outra vila o povo ainda pode estar "malvisto" pela relação entre povos (Drakthar, Porto do Sal): não é o crime.
- 1 em 3 é por hash: Tharion tem 1 guarda de 12; vila de 4 guardas pode ficar com nenhum.
- `fame` (contexto de fala) ainda conta o crime para quem sabe; nenhum banco usa essa condição hoje.
- Save antigo não precisa de conversão: o "quem sabe" é recalculado ao carregar.
