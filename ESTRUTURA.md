# Mapeamento Phaser → Godot 4

## Estrutura de pastas no Godot

```
res://
├── autoloads/
│   └── GameData.gd          # substitui as variáveis globais injetadas pelo PHP
│
├── configs/
│   ├── SpeciesConfig.gd     # substitui os if/else de espécie em player.js e load.js
│   ├── EnemyConfig.gd       # substitui os valores hardcoded em enemies.js
│   └── ItemConfig.gd        # substitui os IDs mágicos (1, 4, 5, 15...)
│
├── scenes/
│   ├── world/
│   │   └── World.tscn + World.gd      # substitui world.js (muito menor)
│   ├── player/
│   │   └── Player.tscn + Player.gd    # substitui player.js
│   ├── enemies/
│   │   ├── Enemy.gd                   # classe base (substitui enemies.js)
│   │   ├── Ogre.tscn                  # cena visual do ogre
│   │   └── Wolf.tscn                  # cena visual do wolf
│   ├── bosses/
│   │   └── Minotaur.tscn + Minotaur.gd
│   ├── npc/
│   │   ├── Npc.gd                     # classe base (substitui npc.js)
│   │   ├── Farmer.tscn + Farmer.gd
│   │   └── Fisherman.tscn + Fisherman.gd
│   ├── ui/
│   │   └── HUD.tscn + HUD.gd         # substitui os document.getElementById() no update()
│   └── effects/
│       ├── HealingEffect.tscn
│       ├── DashSmoke.tscn
│       └── ItemDrop.tscn
│
└── assets/                  # todos os seus sprites e áudios atuais funcionam aqui
```

## Diferenças principais por sistema

| Sistema atual (Phaser)              | Godot equivalente                        |
|-------------------------------------|------------------------------------------|
| Variáveis globais PHP → JS          | Autoload `GameData.gd` + HTTPRequest     |
| `cena.anims.create({ start, end })` | SpriteFrames editor (visual, sem código) |
| `document.getElementById()` no update | Signals do player → HUD                |
| `setInterval` (hunger)              | Nó `Timer` na cena                      |
| `setTimeout` (dash, dash smoke)     | `await get_tree().create_timer().timeout`|
| `physics.add.collider(...)` x10     | CollisionLayer/Mask no editor            |
| `world.js` 788 linhas               | World.gd ~80 linhas + sub-cenas          |
| EasyStar.js (pathfinding manual)    | `NavigationAgent2D` nativo               |
| Life bars como sprites separados    | ProgressBar como filho na cena do inimigo|

## Fluxo de cenas

```
World.tscn
├── TileMap              (seu mapa atual importado do Tiled com plugin)
├── Player.tscn
├── EnemySpawner.gd      (gerencia spawn/despawn)
├── NPCManager.gd        (gerencia NPCs próximos)
├── DayNightCycle.gd
└── HUD.tscn (CanvasLayer)
    ├── HealthBar
    ├── HungerBar
    ├── StaminaBar
    ├── ItemLog
    └── DamageOverlay
```
