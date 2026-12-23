{
  "id": "grimorio_voz_perdida",
  "title": "O grimório das vozes perdidas",
  "kind": "main",
  "summary": "Um grimório abandonado na floresta guarda registros de uma antiga pesquisa sobre memória e Fluxo. Uma nota sugere que o autor escondeu o livro de propósito. Na vila de magos, alguém talvez saiba por quê.",
  "actors": {
    "pesquisador": {
      "npc": "[NPC_ESPECIFICO_ID]",
      "label": "[NPC_ESPECIFICO_NOME]"
    }
  },
  "vars": {
    "pistas_vila": 0,
    "pistas_floresta": 0,
    "verdade": 0,
    "decisao": 0
  },
  "start_node": "encontrar_grimorio",
  "fail_node": "grimorio_esfriou",
  "can_abandon": false,
  "triggers": [
    {
      "reach": {
        "x": "[X_GRIMORIO]",
        "y": "[Y_GRIMORIO]",
        "radius": 120
      },
      "node": "encontrar_grimorio",
      "unknown": true
    }
  ],
  "places": {
    "grimorio": {
      "x": "[X_GRIMORIO]",
      "y": "[Y_GRIMORIO]"
    },
    "arquivo": {
      "x": "[X_ARQUIVO]",
      "y": "[Y_ARQUIVO]"
    },
    "pesquisador": {
      "x": "[X_NPC]",
      "y": "[Y_NPC]"
    },
    "experimento": {
      "x": "[X_EXPERIMENTO]",
      "y": "[Y_EXPERIMENTO]"
    },
    "segunda_nota": {
      "x": "[X_SEGUNDA_NOTA]",
      "y": "[Y_SEGUNDA_NOTA]"
    },
    "manifestacao": {
      "x": "[X_MANIFESTACAO]",
      "y": "[Y_MANIFESTACAO]"
    },
    "destruicao": {
      "x": "[X_LOCAL_DESTRUICAO]",
      "y": "[Y_LOCAL_DESTRUICAO]"
    }
  },
  "facts": [
    {
      "id": "grimorio_encontrado",
      "title": "O grimório abandonado",
      "text": "Encontrei um grimório escondido na floresta. Seu conteúdo fala sobre memória e Fluxo. Uma nota próxima indica que o autor escondeu o livro de propósito e deixou registros de sua pesquisa na vila de magos.",
      "map": {
        "x": "[X_GRIMORIO]",
        "y": "[Y_GRIMORIO]"
      }
    },
    {
      "id": "pesquisa_memoria",
      "title": "A pesquisa interrompida",
      "text": "Uma antiga pesquisa da vila de magos investigava a possibilidade de preservar e reproduzir vestígios de memória através do Fluxo. O estudo foi interrompido após resultados considerados instáveis.",
      "map": {
        "x": "[X_ARQUIVO]",
        "y": "[Y_ARQUIVO]"
      }
    },
    {
      "id": "experimento_floresta",
      "title": "O local dos experimentos",
      "text": "O pesquisador utilizou uma região afastada da floresta para realizar seus experimentos. Marcas, anotações e manifestações de Fluxo indicam que o procedimento foi realizado ali repetidas vezes.",
      "map": {
        "x": "[X_EXPERIMENTO]",
        "y": "[Y_EXPERIMENTO]"
      }
    },
    {
      "id": "verdade_grimorio",
      "title": "As vozes perdidas",
      "text": "O grimório foi escrito por [NPC_ESPECIFICO_NOME]. Ele tentou preservar fragmentos da voz e das lembranças de uma pessoa que perdeu. O procedimento não preservou uma pessoa ou sua consciência. Apenas deixou vestígios mágicos que continuam repetindo fragmentos de sons e palavras.",
      "map": {
        "x": "[X_EXPERIMENTO]",
        "y": "[Y_EXPERIMENTO]"
      }
    }
  ],
  "nodes": {
    "encontrar_grimorio": {
      "title": "O livro abandonado",
      "text": "Encontrei um grimório parcialmente coberto por folhas e terra. A capa está danificada e não há nome de autor. Algumas páginas foram arrancadas. Ao lado, há um pedaço de papel dobrado.",
      "done_text": "Encontrei um grimório e uma nota que indica que o autor deixou registros na vila de magos.",
      "on_enter": {
        "interact": [
          {
            "id": "examinar_grimorio",
            "kind": "note",
            "place": "grimorio",
            "label": "Examinar o grimório",
            "title": "Páginas do grimório",
            "text": "O Fluxo conserva vestígios daquilo que atravessa.\n\nUma lembrança não é uma presença. Ainda assim, talvez seja possível preservar aquilo que permanece.\n\nA terceira tentativa apresentou resultados diferentes. Preciso continuar.",
            "fact": "leu_grimorio",
            "think": "Um grimório abandonado na floresta. O texto fala sobre memória e Fluxo, mas não consigo identificar seu autor."
          },
          {
            "id": "bilhete_inicial",
            "kind": "note",
            "place": "grimorio",
            "label": "Ler o papel dobrado",
            "title": "Anotação encontrada junto ao grimório",
            "text": "Não posso deixá-lo na vila.\n\nOs registros completos continuam onde os estudos eram realizados, mas este livro contém o suficiente para que alguém tente repetir o procedimento.\n\nSe alguém encontrar estas páginas, espero que tenha juízo para não continuar o que comecei.\n\nNão procure respostas apenas no livro.",
            "fact": "leu_bilhete_inicial",
            "think": "O autor escondeu o grimório de propósito. Ele menciona registros completos que ficaram na vila. Talvez alguém de lá reconheça este material.",
            "effects": {
              "set": {
                "pistas_vila": 1
              },
              "world_flag": {
                "grimorio_voz_encontrado": true
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "ler_bilhete",
          "type": "event",
          "event": "read_note",
          "ref": "bilhete_inicial",
          "text": "Descobrir a origem do grimório"
        }
      ],
      "next": [
        {
          "when": {
            "quest_obj": {
              "grimorio_voz_perdida": [
                "ler_bilhete"
              ]
            }
          },
          "to": "investigar_vila"
        }
      ]
    },
    "investigar_vila": {
      "title": "Os registros da vila",
      "text": "A nota menciona registros completos na vila de magos. O grimório parece estar relacionado a uma pesquisa antiga. Talvez os documentos da vila possam esclarecer sua origem.",
      "done_text": "Encontrei informações sobre a pesquisa e descobri que [NPC_ESPECIFICO_NOME] tem alguma ligação com ela.",
      "on_enter": {
        "interact": [
          {
            "id": "registro_memoria",
            "kind": "note",
            "place": "arquivo",
            "label": "Consultar documento antigo",
            "title": "Registro de pesquisa — Ressonância de memórias",
            "text": "O estudo sobre preservação de vestígios no Fluxo foi suspenso após divergências sobre os resultados.\n\nO responsável insistiu que os fragmentos poderiam ser reproduzidos por meio de procedimentos sucessivos.\n\nA comissão considerou os resultados inconclusivos e recomendou o encerramento.\n\nO pesquisador solicitou a retirada de seus materiais e deixou a instituição.\n\nAnotação na margem:\n\nSe alguém ainda souber alguma coisa sobre esse estudo, provavelmente será [NPC_ESPECIFICO_NOME]. Era próximo do pesquisador.",
            "fact": "leu_registro_memoria",
            "think": "A pesquisa foi interrompida, mas alguém retirou os materiais. [NPC_ESPECIFICO_NOME] parece ter alguma ligação com essa história.",
            "effects": {
              "add": {
                "pistas_vila": 1
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "entender_pesquisa",
          "type": "var",
          "var": "pistas_vila",
          "min": 2,
          "text": "Entender o que aconteceu com a antiga pesquisa"
        }
      ],
      "next": [
        {
          "when": {
            "quest_var_min": {
              "grimorio_voz_perdida.pistas_vila": 2
            }
          },
          "to": "conhecer_pesquisador"
        }
      ]
    },
    "conhecer_pesquisador": {
      "title": "Alguém que reconhece a escrita",
      "text": "[NPC_ESPECIFICO_NOME] reconheceu a escrita do grimório, mas evitou falar sobre o assunto. O documento antigo também menciona sua ligação com o pesquisador. Talvez uma conversa mais cuidadosa revele alguma coisa.",
      "done_text": "Descobri que [NPC_ESPECIFICO_NOME] conhece a pesquisa e sabe onde os experimentos eram realizados.",
      "objectives": [
        {
          "id": "conversar_pesquisador",
          "type": "talk",
          "actor": "pesquisador",
          "topic": "q_pesquisador_primeiro_contato",
          "text": "Conversar com [NPC_ESPECIFICO_NOME]"
        }
      ],
      "next": [
        {
          "to": "investigar_floresta"
        }
      ]
    },
    "investigar_floresta": {
      "title": "As marcas na floresta",
      "text": "O pesquisador mencionou que os experimentos aconteciam em uma região afastada da floresta. O lugar onde encontrei o grimório talvez não tenha sido escolhido por acaso. Há marcas e vestígios que merecem atenção.",
      "done_text": "Encontrei outra anotação e observei uma manifestação de Fluxo. Os experimentos deixaram vestígios naquele lugar.",
      "on_enter": {
        "interact": [
          {
            "id": "examinar_marcas",
            "place": "experimento",
            "label": "Examinar os símbolos no terreno",
            "anim": "idle",
            "time": 0.8,
            "think": "Esses símbolos parecem seguir o mesmo padrão de escrita encontrado no grimório. Alguém utilizou este lugar para realizar algum tipo de procedimento mágico.",
            "effects": {
              "add": {
                "pistas_floresta": 1
              }
            }
          },
          {
            "id": "segunda_nota",
            "kind": "note",
            "place": "segunda_nota",
            "label": "Retirar a página escondida",
            "title": "Página arrancada — Anotações pessoais",
            "text": "A primeira tentativa foi um fracasso.\n\nA segunda produziu uma voz. Não era exatamente a voz que eu lembrava, mas uma reprodução de algumas palavras.\n\nNa terceira, ela começou a repetir as mesmas frases, mesmo quando alterei o procedimento.\n\nAinda acredito que exista uma maneira de estabilizar o resultado.\n\nNo verso:\n\nNão posso continuar perto da vila. Preciso de silêncio. Preciso de tempo.",
            "fact": "leu_segunda_nota",
            "think": "O pesquisador estava tentando reproduzir uma voz. Talvez os fenômenos que ainda acontecem aqui estejam relacionados aos experimentos.",
            "effects": {
              "add": {
                "pistas_floresta": 1
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "investigar_local",
          "type": "var",
          "var": "pistas_floresta",
          "min": 2,
          "text": "Descobrir o que aconteceu naquele lugar"
        }
      ],
      "watch": [
        {
          "when": {
            "node_hours_min": 240
          },
          "to": "grimorio_esfriou"
        }
      ],
      "next": [
        {
          "when": {
            "quest_var_min": {
              "grimorio_voz_perdida.pistas_floresta": 2
            }
          },
          "to": "manifestacao_floresta"
        }
      ]
    },
    "manifestacao_floresta": {
      "title": "As vozes na floresta",
      "text": "As anotações descrevem tentativas de reproduzir uma voz. Durante a noite, talvez seja possível observar o que ainda permanece naquele lugar.",
      "done_text": "Observei a manifestação. As vozes parecem repetir fragmentos de uma mesma lembrança.",
      "objectives": [
        {
          "id": "observar_manifestacao",
          "type": "event",
          "event": "noticed",
          "ref": "voz_floresta",
          "text": "Observar o fenômeno na floresta"
        }
      ],
      "watch": [
        {
          "when": {
            "node_hours_min": 240
          },
          "to": "grimorio_esfriou"
        }
      ],
      "next": [
        {
          "to": "confrontar_pesquisador"
        }
      ]
    },
    "confrontar_pesquisador": {
      "title": "O que restou do experimento",
      "text": "As anotações e a manifestação parecem confirmar que o procedimento não foi interrompido corretamente. [NPC_ESPECIFICO_NOME] reconheceu o grimório desde o início. Agora tenho motivos para perguntar novamente sobre o que aconteceu.",
      "done_text": "Descobri a verdade sobre o grimório e sobre as vozes que permanecem na floresta.",
      "objectives": [
        {
          "id": "descobrir_verdade",
          "type": "var",
          "var": "verdade",
          "min": 1,
          "text": "Descobrir a verdade sobre o grimório"
        }
      ],
      "next": [
        {
          "when": {
            "quest_var_min": {
              "grimorio_voz_perdida.verdade": 1
            }
          },
          "to": "decidir_grimorio"
        }
      ]
    },
    "decidir_grimorio": {
      "title": "O destino do conhecimento",
      "text": "Descobri que [NPC_ESPECIFICO_NOME] tentou preservar fragmentos da voz de alguém que perdeu. O procedimento não preservou uma pessoa, apenas deixou repetições instáveis no Fluxo.\n\nO grimório ainda existe. Posso entregá-lo ao arquivo da vila, destruí-lo ou devolvê-lo ao pesquisador. Nenhuma dessas decisões muda o que aconteceu.",
      "done_text": "Decidi o destino do grimório.",
      "objectives": [
        {
          "id": "decidir",
          "type": "manual",
          "text": "Decidir o destino do grimório"
        }
      ]
    },
    "entregar_arquivo": {
      "title": "Conhecimento preservado",
      "text": "Decidi que o grimório deve permanecer na vila, sob responsabilidade do arquivo. O conhecimento não será utilizado livremente, mas também não será apagado.",
      "done_text": "Entreguei o grimório ao arquivo da vila.",
      "on_enter": {
        "interact": [
          {
            "id": "depositar_grimorio",
            "place": "arquivo",
            "label": "Depositar o grimório",
            "anim": "plant",
            "time": 1.2,
            "toast": "O grimório foi guardado no arquivo.",
            "think": "O livro não será esquecido. Talvez algum dia alguém consiga compreender o que aconteceu sem repetir os mesmos erros.",
            "effects": {
              "world_flag": {
                "grimorio_arquivado": true,
                "grimorio_destruido": false,
                "grimorio_devolvido": false
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "depositar",
          "type": "interact",
          "target": "depositar_grimorio",
          "text": "Entregar o grimório ao arquivo"
        }
      ],
      "next": [
        {
          "to": "grimorio_arquivado"
        }
      ]
    },
    "destruir_grimorio": {
      "title": "O conhecimento apagado",
      "text": "Decidi que o grimório não deve continuar existindo. Não quero que outra pessoa tente repetir o procedimento.",
      "done_text": "Destruí o grimório.",
      "on_enter": {
        "interact": [
          {
            "id": "queimar_grimorio",
            "place": "destruicao",
            "label": "Destruir o grimório",
            "anim": "chop",
            "time": 2.0,
            "toast": "As páginas se desfazem em cinzas.",
            "think": "O livro desapareceu. Não sei se destruí um conhecimento perigoso ou algo que deveria ter sido preservado.",
            "effects": {
              "world_flag": {
                "grimorio_arquivado": false,
                "grimorio_destruido": true,
                "grimorio_devolvido": false
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "destruir",
          "type": "interact",
          "target": "queimar_grimorio",
          "text": "Destruir o grimório"
        }
      ],
      "next": [
        {
          "to": "grimorio_destruido"
        }
      ]
    },
    "devolver_grimorio": {
      "title": "O livro retorna ao autor",
      "text": "Decidi devolver o grimório ao homem que o escreveu. O destino do conhecimento ficará nas mãos de quem viveu aquela experiência.",
      "done_text": "Devolvi o grimório ao pesquisador.",
      "on_enter": {
        "interact": [
          {
            "id": "entregar_ao_pesquisador",
            "place": "pesquisador",
            "label": "Entregar o grimório",
            "anim": "idle",
            "time": 1.0,
            "think": "Devolvi o grimório ao homem que o escreveu. O que ele fará com aquelas páginas agora não é mais uma decisão minha.",
            "effects": {
              "world_flag": {
                "grimorio_arquivado": false,
                "grimorio_destruido": false,
                "grimorio_devolvido": true
              }
            }
          }
        ]
      },
      "objectives": [
        {
          "id": "devolver",
          "type": "interact",
          "target": "entregar_ao_pesquisador",
          "text": "Devolver o grimório ao pesquisador"
        }
      ],
      "next": [
        {
          "to": "grimorio_devolvido"
        }
      ]
    },
    "grimorio_arquivado": {
      "end": "success",
      "title": "O conhecimento preservado",
      "text": "Entreguei o grimório ao arquivo da vila. O material será guardado e estudado com cautela. [NPC_ESPECIFICO_NOME] não parece completamente satisfeito, mas aceitou minha decisão.",
      "rewards": {
        "xp": 140,
        "learn": [
          "grimorio_encontrado",
          "pesquisa_memoria",
          "experimento_floresta",
          "verdade_grimorio"
        ],
        "world_flag": {
          "grimorio_arquivado": true,
          "grimorio_destruido": false,
          "grimorio_devolvido": false,
          "voz_floresta_encerrada": true
        },
        "relation": {
          "pesquisador": -1
        },
        "trust": {
          "pesquisador": 1
        }
      }
    },
    "grimorio_destruido": {
      "end": "success",
      "title": "As páginas em cinzas",
      "text": "Destruí o grimório. A vila não poderá estudar seu conteúdo, mas ninguém poderá utilizar aquelas páginas para repetir o experimento. [NPC_ESPECIFICO_NOME] demonstrou alívio, embora não parecesse feliz.",
      "rewards": {
        "xp": 130,
        "learn": [
          "grimorio_encontrado",
          "pesquisa_memoria",
          "experimento_floresta",
          "verdade_grimorio"
        ],
        "world_flag": {
          "grimorio_arquivado": false,
          "grimorio_destruido": true,
          "grimorio_devolvido": false,
          "voz_floresta_encerrada": true
        },
        "relation": {
          "pesquisador": 2
        },
        "trust": {
          "pesquisador": 2
        }
      }
    },
    "grimorio_devolvido": {
      "end": "success",
      "title": "O livro retorna ao autor",
      "text": "Devolvi o grimório ao pesquisador. Ele não prometeu destruí-lo nem continuar os estudos. Apenas agradeceu por eu não ter decidido por ele o destino de algo que escreveu.",
      "rewards": {
        "xp": 120,
        "learn": [
          "grimorio_encontrado",
          "pesquisa_memoria",
          "experimento_floresta",
          "verdade_grimorio"
        ],
        "world_flag": {
          "grimorio_arquivado": false,
          "grimorio_destruido": false,
          "grimorio_devolvido": true,
          "voz_floresta_encerrada": false
        },
        "relation": {
          "pesquisador": 4
        },
        "trust": {
          "pesquisador": 3
        }
      }
    },
    "grimorio_esfriou": {
      "end": "fail",
      "title": "As vozes desapareceram",
      "text": "Demorei demais. A manifestação na floresta desapareceu. Ainda tenho o grimório e algumas anotações, mas perdi a oportunidade de observar os vestígios diretamente. Talvez nunca descubra tudo o que aconteceu.",
      "rewards": {
        "xp": 35,
        "learn": [
          "grimorio_encontrado"
        ],
        "world_flag": {
          "grimorio_arquivado": false,
          "grimorio_destruido": false,
          "grimorio_devolvido": false,
          "voz_floresta_encerrada": true
        },
        "relation": {
          "pesquisador": -2
        },
        "trust": {
          "pesquisador": -2
        }
      }
    }
  },
  "topics": [
    {
      "id": "q_pesquisador_primeiro_contato",
      "label": "Você reconhece este grimório?",
      "requires": {
        "npc_id": [
          "[NPC_ESPECIFICO_ID]"
        ],
        "quest_node": {
          "grimorio_voz_perdida": [
            "conhecer_pesquisador"
          ]
        }
      },
      "replies": [
        {
          "text": "Onde encontrou isso?",
          "next": [
            "q_pesquisador_origem",
            "q_pesquisador_escrita"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_origem",
      "label": "Encontrei na floresta.",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Na floresta... Entendo. Faz sentido que tenha terminado lá.",
          "next": [
            "q_pesquisador_estudo",
            "q_pesquisador_encerrar"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_escrita",
      "label": "Você conhece a escrita?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Conheço. É uma forma antiga de registrar procedimentos relacionados ao Fluxo.",
          "next": [
            "q_pesquisador_estudo",
            "q_pesquisador_encerrar"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_estudo",
      "label": "Você participou daquela pesquisa?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Já faz muito tempo. Não há motivo para voltar àquilo.",
          "next": [
            "q_pesquisador_por_que",
            "q_pesquisador_local"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_por_que",
      "label": "Por que o estudo foi interrompido?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Porque os resultados não eram estáveis. Havia quem acreditasse que estávamos confundindo vestígios do Fluxo com lembranças completas.",
          "next": [
            "q_pesquisador_local",
            "q_pesquisador_encerrar"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_local",
      "label": "Onde os experimentos eram realizados?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Em uma região afastada da floresta. Eu precisava de silêncio e de um lugar onde o Fluxo não sofresse interferências.",
          "effects": {
            "quest": {
              "complete_obj": "conversar_pesquisador"
            },
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_pesquisador_encerrar",
      "label": "Não quero insistir.",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Agradeço. Há coisas que prefiro deixar no passado.",
          "effects": {
            "quest": {
              "complete_obj": "conversar_pesquisador"
            },
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_pesquisador_confissao",
      "label": "Encontrei suas anotações na floresta.",
      "important": true,
      "requires": {
        "quest_node": {
          "grimorio_voz_perdida": [
            "confrontar_pesquisador"
          ]
        },
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        },
        "quest_var_min": {
          "grimorio_voz_perdida.pistas_floresta": 2
        }
      },
      "replies": [
        {
          "text": "Então você encontrou o que deixei para trás...",
          "next": [
            "q_pesquisador_motivo",
            "q_pesquisador_vozes"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_motivo",
      "label": "O que você estava tentando fazer?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Eu perdi alguém muito importante. Não queria esquecer sua voz, suas palavras, os pequenos detalhes que desaparecem com o tempo.\n\nComecei estudando como o Fluxo conservava vestígios de experiências. Depois tentei preservar uma lembrança específica.\n\nNo início, parecia funcionar. Eu conseguia ouvir pequenos fragmentos. Uma palavra, uma frase, uma risada.",
          "next": [
            "q_pesquisador_trazer",
            "q_pesquisador_interromper"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_trazer",
      "label": "Você tentou trazer alguém de volta?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Não. Eu sabia que não era possível. Pelo menos, não daquela maneira.\n\nMas é fácil confundir uma lembrança com a presença de alguém quando se deseja muito que essa pessoa ainda estivesse aqui.",
          "next": [
            "q_pesquisador_vozes",
            "q_pesquisador_interromper"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_vozes",
      "label": "As vozes ainda estão na floresta?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Não são vozes de pessoas. Não existe ninguém preso ali. O Fluxo apenas conserva fragmentos que continuam sendo reproduzidos.\n\nQuando percebi que as palavras já não correspondiam às lembranças que eu tinha, abandonei o local.",
          "next": [
            "q_pesquisador_esconder",
            "q_pesquisador_decisao"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_interromper",
      "label": "Por que você parou?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "As palavras começaram a se repetir. Já não correspondiam às lembranças que eu tinha. Eu estava alimentando uma repetição, não preservando alguém.",
          "next": [
            "q_pesquisador_esconder",
            "q_pesquisador_decisao"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_esconder",
      "label": "Por que escondeu o grimório?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Porque não queria que alguém tentasse continuar o que fiz. Eu deveria ter destruído o livro, mas não consegui. Era o último registro de algo que, para mim, significava muito.",
          "next": [
            "q_pesquisador_decisao"
          ]
        }
      ]
    },
    {
      "id": "q_pesquisador_decisao",
      "label": "O que devo fazer com o grimório?",
      "follow_only": true,
      "requires": {
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Não vou fingir que sei o que deve ser feito. Pode ser que preservar esse conhecimento seja importante. Pode ser que destruí-lo seja a única maneira de impedir que alguém repita meu erro.\n\nO livro está com você. A decisão também.",
          "effects": {
            "set": {
              "verdade": 1
            },
            "quest": {
              "complete_obj": "descobrir_verdade"
            },
            "learn": "verdade_grimorio",
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_decisao_arquivo",
      "label": "Vou entregar o grimório ao arquivo da vila.",
      "requires": {
        "quest_node": {
          "grimorio_voz_perdida": [
            "decidir_grimorio"
          ]
        },
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Talvez seja melhor assim. Ao menos o conhecimento ficará guardado e ninguém precisará repetir os mesmos erros sem saber que eles já aconteceram.",
          "effects": {
            "quest": {
              "goto": "entregar_arquivo"
            },
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_decisao_destruir",
      "label": "Vou destruir o grimório.",
      "requires": {
        "quest_node": {
          "grimorio_voz_perdida": [
            "decidir_grimorio"
          ]
        },
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Não sei se essa é a decisão certa. Mas entendo por que alguém escolheria fazer isso.",
          "effects": {
            "quest": {
              "goto": "destruir_grimorio"
            },
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_decisao_devolver",
      "label": "Acho que o grimório pertence a você.",
      "requires": {
        "quest_node": {
          "grimorio_voz_perdida": [
            "decidir_grimorio"
          ]
        },
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "text": "Você voltou com ele... Durante muito tempo, achei que precisava apagar tudo. Talvez eu só precisasse parar de tentar ouvir o que já não está mais aqui.",
          "effects": {
            "quest": {
              "goto": "devolver_grimorio"
            },
            "end": true
          }
        }
      ]
    },
    {
      "id": "q_pesquisador_depois",
      "label": "E o grimório?",
      "requires": {
        "quest": {
          "grimorio_voz_perdida": [
            "done",
            "failed"
          ]
        },
        "quest_actor": {
          "grimorio_voz_perdida": "pesquisador"
        }
      },
      "replies": [
        {
          "when": {
            "quest_ending": {
              "grimorio_voz_perdida": [
                "grimorio_arquivado"
              ]
            }
          },
          "text": "Está no arquivo, então. Talvez seja melhor assim. Não quero que outra pessoa passe pelo que passei."
        },
        {
          "when": {
            "quest_ending": {
              "grimorio_voz_perdida": [
                "grimorio_destruido"
              ]
            }
          },
          "text": "Você o destruiu... Talvez algumas coisas devam permanecer apenas como lembranças."
        },
        {
          "when": {
            "quest_ending": {
              "grimorio_voz_perdida": [
                "grimorio_devolvido"
              ]
            }
          },
          "text": "Obrigado por não decidir por mim o que deveria ser feito com algo que eu mesmo escrevi."
        },
        {
          "when": {
            "quest_ending": {
              "grimorio_voz_perdida": [
                "grimorio_esfriou"
              ]
            }
          },
          "text": "A manifestação desapareceu? Talvez fosse inevitável. O que restou está nas páginas daquele livro."
        },
        {
          "text": "Há coisas que prefiro deixar no passado."
        }
      ]
    }
  ],
  "schedules": [
    {
      "actor": "pesquisador",
      "nodes": [
        "investigar_floresta",
        "manifestacao_floresta"
      ],
      "from": 22,
      "to": 24,
      "place": "experimento",
      "actions": [
        "look_around"
      ],
      "secret": true,
      "convo": "visita_floresta",
      "on_spotted": {
        "add": {
          "pistas_floresta": 1
        }
      }
    }
  ],
  "convos": {
    "visita_floresta": {
      "radius": 150,
      "fact": "viu_pesquisador_floresta",
      "effects": {
        "add": {
          "pistas_floresta": 1
        }
      },
      "lines": [
        {
          "who": "pesquisador",
          "text": "Ainda está aqui..."
        },
        {
          "who": "pesquisador",
          "text": "Eu achei que tudo tivesse desaparecido."
        },
        {
          "who": "pesquisador",
          "text": "Não deveria ter voltado."
        },
        {
          "who": "pesquisador",
          "text": "Não há mais nada para ouvir."
        }
      ]
    }
  },
  "notices": [
    {
      "id": "voz_floresta",
      "place": "manifestacao",
      "radius": 110,
      "nodes": [
        "investigar_floresta",
        "manifestacao_floresta"
      ],
      "from": 20,
      "to": 4,
      "text": "Há algo estranho no ar. Pequenos fragmentos de palavras parecem surgir entre os sons da floresta...",
      "fact": "observou_voz_floresta",
      "effects": {
        "add": {
          "pistas_floresta": 1
        }
      }
    },
    {
      "id": "marcas_experimento",
      "place": "experimento",
      "radius": 100,
      "nodes": [
        "investigar_floresta"
      ],
      "text": "Há símbolos parcialmente apagados no terreno. Eles parecem seguir o mesmo padrão de escrita do grimório.",
      "fact": "viu_marcas_experimento"
    }
  ]
}