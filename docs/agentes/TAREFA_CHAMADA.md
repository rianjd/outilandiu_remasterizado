# Tarefa (codigo): toda missão inicial tem quem a comente antes de começar
Pedido do usuário (29/12), depois de simular um jogo novo em Ravendell (cinzento, 6 minutos, 4 conversas): "ninguém deu nenhuma dica de cova nenhuma, não tem como começar a missão se não achar a cova, é meio ruim para iniciantes".

## Causa
- `q_pnova_gris` e `q_pnova_velia` pedem `quest_node`, ou seja, só depois de começar. A mina tem `q_mina_rumor` e `q_mina_chamada` com `"quest": {"sombras_mina": ["none"]}` e `puxa`: é o molde.
- Falas da xícara (`xicara_do_viajante` em `assuntos.json`: moradores, Murk, Ashel) dizem "a do moço da cova amanhece morna e vazia" com a cova ainda ABERTA. A versão certa ("Para o moço da cova ainda não puseram: primeiro ele desce") só sai com a missão ativa; tem de ser a versão sempre que nenhuma das três pedras foi posta (`pedra_nome_verdadeiro`, `pedra_nome_inventado`, `pedra_em_branco`), com ou sem missão. Conferir o mesmo defeito em `cova_aberta` e nas falas soltas novas (`bank_greeting`, `bank_npc_chat`, `bank_time_flavor`): nenhuma pode contar o que ainda não houve.

## Regra nova, por dado, para todas as iniciais
1. **Chamada:** a missão lista quem a comenta antes de começar (`puxa`, com `quest: none`). Pelo menos 4 pessoas ou papéis na cidade, de lugares diferentes, e qualquer morador comum serve de reserva.
2. **Garantida, sem parecer aviso:** quem NASCEU na cidade ouve a chamada até a 2ª conversa que tiver ali (a primeira pessoa pode só se apresentar). Quem só visita ouve por acaso, como hoje. Uma pessoa por vez, e depois da primeira as outras viram acaso. Se o jogador já achou o lugar, não se diz mais.
3. **Fica no diário e no mapa:** ouvir ensina o fato, o diário anota a dúvida e o mapa mostra a mancha do lugar (`search_areas` já segue `onde`). Sem "vá", sem tarefa.
4. **Checagem em `tools/check_dialogos.py`** (ao lado de `sem_dica`): missão inicial ligada sem chamada, ou com chamada que não leva ao lugar, é erro.
5. A mina entra na mesma regra: hoje só Tomé e Brida; somar 2 papéis da vila com as falas abaixo.

## Falas (do coordenador; usar assim)
Cova, fato `cova_sem_nome`, lugar `cova` (a oeste da cidade):
- Eron: "Hoje não tenho história. Tem uma cova aberta a oeste, e ninguém sabe de quem é. Não consigo inventar por cima disso."
- Guarda: "Três noites passando pela cova aberta, do lado oeste. Continua vazia. Aqui isso não é normal."
- Dusko: "Cavaram perto das minhas árvores. A pedra já está em pé, lisa. Nunca vi pedra lisa."
- Murk: "Um hóspede meu não desceu para o café. Está na mesa da Ashel. Cova já tem. Nome, não."
- Velia: "Os corvos não descem. Há uma cova aberta a oeste e ninguém para dizer quem vai nela."
- Qualquer morador: "Viu a cova aberta, no lado oeste? Estão esperando um nome. Eu não passo por lá."
- Diário: "Há uma cova aberta a oeste da cidade, e ninguém sabe de quem é. Quem cava antes de saber?"
Mina, fato `luz_mina_velha`:
- Guarda: "Pediram para vigiar o rio, não o morro. Mas luz azul se vê de longe, e eu não sou cego."
- Qualquer morador: "Minha mãe fecha a janela do lado do morro. Diz que é o vento. Vento não é azul."

## Testes
Jogo novo nascendo em Ravendell e em Brasa, com 10 sementes: a chamada sai até a 2ª conversa, seja quem for o morador; diário e mapa mudam; andar até a mancha começa a missão. Visitante de outra cidade não é forçado. Com a cova aberta, nenhuma fala menciona xícara do morto. Partes: `cova mina smoke-npcs smoke-missoes reencarnar`, mais `check_dados` e `check_dialogos` ao mesmo tempo. Meta: 0 falhas.
