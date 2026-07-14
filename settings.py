# ── Screen ──────────────────────────────────────────────
SCREEN_WIDTH  = 1024
SCREEN_HEIGHT = 768
FPS           = 60
TITLE         = "GRID ZERO"

# ── Orman Teması Renkleri ────────────────────────────────
C_BG            = (15,  30,  12)   # koyu orman yeşili
C_GRID          = (20,  45,  18)   # hafif yeşil grid

# Doğa tonları
C_FOREST_DARK   = (10,  22,   8)
C_FOREST_MID    = (34,  85,  30)
C_FOREST_LIGHT  = (60, 130,  50)
C_GRASS         = (45, 110,  35)
C_DIRT          = (80,  55,  30)
C_LEAF_DARK     = (20,  60,  18)
C_LEAF_LIGHT    = (80, 160,  50)

# UI renkleri (orman+neon karışımı)
C_NEON_GREEN    = ( 80, 255,  80)
C_NEON_YELLOW   = (220, 255,  60)
C_NEON_ORANGE   = (255, 140,  30)
C_NEON_RED      = (255,  60,  40)
C_NEON_CYAN     = ( 60, 220, 180)
C_NEON_PINK     = (255,  80, 160)
C_NEON_PURPLE   = (140,  60, 220)
C_WHITE         = (240, 255, 230)
C_GREY          = ( 90, 110,  80)
C_HUD_BG        = ( 8,  20,   6)

# Oyuncu — yeşil kamuflaj askeri
C_PLAYER        = (120, 200,  80)   # üniforma yeşil
C_PLAYER_SUIT   = ( 55,  90,  30)   # koyu üniform
C_PLAYER_SKIN   = (210, 160, 110)   # ten rengi

# Düşmanlar
C_DRONE         = (200,  60,  40)   # kırmızı düşman askeri
C_DRONE_SUIT    = (120,  30,  20)
C_TANK          = (160, 120,  30)   # kahverengi ağır düşman
C_TANK_SUIT     = ( 90,  65,  15)
C_BOMBER        = (220,  80,  20)   # turuncu intihar düşman
C_BOMBER_SUIT   = (130,  45,  10)

# Mermi
C_BULLET_PISTOL  = C_NEON_YELLOW
C_BULLET_SHOTGUN = C_NEON_ORANGE
C_BULLET_LASER   = C_NEON_CYAN

# Drops
C_DROP_HEALTH  = C_NEON_GREEN
C_DROP_AMMO    = C_NEON_YELLOW
C_DROP_WEAPON  = C_NEON_PINK

# Menü buton renkleri
C_BTN_NORMAL   = ( 30,  70,  25)
C_BTN_HOVER    = ( 60, 140,  45)
C_BTN_BORDER   = ( 80, 180,  60)
C_BTN_TEXT     = (200, 255, 160)

# ── Player stats ────────────────────────────────────────
PLAYER_SPEED     = 4
PLAYER_MAX_HP    = 100
PLAYER_RADIUS    = 14

# ── Arena ───────────────────────────────────────────────
ARENA_MARGIN     = 60
GRID_SPACING     = 64

# ── Wave config ─────────────────────────────────────────
BASE_ENEMIES     = 4
ENEMIES_PER_WAVE = 3
WAVE_BREAK       = 3.0

# ── Weapons ─────────────────────────────────────────────
WEAPONS = {
    "pistol": {
        "name":       "TABANCA",
        "damage":     18,
        "speed":      10,
        "spread":     0,
        "pellets":    1,
        "fire_rate":  12,
        "max_ammo":   -1,
        "colour":     C_BULLET_PISTOL,
        "bullet_r":   4,
    },
    "shotgun": {
        "name":       "POMPALITÜFEK",
        "damage":     14,
        "speed":      8,
        "spread":     18,
        "pellets":    5,
        "fire_rate":  35,
        "max_ammo":   40,
        "colour":     C_BULLET_SHOTGUN,
        "bullet_r":   5,
    },
    "laser": {
        "name":       "SNİPER",
        "damage":     40,
        "speed":      16,
        "spread":     0,
        "pellets":    1,
        "fire_rate":  6,
        "max_ammo":   60,
        "colour":     C_BULLET_LASER,
        "bullet_r":   3,
    },
}
