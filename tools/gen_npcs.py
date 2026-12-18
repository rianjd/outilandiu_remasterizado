#!/usr/bin/env python3
# Gera NPCs únicos (data/npcs/*.json) para todas as espécies/raças do jogo.
# Determinístico. Mantém brasa.json como base manual (não sobrescreve).
import json, os, hashlib, random, math

random.seed(20261215)
ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "data", "npcs")
os.makedirs(OUT, exist_ok=True)

races = json.load(open(os.path.join(ROOT, "data/world/races.json"), encoding="utf-8"))["races"]
RACE_IDS = [r["id"] for r in races]
RACE_BY_ID = {r["id"]: r for r in races}

# Roles por compatibilidade (o brain/rotina usa role)
ROLES = ["farmer","fisher","guard","merchant","innkeeper","villager","blacksmith","healer"]
ROLE_LABEL = {
    "farmer":"lavrador","fisher":"pescador","guard":"guarda","merchant":"mercador",
    "innkeeper":"estalajadeiro","villager":"aldeão","blacksmith":"ferreiro","healer":"curandeiro"
}
ROLE_WEIGHTS = {"villager":28,"farmer":18,"fisher":8,"guard":10,"merchant":9,"innkeeper":6,"blacksmith":6,"healer":6, "miner":0}

# species compat with sprite/body system for look (human-like use dude/mage bodies where possible)
def body_for(species, sex):
    if species in ("human","brennan","velados","marechal","cinzento","aurino"):
        return "dude"
    if species == "dwarf":
        return "anao"
    if species == "mage":
        return "mage"
    if species == "fairy":
        return "fairy"
    if species == "dragon":
        return "dragon"
    # other races: humanoid body base (visual placeholder until dedicated sprites exist)
    if species in ("umbrali","ribeirino","vultari","musgari","cauri","ferano","pedrino","ambaro","salino","ignari","glaciani","lunari","verdanos","ferrugem","sibilantes"):
        # use human/dwarf/mage as silhouette proxy
        return "dude" if species not in ("pedrino","cauri") else "anao"
    return "dude"

# Equip presets by role (item ids from ItemConfig)
EQUIP = {
    "farmer": {},
    "fisher": {},
    "guard": {"armor":110,"helmet":111,"weapon":101,"shield":112},
    "merchant": {"armor":115},
    "innkeeper": {"armor":115},
    "villager": {},
    "blacksmith": {"armor":115,"weapon":102},
    "healer": {"armor":115,"weapon":103},
}

# hair palettes
HAIR = [
    [0.62,0.62,0.66],[0.55,0.30,0.18],[0.25,0.18,0.14],[0.75,0.55,0.25],[0.15,0.12,0.10],
    [0.85,0.72,0.55],[0.40,0.22,0.12],[0.20,0.20,0.28],[0.60,0.40,0.30],[0.90,0.85,0.70],
    [0.35,0.50,0.35],[0.50,0.35,0.45],[0.30,0.30,0.30],[0.72,0.45,0.20],[0.10,0.10,0.12],
]

# names per culture/species (natural, not fancy)
NAMES = {
 "human": {"m":["Tome","Osvaldo","Darian","Kael","Breno","Rui","Nilo","Vitor","Hugo","Ciro","Luan","Mauro","Sergio","Ivo","Dante","Joel","Renan","Caio","Tales","Elio","Pavel","Nestor","Alan","Bruno","Otto","Gil","Rafael","Samuel","Heitor","Jonas"],"f":["Brida","Mira","Lena","Nia","Sora","Elisa","Tara","Vera","Lia","Mina","Rosa","Clara","Iris","Duna","Maia","Helena","Bia","Cora","Nara","Yara","Livia","Paula","Sofia","Tessa","Olga","Mara","Ada","Juna","Flora","Selma"]},
 "dwarf": {"m":["Borin","Durgan","Keld","Thorin","Bram","Grom","Rurik","Haldor","Torin","Marnik","Dorel","Krag","Varr","Oskar","Bael","Gund"],"f":["Helga","Brunna","Dora","Frida","Mara","Kelda","Runa","Gilda","Vesna","Brynja","Hilda","Sigrun"]},
 "mage": {"m":["Aldren","Corin","Lucan","Mirel","Soren","Orin","Varek","Timon","Edris","Nolan","Cassian","Rivel"],"f":["Selene","Mirael","Lyra","Ione","Vessa","Althea","Cyria","Neris","Elara","Ophelia","Sibila","Liora"]},
 "fairy": {"m":["Pip","Liri","Fenn","Moss","Thistle","Nim"],"f":["Luma","Sininho","Fia","Néa","Pétala","Zizi","Liri","Tila","Vivi","Mora"]},
 "dragon": {"m":["Drakar","Kaarn","Vorun","Sarith","Ember","Pyros","Basalt"],"f":["Syra","Nyra","Kalith","Embera","Ashra","Vulka","Tiam"]},
 "umbrali": {"m":["Nox","Sable","Riven","Dusk","Kerr","Moro","Umbren","Cair"],"f":["Umbra","Vesper","Nera","Shade","Morna","Lysa","Dima","Noira"]},
 "ribeirino": {"m":["Naru","Ilan","Pelor","Mizu","Rian","Tamar","Delo","Koa"],"f":["Lina","Maree","Nai","Onda","Sela","Riva","Talia","Yara"]},
 "vultari": {"m":["Aren","Skir","Talon","Kaer","Rook","Branoc","Zeph"],"f":["Aeria","Suri","Kira","Nessa","Wyn","Pluma","Ala"]},
 "musgari": {"m":["Bramo","Mossu","Thorn","Raizel","Lodo","Cipre"],"f":["Musga","Folha","Savia","Linae","Mora","Verde"]},
 "cauri": {"m":["Skar","Dun","Khet","Rashid","Zahir","Kash","Obru"],"f":["Sahara","Duna","Naja","Kira","Zara","Rim","Amara"]},
 "ferano": {"m":["Raku","Fang","Torak","Garr","Lobo","Ashen","Kiro"],"f":["Nala","Kira","Freya","Rina","Lupa","Mika","Safa"]},
 "pedrino": {"m":["Granit","Basal","Onyx","Rok","Feld","Gabbro"],"f":["Gema","Agata","Mica","Silex","Petra","Jadea"]},
 "ambaro": {"m":["Resin","Amberk","Copa","Sulco","Oren"],"f":["Âmbra","Suma","Melis","Colme","Resina","Mella"]},
 "salino": {"m":["Marek","Tide","Coral","Naut","Brine","Dorian"],"f":["Marea","Coralia","Nerina","Sal","Ondina","Perla"]},
 "aurino": {"m":["Lumen","Aurel","Solis","Lucen","Orien"],"f":["Aura","Luzia","Solene","Nivea","Elion","Aurora"]},
 "cinzento": {"m":["Ash","Gris","Noct","Varn","Soot","Murk"],"f":["Cinza","Névoa","Bruma","Sombra","Velia","Gloom"]},
 "ignari": {"m":["Flint","Cinder","Brasek","Ingo","Fumar"],"f":["Brasa","Cindra","Faísca","Kala","Pira"]},
 "glaciani": {"m":["Frost","Irik","Nevan","Borel","Gel"],"f":["Neve","Iska","Fria","Lumi","Crista"]},
 "lunari": {"m":["Luno","Selar","Moren","Noctis","Eron"],"f":["Luna","Selena","Noccia","Mirae","Vespera"]},
 "brennan": {"m":["Rolo","Tenda","Carro","Mest","Jaro","Bramo"],"f":["Roda","Lona","Tess","Miri","Carla","Vanda"]},
 "verdanos": {"m":["Galho","Verdo","Cedro","Rowan","Bark"],"f":["Folha","Liaf","Ivy","Verda","Mossy"]},
 "ferrugem": {"m":["Ferro","Cobrex","Anvil","Ruste","Oxid"],"f":["Roxa","Platina","Açoa","Ferra","Tina"]},
 "velados": {"m":["Nemo","Vago","Sussur","Nil","Hush"],"f":["Vela","Nula","Echo","Mim","Sablea"]},
 "marechal": {"m":["Goran","Torg","Brak","Hul","Mast"],"f":["Gora","Hilda","Brumae","Torga","Maga"]},
 "sibilantes": {"m":["Siss","Viper","Nago","Sethis","Kobra"],"f":["Najae","Sira","Vesha","Lamia","Ssis"]},
}

SURNAMES = ["do Vale","da Pedra","do Rio","da Mata","do Norte","da Ponte","do Campo","da Serra","da Brasa","do Poço","da Colina","do Vento","da Névoa","do Carvalho","da Ferrugem","da Areia","da Lua","do Sal","da Sombra","do Fogo"]

def slug(s):
    return "".join(c.lower() if c.isalnum() else "_" for c in s).strip("_")

def pick_name(species, sex, rng):
    pool = NAMES.get(species, NAMES["human"]).get(sex, NAMES["human"]["m"])
    return rng.choice(pool)

def personality_for(role, species, rng):
    # base by role
    base = {
        "farmer":    {"courage":0.4,"humor":0.6,"sociability":0.5,"honesty":0.8,"temper":0.3,"generosity":0.6},
        "fisher":    {"courage":0.5,"humor":0.5,"sociability":0.4,"honesty":0.7,"temper":0.3,"generosity":0.5},
        "guard":     {"courage":0.8,"humor":0.3,"sociability":0.4,"honesty":0.7,"temper":0.6,"generosity":0.4},
        "merchant":  {"courage":0.3,"humor":0.7,"sociability":0.9,"honesty":0.5,"temper":0.4,"generosity":0.4},
        "innkeeper": {"courage":0.4,"humor":0.7,"sociability":0.9,"honesty":0.6,"temper":0.3,"generosity":0.7},
        "villager":  {"courage":0.4,"humor":0.5,"sociability":0.6,"honesty":0.6,"temper":0.4,"generosity":0.5},
        "blacksmith":{"courage":0.6,"humor":0.4,"sociability":0.4,"honesty":0.8,"temper":0.5,"generosity":0.5},
        "healer":    {"courage":0.5,"humor":0.4,"sociability":0.7,"honesty":0.9,"temper":0.2,"generosity":0.9},
    }[role]
    # species nudges
    nudges = {
        "umbrali": {"sociability":-0.2,"courage":0.1}, "vultari":{"courage":0.1,"sociability":-0.05},
        "cauri":{"temper":-0.1,"honesty":0.1}, "ferano":{"courage":0.1,"temper":0.1},
        "musgari":{"temper":-0.1,"generosity":0.1}, "ignari":{"temper":0.2,"courage":0.1},
        "glaciani":{"temper":-0.2}, "cinzento":{"sociability":-0.1}, "aurino":{"generosity":0.1},
        "sibilantes":{"sociability":-0.1},
    }
    out = {}
    for k,v in base.items():
        v = v + nudges.get(species,{}).get(k,0.0) + rng.uniform(-0.15,0.15)
        out[k] = round(max(0.05,min(0.95,v)),2)
    return out

VALUES = {
 "farmer":["terra","família","trabalho"],"fisher":["rio","paciência","família"],"guard":["dever","ordem","coragem"],
 "merchant":["lucro","liberdade","contatos"],"innkeeper":["hospitalidade","paz","moeda"],"villager":["família","vizinhança","paz"],
 "blacksmith":["ofício","qualidade","força"],"healer":["vida","compaixão","conhecimento"],
}
KNOWLEDGE = {
 "farmer":["clima","colheita","pragas"],"fisher":["rio","peixes","tempo"],"guard":["monstros","rotas","armas"],
 "merchant":["preços","rumores","rotas"],"innkeeper":["rumores","viajantes","comida"],"villager":["vizinhos","rotina","boatos"],
 "blacksmith":["metais","armas","ferramentas"],"healer":["ervas","ferimentos","doenças"],
}
LIMITS = {
 "farmer":["não abandona a plantação"],"fisher":["não entra em água desconhecida à noite"],"guard":["não abandona o posto em ataque"],
 "merchant":["não vende fiado para estranho"],"innkeeper":["não tolera briga dentro da estalagem"],"villager":["evita confusão"],
 "blacksmith":["não entrega arma ruim"],"healer":["não nega socorro"],
}

SEEDS_BY_ROLE = {
 "farmer":["A terra devolve o que a gente dá.","Dia bom é dia de colheita."],"fisher":["O rio avisa antes.","Peixe gosta de silêncio."],
 "guard":["Olho aberto.","Melhor prevenir."],"merchant":["Tudo tem preço.","Notícia boa vende."],
 "innkeeper":["Casa cheia, coração quente.","Come e descansa."],"villager":["Aqui a gente se conhece.","Vida simples."],
 "blacksmith":["Metal não mente.","Bom aço leva tempo."],"healer":["Ferida feia precisa de calma.","Erva certa salva."]
}

VILLAGES = [
    # id, label, center, biome, dominant species bias, element
    {"id":"brasa","name":"Vila Brasa","center":[4264,4024],"biome":"grass","bias":["human","dwarf","ferano","mage","brennan"],"element":"fogo"},
    {"id":"mare","name":"Vila Maré","center":[1200,5200],"biome":"grass","bias":["ribeirino","salino","human","fisher","aurino"],"element":"agua"},
    {"id":"raiz","name":"Vila Raiz","center":[6200,1600],"biome":"grass","bias":["musgari","verdanos","ambaro","human","fairy"],"element":"terra"},
    {"id":"brisa","name":"Vila Brisa","center":[7000,5200],"biome":"grass","bias":["vultari","human","ferano","fairy","brennan"],"element":"ar"},
    {"id":"pedrafria","name":"Aldeia Pedrafria","center":[900,1200],"biome":"snow","bias":["dwarf","glaciani","human","pedrino","ferano"],"element":"agua"},
    {"id":"areal","name":"Posto Areal","center":[7600,1800],"biome":"desert","bias":["cauri","human","ignari","sibilantes","brennan"],"element":"fogo"},
    {"id":"limoeiro","name":"Vila Limoeiro","center":[1800,1600],"biome":"swamp","bias":["ribeirino","musgari","ambaro","sibilantes","umbrali"],"element":"terra"},
    {"id":"vale_lua","name":"Vale da Lua","center":[5600,6200],"biome":"grass","bias":["lunari","aurino","umbrali","velados","human"],"element":"ar"},
    {"id":"forjapreta","name":"Forja Preta","center":[3200,1000],"biome":"grass","bias":["dwarf","ferrugem","human","pedrino","ignari"],"element":"fogo"},
    {"id":"porto_sal","name":"Porto Sal","center":[8200,6400],"biome":"grass","bias":["salino","human","brennan","ribeirino","cinzento"],"element":"agua"},
]

# map some biases that are not species to actual species
BIAS_FIX = {"fisher":"human"}

def choose_species(village, rng):
    # mix: 55% biased, 35% any common/uncommon, 10% any including rare
    roll = rng.random()
    if roll < 0.55:
        pick = rng.choice(village["bias"])
        pick = BIAS_FIX.get(pick, pick)
        if pick in RACE_BY_ID:
            return pick
    if roll < 0.90:
        pool = [r["id"] for r in races if r["rarity"] in ("common","uncommon")]
    else:
        pool = RACE_IDS
    # avoid too many dragons as villagers
    w = []
    for s in pool:
        r = RACE_BY_ID[s]
        wt = {"common":10,"uncommon":5,"rare":2,"very_rare":1}.get(r["rarity"],1)
        if s == "dragon": wt = 0.3
        if s == "marechal": wt = 0.6
        # biome fit
        b = village["biome"]
        bmap = {"grass":["grass","forest","city","any"],"snow":["snow","mountain","any"],"desert":["desert","badlands","any"],"swamp":["swamp","river","forest","any"]}
        if not any(x in bmap.get(b,["any"]) for x in r["biomes"]):
            wt *= 0.35
        w.append(wt)
    total = sum(w)
    x = rng.random()*total
    acc=0
    for s,wt in zip(pool,w):
        acc+=wt
        if x<=acc: return s
    return pool[-1]

def choose_role(species, rng):
    # species role bias
    bias = {
        "dwarf": [("blacksmith",3),("guard",2),("farmer",1)],
        "ribeirino": [("fisher",4),("merchant",2)],
        "salino": [("fisher",5),("merchant",2)],
        "vultari": [("guard",3),("merchant",1)],
        "musgari": [("healer",3),("farmer",2)],
        "ambaro": [("healer",4),("merchant",1)],
        "cauri": [("guard",2),("merchant",2),("blacksmith",1)],
        "ferano": [("guard",2),("farmer",2)],
        "pedrino": [("blacksmith",3),("guard",1)],
        "ferrugem": [("blacksmith",4)],
        "aurino": [("healer",3),("mage",0)],
        "mage": [("healer",2),("merchant",1)],
        "dragon": [("guard",2),("villager",2)],
        "cinzento": [("merchant",1),("villager",2)],
        "sibilantes": [("healer",2),("fisher",1)],
    }
    roles = ROLES[:]
    weights = []
    for r in roles:
        wt = {"villager":28,"farmer":18,"fisher":8,"guard":10,"merchant":9,"innkeeper":6,"blacksmith":6,"healer":6}[r]
        for rr,mm in bias.get(species,[]):
            if rr==r: wt *= (1+mm)
        # fishers more where makes sense; caller can ignore
        weights.append(wt)
    total=sum(weights); x=rng.random()*total; acc=0
    for r,wt in zip(roles,weights):
        acc+=wt
        if x<=acc: return r
    return "villager"

def places_for(role, center, rng, idx):
    cx,cy = center
    # spread around center in a believable cluster
    def pt(dx,dy,spread=40):
        return [int(cx+dx+rng.randint(-spread,spread)), int(cy+dy+rng.randint(-spread,spread))]
    home = pt(rng.randint(-420,420), rng.randint(-320,320), 60)
    market = [pt(-40,0,50), pt(-10,-10,50)]
    village = [pt(-100,40,60), pt(40,40,60), pt(0,-60,60)]
    farm = [pt(280, -20,30), pt(300,-20,30), pt(320,-20,30), pt(280,0,30), pt(300,0,30)]
    river = [pt(-450, 300,60), pt(-430,320,60)]
    gate = [pt(0,380,40), pt(-430,-60,40), pt(430,-60,40), pt(0,40,40)]
    inn = [pt(-120,-120,40), pt(-100,-110,30)]
    clinic = [pt(120,-140,40)]
    forge = [pt(200,-180,40)]
    base = {
        "home":[home], "village":village, "market":market, "farm":farm, "river":river,
        "gate":gate, "inn":inn, "clinic":clinic, "forge":forge,
    }
    # ensure role locations exist
    need = {
        "farmer":["home","farm","village"],
        "fisher":["home","river","market","village"],
        "guard":["home","gate","village"],
        "merchant":["home","market","village"],
        "innkeeper":["home","inn","village"],
        "villager":["home","village","market"],
        "blacksmith":["home","forge","village"],
        "healer":["home","clinic","village"],
    }[role]
    return {k:base[k] for k in need}

def make_npc(village, idx, rng):
    species = choose_species(village, rng)
    sex = rng.choice(["m","f"])
    role = choose_role(species, rng)
    # biome-specific role tweaks
    if village["biome"] == "desert" and role == "fisher":
        role = "merchant"
    if village["biome"] == "snow" and role == "fisher" and rng.random()<0.7:
        role = "farmer"
    if village["biome"] == "swamp" and role == "farmer" and rng.random()<0.4:
        role = "fisher"
    name = pick_name(species, sex, rng)
    # avoid duplicate names in same village by adding suffix sometimes
    suffix = ""
    if rng.random() < 0.25:
        suffix = " " + rng.choice(SURNAMES)
    display = name + suffix
    age = rng.randint(16, 78)
    if species in ("dragon","pedrino","glaciani","lunari","musgari"):
        age = rng.randint(20, 180)
    if species == "fairy":
        age = rng.randint(12, 120)
    pid = f"{village['id']}_{role}_{idx:04d}_{slug(name)}"
    equip = dict(EQUIP.get(role, {}))
    # mages/aurinos sometimes carry staff
    if species in ("mage","aurino") and role in ("healer","villager") and rng.random()<0.5:
        equip = {"weapon":103}
    if species == "guard" or role=="guard":
        pass
    look = {"body": body_for(species, sex), "equip": equip, "hair": rng.choice(HAIR)}
    # tint hair for some species
    if species == "glaciani": look["hair"] = rng.choice([[0.85,0.92,1.0],[0.75,0.85,0.95],[0.6,0.75,0.9]])
    if species == "ignari": look["hair"] = rng.choice([[0.9,0.35,0.15],[0.75,0.2,0.1],[0.95,0.6,0.2]])
    if species == "musgari": look["hair"] = rng.choice([[0.25,0.55,0.2],[0.35,0.45,0.2],[0.2,0.4,0.25]])
    if species == "ribeirino": look["hair"] = rng.choice([[0.2,0.45,0.55],[0.25,0.35,0.5],[0.15,0.3,0.35]])
    if species == "umbrali": look["hair"] = rng.choice([[0.2,0.2,0.25],[0.35,0.3,0.4],[0.1,0.1,0.12]])
    if species == "cinzento": look["hair"] = rng.choice([[0.35,0.35,0.38],[0.5,0.5,0.55],[0.2,0.2,0.22]])
    person = personality_for(role, species, rng)
    values = VALUES[role][:]
    knowledge = KNOWLEDGE[role][:]
    limits = LIMITS[role][:]
    seeds = SEEDS_BY_ROLE[role][:]
    # add species-flavored seed
    extra = {
        "umbrali":"Quando o Fluxo torce, eu sinto.","ribeirino":"O rio sempre avisa.","vultari":"Do alto eu vi.",
        "musgari":"A floresta lembra.","cauri":"No deserto, pressa mata.","ferano":"Meu faro não erra.",
        "pedrino":"Pedra não mente.","ambaro":"Erva certa salva.","salino":"A maré decide.",
        "aurino":"O Fluxo tá falando.","ignari":"Fogo resolve.","glaciani":"Calma vence.",
        "lunari":"A lua vê tudo.","sibilantes":"Veneno é ferramenta.","verdanos":"Raiz profunda não cai.",
        "ferrugem":"Metal vivo lembra.","velados":"Você me viu? Que estranho.","marechal":"Eu aguento.",
        "cinzento":"Sombra é casa."
    }
    if species in extra: seeds.append(extra[species])
    # bonds placeholder (filled later? keep simple)
    bonds = {}
    return {
        "id": pid,
        "display_name": display,
        "role": role,
        "role_label": ROLE_LABEL[role],
        "species": species,
        "sex": sex,
        "age": age,
        "personality": person,
        "values": values,
        "bonds": bonds,
        "knowledge": knowledge,
        "limits": limits,
        "seed_phrases": seeds[:2],
        "look": look,
        "places": places_for(role, village["center"], rng, idx),
    }

def main():
    total = 0
    manifest = {"version":1, "villages":[], "total_npcs":0, "by_species":{}, "by_village":{}}
    for v in VILLAGES:
        rng = random.Random(f"npc-{v['id']}-v1")
        count = 220 if v["id"] != "brasa" else 0  # brasa kept manual (already exists)
        npcs = []
        for i in range(count):
            npcs.append(make_npc(v, i+1, rng))
        if v["id"] == "brasa":
            # don't overwrite manual brasa.json
            # count existing
            try:
                existing = json.load(open(os.path.join(OUT,"brasa.json"),encoding='utf-8'))
                n = len(existing.get('npcs',[]))
                manifest['villages'].append(v['id']); manifest['by_village'][v['id']]=n; total+=n
                for npc in existing.get('npcs',[]):
                    sp=npc.get('species','human'); manifest['by_species'][sp]=manifest['by_species'].get(sp,0)+1
            except Exception:
                pass
            continue
        out = {
            "version": 1,
            "village_id": v["id"],
            "village_name": v["name"],
            "biome": v["biome"],
            "element": v["element"],
            "village_center": v["center"],
            "npcs": npcs,
        }
        path = os.path.join(OUT, f"{v['id']}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f, ensure_ascii=False, indent=2)
        manifest['villages'].append(v['id'])
        manifest['by_village'][v['id']]=len(npcs)
        total += len(npcs)
        for npc in npcs:
            sp=npc['species']; manifest['by_species'][sp]=manifest['by_species'].get(sp,0)+1
        print(v['id'], len(npcs))
    manifest['total_npcs']=total
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    print('TOTAL', total)
    print('SPECIES', len(manifest['by_species']))

if __name__ == '__main__':
    main()
