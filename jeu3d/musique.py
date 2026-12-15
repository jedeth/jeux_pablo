"""
LA MUSIQUE PROCÉDURALE
"Procédurale" veut dire que la musique n'est pas enregistrée : le
programme l'INVENTE en direct, en suivant quelques règles.

Les règles :
  - On utilise une gamme qui sonne toujours bien : la gamme "pentatonique"
    de la mineur (la, do, ré, mi, sol). Avec ces 5 notes, impossible de
    faire une fausse note !
  - Une suite de 4 accords tourne en boucle : la mineur, fa, do, sol.
  - La basse joue la note principale de l'accord sur les temps forts.
  - La mélodie se promène au hasard dans la gamme, par petits pas.
  - Le TEMPO (en battements par minute) augmente avec le niveau.
  - En mode zen : tempo lent, nappes douces, peu de notes, pas de batterie.
"""
import random

from .sons import synth

PENTA = [57, 60, 62, 64, 67, 69, 72, 74, 76, 79, 81]   # notes "MIDI" : 57 = la, 60 = do...
CHORDS = [(45, [57, 60, 64]), (41, [53, 57, 60]), (48, [55, 60, 64]), (43, [55, 59, 62])]   # (basse, accord)


def midi_to_freq(m):
    """Convertit un numéro de note en fréquence : chaque demi-ton multiplie par 2^(1/12)."""
    return 440.0 * 2 ** ((m - 69) / 12)


class Music:
    def __init__(self, sounds):
        self.sounds = sounds
        self.on = True
        self.rng = random.Random()   # un hasard à part : la musique ne doit pas changer les pièces
        self.step = 0
        self.timer = 0.0
        self.note_index = 4
        self.ok = sounds.ok
        if not self.ok:
            return
        r, c = sounds.rate, sounds.channels
        f = midi_to_freq
        self.lead = {m: synth(r, c, [(f(m), 0.32)], "triangle", 0.10, 2.0) for m in PENTA}
        self.bell = {m: synth(r, c, [(f(m), 1.1)], "sine", 0.10, 2.5) for m in PENTA}
        self.bass = {b: synth(r, c, [(f(b), 0.35)], "triangle", 0.22, 1.2) for b, _ in CHORDS}
        pad_notes = {m for _, chord in CHORDS for m in chord}
        self.pad = {m: synth(r, c, [(f(m), 2.4)], "sine", 0.05, 1.0) for m in pad_notes}
        self.hat = synth(r, c, [(1, 0.04)], "noise", 0.05, 3.0)

    def toggle(self):
        self.on = not self.on

    def update(self, dt_ms, level, zen):
        """À appeler à chaque image : joue les notes quand c'est leur tour."""
        if not (self.ok and self.on and self.sounds.enabled):
            return
        bpm = 66 if zen else min(190, 100 + 10 * (level - 1))
        step_ms = 60000 / bpm / 2          # 2 pas par battement (des croches)
        self.timer += dt_ms
        while self.timer >= step_ms:
            self.timer -= step_ms
            self.play_step(zen)
            self.step = (self.step + 1) % 32   # 4 mesures de 8 pas

    def play_step(self, zen):
        bar, pos = divmod(self.step, 8)
        bass, chord = CHORDS[bar]
        if zen:
            if pos == 0:
                for m in chord:
                    self.pad[m].play()
            if self.rng.random() < 0.22:
                self.walk()
                self.bell[PENTA[self.note_index]].play()
            return
        if pos in (0, 4):
            self.bass[bass].play()
        if pos % 2 == 1:
            self.hat.play()
        if self.rng.random() < (0.8 if pos % 2 == 0 else 0.45):
            self.walk()
            self.lead[PENTA[self.note_index]].play()

    def walk(self):
        """La mélodie fait un petit pas dans la gamme (vers le haut ou le bas)."""
        self.note_index += self.rng.choice([-2, -1, -1, 0, 1, 1, 2])
        self.note_index = max(0, min(len(PENTA) - 1, self.note_index))
