import pygame
import math
import random
from settings import *


# ── helpers ─────────────────────────────────────────────────────────────────

def glow_circle(surface, colour, pos, radius, alpha=80):
    s = pygame.Surface((radius * 4, radius * 4), pygame.SRCALPHA)
    for r in range(radius * 2, 0, -1):
        a = int(alpha * (r / (radius * 2)) ** 0.6)
        pygame.draw.circle(s, (*colour, a), (radius * 2, radius * 2), r)
    surface.blit(s, (int(pos[0]) - radius * 2, int(pos[1]) - radius * 2))


def angle_to(origin, target):
    dx = target[0] - origin[0]
    dy = target[1] - origin[1]
    return math.atan2(dy, dx)


def _clamp_color(r, g, b, a=255):
    return (max(0, min(255, int(r))),
            max(0, min(255, int(g))),
            max(0, min(255, int(b))),
            max(0, min(255, int(a))))


# ── Kan lekesi (zemine yapışık, kalıcı) ─────────────────────────────────────

class BloodPool:
    """Zemine düşen kalıcı kan lekesi."""
    def __init__(self, x, y, size=12):
        self.x    = x
        self.y    = y
        self.size = size
        self.alpha = 200
        self.blobs = [
            (random.randint(-size, size),
             random.randint(-size // 2, size // 2),
             random.randint(size // 3, size))
            for _ in range(random.randint(3, 6))
        ]

    def draw(self, surface):
        s = pygame.Surface((self.size * 4 + 10, self.size * 3 + 10),
                           pygame.SRCALPHA)
        ox, oy = self.size * 2 + 5, self.size + 5
        for bx, by, br in self.blobs:
            pygame.draw.ellipse(s, (140, 0, 0, self.alpha),
                                (ox + bx - br, oy + by - br // 2,
                                 br * 2, br))
        # merkez koyu
        pygame.draw.ellipse(s, (80, 0, 0, self.alpha),
                            (ox - self.size // 2, oy - self.size // 4,
                             self.size, self.size // 2))
        surface.blit(s, (int(self.x) - ox, int(self.y) - oy))


# ── Kan parçacığı (uçan, sonra leke olur) ───────────────────────────────────

class BloodParticle:
    def __init__(self, x, y, vx, vy):
        self.x, self.y   = float(x), float(y)
        self.vx, self.vy = vx, vy
        self.life        = random.randint(12, 28)
        self.max_life    = self.life
        self.r           = random.randint(2, 5)
        self.settled     = False   # zemine yapıştı mı

    def update(self):
        if self.settled:
            return
        self.x  += self.vx
        self.y  += self.vy
        self.vy += 0.18   # yerçekimi
        self.vx *= 0.88
        self.life -= 1

    def draw(self, surface):
        if self.settled:
            return
        alpha = max(0, int(220 * self.life / self.max_life))
        r     = max(1, self.r)
        s     = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (180, 0, 0, alpha), (r + 1, r + 1), r)
        surface.blit(s, (int(self.x) - r - 1, int(self.y) - r - 1))

    @property
    def dead(self):
        return self.life <= 0 and not self.settled


def blood_burst(x, y, count=14):
    """Kandan parçacık patlaması üret."""
    parts = []
    for _ in range(count):
        angle = random.uniform(0, math.pi * 2)
        spd   = random.uniform(1.5, 5.5)
        parts.append(BloodParticle(x, y,
                                   math.cos(angle) * spd,
                                   math.sin(angle) * spd - 1.5))
    return parts


# ── Genel parçacık ────────────────────────────────────────────────────────────

class Particle:
    def __init__(self, x, y, colour, vx, vy, life=30, r=3):
        self.x, self.y = float(x), float(y)
        self.vx, self.vy = vx, vy
        self.colour = colour
        self.life = life
        self.max_life = life
        self.r = r

    def update(self):
        self.x  += self.vx
        self.y  += self.vy
        self.vx *= 0.92
        self.vy *= 0.92
        self.life -= 1

    def draw(self, surface):
        alpha = max(0, int(255 * self.life / self.max_life))
        r = max(1, int(self.r * self.life / self.max_life))
        s = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.colour, alpha), (r + 1, r + 1), r)
        surface.blit(s, (int(self.x) - r - 1, int(self.y) - r - 1))

    @property
    def dead(self):
        return self.life <= 0


def explosion(x, y, colour, count=18, speed=4):
    parts = []
    for _ in range(count):
        angle = random.uniform(0, math.pi * 2)
        spd   = random.uniform(1, speed)
        parts.append(Particle(x, y, colour,
                               math.cos(angle) * spd,
                               math.sin(angle) * spd,
                               life=random.randint(20, 40),
                               r=random.randint(2, 5)))
    return parts


# ── Detaylı karakter çizimi ───────────────────────────────────────────────────

def draw_soldier(surface, cx, cy, angle, scale,
                 helmet_col, suit_col, skin_col,
                 dashing=False, iframes=0, dead=False,
                 walk_phase=0.0):
    """
    Yukarıdan görünüm (top-down) detaylı asker.
    scale : 1.0 = normal oyuncu boyutu (~14px r)
    """
    s  = scale
    # Temel ölçüler
    br  = int(10 * s)   # gövde yarıçapı
    hr  = int(7  * s)   # kafa yarıçapı
    ar  = int(9  * s)   # kol uzunluğu
    lr  = int(10 * s)   # bacak uzunluğu
    gr  = int(5  * s)   # silah uzunluğu

    # Açı tabanlı yönelim vektörleri
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    # dik vektör (sağ)
    cos_r = math.cos(angle + math.pi / 2)
    sin_r = math.sin(angle + math.pi / 2)

    # ── 1. Gölge ─────────────────────────────────────
    sh = pygame.Surface((br * 4, br * 2), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0, 0, 0, 55),
                        (0, 0, br * 4, br * 2))
    surface.blit(sh, (cx - br * 2, cy - br + int(br * 0.8)))

    if dead:
        # ── Ölü duruş: yanına yatmış ─────────────────
        pygame.draw.ellipse(surface, suit_col,
                            (cx - br, cy - br // 2, br * 2, br))
        pygame.draw.ellipse(surface, _clamp_color(*helmet_col)[:3],
                            (cx + int(cos_a * br * 0.6) - hr,
                             cy + int(sin_a * br * 0.6) - hr // 2,
                             hr * 2, hr))
        # kan leke zeminde (çizim bloods yapılır game.py'de)
        return

    # ── 2. Bacaklar (yürüme animasyonu) ──────────────
    walk = math.sin(walk_phase)
    leg_spread = int(4 * s)
    for side, sign in [("left", -1), ("right", 1)]:
        swing = int(walk * lr * 0.45 * sign)
        bleg_x = cx + int(cos_r * leg_spread * sign)
        bleg_y = cy + int(sin_r * leg_spread * sign)
        foot_x = bleg_x - int(cos_a * (lr // 2 + swing))
        foot_y = bleg_y - int(sin_a * (lr // 2 + swing))
        # bacak alt
        leg_col = (
            max(0, suit_col[0] - 20),
            max(0, suit_col[1] - 20),
            max(0, suit_col[2] - 20),
        )
        pygame.draw.line(surface, leg_col,
                         (bleg_x, bleg_y), (foot_x, foot_y), max(2, int(3 * s)))
        # bot / ayak
        pygame.draw.circle(surface, (30, 25, 20), (foot_x, foot_y), max(2, int(3 * s)))

    # ── 3. Gövde (torso) ────────────────────────────
    body_pts = []
    for da in range(0, 360, 30):
        ra = math.radians(da)
        bx = cx + int(math.cos(ra) * br * (0.9 if abs(math.cos(ra)) < 0.5 else 0.7))
        by = cy + int(math.sin(ra) * br * 0.75)
        body_pts.append((bx, by))
    if len(body_pts) >= 3:
        pygame.draw.polygon(surface, suit_col, body_pts)
        pygame.draw.polygon(surface, (
            max(0, suit_col[0] - 30),
            max(0, suit_col[1] - 30),
            max(0, suit_col[2] - 30),
        ), body_pts, 1)

    # Yelek / zırh detayı
    vest_r = int(br * 0.6)
    vest_col = (
        max(0, suit_col[0] - 15),
        max(0, suit_col[1] - 15),
        max(0, suit_col[2] - 15),
    )
    pygame.draw.circle(surface, vest_col, (cx, cy), vest_r)

    # ── 4. Sol kol (geri) ────────────────────────────
    back_a  = angle + math.pi * 0.75
    larm_x  = cx + int(math.cos(back_a) * ar)
    larm_y  = cy + int(math.sin(back_a) * ar)
    pygame.draw.line(surface, suit_col,
                     (cx, cy), (larm_x, larm_y), max(2, int(3 * s)))
    pygame.draw.circle(surface, skin_col, (larm_x, larm_y), max(2, int(3 * s)))

    # ── 5. Sağ kol + silah ────────────────────────────
    rarm_x = cx + int(cos_a * ar)
    rarm_y = cy + int(sin_a * ar)
    pygame.draw.line(surface, suit_col,
                     (cx, cy), (rarm_x, rarm_y), max(2, int(3 * s)))
    # Silah (koyu gri)
    gun_end_x = rarm_x + int(cos_a * (gr + int(4 * s)))
    gun_end_y = rarm_y + int(sin_a * (gr + int(4 * s)))
    pygame.draw.line(surface, (45, 45, 45),
                     (rarm_x, rarm_y), (gun_end_x, gun_end_y),
                     max(2, int(3 * s)))
    # Namlu ucu
    pygame.draw.circle(surface, (70, 70, 70), (gun_end_x, gun_end_y),
                       max(1, int(2 * s)))

    # ── 6. Kafa ──────────────────────────────────────
    # Boyun
    neck_x = cx + int(cos_a * int(3 * s))
    neck_y = cy + int(sin_a * int(3 * s))
    pygame.draw.circle(surface, skin_col, (neck_x, neck_y), max(2, int(3 * s)))

    # Kafa (yüz)
    head_cx = cx + int(cos_a * int(5 * s))
    head_cy = cy + int(sin_a * int(5 * s))
    pygame.draw.circle(surface, skin_col, (head_cx, head_cy), hr)

    # Kask / baret
    helm_pts = []
    for da in range(0, 360, 40):
        ra = math.radians(da)
        hx = head_cx + int(math.cos(ra) * (hr + 2))
        hy = head_cy + int(math.sin(ra) * (hr + 1))
        helm_pts.append((hx, hy))
    if len(helm_pts) >= 3:
        pygame.draw.polygon(surface, helmet_col, helm_pts)
    pygame.draw.circle(surface, (
        max(0, helmet_col[0] - 20),
        max(0, helmet_col[1] - 20),
        max(0, helmet_col[2] - 20),
    ), (head_cx, head_cy), hr - 1, 1)

    # Yüz detayı: gözler / gözlük
    eye_offset = int(3 * s)
    for side in [-1, 1]:
        ex = head_cx + int(cos_r * eye_offset * side) + int(cos_a * 2)
        ey = head_cy + int(sin_r * eye_offset * side) + int(sin_a * 2)
        pygame.draw.circle(surface, (20, 20, 20), (ex, ey), max(1, int(2 * s)))
        pygame.draw.circle(surface, (200, 200, 180), (ex, ey), max(1, int(2 * s)), 1)

    # Dash efekti: cyan parlama
    if dashing:
        ds = pygame.Surface((br * 4 + 8, br * 4 + 8), pygame.SRCALPHA)
        pygame.draw.circle(ds, (0, 220, 255, 70),
                           (br * 2 + 4, br * 2 + 4), br * 2 + 4)
        surface.blit(ds, (cx - br * 2 - 4, cy - br * 2 - 4))

    # Hasar yanıp sönme
    if iframes > 0 and (iframes // 4) % 2 == 0:
        ds = pygame.Surface((br * 4, br * 4), pygame.SRCALPHA)
        pygame.draw.circle(ds, (255, 60, 60, 80),
                           (br * 2, br * 2), br * 2)
        surface.blit(ds, (cx - br * 2, cy - br * 2))


# ── EBullet (düşman mermisi) ─────────────────────────────────────────────────

class EBullet:
    def __init__(self, x, y, angle, dmg, speed=5):
        self.x     = float(x)
        self.y     = float(y)
        self.vx    = math.cos(angle) * speed
        self.vy    = math.sin(angle) * speed
        self.dmg   = dmg
        self.r     = 5
        self.alive = True
        self.trail = []

    def update(self):
        self.trail.append((int(self.x), int(self.y)))
        if len(self.trail) > 5:
            self.trail.pop(0)
        self.x += self.vx
        self.y += self.vy
        if (self.x < 0 or self.x > SCREEN_WIDTH or
                self.y < 0 or self.y > SCREEN_HEIGHT):
            self.alive = False

    def draw(self, surface):
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(150 * i / max(1, len(self.trail)))
            s = pygame.Surface((6, 6), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 80, 80, alpha), (3, 3), 2)
            surface.blit(s, (tx - 3, ty - 3))
        pygame.draw.circle(surface, (255, 60, 60), (int(self.x), int(self.y)), self.r)
        pygame.draw.circle(surface, (255, 180, 180), (int(self.x), int(self.y)), self.r - 2)


# ── Drop font cache ───────────────────────────────────────────────────────────
_DROP_FONT = None
def _get_drop_font():
    global _DROP_FONT
    if _DROP_FONT is None:
        _DROP_FONT = pygame.font.SysFont("Consolas", 11, bold=True)
    return _DROP_FONT


# ── Bullet ───────────────────────────────────────────────────────────────────

class Bullet:
    def __init__(self, x, y, angle, weapon_key):
        cfg = WEAPONS[weapon_key]
        self.x      = float(x)
        self.y      = float(y)
        self.vx     = math.cos(angle) * cfg["speed"]
        self.vy     = math.sin(angle) * cfg["speed"]
        self.dmg    = cfg["damage"]
        self.r      = cfg["bullet_r"]
        self.colour = cfg["colour"]
        self.alive  = True
        self.trail  = []

    def update(self):
        self.trail.append((int(self.x), int(self.y)))
        if len(self.trail) > 8:
            self.trail.pop(0)
        self.x += self.vx
        self.y += self.vy
        if (self.x < 0 or self.x > SCREEN_WIDTH or
                self.y < 0 or self.y > SCREEN_HEIGHT):
            self.alive = False

    def draw(self, surface):
        for i, (tx, ty) in enumerate(self.trail):
            alpha = int(180 * (i / max(1, len(self.trail))))
            tr    = max(1, int(self.r * i / max(1, len(self.trail))))
            s     = pygame.Surface((tr * 2 + 2, tr * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.colour, alpha), (tr + 1, tr + 1), tr)
            surface.blit(s, (tx - tr - 1, ty - tr - 1))
        glow_circle(surface, self.colour, (self.x, self.y), self.r + 4, 60)
        pygame.draw.circle(surface, self.colour,
                           (int(self.x), int(self.y)), self.r)
        pygame.draw.circle(surface, C_WHITE,
                           (int(self.x), int(self.y)), max(1, self.r - 2))


# ── Player ───────────────────────────────────────────────────────────────────

class Player:
    def __init__(self, x, y):
        self.x      = float(x)
        self.y      = float(y)
        self.hp     = PLAYER_MAX_HP
        self.max_hp = PLAYER_MAX_HP
        self.r      = PLAYER_RADIUS
        self.alive  = True

        self.weapon_keys = ["pistol", "shotgun", "laser"]
        self.weapon_idx  = 0
        self.ammo = {
            "pistol":  -1,
            "shotgun": 40,
            "laser":   60,
        }
        self.fire_timer = 0
        self.angle      = 0.0
        self.iframes    = 0

        self.dash_timer = 0
        self.dash_cd    = 0
        self.dash_vx    = 0.0
        self.dash_vy    = 0.0

        self._walk_phase = 0.0
        self._moving     = False

    @property
    def weapon(self):
        return self.weapon_keys[self.weapon_idx]

    @property
    def weapon_cfg(self):
        return WEAPONS[self.weapon]

    def switch_weapon(self, direction):
        self.weapon_idx = (self.weapon_idx + direction) % len(self.weapon_keys)
        self.fire_timer = 0

    def take_damage(self, dmg):
        if self.iframes > 0:
            return
        self.hp     -= dmg
        self.iframes = 30
        if self.hp <= 0:
            self.hp    = 0
            self.alive = False

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)

    def update(self, keys, mouse_pos, arena_rect):
        if not self.alive:
            return []

        self.fire_timer = max(0, self.fire_timer - 1)
        self.iframes    = max(0, self.iframes - 1)
        self.dash_cd    = max(0, self.dash_cd - 1)
        self.angle      = angle_to((self.x, self.y), mouse_pos)

        if keys[pygame.K_SPACE] and self.dash_cd == 0:
            self.dash_timer = 10
            self.dash_cd    = 50
            self.dash_vx    = math.cos(self.angle) * 9
            self.dash_vy    = math.sin(self.angle) * 9

        self._moving = False
        if self.dash_timer > 0:
            self.x += self.dash_vx
            self.y += self.dash_vy
            self.dash_timer -= 1
            self._moving = True
        else:
            dx = dy = 0
            if keys[pygame.K_w] or keys[pygame.K_UP]:    dy -= 1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]:  dy += 1
            if keys[pygame.K_a] or keys[pygame.K_LEFT]:  dx -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: dx += 1
            if dx != 0 or dy != 0:
                self._moving = True
            if dx and dy:
                dx *= 0.707; dy *= 0.707
            self.x += dx * PLAYER_SPEED
            self.y += dy * PLAYER_SPEED

        if self._moving:
            self._walk_phase += 0.22

        self.x = max(arena_rect.left  + self.r, min(arena_rect.right  - self.r, self.x))
        self.y = max(arena_rect.top   + self.r, min(arena_rect.bottom - self.r, self.y))
        return []

    def shoot(self, mouse_pos):
        cfg = self.weapon_cfg
        if self.fire_timer > 0:
            return []
        ammo = self.ammo[self.weapon]
        if ammo == 0:
            return []
        if ammo > 0:
            self.ammo[self.weapon] -= 1
        self.fire_timer = cfg["fire_rate"]
        bullets = []
        base_angle = angle_to((self.x, self.y), mouse_pos)
        spread_rad = math.radians(cfg["spread"])
        for i in range(cfg["pellets"]):
            if cfg["pellets"] > 1:
                offset = -spread_rad / 2 + spread_rad * i / (cfg["pellets"] - 1)
            else:
                offset = 0
            a = base_angle + offset + random.uniform(-0.02, 0.02)
            bullets.append(Bullet(self.x, self.y, a, self.weapon))
        return bullets

    def draw(self, surface):
        cx, cy = int(self.x), int(self.y)
        draw_soldier(
            surface, cx, cy, self.angle,
            scale       = self.r / 14.0,
            helmet_col  = (55, 80, 35),     # koyu yeşil kask
            suit_col    = C_PLAYER,
            skin_col    = C_PLAYER_SKIN,
            dashing     = self.dash_timer > 0,
            iframes     = self.iframes,
            walk_phase  = self._walk_phase,
        )


# ── Enemy ────────────────────────────────────────────────────────────────────

class Enemy:
    def __init__(self, x, y, kind):
        self.x, self.y = float(x), float(y)
        self.kind  = kind
        self.alive = True
        self.t     = random.randint(0, 60)
        self.angle = 0.0
        self._walk_phase = random.uniform(0, math.pi * 2)

        if kind == "drone":
            self.hp = self.max_hp = 30
            self.speed  = 2.8
            self.r      = 13
            self.damage = 8
            self.score  = 10
            self.colour = C_DRONE
            self.suit   = C_DRONE_SUIT
            self._helm  = (100, 20, 15)
            self.shoot_cd = 0
            self.shoot_range = 200
        elif kind == "tank":
            self.hp = self.max_hp = 140
            self.speed  = 1.2
            self.r      = 18
            self.damage = 20
            self.score  = 30
            self.colour = C_TANK
            self.suit   = C_TANK_SUIT
            self._helm  = (80, 60, 10)
            self.shoot_cd = 0
            self.shoot_range = 300
        elif kind == "bomber":
            self.hp = self.max_hp = 50
            self.speed  = 2.0
            self.r      = 13
            self.damage = 35
            self.score  = 20
            self.colour = C_BOMBER
            self.suit   = C_BOMBER_SUIT
            self._helm  = (120, 35, 5)
            self.fuse   = False
            self.shoot_cd = 0
            self.shoot_range = 0
        elif kind == "boss":
            self.hp = self.max_hp = 600
            self.speed  = 1.8
            self.r      = 26
            self.damage = 30
            self.score  = 200
            self.colour = (180, 0, 180)
            self.suit   = (90, 0, 90)
            self._helm  = (60, 0, 60)
            self.shoot_cd = 0
            self.shoot_range = 400
            self.fuse   = False

    def update(self, player):
        self.t += 1
        if not self.alive:
            return
        dx   = player.x - self.x
        dy   = player.y - self.y
        dist = math.hypot(dx, dy) or 1
        self.angle = math.atan2(dy, dx)
        spd = self.speed
        if self.kind == "tank":
            spd += 0.3 * math.sin(self.t * 0.08)
        # Boss: sürünerek yaklaş, etrafında dön
        if self.kind == "boss":
            if dist > 180:
                self.x += (dx / dist) * spd
                self.y += (dy / dist) * spd
            else:
                orbit = self.angle + math.pi / 2
                self.x += math.cos(orbit) * spd * 0.8
                self.y += math.sin(orbit) * spd * 0.8
        else:
            self.x += (dx / dist) * spd
            self.y += (dy / dist) * spd
        self._walk_phase += 0.20
        if self.kind == "bomber" and dist < 60:
            self.fuse = True
        # Shoot cooldown
        if hasattr(self, 'shoot_cd'):
            self.shoot_cd = max(0, self.shoot_cd - 1)

    def shoot(self, player):
        """Düşman ateşi — EBullet listesi döndürür."""
        if self.kind == "bomber":
            return []
        if not hasattr(self, 'shoot_range') or self.shoot_range == 0:
            return []
        dx   = player.x - self.x
        dy   = player.y - self.y
        dist = math.hypot(dx, dy) or 1
        if dist > self.shoot_range:
            return []
        # cooldown
        fire_rate = 90 if self.kind == "drone" else 60 if self.kind == "tank" else 40
        if self.shoot_cd > 0:
            return []
        self.shoot_cd = fire_rate
        bullets = []
        base_a = math.atan2(dy, dx)
        if self.kind == "boss":
            # Boss: 3 yönlü ateş
            for off in [-0.25, 0, 0.25]:
                bullets.append(EBullet(self.x, self.y, base_a + off, self.damage // 3))
        else:
            bullets.append(EBullet(self.x, self.y, base_a, self.damage // 3))
        return bullets

    def take_damage(self, dmg):
        self.hp -= dmg
        if self.hp <= 0:
            self.hp    = 0
            self.alive = False

    def draw(self, surface):
        cx, cy = int(self.x), int(self.y)

        # Bomber fuse uyarısı
        if self.kind == "bomber" and self.fuse:
            pulse_r = self.r + int(4 * math.sin(self.t * 0.3)) + 8
            s = pygame.Surface((pulse_r * 2 + 4, pulse_r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 60, 0, 55),
                               (pulse_r + 2, pulse_r + 2), pulse_r)
            surface.blit(s, (cx - pulse_r - 2, cy - pulse_r - 2))

        draw_soldier(
            surface, cx, cy, self.angle,
            scale      = self.r / 14.0,
            helmet_col = self._helm,
            suit_col   = self.colour,
            skin_col   = self.suit,
            walk_phase = self._walk_phase,
        )

        # Boss: özel efekt — mor ışıltı
        if self.kind == "boss":
            bs = pygame.Surface((self.r * 4, self.r * 4), pygame.SRCALPHA)
            pulse = int(40 + 30 * math.sin(self.t * 0.1))
            pygame.draw.circle(bs, (180, 0, 220, pulse),
                               (self.r * 2, self.r * 2), self.r * 2)
            surface.blit(bs, (cx - self.r * 2, cy - self.r * 2))

        # Tank: ekstra zırh plakası çevresi
        if self.kind == "tank":
            armor_col = (max(0,self._helm[0]-10),
                         max(0,self._helm[1]-10),
                         max(0,self._helm[2]-10))
            pygame.draw.circle(surface, armor_col,
                               (cx, cy), int(self.r * 1.1), 3)

        # Bomber: yanıp sönen X
        if self.kind == "bomber":
            col = (255, 40, 0) if self.fuse else self.colour
            ex, ey = cx + int(math.cos(self.angle) * 4), cy + int(math.sin(self.angle) * 4)
            pygame.draw.line(surface, col, (ex-4, ey-4), (ex+4, ey+4), 2)
            pygame.draw.line(surface, col, (ex+4, ey-4), (ex-4, ey+4), 2)

        # HP bar
        bar_w = max(self.r * 2, 22)
        bx    = cx - bar_w // 2
        by    = cy - self.r - 14
        pygame.draw.rect(surface, (50, 8, 8), (bx, by, bar_w, 4))
        fill = int(bar_w * self.hp / self.max_hp)
        if fill > 0:
            pygame.draw.rect(surface, C_NEON_GREEN, (bx, by, fill, 4))


# ── Drop ─────────────────────────────────────────────────────────────────────

class Drop:
    def __init__(self, x, y, kind):
        self.x, self.y = float(x), float(y)
        self.kind     = kind
        self.t        = 0
        self.alive    = True
        self.r        = 10
        self.lifetime = 300

        if kind == "health":
            self.colour = C_DROP_HEALTH
        elif kind == "ammo":
            self.colour = C_DROP_AMMO
        else:
            self.colour = C_DROP_WEAPON
            self.weapon_key = random.choice(["shotgun", "laser"])

    def update(self):
        self.t        += 1
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False

    def draw(self, surface):
        cx = int(self.x)
        cy = int(self.y) + int(math.sin(self.t * 0.1) * 3)

        # Zemin gölgesi
        sh = pygame.Surface((self.r * 3, self.r), pygame.SRCALPHA)
        pygame.draw.ellipse(sh, (0, 0, 0, 50), (0, 0, self.r * 3, self.r))
        surface.blit(sh, (cx - self.r * 3 // 2, cy + self.r - 2))

        glow_circle(surface, self.colour, (cx, cy), self.r + 6, 45)

        # Drop kutusu (daha gerçekçi görünüm)
        box_r = self.r - 2
        pygame.draw.rect(surface, (
            max(0, self.colour[0] - 40),
            max(0, self.colour[1] - 40),
            max(0, self.colour[2] - 40),
        ), (cx - box_r, cy - box_r, box_r * 2, box_r * 2), border_radius=3)
        pygame.draw.rect(surface, self.colour,
                         (cx - box_r, cy - box_r, box_r * 2, box_r * 2),
                         2, border_radius=3)

        font = _get_drop_font()
        icons = {"health": "+", "ammo": "A", "weapon": "W"}
        txt = font.render(icons[self.kind], True, C_WHITE)
        surface.blit(txt, (cx - txt.get_width() // 2,
                           cy - txt.get_height() // 2))


# ── Orman arka planı ─────────────────────────────────────────────────────────

class ForestBackground:
    def __init__(self, arena: pygame.Rect):
        self.arena = arena
        rng = random.Random(42)

        self.grass_patches = [
            (rng.randint(arena.left + 10, arena.right  - 10),
             rng.randint(arena.top  + 10, arena.bottom - 10),
             rng.randint(20, 60), rng.randint(10, 30))
            for _ in range(60)
        ]
        self.dirt_spots = [
            (rng.randint(arena.left + 5, arena.right  - 5),
             rng.randint(arena.top  + 5, arena.bottom - 5),
             rng.randint(4, 10))
            for _ in range(35)
        ]
        self.trees = []
        for _ in range(28):
            side = rng.randint(0, 3)
            if side == 0:
                tx = rng.randint(0, SCREEN_WIDTH); ty = rng.randint(0, arena.top - 5)
            elif side == 1:
                tx = rng.randint(0, SCREEN_WIDTH); ty = rng.randint(arena.bottom + 5, SCREEN_HEIGHT)
            elif side == 2:
                tx = rng.randint(0, arena.left - 5); ty = rng.randint(0, SCREEN_HEIGHT)
            else:
                tx = rng.randint(arena.right + 5, SCREEN_WIDTH); ty = rng.randint(0, SCREEN_HEIGHT)
            self.trees.append((tx, ty, rng.randint(14, 28)))

        self.bushes = [
            (rng.randint(arena.left + 20, arena.right  - 20),
             rng.randint(arena.top  + 20, arena.bottom - 20),
             rng.randint(5, 12))
            for _ in range(18)
        ]

        # Kan lekeleri listesi (game.py tarafından doldurulur)
        self.blood_pools: list[BloodPool] = []

    def add_blood(self, x, y, size=14):
        self.blood_pools.append(BloodPool(x, y, size))

    def draw(self, surface, t: int):
        a = self.arena
        pygame.draw.rect(surface, C_FOREST_DARK, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.draw.rect(surface, C_GRASS, a)

        for (gx, gy, gw, gh) in self.grass_patches:
            pygame.draw.ellipse(surface, C_FOREST_MID,
                                (gx - gw // 2, gy - gh // 2, gw, gh))
        for (dx, dy, dr) in self.dirt_spots:
            pygame.draw.circle(surface, C_DIRT, (dx, dy), dr)

        # Kan lekeleri zeminde (çalıların altında ama düşmanların üstünde)
        for bp in self.blood_pools:
            bp.draw(surface)

        for (bx, by, br) in self.bushes:
            sway = int(math.sin(t * 0.04 + bx * 0.1) * 1)
            pygame.draw.circle(surface, C_LEAF_DARK,  (bx + sway, by), br + 2)
            pygame.draw.circle(surface, C_LEAF_LIGHT, (bx + sway, by - 2), br)

        pygame.draw.rect(surface, C_FOREST_DARK, (0, 0, SCREEN_WIDTH, SCREEN_HEIGHT), ARENA_MARGIN)
        pygame.draw.rect(surface, C_FOREST_MID, a, 3)

        for cx2, cy2 in [(a.left, a.top), (a.right, a.top),
                         (a.left, a.bottom), (a.right, a.bottom)]:
            pygame.draw.circle(surface, C_LEAF_LIGHT, (cx2, cy2), 7)
            pygame.draw.circle(surface, C_FOREST_DARK, (cx2, cy2), 4)

        for (tx, ty, tr) in self.trees:
            sway = int(math.sin(t * 0.03 + tx * 0.05) * 2)
            pygame.draw.rect(surface, C_DIRT,
                             (tx - 4 + sway // 2, ty - tr, 8, tr * 2), border_radius=3)
            pygame.draw.circle(surface, C_LEAF_DARK,  (tx + sway, ty - tr), tr + 4)
            pygame.draw.circle(surface, C_FOREST_LIGHT, (tx + sway, ty - tr - 4), tr)
            pygame.draw.circle(surface, C_LEAF_LIGHT, (tx + sway - 3, ty - tr - 6), tr // 2)
