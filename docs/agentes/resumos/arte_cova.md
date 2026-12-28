# Arte da cova de Ravendell (28/12): prévia pronta, ESPERA O OK do usuário
- Script: `cd tools/world && ../../.venv/bin/python pecas_cova.py ../../images/pack [previa.png]`, gera `images/pack/cova_acampamento.png/_night.png/.json`. Prévia: `previas/cova/cova.png` (3 rodadas).
- Acampamento: `fogueira_chaleira` (com `anim` de 6 quadros, 7 fps, e luz), `caneca_tadeu`, `caneca_filho` (menor e clara), `manta`, `mochila`, `mochila_bone`, `bone_menino`.
- Já existiam, não refeitos: toco = `roda_rubro:toco`; pedra de espiar = `fm:pedra_darkwood0` (59x70, humano tem 29 px de altura).
- Quarto: `tabua_fechada`, `tabua_levantada` (vão de 40x16 = duas tábuas do chão), `carta`, `corda_cortada`, `saquinho_moedas`.
- A tábua sai do chão `ravendell` de `cascas.png` (fiadas de 8 px): o y da base tem de cair em múltiplo de 8 a partir do alto do chão. Na prévia, os achados ficam 2 px acima da base da tábua, em x -12, 0 e +13. Outra vila pede recorte de outro chão.
- Pedras: `pedra_no_corda`, `pedra_partida`, `pedra_dois_nomes`, `pedra_letra`, todas 26x36, base [9,30], foot [24,12], iguais à `pedra_branco`.
- Não deu certo: reduzir o ícone da caneca (perde a asa) e o da corda (vira bola); topo da pedra girado 90 graus (parecia pedra solta).
- Falta depois do OK (agente codigo): importar no Godot e pôr as linhas em `cenario.json`. A ficha chama as pedras de `pedra_no_de_corda` e `pedra_ivo_quebrada`: são as flags; as peças têm os nomes daqui. Não há fogueira apagada.
- Nada foi aberto no Godot. `cova_ravendell` e `roda_rubro` gerados de novo saem iguais pixel a pixel.
