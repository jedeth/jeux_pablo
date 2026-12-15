"""
LES RÈGLES DU JEU
Ce module ne dessine RIEN et ne joue aucun son : il ne fait que calculer.

- Quand il se passe quelque chose d'intéressant (une pièce se pose, un plan
  disparaît...), il le note dans une liste d'"événements". Le reste du
  programme lit ces événements pour jouer un son ou lancer une animation.
- Toutes les actions du joueur passent par act(), qui les note dans un
  journal (self.log) avec le "tick" où elles ont eu lieu. Avec le même
  tirage au sort (la "graine", seed) et le même journal, on peut rejouer
  la partie à l'identique : c'est le REPLAY.

Dans le puits, chaque case vaut : 0 = vide, 1 = cube, 2 = cube gris (mode défi).
"""
import random

from .config import (DEFI_LAYERS, H, SOFT_DROP_DELAY, SPRINT_GOALS, TICK_MS, ZEN_DELAY)
from .pieces import BOMB, Piece, bag_for, rotate_cells

# Petits décalages essayés quand une rotation cogne un mur
KICKS = [(0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
         (0, 0, -1), (0, 0, -2), (2, 0, 0), (-2, 0, 0), (0, 2, 0), (0, -2, 0)]


class Game:
    def __init__(self, size, mode="classique", seed=None):
        self.w = size   # largeur du puits
        self.d = size   # longueur du puits
        self.h = H      # profondeur du puits
        self.mode = mode
        # La graine du hasard : la même graine donne toujours les mêmes pièces
        self.seed = seed if seed is not None else random.randrange(1 << 30)
        self.rng = random.Random(self.seed)
        self.board = [[[0] * self.w for _ in range(self.d)] for _ in range(self.h)]
        self.bag = []
        self.events = []
        self.log = []                 # journal des actions, pour le replay
        self.ticks = 0                # nombre de pas de 10 ms écoulés
        self.soft = False             # descente rapide en cours ?
        self.held = None              # la pièce en réserve (son nom), ou None
        self.can_hold = True          # la réserve ne sert qu'une fois par pièce
        self.score = 0
        self.layers = 0               # nombre de plans effacés
        self.level = 1
        self.fall_timer = 0
        self.pieces_used = 0          # nombre de pièces posées
        self.piece_id = 0             # numéro de la pièce actuelle (change à chaque nouvelle pièce)
        self.last_rot = None          # dernière rotation : (axe, sens, cubes avant, cubes après)
        self.game_over = False        # perdu
        self.finished = False         # gagné (sprint ou défi terminé)
        self.paused = False
        self.ai_used = False          # si l'IA a joué, le score ne compte pas pour les records
        self.goal = SPRINT_GOALS[size] if mode == "sprint" else None
        if mode == "defi":
            self.prefill()
        self.current = self.new_piece()
        self.next = self.new_piece()

    @property
    def over(self):
        """Vrai si la partie est terminée (perdue ou gagnée)."""
        return self.game_over or self.finished

    def prefill(self):
        """Mode défi : remplit le bas du puits de cubes gris, avec quelques trous."""
        holes_per_layer = 2 if self.w >= 5 else 1
        for z in range(DEFI_LAYERS[self.w]):
            holes = set()
            while len(holes) < holes_per_layer:
                holes.add((self.rng.randrange(self.w), self.rng.randrange(self.d)))
            for y in range(self.d):
                for x in range(self.w):
                    if (x, y) not in holes:
                        self.board[z][y][x] = 2

    def garbage_left(self):
        return sum(row.count(2) for layer in self.board for row in layer)

    # --- Événements -----------------------------------------------------
    def emit(self, *event):
        self.events.append(event)

    def pop_events(self):
        events, self.events = self.events, []
        return events

    # --- Pièces ---------------------------------------------------------
    def next_name(self):
        """Pioche dans un sac mélangé : chaque pièce sort une fois par sac."""
        if not self.bag:
            self.bag = bag_for(self.mode)
            self.rng.shuffle(self.bag)
        return self.bag.pop()

    def new_piece(self, name=None):
        return Piece(name or self.next_name(), self.w, self.d, self.h)

    def fall_delay(self):
        """Millisecondes entre deux descentes."""
        if self.mode == "zen":
            return ZEN_DELAY
        return max(100, 1000 - (self.level - 1) * 90)

    def valid(self, blocks):
        """Vrai si tous les cubes sont DANS le puits et sur des cases LIBRES."""
        for x, y, z in blocks:
            if not (0 <= x < self.w and 0 <= y < self.d and 0 <= z < self.h):
                return False
            if self.board[z][y][x]:
                return False
        return True

    # --- Toutes les actions du joueur (ou de l'IA) passent par ici -----------
    def act(self, action):
        """action est une liste : ["move", dx, dy], ["rot", axe, sens], ["drop"], ["hold"], ["soft", 0 ou 1]."""
        if self.over or self.paused:
            return False
        action = list(action)
        self.log.append([self.ticks] + action)   # on note l'action dans le journal
        kind = action[0]
        if kind == "move":
            return self.move(action[1], action[2], 0)
        if kind == "rot":
            return self.rotate(action[1], action[2])
        if kind == "drop":
            self.hard_drop()
            return True
        if kind == "hold":
            self.hold()
            return True
        if kind == "soft":
            self.soft = bool(action[1])
            return True
        return False

    def move(self, dx, dy, dz):
        p = self.current
        if self.valid(p.blocks(x=p.x + dx, y=p.y + dy, z=p.z + dz)):
            p.x += dx
            p.y += dy
            p.z += dz
            return True
        return False

    def rotate(self, axis, sign):
        p = self.current
        new = rotate_cells(p.cells, axis, sign)
        for dx, dy, dz in KICKS:
            if self.valid(p.blocks(new, p.x + dx, p.y + dy, p.z + dz)):
                self.last_rot = (axis, sign, list(p.cells), list(new))
                p.cells = new
                p.x, p.y, p.z = p.x + dx, p.y + dy, p.z + dz
                self.emit("rotate")
                return True
        return False

    def ghost_z(self):
        """Profondeur où la pièce atterrirait : sert à dessiner l'ombre."""
        p = self.current
        z = p.z
        while self.valid(p.blocks(z=z - 1)):
            z -= 1
        return z

    def hard_drop(self):
        """Chute immédiate (2 points par étage parcouru)."""
        dist = self.current.z - self.ghost_z()
        self.current.z -= dist
        self.score += dist * 2
        self.emit("drop")
        self.lock(silent=True)

    def hold(self):
        """Met la pièce actuelle en réserve (ou l'échange avec celle de la réserve)."""
        if not self.can_hold:
            return
        name = self.current.name
        if self.held is None:
            self.current = self.next
            self.next = self.new_piece()
        else:
            self.current = self.new_piece(self.held)
        self.held = name
        self.can_hold = False
        self.fall_timer = 0
        self.piece_id += 1
        self.emit("hold")
        if not self.valid(self.current.blocks()):
            self.spawn_blocked()

    # --- Mécanique interne ----------------------------------------------
    def step(self):
        """Un pas de temps de 10 ms : la pièce descend quand le moment est venu."""
        if self.over or self.paused:
            return
        self.ticks += 1
        delay = self.fall_delay()
        if self.soft:
            delay = min(delay, SOFT_DROP_DELAY)
        self.fall_timer += TICK_MS
        if self.fall_timer >= delay:
            self.fall_timer = 0
            if self.move(0, 0, -1):
                if self.soft:
                    self.score += 1
            else:
                self.lock()

    def lock(self, silent=False):
        """Pose la pièce, efface les plans pleins, fait venir la suivante."""
        for x, y, z in self.current.blocks():
            self.board[z][y][x] = 1
        self.pieces_used += 1
        if self.current.name == BOMB:
            self.explode(*self.current.blocks()[0])
        cleared = self.clear_layers()
        if not cleared and not silent:
            self.emit("lock")
        self.check_win()
        if self.finished:
            return
        self.current = self.next
        self.next = self.new_piece()
        self.can_hold = True
        self.piece_id += 1
        if not self.valid(self.current.blocks()):
            self.spawn_blocked()

    def explode(self, bx, by, bz):
        """La bombe détruit tous les cubes autour d'elle (un cube de 3 x 3 x 3)."""
        removed = []
        for z in range(bz - 1, bz + 2):
            for y in range(by - 1, by + 2):
                for x in range(bx - 1, bx + 2):
                    if 0 <= x < self.w and 0 <= y < self.d and 0 <= z < self.h and self.board[z][y][x]:
                        removed.append((x, y, z, self.board[z][y][x]))
                        self.board[z][y][x] = 0
        self.score += 10 * (len(removed) - 1)
        self.emit("bomb", (bx, by, bz), removed)

    def spawn_blocked(self):
        """La nouvelle pièce n'a pas la place d'apparaître."""
        if self.mode == "zen":
            # En mode zen, on ne perd jamais : le puits se vide et on continue.
            removed = [(x, y, z, v) for z, layer in enumerate(self.board)
                       for y, row in enumerate(layer) for x, v in enumerate(row) if v]
            self.board = [[[0] * self.w for _ in range(self.d)] for _ in range(self.h)]
            self.emit("zenreset", removed)
        else:
            self.game_over = True
            self.emit("gameover")

    def check_win(self):
        if self.mode == "sprint" and self.layers >= self.goal:
            self.finished = True
        elif self.mode == "defi" and self.garbage_left() == 0:
            self.finished = True
        if self.finished:
            self.emit("win")

    def clear_layers(self):
        """Efface les plans pleins. Plusieurs plans d'un coup = bonus !"""
        full = [z for z in range(self.h) if all(all(row) for row in self.board[z])]
        if not full:
            return []
        for z in reversed(full):   # du haut vers le bas, pour ne pas décaler les numéros
            del self.board[z]
            self.board.append([[0] * self.w for _ in range(self.d)])
        n = len(full)
        self.layers += n
        # 1 plan = 100, 2 plans = 400, 3 plans = 900... (n au carré), multiplié par le niveau
        self.score += 100 * n * n * self.level
        if self.mode != "zen":
            self.level = self.layers // 5 + 1
        self.emit("clear", full)
        return full

    def elapsed_ms(self):
        return self.ticks * TICK_MS
