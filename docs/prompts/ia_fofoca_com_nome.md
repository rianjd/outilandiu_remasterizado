# Prompt: fofocas (rumor_lines) precisam dizer o nome da pessoa

Regra do jogo: o jogador só conhece uma pessoa quando um texto que ele viu cita o nome dela
(`display_name` exato). A pergunta "Sabe onde está X?" só aparece depois que ele ouviu o nome de X.

`rumor_lines` de cada NPC em `data/npcs/*.json` são ditas por OUTRO morador, falando desse NPC.
Hoje 10 de 14 NPCs têm fofocas sem o nome deles (ex.: Doran: "A vila precisa de mãos firmes." —
parece o próprio Doran falando). O jogo ignora toda fofoca sem o nome.

Reescreva `rumor_lines` de todos os NPCs:
- terceira pessoa, dita por um vizinho;
- cada linha contém o `display_name` exato (mesma grafia, maiúscula);
- 2 a 4 linhas, curtas, que deem pista de quem é e onde costuma ficar.

Ex. (Doran): "Doran não sai da sede desde a última colheita ruim." / "Se for falar com Doran, vá cedo; à tarde ele some nos campos."
