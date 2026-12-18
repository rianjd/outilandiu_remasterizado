#!/usr/bin/env python3
# Gera banco grande de falas tagueadas (naturais) + ações interligadas.
# Determinístico. Saída: data/dialogue/bank_*.json + index.json + actions.json (mantém se existir)
import json, os, hashlib, random

random.seed(2026)
ROOT = os.path.join(os.path.dirname(__file__), "..", "data", "dialogue")
os.makedirs(ROOT, exist_ok=True)

SPECIES = ["human", "dwarf", "mage", "fairy", "dragon"]
SEX = ["m", "f"]
BIOMES = ["grass", "snow", "desert", "swamp"]
PHASES = ["dawn", "day", "dusk", "night"]
REL = ["stranger", "acquaintance", "friend", "close", "rival"]
MOODS = ["neutral", "happy", "sad", "angry", "scared", "tired"]
WEATHER = ["clear", "rain", "snow", "storm"]
ROLES = ["farmer", "fisher", "guard", "merchant", "innkeeper", "villager", "blacksmith", "healer"]

def hid(prefix, *parts):
    raw = "|".join([prefix] + [str(p) for p in parts])
    return prefix + "_" + hashlib.md5(raw.encode()).hexdigest()[:10]

def entry(prefix, text, intent, tags=None, weight=1, effects=None, conditions=None, actions=None):
    e = {
        "id": hid(prefix, text, json.dumps(tags or {}, sort_keys=True), json.dumps(actions or [], sort_keys=True)),
        "intent": intent,
        "text": text,
        "tags": tags or {},
        "weight": weight,
    }
    if actions:
        e["actions"] = actions
    if effects:
        e["effects"] = effects
    if conditions:
        e["conditions"] = conditions
    return e

bank = []

# ---------- Natural line pools ----------
GREET = {
    "dawn": {
        "m": {
            "stranger": ["E aí.", "Bom dia.", "Tá cedo, hein.", "Opa. Madrugou."],
            "acquaintance": ["E aí, beleza?", "Bom dia. Tudo certo?", "Opa, cedo hoje."],
            "friend": ["E aí! Dormiu bem?", "Fala! Tudo certo?", "Bom dia! Achei que nem ia te ver."],
            "close": ["E aí, cara! Sumiu, hein.", "Bom dia! Já tava sentindo falta.", "Fala! Tudo em paz?"],
            "rival": ["...Bom dia.", "Hm. É você.", "Tá cedo pra te ver."],
        },
        "f": {
            "stranger": ["Oi. Bom dia.", "Oi... tá cedo, né?", "Bom dia."],
            "acquaintance": ["Oi! Tudo bem?", "Bom dia! Tudo certo por aí?", "Oi, cedo hoje!"],
            "friend": ["E aí! Tudo bem?", "Oi! Que bom te ver.", "Bom dia! Dormiu bem?"],
            "close": ["Oii! Finalmente apareceu.", "E aí! Tava com saudade.", "Bom dia! Vem cá, tudo bem?"],
            "rival": ["Oi.", "Ah. Você.", "Bom dia... eu acho."],
        },
    },
    "day": {
        "m": {
            "stranger": ["E aí.", "Opa.", "Fala."],
            "acquaintance": ["E aí, tudo certo?", "Opa. Beleza?", "Fala, tranquilo?"],
            "friend": ["E aí! Suave?", "Fala! Como é que tá?", "Opa! Tudo certo?"],
            "close": ["E aí, irmão! Tranquilo?", "Fala! Por onde você andava?", "Opa! Bom te ver."],
            "rival": ["Hmph.", "Fala.", "O que foi?"],
        },
        "f": {
            "stranger": ["Oi.", "Olá.", "Oi, tudo bem?"],
            "acquaintance": ["Oi! Tudo bem?", "E aí, beleza?", "Oi! Como vai?"],
            "friend": ["Oi! Que bom te ver.", "E aí! Tudo certo?", "Oi! Saudade."],
            "close": ["Ei! Vem aqui!", "Oi! Tava pensando em você.", "E aí! Tudo bem mesmo?"],
            "rival": ["Oi.", "Sei.", "Oi..."],
        },
    },
    "dusk": {
        "m": {
            "stranger": ["Boa tarde.", "E aí.", "Opa."],
            "acquaintance": ["E aí, boa tarde.", "Opa. Tudo certo?", "Boa tarde. Cansado?"],
            "friend": ["E aí! Sobreviveu ao dia?", "Fala! Dia longo, né?", "Opa! Tudo certo?"],
            "close": ["E aí! Pensei que não vinha mais.", "Fala, irmão. Dia puxado?", "Opa! Senta aí."],
            "rival": ["Tarde.", "Hm.", "Ainda por aqui?"],
        },
        "f": {
            "stranger": ["Boa tarde.", "Oi.", "Oi... boa tarde."],
            "acquaintance": ["Oi! Boa tarde.", "E aí, tudo bem?", "Boa tarde! Dia cheio?"],
            "friend": ["Oi! Como foi o dia?", "E aí! Ufa, fim de dia.", "Oi! Tudo certo?"],
            "close": ["Ei! Chegou bem.", "Oi! Senta um pouco, vai.", "E aí! Tava te esperando."],
            "rival": ["Boa tarde.", "Oi.", "Ah. É você."],
        },
    },
    "night": {
        "m": {
            "stranger": ["Boa noite.", "E aí. Ainda acordado?", "Opa. Tarde, hein."],
            "acquaintance": ["E aí. Tudo certo?", "Boa noite. Não dormiu?", "Opa. Tudo tranquilo?"],
            "friend": ["E aí! Ainda de pé?", "Fala! Noite longa, né?", "Opa! Tudo bem?"],
            "close": ["E aí! Não consegue dormir também?", "Fala, irmão. Tudo certo?", "Opa. Bom te ver, mesmo tarde."],
            "rival": ["Boa noite.", "Hm. Some não?", "Tarde pra conversa."],
        },
        "f": {
            "stranger": ["Boa noite.", "Oi... tá tarde.", "Boa noite. Tudo bem?"],
            "acquaintance": ["Oi. Tudo certo?", "Boa noite! Ainda acordada.", "Oi. Noite estranha, né?"],
            "friend": ["Oi! Não dormiu?", "E aí! Tudo bem?", "Boa noite! Que bom te ver."],
            "close": ["Ei... não dorme tarde, tá?", "Oi! Vem cá, fica aqui um pouco.", "E aí! Ainda bem que você apareceu."],
            "rival": ["Boa noite.", "Oi.", "...Oi."],
        },
    },
}

FAREWELL = {
    "m": {
        "stranger": ["Até.", "Falou.", "Fica bem."],
        "acquaintance": ["Até mais.", "Falou, se cuida.", "A gente se vê."],
        "friend": ["Falou! Se cuida.", "Até mais, viu.", "Vai lá. A gente se tromba."],
        "close": ["Vai com cuidado, tá?", "Até já. Volta inteiro.", "Falou, irmão. Se cuida."],
        "rival": ["Vai logo.", "Tchau.", "Some."],
    },
    "f": {
        "stranger": ["Tchau.", "Até.", "Se cuida."],
        "acquaintance": ["Até mais!", "Tchau, se cuida.", "A gente se vê."],
        "friend": ["Até! Se cuida, tá?", "Vai lá! Volta depois.", "Tchau! Boa sorte."],
        "close": ["Se cuida mesmo, tá?", "Volta logo.", "Até já. Fico esperando."],
        "rival": ["Tchau.", "Tá.", "Vai."],
    },
}

# smalltalk - natural, short, not ambient narration
SMALLTALK = {
    "farmer": [
        "A terra tá meio teimosa esse ano.", "Tenho que acordar cedo amanhã de novo.", "O bicho mexeu na cerca outra vez.",
        "Se a chuva ajudar, dá bom.", "Minhas costas tão acabadas.", "Tô cansado, mas fazer o quê.",
        "Você entende de planta?", "A vida aqui é simples. E pesada.", "Nem todo dia é igual na roça.",
    ],
    "fisher": [
        "O rio tá estranho hoje.", "Quase peguei um grandão ontem.", "Cheiro de peixe não sai nunca, né.",
        "O peixe some quando você mais precisa.", "Cê pesca?", "Melhor pescar do que ficar parado.",
        "A água conta coisa se você prestar atenção.", "Perdi uma isca boa ontem.",
    ],
    "guard": [
        "Tô de olho.", "Ronda longa hoje.", "Se vir algo estranho, me fala.",
        "Não confio nesse silêncio.", "Meu pé tá doendo, mas não posso parar.", "Já vi coisa pior.",
        "Fica atento por aí.", "Aqui é calmo. Gosto assim.", "Ninguém entra sem eu ver.",
    ],
    "merchant": [
        "Tô com coisa boa hoje.", "Se precisar de algo, fala.", "Preço justo, sem enrolação.",
        "Já rodei muito pra chegar aqui.", "Tem dias que não vendo nada.", "Quer ver o que tenho?",
        "Negócio é negócio, né.", "Sempre aparece alguém precisando de algo.",
    ],
    "innkeeper": [
        "Quer comer alguma coisa?", "Tem cama limpa lá dentro.", "Sempre chega gente com história pra contar.",
        "Hoje o dia foi cheio.", "Se quiser descansar, pode ficar.", "A comida tá simples, mas tá boa.",
        "Você parece cansado.", "Viaja muito?",
    ],
    "villager": [
        "Dia igual aos outros.", "Conheço todo mundo aqui.", "Às vezes enjoa, mas é casa.",
        "Você é novo por aqui?", "Tá precisando de algo?", "Aqui a gente se vira.",
        "Ouvi um barulho estranho ontem.", "A vida segue.",
    ],
    "blacksmith": [
        "Mão calejada, mas orgulhosa.", "Se quebrar algo, traz aqui.", "Metal bom é outra coisa.",
        "O fogo não perdoa bobeira.", "Tô terminando uma peça.", "Quer uma lâmina decente?",
        "Trabalho pesado, mas honesto.", "Nada como ferramenta bem feita.",
    ],
    "healer": [
        "Você tá bem?", "Se doer, me procura.", "Nem toda ferida é de faca.",
        "Erva errada faz estrago.", "Já vi gente ignorar machucado e se dar mal.", "Descanso também é remédio.",
        "Bebe água. Sério.", "Tô com pouco remédio aqui.",
    ],
}

ASK_HELP = {
    "farmer": [
        ("Me ajuda com a colheita?", "offer_quest", {"offer_quest":"harvest"}, ["point_direction"]),
        ("Tem bicho mexendo na plantação. Dá uma olhada?", "offer_quest", {"offer_quest":"clear_pests"}, ["look_around","point_direction"]),
        ("Tô precisando de umas tábuas. Consegue?", "request_item", {"request_item_id":1}, ["shrug"]),
        ("Me dá uma mão aqui rapidinho?", "offer_quest", {"offer_quest":"help_farm"}, ["nod"]),
    ],
    "fisher": [
        ("Me falta isca. Tem carne aí?", "request_item", {"request_item_id":4}, ["shrug"]),
        ("Vi algo estranho no rio. Vai olhar?", "offer_quest", {"offer_quest":"check_river"}, ["point_direction","look_around"]),
        ("Os peixes sumiram. Isso tá errado.", "offer_quest", {"offer_quest":"investigate_river"}, ["look_around"]),
    ],
    "guard": [
        ("Vi pegada estranha perto da vila. Confere pra mim?", "offer_quest", {"offer_quest":"investigate_tracks"}, ["point_direction"]),
        ("Me ajuda na ronda?", "offer_quest", {"offer_quest":"patrol"}, ["nod"]),
        ("Um viajante sumiu na estrada. Procura ele.", "offer_quest", {"offer_quest":"find_traveler"}, ["point_direction"]),
    ],
    "merchant": [
        ("Tô esperando uma entrega. Busca pra mim?", "offer_quest", {"offer_quest":"delivery"}, ["point_direction"]),
        ("Preciso de couro. Você tem?", "request_item", {"request_item_id":4}, ["nod"]),
        ("Tem ladrão de carga por aí. Fica ligado.", "warn", {}, ["look_around"]),
    ],
    "innkeeper": [
        ("Acabou a lenha. Traz umas toras?", "request_item", {"request_item_id":1}, ["shrug"]),
        ("Preciso de ervas pro caldo. Pega pra mim?", "offer_quest", {"offer_quest":"gather_herbs"}, ["nod"]),
        ("Um hóspede esqueceu uma bolsa na estrada. Acha?", "offer_quest", {"offer_quest":"lost_bag"}, ["point_direction"]),
    ],
    "villager": [
        ("Meu gato sumiu. Viu ele?", "offer_quest", {"offer_quest":"find_cat"}, ["look_around"]),
        ("Pode levar isso pro vizinho?", "offer_quest", {"offer_quest":"deliver_message"}, ["give_item"]),
        ("Tô preocupado com um parente no bosque.", "offer_quest", {"offer_quest":"check_woods"}, ["point_direction"]),
    ],
    "blacksmith": [
        ("Tô sem minério. Se achar, me traz.", "request_item", {"request_item_id":1}, ["nod"]),
        ("Quero testar essa lâmina. Mata uns bichos com ela?", "offer_quest", {"offer_quest":"test_weapon"}, ["offer_quest"]),
        ("Traz couro bom que eu te faço algo.", "offer_quest", {"offer_quest":"bring_leather"}, ["nod"]),
    ],
    "healer": [
        ("Preciso de erva rara. Procura pra mim?", "offer_quest", {"offer_quest":"gather_rare_herb"}, ["point_direction"]),
        ("Traz água limpa, rápido.", "offer_quest", {"offer_quest":"fetch_water"}, ["point_direction"]),
        ("Vi um cogumelo vermelho no pântano. Pega com cuidado.", "offer_quest", {"offer_quest":"swamp_mushroom"}, ["point_direction"]),
    ],
}

TASK_COMPLETE = {
    "m": ["Boa. Valeu mesmo.", "Resolveu? Show.", "Mandou bem.", "Isso aí. Obrigado.", "Ajudou demais."],
    "f": ["Obrigada! Sério.", "Você conseguiu! Ufa.", "Valeu mesmo!", "Ajudou demais, obrigada.", "Que alívio. Obrigada."],
}

RUMORS = [
    "Ouvi que tem ruína velha pro norte.", "Dizem que viram um draco nas montanhas.",
    "Tem uma caverna com cristal brilhando por aí.", "Um mago sumiu faz tempo. Ninguém sabe.",
    "A vila vizinha tá pedindo ajuda.", "Dizem que tem coisa enterrada perto do rio.",
    "Tem um lobo enorme rondando a floresta.", "Dizem que antes da Ruptura isso aqui era outro lugar.",
    "Juro que vi uma fada perto da lua cheia.", "O preço do couro subiu na cidade.",
    "Tem bandido na estrada, cuidado.", "Dizem que a água do poço velho cura ferida.",
    "Teve gente que entrou na mata e não voltou.", "Ouvi barulho de metal vindo das ruínas.",
]

LORE = [
    "O Fluxo tá em tudo. Até na gente.", "Minha avó falava da Era das Rupturas como se fosse ontem.",
    "Tem ruína que ninguém sabe quem fez.", "Dizem que antes da Ruptura o mundo era outro.",
    "Magia existe, sim. Usar bem é que é difícil.", "Ninguém manda no mundo todo. Nunca mandou.",
    "Cada vila tem seu jeito.", "Já vi objeto mágico que ninguém explica.",
    "Draco é o que sobrou de elfos que tentaram roubar o poder dos dragões.", "Fada não é conto. Eu já vi... acho.",
    "Nem todo mago é igual.", "Gente é gente, não importa a espécie.",
]

WEATHER = {
    ("clear","grass"): ["Tempo bom hoje.", "Céu limpo, pelo menos.", "Dá pra trabalhar tranquilo."],
    ("rain","grass"): ["Essa chuva não para.", "Vai virar lama isso aí.", "Chuva boa pra terra, péssima pra andar."],
    ("storm","grass"): ["Que tempestade, hein.", "Esse vento tá brabo.", "Melhor não sair agora."],
    ("clear","snow"): ["Frio, mas pelo menos tá limpo.", "Céu aberto e gelo no chão.", "Bonito, mas congela."],
    ("snow","snow"): ["Tá nevando de novo.", "Muita neve pra pouco pé.", "Isso não vai parar tão cedo."],
    ("storm","snow"): ["Nevasca feia. Fica perto do fogo.", "Esse vento corta.", "Lá fora tá perigoso."],
    ("clear","desert"): ["Calor doido hoje.", "Sol rachando.", "Bebe água, sério."],
    ("storm","desert"): ["Vem areia aí!", "Tempestade de areia. Cobre o rosto!", "Não dá pra enxergar nada."],
    ("clear","swamp"): ["Pelo menos não tá chovendo.", "Calor úmido, que saco.", "Mosquito demais."],
    ("rain","swamp"): ["Chuva no pântano é pedir lama.", "Mais água era só o que faltava.", "Vai alagar tudo."],
}

DANGER = {
    "grass":["Cuidado com os ogros na mata.", "Vi bicho grande entre as árvores.", "Não vai longe sozinho."],
    "snow":["Lobo por aqui caça em bando.", "Na neve você não ouve eles chegando.", "Frio não é o único perigo."],
    "desert":["A areia esconde bicho.", "Silêncio demais no deserto é cilada.", "Nem tudo que parece pedra é pedra."],
    "swamp":["O pântano puxa quem bobeia.", "Tem coisa viva nessa lama.", "Pisa errado e afunda."],
}

NIGHT = ["De noite os bicho fica ousado.", "Não pega estrada depois do escuro.", "Ouvi grito na floresta de noite. Não fui ver.", "Leva tocha. E arma."]

MOOD_LINES = {
    "happy":["Tô de boa hoje.", "Hoje o dia rendeu.", "Tô numa boa."],
    "sad":["Hoje não tá fácil.", "Tô meio pra baixo.", "É... deixa quieto."],
    "angry":["Tô sem paciência.", "Não me enche hoje.", "Tô irritado."],
    "scared":["Tô com um mau pressentimento.", "Ouvi barulho estranho.", "Tem algo errado."],
    "tired":["Tô morto de cansaço.", "Não dormi nada.", "Só queria deitar."],
    "neutral":["Tudo normal por aqui.", "Nada demais.", "Seguindo."],
}

# actions by intent/mood (interlinked)
ACT = {
    "greeting": {
        "friend": ["wave","nod","step_closer"], "close": ["wave","step_closer"], "stranger": ["nod","none","look_around"],
        "acquaintance": ["nod","wave"], "rival": ["cross_arms","none","backoff"]
    },
    "farewell": {"friend":["wave","nod"],"close":["wave","step_closer"],"rival":["cross_arms","none"],"stranger":["nod","none"],"acquaintance":["nod","wave"]},
    "small_talk": {"happy":["laugh","nod"],"sad":["sigh","shrug"],"angry":["cross_arms","shrug"],"scared":["look_around","laugh_nervous"],"tired":["sigh","shrug"],"neutral":["shrug","nod","none"]},
    "gossip": {"default":["whisper","look_around","shrug"]},
    "rumor": {"default":["look_around","whisper","point_direction"]},
    "danger_warning": {"default":["point_direction","look_around","scared_startle"]},
    "world_reaction": {"npc_died":["cry","pray","sigh"], "monster_attack":["scared_startle","look_around","backoff"], "theft":["cross_arms","look_around"], "default":["sigh","look_around","nod"]},
    "ask_for_help": {"default":["point_direction","beg","nod"]},
    "request_item": {"default":["beg","shrug","nod"]},
    "task_complete": {"default":["nod","wave","give_item"]},
    "player_low_health": {"default":["look_around","point_direction","scared_startle"]},
    "mood_line": {"happy":["laugh"],"sad":["sigh","cry"],"angry":["cross_arms","threaten"],"scared":["scared_startle","backoff","look_around"],"tired":["sigh"],"neutral":["none","shrug"]},
}

def pick_actions(intent, ctx, extra=None):
    out = []
    # mood/event specific
    mood = ctx.get("mood")
    rel = ctx.get("relation")
    ev = ctx.get("event")
    m = ACT.get(intent, {})
    cand = []
    if intent == "world_reaction" and ev in m:
        cand = m[ev]
    elif intent in ("greeting","farewell") and rel in m:
        cand = m[rel]
    elif intent in ("small_talk","mood_line") and mood in m:
        cand = m[mood]
    else:
        cand = m.get("default", m.get("neutral", ["none"]))
    if extra:
        cand = extra + cand
    # pick 1-2 deterministic-ish by hash
    base = hid("act", intent, json.dumps(ctx, sort_keys=True))
    r = int(base[-4:], 16)
    if cand:
        out.append(cand[r % len(cand)])
        if len(cand) > 1 and r % 3 == 0:
            out.append(cand[(r+1) % len(cand)])
    # scared can escalate to flee
    if ctx.get("mood") == "scared" and ctx.get("personality") == "coward" and "flee" not in out:
        if r % 2 == 0:
            out.append("flee")
    # dedupe preserve order
    seen=set(); res=[]
    for a in out:
        if a not in seen:
            seen.add(a); res.append(a)
    return res

# ---------- build ----------
# greetings
for phase in PHASES:
    for sex in SEX:
        for rel in REL:
            for role in ROLES:
                for biome in BIOMES:
                    lines = GREET[phase][sex][rel]
                    for line in lines:
                        ctx = {"species":"human","sex":sex,"phase":phase,"relation":rel,"role":role,"biome":biome}
                        acts = pick_actions("greeting", ctx)
                        bank.append(entry("greet", line, "greeting", ctx, weight=2, actions=acts))
    # non-human short greetings
    for rel in ["stranger","acquaintance","friend","close","rival"]:
        for biome in BIOMES:
            bank.append(entry("greet_dw", "E aí. Firme?", "greeting", {"species":"dwarf","sex":"m","phase":phase,"relation":rel,"biome":biome}, weight=2, actions=pick_actions("greeting",{"relation":rel,"species":"dwarf"})))
            bank.append(entry("greet_dw", "Oi. Tudo firme?", "greeting", {"species":"dwarf","sex":"f","phase":phase,"relation":rel,"biome":biome}, weight=2, actions=pick_actions("greeting",{"relation":rel,"species":"dwarf"})))
            bank.append(entry("greet_mg", "Oi. Sentiu isso também?", "greeting", {"species":"mage","sex":"m","phase":phase,"relation":rel,"biome":biome}, weight=1, actions=pick_actions("greeting",{"relation":rel,"species":"mage"})+["look_around"]))
            bank.append(entry("greet_mg", "Oi. O Fluxo tá estranho hoje.", "greeting", {"species":"mage","sex":"f","phase":phase,"relation":rel,"biome":biome}, weight=1, actions=pick_actions("greeting",{"relation":rel,"species":"mage"})+["look_around"]))
            bank.append(entry("greet_fa", "Oi oi!", "greeting", {"species":"fairy","phase":phase,"relation":rel,"biome":biome}, weight=2, actions=["wave","laugh"] if rel in ("friend","close") else ["wave"]))
            bank.append(entry("greet_dr", "Hm. Você.", "greeting", {"species":"dragon","phase":phase,"relation":rel,"biome":biome}, weight=1, actions=["nod","look_around"]))

# farewells
for sex in SEX:
    for rel in REL:
        for phase in PHASES:
            for role in ROLES:
                for line in FAREWELL[sex][rel]:
                    ctx={"sex":sex,"relation":rel,"phase":phase,"role":role,"species":"human"}
                    bank.append(entry("bye", line, "farewell", ctx, weight=1, actions=pick_actions("farewell",ctx)))

# smalltalk
for role, lines in SMALLTALK.items():
    for line in lines:
        for sex in SEX:
            for rel in ["stranger","acquaintance","friend","close"]:
                for phase in PHASES:
                    for mood in ["neutral","happy","tired"]:
                        ctx={"role":role,"sex":sex,"relation":rel,"phase":phase,"mood":mood,"species":"human"}
                        bank.append(entry("small", line, "small_talk", ctx, weight=1, actions=pick_actions("small_talk",ctx)))

# mood lines
for mood, lines in MOOD_LINES.items():
    for line in lines:
        for sex in SEX:
            for role in ROLES:
                for phase in PHASES:
                    for rel in REL:
                        ctx={"mood":mood,"sex":sex,"role":role,"phase":phase,"relation":rel,"species":"human"}
                        bank.append(entry("mood", line, "mood_line", ctx, weight=1, actions=pick_actions("mood_line",ctx)))

# weather
for (weather, biome), lines in WEATHER.items():
    for line in lines:
        for sex in SEX:
            for phase in PHASES:
                for rel in ["stranger","acquaintance","friend","close"]:
                    for role in ROLES:
                        ctx={"weather":weather,"biome":biome,"sex":sex,"phase":phase,"relation":rel,"role":role,"species":"human"}
                        acts=["shrug"] if weather=="clear" else ["look_around","shrug"]
                        bank.append(entry("weather", line, "weather_talk", ctx, weight=1, actions=acts))

# ask for help / request
for role, items in ASK_HELP.items():
    for (line, kind, eff, acts) in items:
        for sex in SEX:
            for rel in ["stranger","acquaintance","friend","close"]:
                for phase in PHASES:
                    ctx={"role":role,"sex":sex,"relation":rel,"phase":phase,"species":"human"}
                    bank.append(entry("ask", line, "ask_for_help", ctx, weight=2, actions=acts+pick_actions("ask_for_help",ctx), effects=eff))

# task complete
for sex in SEX:
    for line in TASK_COMPLETE[sex]:
        for role in ROLES:
            for rel in ["acquaintance","friend","close"]:
                ctx={"sex":sex,"role":role,"relation":rel,"species":"human"}
                bank.append(entry("done", line, "task_complete", ctx, weight=2, actions=pick_actions("task_complete",ctx), effects={"relation_delta":1}))

# rumors
for r in RUMORS:
    for sex in SEX:
        for role in ROLES:
            for rel in ["acquaintance","friend","close"]:
                ctx={"sex":sex,"role":role,"relation":rel,"species":"human"}
                bank.append(entry("rumor", r, "rumor", ctx, weight=1, actions=pick_actions("rumor",ctx)))

# lore
for l in LORE:
    for role in ROLES:
        for rel in ["acquaintance","friend","close"]:
            for sex in SEX:
                ctx={"sex":sex,"role":role,"relation":rel,"species":"human"}
                bank.append(entry("lore", l, "lore_talk", ctx, weight=1, actions=["nod","shrug"]))

# world reactions (while away)
EVENTS = {
    "npc_died": [
        "Você soube do {name}? Morreu.", "Mataram o {name}... quer dizer, acharam morto.", "O {name} se foi. Tá pesado aqui.",
        "Pois é... o {name} morreu enquanto você tava fora."
    ],
    "monster_attack": [
        "Um bicho entrou aqui e feriu o {name}.", "Teve ataque enquanto você tava fora. Foi feio.",
        "Quase deu ruim. Monstro apareceu do nada.", "A gente se virou, mas o susto foi grande."
    ],
    "harvest_good": [
        "A colheita rendeu bem.", "Conseguimos juntar bastante.", "Dessa vez a terra ajudou."
    ],
    "harvest_bad": [
        "A colheita foi uma droga.", "Perdemos boa parte da plantação.", "Vai faltar coisa esse mês."
    ],
    "stranger_arrived": [
        "Passou um estranho por aqui.", "Chegou gente nova. Ninguém conhece.", "Um viajante dormiu aqui. Falou pouco."
    ],
    "theft": [
        "Roubaram coisa no armazém.", "Sumiu mercadoria. Ninguém viu nada.", "Tem ladrão por aqui."
    ],
    "birth": [
        "Nasceu um bebê na vila!", "Teve nascimento enquanto você tava fora.", "Tem criança nova por aqui."
    ],
    "festival": [
        "Teve festa na praça. Foi boa.", "A vila comemorou. Você perdeu.", "Rolou uma festa por aqui."
    ],
}
NAMES = ["Tomas","Mira","Borin","Lena","Darian","Sora","Kael","Nia"]
for ev, lines in EVENTS.items():
    for tmpl in lines:
        names = NAMES if "{name}" in tmpl else [""]
        for name in names:
            text = tmpl.replace("{name}", name)
            for sex in SEX:
                for rel in ["acquaintance","friend","close"]:
                    for phase in PHASES:
                        ctx={"event":ev,"sex":sex,"relation":rel,"phase":phase,"species":"human"}
                        bank.append(entry("ev", text, "world_reaction", ctx, weight=2, actions=pick_actions("world_reaction",ctx), conditions={"event_recent":ev}))

# danger/night/player low hp
for biome, lines in DANGER.items():
    for line in lines:
        for role in ["guard","villager","farmer","fisher","merchant","innkeeper"]:
            for sex in SEX:
                for phase in ["dusk","night","day"]:
                    ctx={"biome":biome,"role":role,"sex":sex,"phase":phase,"species":"human"}
                    bank.append(entry("danger", line, "danger_warning", ctx, weight=2, actions=pick_actions("danger_warning",ctx)))
for line in NIGHT:
    for role in ROLES:
        for sex in SEX:
            for rel in REL:
                ctx={"phase":"night","role":role,"sex":sex,"relation":rel,"species":"human"}
                bank.append(entry("night", line, "night_warning", ctx, weight=2, actions=["look_around","point_direction"]))
LOW_HP_M = ["Você tá zoado. Se cuida.", "Tá sangrando. Para um pouco.", "Vai morrer desse jeito. Se cura."]
LOW_HP_F = ["Você tá machucado! Se cuida.", "Para e se cura, por favor.", "Você tá mal. Descansa um pouco."]
for line in LOW_HP_M:
    for role in ["healer","villager","guard","innkeeper"]:
        for rel in REL:
            ctx={"sex":"m","role":role,"relation":rel,"species":"human"}
            bank.append(entry("lowhp", line, "player_low_health", ctx, weight=3, actions=pick_actions("player_low_health",ctx), conditions={"player_hp_below":0.35}))
for line in LOW_HP_F:
    for role in ["healer","villager","guard","innkeeper"]:
        for rel in REL:
            ctx={"sex":"f","role":role,"relation":rel,"species":"human"}
            bank.append(entry("lowhp", line, "player_low_health", ctx, weight=3, actions=pick_actions("player_low_health",ctx), conditions={"player_hp_below":0.35}))

# gossip
GOSSIP = [
    ("Ouvi que o {other} tá escondendo algo.", ["whisper","look_around"]),
    ("O {other} anda estranho, né?", ["shrug","look_around"]),
    ("Dizem que o {other} brigou com alguém.", ["whisper"]),
    ("Confio no {other}. Gente boa.", ["nod"]),
    ("Não confio muito no {other}.", ["cross_arms","look_around"]),
    ("O {other} sumiu esses dias.", ["shrug"]),
]
OTHERS = ["fazendeiro","pescador","guarda","mercador","estalajadeiro","ferreiro","curandeiro","viajante"]
for other in OTHERS:
    for line, acts in GOSSIP:
        for sex in SEX:
            for rel in ["acquaintance","friend","close"]:
                ctx={"sex":sex,"relation":rel,"species":"human","about_role":other}
                bank.append(entry("gossip", line.replace("{other}",other), "gossip", ctx, weight=1, actions=acts))

# request_item
REQ = [("madeira",1,"wood"),("couro",4,"leather"),("trigo",5,"wheat"),("poção de vida",15,"potion")]
REQ_TMPL = ["Tô precisando de {item}. Tem aí?", "Me arruma {item}?", "Se tiver {item}, me vende?", "Falta {item} aqui."]
for name,item_id,key in REQ:
    for tmpl in REQ_TMPL:
        for sex in SEX:
            for role in ROLES:
                for rel in ["stranger","acquaintance","friend","close"]:
                    ctx={"sex":sex,"role":role,"relation":rel,"species":"human","wants":key}
                    bank.append(entry("req", tmpl.replace("{item}",name), "request_item", ctx, weight=1, actions=["beg","shrug","nod"], effects={"request_item_id":item_id}))

# combat barks / boss (kept, with actions)
ENEMY_BARKS = {
    "ogre": {
        "spot": (["GRRR!","Sai daí!","Te vi!","Hora de esmagar!"], ["threaten","step_closer"]),
        "attack": (["TOMA!","QUEBRA!","CALA!"], ["step_closer"]),
        "hurt": (["ARGH!","Você paga!","DÓI!"], ["backoff"]),
        "low_hp": (["Não caio!","RAIVA!"], ["threaten"]),
        "die": (["urgh...","não..."], ["none"]),
    },
    "wolf": {
        "spot": (["*rosna*","*fareja*","Grrr..."], ["step_closer","look_around"]),
        "attack": (["*morde*","*avança*"], ["step_closer"]),
        "hurt": (["Auu!","*ganido*"], ["backoff"]),
        "low_hp": (["*rosna baixo*"], ["backoff","flee"]),
        "die": (["*ganido fraco*"], ["none"]),
    },
    "bandit": {
        "spot": (["Passa tudo!","Olha só...","Errado de lugar, hein."], ["threaten","point_direction"]),
        "attack": (["Quieto!","Sem herói!","Toma!"], ["step_closer"]),
        "hurt": (["Droga!","Vai pagar!"], ["backoff"]),
        "low_hp": (["Ferrou...","Recuar!"], ["flee","backoff"]),
        "die": (["Maldito..."], ["none"]),
    },
    "skeleton": {
        "spot": (["*clack*","...","*ossos rangendo*"], ["step_closer"]),
        "attack": (["*golpe seco*","*estalo*"], ["step_closer"]),
        "hurt": (["*racha*"], ["backoff"]),
        "low_hp": (["*desmorona*"], ["backoff"]),
        "die": (["*ossos ao chão*"], ["none"]),
    },
}
for enemy, kinds in ENEMY_BARKS.items():
    for kind,(lines,acts) in kinds.items():
        for line in lines:
            for hp in ["high","mid","low"]:
                bank.append(entry("bark", line, "combat_bark", {"speaker":enemy,"bark":kind,"hp_state":hp}, weight=1, actions=acts))

# boss
BOSS = {
    "boss_generic": {
        "intro":(["Então você chegou.","Poucos passam daqui."], ["threaten","look_around"]),
        "phase2":(["Tá bom. Agora é sério."], ["threaten"]),
        "phase3":(["Chega!"], ["threaten","step_closer"]),
        "defeat":(["Impossível...","Isso não acaba aqui..."], ["backoff"]),
    }
}
for boss,kinds in BOSS.items():
    for kind,(lines,acts) in kinds.items():
        for line in lines:
            bank.append(entry("boss", line, "boss_line", {"speaker":boss,"phase_kind":kind}, weight=1, actions=acts))

# merchant
BUY=["Boa escolha.","Serve bem.","Preço justo.","Leva."]
SELL=["Compro.","Aceito.","Dá pra vender.","Fechado."]
for line in BUY:
    for sex in SEX:
        for rel in REL:
            for biome in BIOMES:
                ctx={"role":"merchant","sex":sex,"relation":rel,"biome":biome}
                bank.append(entry("buy", line, "merchant_buy", ctx, weight=1, actions=["trade_open","nod"]))
for line in SELL:
    for sex in SEX:
        for rel in REL:
            for biome in BIOMES:
                ctx={"role":"merchant","sex":sex,"relation":rel,"biome":biome}
                bank.append(entry("sell", line, "merchant_sell", ctx, weight=1, actions=["trade_open","nod"]))

# personal / relationship
PERSONAL = {
    "friend":["Pode contar comigo.","Que bom que você passou.","Gosto de te ver por aqui."],
    "close":["Você é família pra mim.","Se sumir, eu vou atrás.","Confio em você."],
    "rival":["Não esqueci o que você fez.","Um dia a gente acerta isso.","Fica esperto."],
}
for rel,lines in PERSONAL.items():
    for line in lines:
        for sex in SEX:
            for role in ROLES:
                for phase in PHASES:
                    ctx={"relation":rel,"sex":sex,"role":role,"phase":phase,"species":"human"}
                    acts=["step_closer","nod"] if rel!="rival" else ["cross_arms","threaten"]
                    bank.append(entry("personal", line, "personal", ctx, weight=2, actions=acts))

# react to player
for sex in SEX:
    for rel in ["stranger","acquaintance","friend","close"]:
        ctx={"sex":sex,"relation":rel,"species":"human"}
        bank.append(entry("react", "Vi você lutando. Mandou bem." if sex=="m" else "Vi você lutando. Foi incrível.", "react_player_combat", ctx, weight=1, actions=["nod","look_around"], conditions={"player_recent":"combat"}))
        bank.append(entry("react", "Soube que você ajudou alguém aqui. Valeu." if sex=="m" else "Soube que você ajudou alguém. Obrigada por isso.", "react_player_helped", ctx, weight=1, actions=["nod","wave"], conditions={"player_recent":"helped_npc"}))
        bank.append(entry("react", "Você anda muito por aí. Cuidado." if sex=="m" else "Você explora demais. Se cuida.", "react_player_explore", ctx, weight=1, actions=["look_around","point_direction"], conditions={"player_recent":"explore"}))

# species flavor
SPECIES_LINES = {
    "dwarf": ["Pedra boa aqui.", "Nada como trabalho bem feito.", "Forja fala mais que palavra."],
    "mage": ["O Fluxo tá estranho aqui.", "Já li sobre isso num grimório.", "Magia pede calma."],
    "fairy": ["As flores me contaram algo.", "O vento tá diferente.", "O mundo é mais velho do que parece."],
    "dragon": ["Território se defende com presença.", "O sangue élfico lembra o que a fera esqueceu.", "Crescer é aprender a não rugir."],
}
for sp, lines in SPECIES_LINES.items():
    for line in lines:
        for phase in PHASES:
            for rel in REL:
                for biome in BIOMES:
                    ctx={"species":sp,"phase":phase,"relation":rel,"biome":biome}
                    bank.append(entry(f"sp_{sp}", line, "species_flavor", ctx, weight=1, actions=["nod","look_around"]))

# time flavor natural
TIME_FLAVOR = {
    "dawn":["Cedo ainda.","Dia começando."],
    "day":["Dia cheio.","Sol alto."],
    "dusk":["Tá escurecendo.","Fim de dia."],
    "night":["Tarde pra caramba.","Noite quieta... até demais."],
}
for phase, lines in TIME_FLAVOR.items():
    for line in lines:
        for sex in SEX:
            for role in ROLES:
                ctx={"phase":phase,"sex":sex,"role":role,"species":"human"}
                bank.append(entry("time", line, "time_flavor", ctx, weight=1, actions=["shrug","look_around"] if phase in ("dusk","night") else ["nod"]))

# dedupe
seen = set()
uniq = []
for e in bank:
    if e["id"] in seen:
        i = 2
        nid = e["id"] + f"_{i}"
        while nid in seen:
            i += 1
            nid = e["id"] + f"_{i}"
        e["id"] = nid
    seen.add(e["id"])
    uniq.append(e)
bank = uniq

# write
by_intent = {}
for e in bank:
    by_intent.setdefault(e["intent"], []).append(e)

index = {"version": 2, "total": len(bank), "intents": {}, "tag_keys": [
    "species","sex","role","biome","phase","weather","relation","mood","personality","event","about_role","wants","player_hp_below","player_recent","event_recent","speaker","bark","hp_state","phase_kind"
], "files": []}

for intent, items in sorted(by_intent.items()):
    fname = f"bank_{intent}.json"
    path = os.path.join(ROOT, fname)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"intent": intent, "count": len(items), "entries": items}, f, ensure_ascii=False, indent=2)
    index["intents"][intent] = len(items)
    index["files"].append(fname)
    print(intent, len(items))

with open(os.path.join(ROOT, "bank_all.json"), "w", encoding="utf-8") as f:
    json.dump({"version":2,"count":len(bank),"entries":bank}, f, ensure_ascii=False)

with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as f:
    json.dump(index, f, ensure_ascii=False, indent=2)

print("TOTAL", len(bank))
