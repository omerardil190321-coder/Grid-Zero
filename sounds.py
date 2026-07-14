"""
sounds.py  –  GridZero ses motoru
Harici dosya gerektirmeden numpy + pygame ile
prosedürel ses üretir.
"""
import pygame
import numpy as np

# ── Temel parametreler ──────────────────────────────────
SAMPLE_RATE = 44100
CHANNELS    = 2   # stereo


def _stereo(mono: np.ndarray) -> np.ndarray:
    """Mono dizisini stereo'ya çevir."""
    return np.column_stack([mono, mono])


def _make_sound(mono: np.ndarray) -> pygame.sndarray.make_sound:
    """numpy dizisini pygame.Sound'a çevir."""
    mono  = np.clip(mono, -32767, 32767).astype(np.int16)
    stereo = _stereo(mono)
    return pygame.sndarray.make_sound(stereo)


# ────────────────────────────────────────────────────────
#  Dalga üreticiler
# ────────────────────────────────────────────────────────

def _sine(freq, duration, volume=0.5, sr=SAMPLE_RATE):
    t   = np.linspace(0, duration, int(sr * duration), endpoint=False)
    env = np.exp(-t * 8)          # hızlı zarf
    return (np.sin(2 * np.pi * freq * t) * env * volume * 32767).astype(np.float32)


def _noise(duration, volume=0.3, sr=SAMPLE_RATE):
    n   = int(sr * duration)
    env = np.exp(-np.linspace(0, 8, n))
    return (np.random.uniform(-1, 1, n) * env * volume * 32767).astype(np.float32)


def _sweep(f0, f1, duration, volume=0.5, sr=SAMPLE_RATE):
    t    = np.linspace(0, duration, int(sr * duration), endpoint=False)
    freq = np.linspace(f0, f1, len(t))
    env  = np.exp(-t * 6)
    phase = np.cumsum(2 * np.pi * freq / sr)
    return (np.sin(phase) * env * volume * 32767).astype(np.float32)


# ────────────────────────────────────────────────────────
#  Ses tanımları
# ────────────────────────────────────────────────────────

def _build_pistol():
    """Kısa, keskin tıklama + hafif patlama."""
    click = _sweep(800, 200, 0.08, volume=0.6)
    noise = _noise(0.06, volume=0.35)
    n     = min(len(click), len(noise))
    return _make_sound(click[:n] + noise[:n])


def _build_shotgun():
    """Geniş, dolu bir patlama."""
    body  = _noise(0.18, volume=0.8)
    boom  = _sweep(180, 60, 0.18, volume=0.5)
    n     = min(len(body), len(boom))
    mix   = body[:n] * 0.6 + boom[:n] * 0.4
    return _make_sound(mix)


def _build_laser():
    """Yüksek frekanslı elektrik çığlığı."""
    sr    = SAMPLE_RATE
    dur   = 0.12
    t     = np.linspace(0, dur, int(sr * dur), endpoint=False)
    freq  = np.linspace(1800, 600, len(t))
    env   = np.exp(-t * 14)
    phase = np.cumsum(2 * np.pi * freq / sr)
    wave  = np.sin(phase) * env * 0.7 * 32767
    # hafif harmonik ekle
    wave += np.sin(phase * 2) * env * 0.25 * 32767
    return _make_sound(wave.astype(np.float32))


def _build_explosion():
    """Düşman ölümü / bomba patlaması."""
    body = _noise(0.28, volume=0.9)
    boom = _sweep(120, 30, 0.28, volume=0.55)
    n    = min(len(body), len(boom))
    mix  = body[:n] * 0.55 + boom[:n] * 0.45
    return _make_sound(mix)


def _build_hit():
    """Mermi düşmana isabet."""
    imp  = _sweep(500, 150, 0.07, volume=0.45)
    nz   = _noise(0.05, volume=0.25)
    n    = min(len(imp), len(nz))
    return _make_sound(imp[:n] + nz[:n])


def _build_player_hit():
    """Oyuncuya hasar."""
    low  = _sweep(300, 80, 0.12, volume=0.6)
    nz   = _noise(0.10, volume=0.4)
    n    = min(len(low), len(nz))
    return _make_sound(low[:n] + nz[:n])


def _build_pickup():
    """İtem toplandı — yükselen ding."""
    s1   = _sine(660,  0.08, volume=0.5)
    s2   = _sine(880,  0.08, volume=0.5)
    s3   = _sine(1100, 0.10, volume=0.4)
    return _make_sound(np.concatenate([s1, s2, s3]))


def _build_dash():
    """Dash hamlesi — hızlı swoosh."""
    return _make_sound(_sweep(400, 900, 0.10, volume=0.4))


def _build_wave_start():
    """Yeni dalga gelişi — alçalır-yükselir."""
    lo   = _sweep(220, 440, 0.18, volume=0.5)
    hi   = _sweep(440, 880, 0.18, volume=0.35)
    n    = min(len(lo), len(hi))
    return _make_sound(lo[:n] + hi[:n])


def _build_game_over():
    """Oyun bitti — dramatik iniş."""
    sr   = SAMPLE_RATE
    dur  = 0.6
    t    = np.linspace(0, dur, int(sr * dur), endpoint=False)
    freq = np.linspace(440, 55, len(t))
    env  = np.exp(-t * 2.5)
    phase= np.cumsum(2 * np.pi * freq / sr)
    wave = np.sin(phase) * env * 0.7 * 32767
    return _make_sound(wave.astype(np.float32))


def _build_enemy_death():
    """Düşman ölüm çığlığı — kısa acı sesi."""
    sr  = SAMPLE_RATE
    dur = 0.22
    t   = np.linspace(0, dur, int(sr * dur), endpoint=False)
    # Frekans hızla düşer (çığlık → guruldama)
    freq  = np.linspace(900, 120, len(t))
    env   = np.exp(-t * 9)
    phase = np.cumsum(2 * np.pi * freq / sr)
    cry   = np.sin(phase) * env * 0.55 * 32767
    # üstüne gürültü (nefes kesiliyor hissi)
    nz    = _noise(0.18, volume=0.3)
    n     = min(len(cry), len(nz))
    mix   = cry[:n] + nz[:n]
    return _make_sound(mix)


def _build_player_death():
    """Oyuncu öldü — ağır, dramatik düşüş."""
    sr  = SAMPLE_RATE
    dur = 0.5
    t   = np.linspace(0, dur, int(sr * dur), endpoint=False)
    freq  = np.linspace(600, 80, len(t))
    env   = np.exp(-t * 3.5)
    phase = np.cumsum(2 * np.pi * freq / sr)
    cry   = np.sin(phase) * env * 0.7 * 32767
    nz    = _noise(0.45, volume=0.5)
    n     = min(len(cry), len(nz))
    mix   = cry[:n] * 0.6 + nz[:n] * 0.4
    return _make_sound(mix)


def _build_blood_splat():
    """Kan sıçraması — ıslak darbe sesi."""
    # Düşük frekanslı ıslak çarpma
    body  = _sweep(280, 60, 0.09, volume=0.5)
    wet   = _noise(0.07, volume=0.4)
    n     = min(len(body), len(wet))
    mix   = body[:n] * 0.5 + wet[:n] * 0.5
    return _make_sound(mix)


def _build_footstep():
    """Adım sesi — toprak üzerinde."""
    nz  = _noise(0.06, volume=0.18)
    hit = _sweep(200, 80, 0.05, volume=0.15)
    n   = min(len(nz), len(hit))
    return _make_sound(nz[:n] + hit[:n])


# ────────────────────────────────────────────────────────
#  Arka plan müziği (prosedürel loop)
# ────────────────────────────────────────────────────────

def _build_bgm() -> pygame.mixer.Sound:
    """
    Basit ambient döngü:
    düşük bas darbesi + yüksek frekanslı titreşim katmanı.
    ~2 saniyelik seamless loop.
    """
    sr       = SAMPLE_RATE
    duration = 2.0
    n        = int(sr * duration)
    t        = np.linspace(0, duration, n, endpoint=False)

    # bas vuruşu (0, 0.5, 1.0, 1.5 saniyelerinde)
    bass = np.zeros(n, dtype=np.float32)
    for beat_t in [0.0, 0.5, 1.0, 1.5]:
        start = int(beat_t * sr)
        dur_s = 0.12
        dur_n = int(dur_s * sr)
        env   = np.exp(-np.linspace(0, 10, dur_n))
        b_freq= 55  # Hz — derin bas
        b_t   = np.linspace(0, dur_s, dur_n, endpoint=False)
        b_wave= np.sin(2 * np.pi * b_freq * b_t) * env
        end   = min(start + dur_n, n)
        bass[start:end] += b_wave[:end - start]

    # sürekli elektrik hum (110 Hz + harmonikler)
    hum  = (np.sin(2 * np.pi * 110 * t) * 0.08 +
            np.sin(2 * np.pi * 220 * t) * 0.04 +
            np.sin(2 * np.pi * 330 * t) * 0.02)

    # hafif tiz shimmer (1200 Hz, çok sessiz)
    shimmer = np.sin(2 * np.pi * 1200 * t + np.sin(2 * np.pi * 0.7 * t) * 0.3) * 0.018

    mix = (bass * 0.55 + hum + shimmer) * 32767
    mix = np.clip(mix, -32767, 32767).astype(np.int16)

    stereo = np.column_stack([mix, mix])
    return pygame.sndarray.make_sound(stereo)


# ────────────────────────────────────────────────────────
#  SoundManager — tek erişim noktası
# ────────────────────────────────────────────────────────

class SoundManager:
    """
    Kullanımı::

        sm = SoundManager()
        sm.play("pistol")
        sm.play_bgm()
        sm.stop_bgm()
        sm.set_sfx_volume(0.6)   # 0.0 – 1.0
        sm.set_bgm_volume(0.3)
    """

    def __init__(self):
        # mixer zaten main.py'de init edildi, tekrar etmiyoruz
        self._sfx_vol = 0.55
        self._bgm_vol = 0.25
        self._sounds: dict[str, pygame.mixer.Sound] = {}
        self._bgm:    pygame.mixer.Sound | None = None
        self._bgm_channel: pygame.mixer.Channel | None = None
        self._loaded = False

    # ── yükleme ──────────────────────────────────────────
    def load(self):
        """Tüm sesleri oluştur. pygame.mixer hazır olmalı."""
        builders = {
            "pistol":        _build_pistol,
            "shotgun":       _build_shotgun,
            "laser":         _build_laser,
            "explosion":     _build_explosion,
            "hit":           _build_hit,
            "player_hit":    _build_player_hit,
            "pickup":        _build_pickup,
            "dash":          _build_dash,
            "wave_start":    _build_wave_start,
            "game_over":     _build_game_over,
            "enemy_death":   _build_enemy_death,
            "player_death":  _build_player_death,
            "blood_splat":   _build_blood_splat,
            "footstep":      _build_footstep,
        }
        for name, fn in builders.items():
            snd = fn()
            snd.set_volume(self._sfx_vol)
            self._sounds[name] = snd

        self._bgm = _build_bgm()
        self._bgm.set_volume(self._bgm_vol)
        self._loaded = True

    # ── çalma ────────────────────────────────────────────
    def play(self, name: str, volume_scale: float = 1.0):
        if not self._loaded:
            return
        snd = self._sounds.get(name)
        if snd:
            snd.set_volume(self._sfx_vol * volume_scale)
            snd.play()

    def play_bgm(self):
        if not self._loaded or self._bgm is None:
            return
        self._bgm_channel = self._bgm.play(loops=-1)

    def stop_bgm(self):
        if self._bgm_channel:
            self._bgm_channel.stop()

    # ── ses seviyeleri ────────────────────────────────────
    def set_sfx_volume(self, v: float):
        self._sfx_vol = max(0.0, min(1.0, v))
        for snd in self._sounds.values():
            snd.set_volume(self._sfx_vol)

    def set_bgm_volume(self, v: float):
        self._bgm_vol = max(0.0, min(1.0, v))
        if self._bgm:
            self._bgm.set_volume(self._bgm_vol)

    def toggle_bgm(self):
        if self._bgm_channel and self._bgm_channel.get_busy():
            self.stop_bgm()
        else:
            self.play_bgm()
