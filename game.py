import pygame
import math
import random
import json
import os
from settings import *
from sprites  import (Player, Enemy, Drop, Bullet, EBullet, Particle,
                      explosion, glow_circle, ForestBackground,
                      blood_burst, BloodParticle)
from sounds   import SoundManager

SAVE_FILE = os.path.join(os.path.dirname(__file__), "highscore.json")


def load_highscore():
    if os.path.exists(SAVE_FILE):
        try:
            with open(SAVE_FILE) as f:
                return json.load(f).get("highscore", 0)
        except Exception:
            pass
    return 0


def save_highscore(score):
    with open(SAVE_FILE, "w") as f:
        json.dump({"highscore": score}, f)


# ── Buton yardımcısı ─────────────────────────────────────────────────────────

class Button:
    def __init__(self, cx, cy, w, h, text, font):
        self.rect  = pygame.Rect(cx - w // 2, cy - h // 2, w, h)
        self.text  = text
        self.font  = font
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos)

    def draw(self, surface):
        col_bg  = C_BTN_HOVER   if self.hovered else C_BTN_NORMAL
        col_brd = C_NEON_GREEN  if self.hovered else C_BTN_BORDER
        pygame.draw.rect(surface, col_bg,  self.rect, border_radius=8)
        pygame.draw.rect(surface, col_brd, self.rect, 2, border_radius=8)
        txt = self.font.render(self.text, True,
                               C_WHITE if self.hovered else C_BTN_TEXT)
        surface.blit(txt, (self.rect.centerx - txt.get_width() // 2,
                           self.rect.centery - txt.get_height() // 2))

    def clicked(self, event):
        return (event.type == pygame.MOUSEBUTTONDOWN and
                event.button == 1 and
                self.rect.collidepoint(event.pos))


# ── Slider yardımcısı ────────────────────────────────────────────────────────

class Slider:
    def __init__(self, cx, cy, w, label, font, value=0.5):
        self.rect   = pygame.Rect(cx - w // 2, cy - 8, w, 16)
        self.label  = label
        self.font   = font
        self.value  = value   # 0.0 – 1.0
        self.dragging = False

    def update(self, mouse_pos, mouse_down):
        if mouse_down and self.rect.collidepoint(mouse_pos):
            self.dragging = True
        if not mouse_down:
            self.dragging = False
        if self.dragging:
            rel   = mouse_pos[0] - self.rect.left
            self.value = max(0.0, min(1.0, rel / self.rect.width))

    def draw(self, surface):
        # arka plan çizgi
        mx = self.rect.centerx
        my = self.rect.centery
        pygame.draw.line(surface, C_GREY,
                         (self.rect.left, my), (self.rect.right, my), 4)
        # dolu kısım
        fill_x = self.rect.left + int(self.rect.width * self.value)
        pygame.draw.line(surface, C_NEON_GREEN,
                         (self.rect.left, my), (fill_x, my), 4)
        # tutamaç
        pygame.draw.circle(surface, C_NEON_GREEN, (fill_x, my), 9)
        pygame.draw.circle(surface, C_WHITE,      (fill_x, my), 9, 2)
        # etiket
        lbl = self.font.render(
            f"{self.label}  {int(self.value * 100)}%", True, C_WHITE)
        surface.blit(lbl, (self.rect.left,
                           self.rect.top - lbl.get_height() - 4))


# ── Game ─────────────────────────────────────────────────────────────────────

class Game:
    def __init__(self, screen, clock, sounds: SoundManager):
        self.screen = screen
        self.clock  = clock
        self.sounds = sounds

        self.font_big   = pygame.font.SysFont("Consolas", 56, bold=True)
        self.font_med   = pygame.font.SysFont("Consolas", 30, bold=True)
        self.font_small = pygame.font.SysFont("Consolas", 19)

        self.highscore = load_highscore()
        self.state     = "menu"
        self.t_global  = 0

        self.arena = pygame.Rect(
            ARENA_MARGIN, ARENA_MARGIN,
            SCREEN_WIDTH  - ARENA_MARGIN * 2,
            SCREEN_HEIGHT - ARENA_MARGIN * 2,
        )

        cx = SCREEN_WIDTH // 2
        self._btn_start    = Button(cx, 300, 260, 52, "BAŞLA",   self.font_med)
        self._btn_settings = Button(cx, 375, 260, 52, "AYARLAR", self.font_med)
        self._btn_quit     = Button(cx, 450, 260, 52, "ÇIKIŞ",   self.font_med)
        self._btn_back     = Button(cx, 550, 220, 46, "GERİ",    self.font_med)
        self._btn_resume   = Button(cx, 320, 260, 52, "DEVAM ET", self.font_med)
        self._btn_menu_p   = Button(cx, 395, 260, 52, "MENÜ",    self.font_med)

        self._sfx_slider = Slider(cx, 340, 320, "SES EFEKTİ", self.font_small,
                                  value=self.sounds._sfx_vol)
        self._bgm_slider = Slider(cx, 430, 320, "MÜZİK",      self.font_small,
                                  value=self.sounds._bgm_vol)

        # orman arka planı (oyun başladığında yeniden oluşturulur)
        self.forest: ForestBackground | None = None

        # ── Menü animasyon verileri ────────────────────────────────────────
        rng = random.Random(42)

        # Yıldızlar (x, y, parlaklık_faz, boyut)
        self._stars = [
            (rng.randint(0, SCREEN_WIDTH),
             rng.randint(0, SCREEN_HEIGHT // 2 + 60),
             rng.uniform(0, math.pi * 2),
             rng.uniform(0.8, 2.2))
            for _ in range(110)
        ]

        # Ateşböcekleri (x, y, hız_x, hız_y, faz, renk_tonu)
        self._fireflies = [
            [rng.uniform(40, SCREEN_WIDTH - 40),
             rng.uniform(SCREEN_HEIGHT * 0.35, SCREEN_HEIGHT - 40),
             rng.uniform(-0.6, 0.6),
             rng.uniform(-0.3, 0.3),
             rng.uniform(0, math.pi * 2),
             rng.choice([(120,255,80),(180,255,120),(80,220,60),(200,255,100)])]
            for _ in range(28)
        ]

        # Yaprak parçacıkları (x, y, vx, vy, faz, boyut, renk)
        self._leaves = [
            [rng.uniform(0, SCREEN_WIDTH),
             rng.uniform(-SCREEN_HEIGHT, 0),
             rng.uniform(-0.5, 0.5),
             rng.uniform(0.4, 1.4),
             rng.uniform(0, math.pi * 2),
             rng.randint(4, 9),
             rng.choice([(45,110,35),(60,130,50),(30,80,25),(80,160,50)])]
            for _ in range(40)
        ]

        # Parallax ağaç katmanları: (x, y, r, hız_katsayısı, renk_tonu)
        self._ptrees = {
            "far":  [(rng.randint(0, SCREEN_WIDTH),
                      rng.randint(SCREEN_HEIGHT//2+20, SCREEN_HEIGHT-10),
                      rng.randint(14, 24), 0.3,
                      rng.uniform(0.7, 0.9))
                     for _ in range(12)],
            "mid":  [(rng.randint(0, SCREEN_WIDTH),
                      rng.randint(SCREEN_HEIGHT//2+50, SCREEN_HEIGHT+10),
                      rng.randint(22, 38), 0.6,
                      rng.uniform(0.9, 1.1))
                     for _ in range(9)],
            "near": [(rng.randint(0, SCREEN_WIDTH),
                      rng.randint(SCREEN_HEIGHT*2//3, SCREEN_HEIGHT+30),
                      rng.randint(35, 60), 1.0,
                      rng.uniform(0.5, 0.8))
                     for _ in range(7)],
        }

        # Sis bulutları (x, y, genişlik, yoğunluk, faz)
        self._mist = [
            [rng.uniform(-200, SCREEN_WIDTH + 200),
             rng.uniform(SCREEN_HEIGHT * 0.55, SCREEN_HEIGHT),
             rng.uniform(180, 350),
             rng.uniform(18, 35),
             rng.uniform(0, math.pi * 2)]
            for _ in range(14)
        ]

    # ── ana döngü ────────────────────────────────────────────────────────────
    def run(self):
        while True:
            dt = self.clock.tick(FPS) / 1000.0
            self.t_global += 1
            self._handle_events()
            self._update(dt)
            self._draw()

    # ── olaylar ──────────────────────────────────────────────────────────────
    def _handle_events(self):
        mouse_pos  = pygame.mouse.get_pos()
        mouse_down = pygame.mouse.get_pressed()[0]

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                import sys; sys.exit()

            # ── menü ───────────────────────────────────
            if self.state == "menu":
                if self._btn_start.clicked(ev):
                    self._start_game()
                if self._btn_settings.clicked(ev):
                    self.state = "settings"
                if self._btn_quit.clicked(ev):
                    pygame.quit()
                    import sys; sys.exit()

            # ── ayarlar ────────────────────────────────
            elif self.state == "settings":
                if self._btn_back.clicked(ev):
                    self.state = "menu"
                if ev.type == pygame.KEYDOWN and ev.key == pygame.K_ESCAPE:
                    self.state = "menu"

            # ── oyun içi ───────────────────────────────
            elif self.state == "playing":
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "paused"
                    if ev.key == pygame.K_m:
                        self.sounds.toggle_bgm()
                    if ev.key == pygame.K_q:
                        self.player.switch_weapon(-1)
                    if ev.key == pygame.K_e:
                        self.player.switch_weapon(1)
                    if ev.key == pygame.K_1:
                        self.player.weapon_idx = 0
                    if ev.key == pygame.K_2:
                        self.player.weapon_idx = 1
                    if ev.key == pygame.K_3:
                        self.player.weapon_idx = 2
                if ev.type == pygame.MOUSEBUTTONDOWN:
                    if ev.button == 4:
                        self.player.switch_weapon(1)
                    if ev.button == 5:
                        self.player.switch_weapon(-1)

            # ── pause ──────────────────────────────────
            elif self.state == "paused":
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_ESCAPE or ev.key == pygame.K_p:
                        self.state = "playing"
                if self._btn_resume.clicked(ev):
                    self.state = "playing"
                if self._btn_menu_p.clicked(ev):
                    self.sounds.stop_bgm()
                    self.state = "menu"

            # ── oyun bitti ─────────────────────────────
            elif self.state == "game_over":
                if ev.type == pygame.KEYDOWN:
                    if ev.key == pygame.K_RETURN:
                        self._start_game()
                    if ev.key == pygame.K_ESCAPE:
                        self.state = "menu"

        # Slider sürekli güncelleme (sürükleme için)
        if self.state == "settings":
            self._sfx_slider.update(mouse_pos, mouse_down)
            self._bgm_slider.update(mouse_pos, mouse_down)
            self.sounds.set_sfx_volume(self._sfx_slider.value)
            self.sounds.set_bgm_volume(self._bgm_slider.value)

        # Buton hover güncelleme
        self._btn_start.update(mouse_pos)
        self._btn_settings.update(mouse_pos)
        self._btn_quit.update(mouse_pos)
        self._btn_back.update(mouse_pos)
        self._btn_resume.update(mouse_pos)
        self._btn_menu_p.update(mouse_pos)

    # ── başlat ───────────────────────────────────────────────────────────────
    def _start_game(self):
        cx = SCREEN_WIDTH  // 2
        cy = SCREEN_HEIGHT // 2
        self.player    = Player(cx, cy)
        self.bullets   = []
        self.e_bullets = []
        self.enemies   = []
        self.drops     = []
        self.particles = []

        self.score      = 0
        self.wave       = 0
        self.wave_timer = 0.0
        self.between    = False
        self.kill_count = 0
        self.t          = 0

        self.forest = ForestBackground(self.arena)
        self.blood_particles: list[BloodParticle] = []
        self._spawn_wave()
        self.state = "playing"
        self.sounds.play_bgm()
        self._shake     = 0      # ekran sarsıntısı frame sayısı
        self._shake_mag = 0      # sarsıntı şiddeti
        self._wave_announce = 0  # dalga duyuru sayacı (frame)
        self._footstep_cd = 0    # adım sesi bekleme

    # ── dalga ────────────────────────────────────────────────────────────────
    def _spawn_wave(self):
        self.wave    += 1
        self.between  = False
        count = BASE_ENEMIES + (self.wave - 1) * ENEMIES_PER_WAVE

        kinds = ["drone"] * max(1, count - self.wave // 2)
        if self.wave >= 3:
            kinds += ["tank"] * (self.wave // 3)
        if self.wave >= 2:
            kinds += ["bomber"] * (self.wave // 2)
        random.shuffle(kinds)
        kinds = kinds[:count]

        for kind in kinds:
            x, y = self._spawn_pos()
            self.enemies.append(Enemy(x, y, kind))

        # Boss dalgaları: 5, 10, 15...
        if self.wave % 5 == 0:
            x, y = self._spawn_pos()
            self.enemies.append(Enemy(x, y, "boss"))

        self.sounds.play("wave_start")
        self._wave_announce = 180  # 3 saniyelik duyuru

    def _spawn_pos(self):
        side = random.randint(0, 3)
        a    = self.arena
        if side == 0:
            return random.randint(a.left, a.right), a.top
        elif side == 1:
            return random.randint(a.left, a.right), a.bottom
        elif side == 2:
            return a.left, random.randint(a.top, a.bottom)
        else:
            return a.right, random.randint(a.top, a.bottom)

    # ── güncelle ─────────────────────────────────────────────────────────────
    def _update(self, dt):
        if self.state != "playing":
            return

        self.t          += 1
        self.wave_timer += dt

        keys      = pygame.key.get_pressed()
        mouse_pos = pygame.mouse.get_pos()

        # dash tespiti
        old_dash_cd = self.player.dash_cd
        self.player.update(keys, mouse_pos, self.arena)
        if old_dash_cd == 0 and self.player.dash_timer > 0:
            self.sounds.play("dash")

        # ateş
        if pygame.mouse.get_pressed()[0]:
            new_bullets = self.player.shoot(mouse_pos)
            self.bullets.extend(new_bullets)
            for b in new_bullets:
                self.particles.extend(
                    explosion(b.x, b.y, b.colour, count=5, speed=3))
            if new_bullets:
                self.sounds.play(self.player.weapon)

        # mermiler
        for b in self.bullets:
            b.update()
        self.bullets = [b for b in self.bullets if b.alive]

        # düşmanlar
        for e in self.enemies:
            e.update(self.player)

        # bomber patlama
        for e in self.enemies:
            if not e.alive:
                continue
            if e.kind == "bomber" and e.fuse:
                dist = math.hypot(e.x - self.player.x, e.y - self.player.y)
                if dist < e.r + self.player.r:
                    self.player.take_damage(e.damage)
                    self.particles.extend(
                        explosion(e.x, e.y, C_BOMBER, count=30, speed=6))
                    self.sounds.play("explosion")
                    self.sounds.play("player_hit")
                    self.blood_particles.extend(
                        blood_burst(self.player.x, self.player.y, count=14))
                    self._on_kill(e)
                    e.alive = False

        # mermi ↔ düşman
        for b in self.bullets:
            if not b.alive:
                continue
            for e in self.enemies:
                if not e.alive:
                    continue
                dist = math.hypot(b.x - e.x, b.y - e.y)
                if dist < b.r + e.r:
                    e.take_damage(b.dmg)
                    b.alive = False
                    self.particles.extend(
                        explosion(b.x, b.y, b.colour, count=8, speed=3))
                    if not e.alive:
                        self._on_kill(e)
                    else:
                        self.sounds.play("hit")
                    break

        # düşman ↔ oyuncu temas
        for e in self.enemies:
            if not e.alive or e.kind == "bomber":
                continue
            dist = math.hypot(e.x - self.player.x, e.y - self.player.y)
            if dist < e.r + self.player.r:
                prev = self.player.iframes
                self.player.take_damage(e.damage // 4)
                if prev == 0 and self.player.iframes > 0:
                    self.sounds.play("player_hit")
                    self.blood_particles.extend(
                        blood_burst(self.player.x, self.player.y, count=8))

        # dropler
        for d in self.drops:
            d.update()
            if not d.alive:
                continue
            dist = math.hypot(d.x - self.player.x, d.y - self.player.y)
            if dist < d.r + self.player.r:
                self._pickup(d)
                self.sounds.play("pickup")
                d.alive = False
        self.drops = [d for d in self.drops if d.alive]

        # parçacıklar
        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if not p.dead]

        # kan parçacıkları
        for bp in self.blood_particles:
            bp.update()
        self.blood_particles = [bp for bp in self.blood_particles if not bp.dead]

        self.enemies = [e for e in self.enemies if e.alive]

        # dalga bitti mi?
        if not self.enemies and not self.between:
            self.between    = True
            self.wave_timer = 0.0
            self.score     += self.wave * 50

        if self.between and self.wave_timer >= WAVE_BREAK:
            self._spawn_wave()

        # ölüm
        if not self.player.alive:
            if self.score > self.highscore:
                self.highscore = self.score
                save_highscore(self.highscore)
            self.sounds.stop_bgm()
            self.sounds.play("player_death")
            self.sounds.play("game_over")
            self.state = "game_over"

    def _on_kill(self, enemy):
        self.score      += enemy.score
        self.kill_count += 1
        self.sounds.play("explosion")
        # Ölüm sesi + kan
        self.sounds.play("enemy_death")
        self.sounds.play("blood_splat")
        # Kan parçacıkları
        self.blood_particles.extend(blood_burst(enemy.x, enemy.y, count=18))
        # Zemine kan lekesi
        if self.forest:
            self.forest.add_blood(enemy.x, enemy.y,
                                  size=random.randint(10, 20))
        roll = random.random()
        if roll < 0.25:
            kind = random.choices(
                ["health", "ammo", "weapon"],
                weights=[50, 40, 10])[0]
            self.drops.append(Drop(enemy.x, enemy.y, kind))
        self.particles.extend(
            explosion(enemy.x, enemy.y, enemy.colour, count=20, speed=5))

    def _pickup(self, drop):
        if drop.kind == "health":
            self.player.heal(30)
            self.particles.extend(
                explosion(drop.x, drop.y, C_DROP_HEALTH, count=10, speed=2))
        elif drop.kind == "ammo":
            w   = self.player.weapon
            cfg = WEAPONS[w]
            if cfg["max_ammo"] > 0:
                self.player.ammo[w] = min(
                    cfg["max_ammo"],
                    self.player.ammo[w] + cfg["max_ammo"] // 2)
            self.particles.extend(
                explosion(drop.x, drop.y, C_DROP_AMMO, count=10, speed=2))
        elif drop.kind == "weapon":
            key = drop.weapon_key
            self.player.ammo[key] = WEAPONS[key]["max_ammo"]
            self.particles.extend(
                explosion(drop.x, drop.y, C_DROP_WEAPON, count=10, speed=2))

    # ── çiz ──────────────────────────────────────────────────────────────────
    def _draw(self):
        if self.state == "menu":
            self._draw_menu()
        elif self.state == "settings":
            self._draw_settings()
        elif self.state == "playing":
            self._draw_game()
        elif self.state == "game_over":
            self._draw_game_over()
        pygame.display.flip()

    # ── orman arena ──────────────────────────────────────────────────────────
    def _draw_arena(self):
        if self.forest:
            self.forest.draw(self.screen, self.t)

    def _draw_game(self):
        self._draw_arena()

        # Kan parçacıkları (zeminin üstünde)
        for bp in self.blood_particles:
            bp.draw(self.screen)

        for d in self.drops:
            d.draw(self.screen)
        for b in self.bullets:
            b.draw(self.screen)
        for e in self.enemies:
            e.draw(self.screen)
        self.player.draw(self.screen)
        for p in self.particles:
            p.draw(self.screen)

        self._draw_hud()

    # ── HUD ──────────────────────────────────────────────────────────────────
    def _draw_hud(self):
        p   = self.player
        cfg = p.weapon_cfg

        # Sol panel — yarı şeffaf
        panel = pygame.Surface((230, 115), pygame.SRCALPHA)
        panel.fill((*C_HUD_BG, 200))
        self.screen.blit(panel, (0, 0))
        pygame.draw.rect(self.screen, C_FOREST_MID, (0, 0, 230, 115), 2)

        # HP bar
        bar_w = 210
        pygame.draw.rect(self.screen, (40, 10, 10), (10, 12, bar_w, 14))
        hp_fill = int(bar_w * p.hp / p.max_hp)
        hp_col  = C_NEON_GREEN if p.hp > 40 else C_NEON_ORANGE if p.hp > 20 else C_NEON_RED
        if hp_fill > 0:
            pygame.draw.rect(self.screen, hp_col, (10, 12, hp_fill, 14))
        hp_txt = self.font_small.render(f"CAN  {p.hp}/{p.max_hp}", True, C_WHITE)
        self.screen.blit(hp_txt, (10, 30))

        w_col = WEAPONS[p.weapon]["colour"]
        w_txt = self.font_small.render(
            f"[{p.weapon_idx+1}] {cfg['name']}", True, w_col)
        self.screen.blit(w_txt, (10, 52))

        ammo     = p.ammo[p.weapon]
        ammo_str = "∞" if ammo < 0 else str(ammo)
        a_txt = self.font_small.render(f"MERMİ  {ammo_str}", True, C_NEON_YELLOW)
        self.screen.blit(a_txt, (10, 74))

        for i, wk in enumerate(p.weapon_keys):
            col   = WEAPONS[wk]["colour"] if i == p.weapon_idx else C_GREY
            dot_x = 10 + i * 22
            pygame.draw.circle(self.screen, col, (dot_x, 104), 6)
            if i == p.weapon_idx:
                pygame.draw.circle(self.screen, C_WHITE, (dot_x, 104), 6, 1)

        # Sağ üst
        score_txt = self.font_med.render(
            f"PUAN  {self.score:06d}", True, C_NEON_GREEN)
        self.screen.blit(score_txt,
                         (SCREEN_WIDTH - score_txt.get_width() - 10, 8))

        wave_txt = self.font_small.render(f"DALGA  {self.wave}", True, C_NEON_YELLOW)
        self.screen.blit(wave_txt,
                         (SCREEN_WIDTH - wave_txt.get_width() - 10, 42))

        kills_txt = self.font_small.render(f"ÖLDÜRME  {self.kill_count}", True, C_GREY)
        self.screen.blit(kills_txt,
                         (SCREEN_WIDTH - kills_txt.get_width() - 10, 64))

        # Dalga arası sayaç
        if self.between:
            remaining = max(0, WAVE_BREAK - self.wave_timer)
            msg = self.font_med.render(
                f"SONRAKİ DALGA  {remaining:.1f}s", True, C_NEON_YELLOW)
            self.screen.blit(msg,
                (SCREEN_WIDTH // 2 - msg.get_width() // 2,
                 SCREEN_HEIGHT - 50))

        # Müzik ipucu
        m_txt = self.font_small.render("M — MÜZİK", True, C_GREY)
        self.screen.blit(m_txt,
            (SCREEN_WIDTH - m_txt.get_width() - 10,
             SCREEN_HEIGHT - m_txt.get_height() - 10))

        # Dash çubuğu
        if p.dash_cd > 0:
            frac = 1 - p.dash_cd / 50
            bx   = SCREEN_WIDTH // 2 - 60
            by   = SCREEN_HEIGHT - 35
            pygame.draw.rect(self.screen, C_HUD_BG, (bx, by, 120, 10))
            pygame.draw.rect(self.screen, C_NEON_CYAN,
                             (bx, by, int(120 * frac), 10))
            d_lbl = self.font_small.render("ATILIM", True, C_NEON_CYAN)
            self.screen.blit(d_lbl,
                (SCREEN_WIDTH // 2 - d_lbl.get_width() // 2, by - 18))

    # ── Menü animasyon güncelle ───────────────────────────────────────────────
    def _update_menu_particles(self):
        W, H = SCREEN_WIDTH, SCREEN_HEIGHT

        # Ateşböcekleri hareket
        for ff in self._fireflies:
            ff[0] += ff[2] + math.sin(self.t_global * 0.018 + ff[4]) * 0.4
            ff[1] += ff[3] + math.cos(self.t_global * 0.013 + ff[4]) * 0.25
            ff[4] += 0.04
            # sınır dışı çıkarsa karşı taraftan gir
            if ff[0] < -20:  ff[0] = W + 20
            if ff[0] > W+20: ff[0] = -20
            if ff[1] < H*0.3: ff[1] = H*0.3
            if ff[1] > H+20:  ff[1] = H * 0.35

        # Yapraklar düş
        for lf in self._leaves:
            lf[0] += lf[2] + math.sin(self.t_global * 0.02 + lf[4]) * 0.5
            lf[1] += lf[3]
            lf[4] += 0.05
            if lf[1] > H + 20:
                lf[1] = -10
                lf[0] = random.uniform(0, W)

        # Sis kayma
        for ms in self._mist:
            ms[0] += 0.18
            if ms[0] > W + ms[2]:
                ms[0] = -ms[2]

    # ── Menü ─────────────────────────────────────────────────────────────────
    def _draw_menu(self):
        t  = self.t_global
        cx = SCREEN_WIDTH  // 2
        W, H = SCREEN_WIDTH, SCREEN_HEIGHT

        self._update_menu_particles()

        # ── 1. Gökyüzü gradyanı ──────────────────────────────────────────────
        sky_surf = pygame.Surface((W, H))
        for y in range(H):
            frac = y / H
            r = int(2  + 8  * frac)
            g = int(8  + 22 * frac)
            b = int(4  + 14 * frac)
            pygame.draw.line(sky_surf, (r, g, b), (0, y), (W, y))
        self.screen.blit(sky_surf, (0, 0))

        # ── 2. Yıldızlar ─────────────────────────────────────────────────────
        star_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        for (sx, sy, faz, boyut) in self._stars:
            bright = int(120 + 120 * math.sin(t * 0.04 + faz))
            bright = max(0, min(255, bright))
            b2     = max(0, bright - 20)
            b3     = max(0, bright - 10)
            r = max(1, int(boyut))
            if r <= 1:
                pygame.draw.circle(star_surf, (bright, bright, b2, bright),
                                   (int(sx), int(sy)), 1)
            else:
                pygame.draw.circle(star_surf, (bright, bright, b3, bright // 2),
                                   (int(sx), int(sy)), r)
                pygame.draw.circle(star_surf, (bright, bright, bright, bright),
                                   (int(sx), int(sy)), max(1, r - 1))
        self.screen.blit(star_surf, (0, 0))

        # ── 3. Ay + ışık huzmesi ─────────────────────────────────────────────
        moon_y = 72 + int(math.sin(t * 0.008) * 8)
        # huzme
        huzme = pygame.Surface((W, H), pygame.SRCALPHA)
        for r in range(340, 10, -18):
            a = max(0, 9 - (340 - r) // 30)
            pygame.draw.circle(huzme, (210, 235, 190, a), (cx, moon_y), r)
        self.screen.blit(huzme, (0, 0))
        # ay gövdesi
        pygame.draw.circle(self.screen, (180, 200, 160), (cx, moon_y), 36)
        pygame.draw.circle(self.screen, (220, 238, 200), (cx, moon_y), 30)
        pygame.draw.circle(self.screen, (245, 255, 225), (cx, moon_y), 22)
        # ay krater
        pygame.draw.circle(self.screen, (200, 220, 180), (cx+8, moon_y-6), 6)
        pygame.draw.circle(self.screen, (200, 220, 180), (cx-10, moon_y+8), 4)

        # ── 4. FAR ağaç katmanı (en uzak, soluk) ─────────────────────────────
        for i, (tx, ty, tr, spd, tone) in enumerate(self._ptrees["far"]):
            sway = int(math.sin(t * 0.022 * spd + i * 1.3) * 2)
            dark = (int(12*tone), int(38*tone), int(10*tone))
            mid  = (int(20*tone), int(55*tone), int(16*tone))
            pygame.draw.rect(self.screen, dark,
                             (tx-3+sway//2, ty-tr, 6, tr*2))
            pygame.draw.circle(self.screen, dark,  (tx+sway, ty-tr),   tr+5)
            pygame.draw.circle(self.screen, mid,   (tx+sway, ty-tr-4), tr)

        # ── 5. MID ağaç katmanı ───────────────────────────────────────────────
        for i, (tx, ty, tr, spd, tone) in enumerate(self._ptrees["mid"]):
            sway = int(math.sin(t * 0.028 * spd + i * 0.9) * 3)
            dark = (int(16*tone), int(52*tone), int(14*tone))
            mid  = (int(28*tone), int(80*tone), int(20*tone))
            lght = (int(45*tone), int(110*tone), int(32*tone))
            pygame.draw.rect(self.screen, (int(55*tone),int(35*tone),8),
                             (tx-4+sway//2, ty-tr, 8, tr*2))
            pygame.draw.circle(self.screen, dark,  (tx+sway,   ty-tr),   tr+6)
            pygame.draw.circle(self.screen, mid,   (tx+sway,   ty-tr-5), tr)
            pygame.draw.circle(self.screen, lght,  (tx+sway-4, ty-tr-8), tr//2)

        # ── 6. Sis / duman zeminde ────────────────────────────────────────────
        mist_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        for ms in self._mist:
            mx, my2, mw, mo, mfaz = ms
            alpha = int(mo + 10 * math.sin(t * 0.015 + mfaz))
            alpha = max(0, min(50, alpha))
            s = pygame.Surface((int(mw), 60), pygame.SRCALPHA)
            for row in range(30):
                a2 = int(alpha * (1 - row / 30))
                pygame.draw.line(s, (180, 220, 160, a2), (0, row), (int(mw), row))
            mist_surf.blit(s, (int(mx - mw//2), int(my2 - 15)))
        self.screen.blit(mist_surf, (0, 0))

        # ── 7. NEAR ağaç katmanı (en önde, en koyu) ──────────────────────────
        for i, (tx, ty, tr, spd, tone) in enumerate(self._ptrees["near"]):
            sway = int(math.sin(t * 0.032 * spd + i * 0.7) * 5)
            dark = (int(8*tone),  int(28*tone), int(8*tone))
            mid  = (int(18*tone), int(55*tone), int(12*tone))
            pygame.draw.rect(self.screen, (int(40*tone),int(25*tone),5),
                             (tx-5+sway//2, ty-tr, 10, tr*2+20))
            pygame.draw.circle(self.screen, dark, (tx+sway,   ty-tr),   tr+8)
            pygame.draw.circle(self.screen, mid,  (tx+sway,   ty-tr-6), tr)
            pygame.draw.circle(self.screen, dark, (tx+sway+8, ty-tr+4), tr//2+3)

        # ── 8. Yapraklar ──────────────────────────────────────────────────────
        leaf_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        for lf in self._leaves:
            lx, ly, _, _, lfaz, lr, lcol = lf
            angle = lfaz * 2
            pts = []
            for k in range(5):
                a = angle + k * (math.pi * 2 / 5)
                pts.append((int(lx + math.cos(a) * lr),
                            int(ly + math.sin(a) * lr * 0.6)))
            if len(pts) >= 3:
                pygame.draw.polygon(leaf_surf, (*lcol, 180), pts)
        self.screen.blit(leaf_surf, (0, 0))

        # ── 9. Ateşböcekleri ─────────────────────────────────────────────────
        ff_surf = pygame.Surface((W, H), pygame.SRCALPHA)
        for ff in self._fireflies:
            fx, fy, _, _, ffaz, fcol = ff
            bright = 0.5 + 0.5 * math.sin(ffaz * 2.5)
            r_out  = int(bright * 14)
            r_in   = max(1, int(bright * 4))
            alpha  = int(bright * 200)
            if r_out > 0:
                pygame.draw.circle(ff_surf, (*fcol, alpha//4),
                                   (int(fx), int(fy)), r_out)
            pygame.draw.circle(ff_surf, (*fcol, alpha),
                               (int(fx), int(fy)), r_in)
        self.screen.blit(ff_surf, (0, 0))

        # ── 10. Başlık + UI ───────────────────────────────────────────────────
        # Başlık gölgesi
        shadow = self.font_big.render("GRID ZERO", True, (0, 20, 0))
        self.screen.blit(shadow, (cx - shadow.get_width()//2 + 3, 153))
        # Başlık parlayan
        pulse = int(140 + 90 * math.sin(t * 0.05))
        title = self.font_big.render("GRID ZERO", True, (pulse, 230, pulse//2))
        self.screen.blit(title, (cx - title.get_width()//2, 150))

        sub = self.font_small.render("DALGALARA KARŞI HAYATTA KAL",
                                     True, C_NEON_GREEN)
        self.screen.blit(sub, (cx - sub.get_width()//2, 222))

        hs = self.font_small.render(
            f"EN İYİ  {self.highscore:06d}", True, C_NEON_YELLOW)
        self.screen.blit(hs, (cx - hs.get_width()//2, 256))

        # Butonlar
        self._btn_start.draw(self.screen)
        self._btn_settings.draw(self.screen)
        self._btn_quit.draw(self.screen)

    # ── Ayarlar ──────────────────────────────────────────────────────────────
    def _draw_settings(self):
        cx = SCREEN_WIDTH  // 2
        cy = SCREEN_HEIGHT // 2
        self.screen.fill(C_FOREST_DARK)

        # Panel kutusu
        panel = pygame.Surface((460, 300), pygame.SRCALPHA)
        panel.fill((*C_HUD_BG, 220))
        px = cx - 230
        py = cy - 150
        self.screen.blit(panel, (px, py))
        pygame.draw.rect(self.screen, C_FOREST_MID,
                         (px, py, 460, 300), 2, border_radius=10)

        title = self.font_med.render("AYARLAR", True, C_NEON_GREEN)
        self.screen.blit(title, (cx - title.get_width() // 2, py + 20))

        self._sfx_slider.draw(self.screen)
        self._bgm_slider.draw(self.screen)
        self._btn_back.draw(self.screen)

        hint = self.font_small.render("ESC — Geri", True, C_GREY)
        self.screen.blit(hint, (cx - hint.get_width() // 2, py + 270))

    # ── Oyun Bitti ───────────────────────────────────────────────────────────
    def _draw_game_over(self):
        self.screen.fill(C_FOREST_DARK)
        cx = SCREEN_WIDTH  // 2
        cy = SCREEN_HEIGHT // 2
        t  = self.t_global * 0.016

        pulse = int(180 + 75 * math.sin(t * 3))
        over = self.font_big.render("SİSTEM ÇÖKTÜ", True, (pulse, 20, 10))
        self.screen.blit(over, (cx - over.get_width() // 2, cy - 140))

        for txt_str, col, yoff in [
            (f"PUAN       {self.score:06d}", C_NEON_YELLOW,  -50),
            (f"DALGA      {self.wave}",      C_NEON_GREEN,   -10),
            (f"ÖLDÜRME    {self.kill_count}", C_NEON_ORANGE,  30),
            (f"EN İYİ     {self.highscore:06d}",
             C_NEON_GREEN if self.score >= self.highscore else C_GREY, 80),
        ]:
            s = self.font_med.render(txt_str, True, col)
            self.screen.blit(s, (cx - s.get_width() // 2, cy + yoff))

        if self.score >= self.highscore and self.score > 0:
            nh = self.font_small.render("★ YENİ REKOR ★", True, C_NEON_YELLOW)
            self.screen.blit(nh, (cx - nh.get_width() // 2, cy + 120))

        hint = self.font_small.render(
            "ENTER — Tekrar     ESC — Menü", True, C_GREY)
        self.screen.blit(hint, (cx - hint.get_width() // 2, cy + 155))
