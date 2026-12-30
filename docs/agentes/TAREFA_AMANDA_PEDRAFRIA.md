# Amanda, parte de Pedrafria: confiança por favores (história, depois código)

Retorno do usuário em 30/12: "história da Amanda é boa, só que chegando em Pedrafria eu precisaria **ganhar confiança, tipo fazendo
favores em troca de uma informação sobre algum lugar quente na vila** (Casa Morna)"; dentro da casa "tem NPCs parados".
(O travamento era defeito: porta e esteira não somavam `sinais`. Corrigido, com teste.)

## Desenho
1. **Chegar.** Pedrafria recebe bem e não diz nada. Falam que o inverno está bom; ninguém tosse na rua. Perguntar direto fecha a cara.
2. **Favores (nó novo `confianca`, antes da casa):** 4 ou 5 oferecidos, **dois bastam**, em qualquer mistura, cada um com dono e motivo
   próprios, ligados ao frio e a quem morreu dele (Kira, Cindra, Feld, Gel, Helena, Teo já são atores). Variar: buscar, levar, caçar
   (o troll do depósito já existe), ajudar a carregar, ficar de companhia. Usar os objetivos prontos (`docs/agentes/resumos/favores.md`).
   Quem ajuda ouve de cada um **um pedaço diferente** (onde a neve não pega; para onde Teo leva a panela; por que ninguém tosse).
3. **A troca.** Depois do segundo, a pessoa conta do lugar quente. É aí que a Casa Morna entra no mapa e no pensamento, e que os de
   dentro o recebem ("a Kira falou de você"). Uma consequência fica: quem confiou se sente traído se ele soltar Margot.
4. **Outro jeito** continua: seguir Teo de noite com a panela, ou os turnos e a chaminé. Quem abre a porta sem ninguém ter contado
   entra, mas todos se calam e o alçapão tem gente em cima; o pensamento diz que falta alguém dizer por ele.
5. **Dentro da casa, vida.** Conversa entre eles que se ouve ao entrar (3 ou mais, mudam com o que ele sabe), fala nova por visita,
   Nive desenhando, Sárvio contando os nomes, Orla rondando entre fogo e porta, gente que chega para dormir às 19h e sai de manhã. O
   próximo passo fica claro sem ordem ("fica esta noite, a esteira do canto é de quem chega").

## Regras
Dica nunca some; ator da missão só fala da missão; toda etapa com pensamento e marca no mapa; `"!"` em quem é o próximo passo.
Efeito de ponto do mapa é direto (`{"add": ...}`), nunca dentro de `"quest"` (o jogo não lê; `check_dialogos.py` acusa).
Save que já está em `infiltrar` ou `descer` continua valendo. Sem revelar que há dragão antes do porão. Testar o caminho inteiro sem `goto`.
