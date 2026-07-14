# Grid Zero 🔫⚡

A top-down cyberpunk **wave survival shooter** built with Python and Pygame.
Survive endless waves of enemy drones, tanks, and bombers in a neon-lit arena.

## 🎮 Features

- **Infinite wave system** — waves get harder every round
- **3 weapons:** Pistol (infinite), Shotgun, Laser Rifle
- **3 enemy types:** Drone (fast), Tank Bot (armored), Bomber (explodes on contact)
- **Drop system:** enemies drop health packs, ammo, and weapons
- **Dash mechanic** — dodge in any direction
- **Highscore saving** — persists between sessions
- Full neon cyberpunk visuals — zero external assets

## 🕹️ Controls

| Key / Input | Action |
|-------------|--------|
| WASD / Arrows | Move |
| Mouse Aim + LMB | Shoot |
| Space | Dash toward cursor |
| 1 / 2 / 3 | Switch weapon |
| Q / E or Scroll | Cycle weapons |
| Esc | Back to menu |

## 🚀 How to Run

1. Install dependency:
   ```bash
   pip install pygame-ce
   ```
2. Run:
   ```bash
   python main.py
   ```

## 📁 Structure

```
GridZero/
├── main.py       # Entry point
├── game.py       # Game loop, wave system, HUD, screens
├── sprites.py    # Player, Enemy, Bullet, Drop, Particle
├── settings.py   # Constants, colours, weapon stats
└── README.md
```

---

*How many waves can you survive? 🏆*
