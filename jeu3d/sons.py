"""
LES SONS
Aucun fichier audio : on FABRIQUE les sons avec des maths !
Un son, c'est une onde : une valeur qui monte et descend très vite.
  - Une onde "sinus" donne un son doux.
  - Une onde "carrée" (qui saute entre +1 et -1) donne un son de vieille console.
  - Une onde "triangle" est entre les deux.
  - Du "bruit" (des valeurs au hasard) donne un souffle, comme une cymbale.
La FRÉQUENCE (en hertz) donne la note : 440 Hz = le "la".
On calcule 22 050 valeurs par seconde, qu'on donne à la carte son.
"""
import math
import random
from array import array

import pygame


def synth(rate, channels, notes, wave="sine", volume=0.3, decay=1.5):
    """Fabrique un son à partir d'une liste de notes (fréquence, durée en secondes).

    decay : plus il est grand, plus le son s'éteint vite.
    """
    samples = array("h")   # "h" = nombres entiers entre -32768 et 32767
    noise = random.Random(1)
    for freq, duration in notes:
        n = int(rate * duration)
        for i in range(n):
            t = i / rate
            phase = (freq * t) % 1.0   # où on en est dans l'onde, entre 0 et 1
            if wave == "square":
                v = 1.0 if phase < 0.5 else -1.0
            elif wave == "triangle":
                v = 4 * abs(phase - 0.5) - 1
            elif wave == "noise":
                v = noise.uniform(-1, 1)
            else:
                v = math.sin(2 * math.pi * phase)
            # "Enveloppe" : le son démarre doucement et s'éteint petit à petit (sinon ça claque)
            env = min(1.0, i / (rate * 0.005)) * (1 - i / n) ** decay
            value = int(32767 * volume * env * v)
            for _ in range(channels):   # en stéréo, la même valeur à gauche et à droite
                samples.append(value)
    return pygame.mixer.Sound(buffer=samples.tobytes())


class Sounds:
    def __init__(self):
        self.enabled = True
        self.sounds = {}
        self.ok = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(22050, -16, 1, 512)
            self.rate, _, self.channels = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(24)
        except pygame.error:
            self.enabled = False   # pas de carte son : le jeu marche quand même, sans son
            return
        self.ok = True
        r, c = self.rate, self.channels
        self.sounds = {
            "rotate": synth(r, c, [(880, 0.05)], "square", 0.10),
            "hold": synth(r, c, [(660, 0.06), (990, 0.06)], "square", 0.10),
            "lock": synth(r, c, [(150, 0.12)], "sine", 0.50),
            "drop": synth(r, c, [(110, 0.16)], "sine", 0.60),
            "clear": synth(r, c, [(523, 0.07), (659, 0.07), (784, 0.07), (1047, 0.2)], "square", 0.14),
            "gameover": synth(r, c, [(392, 0.18), (330, 0.18), (262, 0.18), (196, 0.45)], "square", 0.14),
            "win": synth(r, c, [(523, 0.1), (659, 0.1), (784, 0.1), (1047, 0.1), (1319, 0.4)], "square", 0.14),
            "bomb": synth(r, c, [(1, 0.45)], "noise", 0.45, 2.5),
            "zenreset": synth(r, c, [(392, 0.3), (523, 0.6)], "sine", 0.25),
            "start": synth(r, c, [(523, 0.06), (784, 0.12)], "square", 0.12),
            "click": synth(r, c, [(700, 0.03)], "square", 0.08),
        }

    def play(self, name):
        if self.enabled and name in self.sounds:
            self.sounds[name].play()

    def toggle(self):
        """Touche M : couper / remettre tous les sons."""
        if self.ok:
            self.enabled = not self.enabled
