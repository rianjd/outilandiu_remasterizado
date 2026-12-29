# Regras comuns dos agentes (Outilandiu, Godot 4.6.3)
Quem faz o quê: `.claude/agents/`. `arte` (Opus), `codigo` e `historia` (Sonnet), `apoio` (Haiku). O coordenador revisa, junta e fala com o usuário.

## Onde trabalhar
- Só na cópia do projeto indicada no pedido. Nunca no projeto do usuário (editor aberto) nem na cópia de outro agente. O arquivo da tarefa pode estar no projeto do usuário: ali, só leitura.
- Na casa (Windows): cópias em `C:/Users/rianj/.cache/outilandiu-agentes/<cópia>`, prévias e rascunhos em `previas/<assunto>/` ao lado delas. Comece todo comando com `cd` na sua cópia. Caminho `/home/cda/...` ou `/tmp/claude-1000/...` em tarefa antiga é da máquina do trabalho (Linux, fraca): troque.
- Não faça commit nem push: o coordenador grava depois do OK. Não rode `graphify update`.
- Procurar código do jogo (`.gd`): `python tools/indice_codigo.py busca <palavras>`, em português (até 20 linhas `arquivo:linha função — comentário`). Leia do arquivo só as linhas achadas. Não achou: `grep -n` na pasta provável, e ponha a palavra que faltou em `docs/indice/sinonimos.json`. O graphify não lê GDScript: use `graphify query` só para as ferramentas em Python e os documentos, e ignore o lembrete dele quando o assunto for `.gd`.

## Proibido
- Abrir outros agentes, publicar, mandar e-mail, usar a internet, falar com o usuário (dúvida vai no relatório, com a sua recomendação).
- Ler pasta fora do projeto, das prévias e do seu rascunho.
- Tocar nos saves do usuário (`AppData/Roaming/Godot`, `~/.local/share/godot`), fechar o Godot dele ou parar processo que você não abriu.
- Apagar o que você não criou: deixe para o coordenador.
- Gerar de novo o corpo do anão (ajustado à mão). Sobrescrever `audio/world/chop.wav` (o erro de importação dele é antigo). Export web.
- `data/dialogue`, `data/npcs`, `data/quests` e `docs/lore`: só o agente `historia`. Os outros escrevem o pedido no relatório.

## Rodar
- Godot na casa: `C:/Users/rianj/Godot/Godot_v4.6.3-stable_win64_console.exe --headless --path . res://tests/Smoke.tscn -- --saves-dir=<pasta nova>`. **Sempre `--saves-dir`**, uma pasta por processo. Antes, se há arquivo novo: `--import`.
- `export PYTHONDONTWRITEBYTECODE=1 PYTHONIOENCODING=utf8`. Em Python, caminhos `C:/...`, não `/c/...`.
- **Testes sempre por `python3 tools/testes.py`**: sem nada, só as partes ligadas ao que mudou; `<parte>` (nomes em `lista`), só essa; `tudo`, uma vez, antes do commit grande. O Smoke inteiro não cabe no PC do trabalho. O script já separa os saves e controla quantos Godot rodam juntos. Não pule teste nem diminua cobertura para ganhar tempo.
- Parte nova (`tests/partes.json`) monta o próprio estado, sem depender de outra ter rodado antes. Tempo em teste é o do jogo, nunca `Time.get_ticks_*`: PC lento não pode mudar o resultado.
- Base em 25/12 (commit 412a4ff): Smoke 1046 OK, 0 falhas. Teste cortado pelo tempo não é teste que passou.

## Código
- **"sem if, sem gambiarra, sem exceção":** uma regra que valha para todos, por dado, não um caso especial. Apague o que ela tornar inútil.
- Imite o estilo em volta: comentário curto em português, sem arquivo novo se um existente serve.
- Mecânica nova: antes, decida o que grava em `WorldMemory` e `PlayerLog` e como os NPCs reagem. O mundo não anda com o jogo fechado. Save antigo tem de abrir.

## História
- **Profundidade são os diálogos, as descobertas e a reação dos NPCs** (regra do usuário, 29/12), não só o enredo. Missão só está pronta com as três: conversa com escolha que muda a resposta e gente que quer ou esconde algo; coisas para achar olhando e ligando pistas, também as que não são precisas para terminar; a vila que percebe e comenta o que o jogador fez, durante e depois, conforme a escolha. A ficha já nasce com elas. Ver `docs/agentes/memoria/story-depth.md`.

## Arte
- **Prévia, OK do usuário, e só então o jogo.** Regras em `docs/ARTE.md`; o que se mexe, também `docs/agentes/ANIMACAO.md`. Não use a skill codixel.
- Nunca do zero: recorte, componha ou recolora o que existe; diga a origem de cada parte e o que inventou.
- Casa nunca sobre rua, caminho, muro ou água. Telhado só em cor de material. Sem planta no subsolo. Povo não usa cabelo nem corpo de humano pintado.

## Gastar pouco sem perder qualidade
- **O que mais gasta é reler a própria conversa a cada passo** (medido em 28/12). Por isso, as quatro regras abaixo valem para todos.
- **Agente curto:** faça só a tarefa pedida. Perto de 100 mil tokens de conversa (uns 40 passos), termine a peça que está no meio, grave o resumo e pare, mesmo com trabalho sobrando. O próximo continua.
- **Resumo no fim, sempre:** `docs/agentes/resumos/<assunto>.md`, até 40 linhas: o que está pronto, o que falta, em que arquivo e linha, comandos exatos, o que tentou e não deu certo, e o que NÃO é preciso ler. Se já existe um do seu assunto, comece por ele e atualize-o.
- **Menos passos:** junte os comandos que não dependem um do outro. Testes, um script só, que imprime nome, código de saída, OK e falhas.
- **Menos imagens:** uma folha só por rodada, reduzida ao tamanho em que o defeito ainda aparece. Não abra os quadros um a um.
- Leia só o que a tarefa cita e o trecho que vai usar. Imprima totais, não listas. Não releia o que já leu.
- Economize em leitura e repetição, nunca em conferência: olhar a imagem, rodar o teste e revisar o que fez não se cortam.
- Mesma abordagem falhou 2 vezes: escreva a causa provável em uma frase e mude de caminho. Não resolveu: pare e devolva com o que descobriu.
- Cada rodada de retoque tem de melhorar um defeito que você nomeou.

## Relatório final (só o coordenador lê; português; até 25 linhas)
1. O que ficou pronto, com números. 2. Como conferiu (saída do teste, caminho completo das imagens). 3. O que não ficou pronto, defeito conhecido ou não testado: seja franco. 4. Decisões que tomou. 5. Arquivos mudados. 6. O que espera aprovação.
