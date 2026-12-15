"""
LES EFFETS (le "juice" : ce qui rend le jeu agréable à regarder)
  - un FLASH blanc à l'endroit d'un plan effacé,
  - une EXPLOSION de petits cubes qui retombent avec la gravité,
  - un petit TREMBLEMENT de l'écran.
"""
import random

FLASH_TIME = 0.35   # durée du flash, en secondes
SHAKE_TIME = 0.35   # durée du tremblement
GRAVITY = 14.0      # force de la gravité sur les débris
MAX_PARTICLES = 1500


class Effects:
    def __init__(self):
        # Chaque débris : [x, y, z, vitesse_x, vitesse_y, vitesse_z, vie_restante, vie_totale, couleur]
        self.particles = []
        self.flashes = []      # chaque flash : [étage, temps écoulé]
        self.shake_t = 0.0
        self.shake_amp = 0.0

    def debris(self, x, y, z, color, count=3, power=4.0):
        """Fait jaillir quelques débris depuis le cube (x, y, z)."""
        for _ in range(count):
            if len(self.particles) >= MAX_PARTICLES:
                return
            life = random.uniform(0.6, 1.1)
            self.particles.append([
                x + 0.5, y + 0.5, z + 0.5,
                random.uniform(-power, power), random.uniform(-power, power), random.uniform(2, 7),
                life, life, color])

    def shake(self, amplitude):
        self.shake_amp = max(self.shake_amp if self.shake_t > 0 else 0, amplitude)
        self.shake_t = SHAKE_TIME

    def layer_cleared(self, layers, w, d, colors):
        """Plans effacés : flash + débris + tremblement."""
        for z in layers:
            self.flashes.append([z, 0.0])
            for y in range(d):
                for x in range(w):
                    self.debris(x, y, z, colors[z])
        self.shake(4 + 4 * len(layers))   # plus de plans = plus de tremblement

    def burst(self, cubes, amplitude, power=6.0):
        """Explosion (bombe, remise à zéro du mode zen) : cubes = [(x, y, z, couleur), ...]."""
        for x, y, z, color in cubes:
            self.debris(x, y, z, color, 2, power)
        self.shake(amplitude)

    def update(self, s):
        """Fait avancer les animations de "s" secondes."""
        for f in self.flashes:
            f[1] += s
        self.flashes = [f for f in self.flashes if f[1] < FLASH_TIME]
        for p in self.particles:
            p[5] -= GRAVITY * s      # la gravité fait baisser la vitesse verticale
            p[0] += p[3] * s         # position += vitesse x temps
            p[1] += p[4] * s
            p[2] += p[5] * s
            p[6] -= s                # le débris "vieillit"
        self.particles = [p for p in self.particles if p[6] > 0]
        self.shake_t = max(0.0, self.shake_t - s)

    def shake_offset(self):
        """Décalage aléatoire de l'écran, qui diminue avec le temps."""
        if self.shake_t <= 0:
            return (0.0, 0.0)
        a = self.shake_amp * self.shake_t / SHAKE_TIME
        return (random.uniform(-a, a), random.uniform(-a, a))
