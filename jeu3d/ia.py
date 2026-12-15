"""
L'INTELLIGENCE ARTIFICIELLE

1) COMMENT L'IA CHOISIT OÙ POSER UNE PIÈCE
   Pour chaque façon de tourner la pièce (jusqu'à 24 en 3D !) et chaque
   position possible, l'IA IMAGINE le puits après avoir posé la pièce.
   Elle mesure 4 "caractéristiques" de ce puits imaginaire :
     - la hauteur moyenne des colonnes,
     - la hauteur de la colonne la plus haute,
     - le nombre de trous (cases vides sous un cube),
     - les bosses (différences de hauteur entre colonnes voisines).
   Elle donne une NOTE à chaque position :
     note = plans effacés + poids1 x hauteur moy + poids2 x hauteur max + ...
   et choisit la meilleure note.

2) IA À HEURISTIQUES : les poids sont choisis à la main par un humain.

3) IA PAR RENFORCEMENT : les poids commencent à zéro, et l'IA les ajuste
   elle-même en jouant des milliers de parties. Méthode utilisée :
   "TD-learning" (apprentissage par différence temporelle).
   Après chaque pièce, l'IA compare ce qu'elle PRÉVOYAIT (sa note) avec ce
   qui s'est VRAIMENT passé ensuite (plans gagnés + note de la position
   suivante). La différence s'appelle l'ERREUR. Elle corrige chaque poids
   un petit peu dans le sens qui réduit cette erreur.

ASTUCE DE VITESSE : chaque colonne du puits est rangée dans UN SEUL nombre
entier, dont chaque bit vaut 1 s'il y a un cube à cet étage
(bit 0 = fond du puits). Par exemple 0b0111 = 7 = trois cubes empilés.
Les calculs sont alors très rapides.
"""
import json
import random
import time

from .config import AI_STEP_MS, H, IA_FILE
from .pieces import ALL_SHAPES, PIECES, rotate_cells

FEATURE_NAMES = ["Hauteur moyenne", "Hauteur max", "Trous", "Bosses"]
HEURISTIC_WEIGHTS = [-4.0, -2.0, -6.0, -3.0]   # choisis à la main (et ajustés par essais)
ROT_OPS = [(a, s) for a in "xyz" for s in (1, -1)]

_orient_cache = {}


def orientations(cells):
    """Toutes les orientations différentes d'une pièce, avec les rotations pour y arriver.

    On part de la pièce telle qu'elle est, on essaie les 6 rotations possibles,
    puis les 6 rotations de chaque nouvelle orientation, etc. ("parcours en largeur").
    Renvoie une liste de (cubes, liste de rotations).
    """
    key = tuple(sorted(cells))
    if key in _orient_cache:
        return _orient_cache[key]
    seen = {key: []}
    queue = [key]
    while queue:
        cur = queue.pop(0)
        for axis, sign in ROT_OPS:
            nxt = tuple(sorted(rotate_cells(cur, axis, sign)))
            if nxt not in seen:
                seen[nxt] = seen[cur] + [(axis, sign)]
                queue.append(nxt)
    result = list(seen.items())
    _orient_cache[key] = result
    return result


def board_columns(board, w, d, h):
    """Transforme le puits en une liste de colonnes, chaque colonne = un nombre entier."""
    cols = [0] * (w * d)
    for z in range(h):
        layer = board[z]
        for y in range(d):
            row = layer[y]
            for x in range(w):
                if row[x]:
                    cols[y * w + x] |= 1 << z
    return cols


def remove_bits(col, mask):
    """Retire d'une colonne les étages effacés (les bits de "mask") et tasse le reste."""
    result, out_bit, z = 0, 0, 0
    while col >> z:
        if not (mask >> z) & 1:
            if (col >> z) & 1:
                result |= 1 << out_bit
            out_bit += 1
        z += 1
    return result


def clear_full(cols):
    """Efface les plans pleins. Renvoie (nouvelles colonnes, nombre de plans effacés)."""
    full = cols[0]
    for c in cols:
        full &= c   # un étage est plein si son bit vaut 1 dans TOUTES les colonnes
    if not full:
        return cols, 0
    return [remove_bits(c, full) for c in cols], bin(full).count("1")


def features(cols, w, d, h):
    """Les 4 caractéristiques du puits, divisées par sa hauteur (pour rester entre 0 et 1 environ)."""
    heights = [c.bit_length() for c in cols]   # hauteur = position du cube le plus haut + 1
    n = w * d
    holes = sum(hh - bin(c).count("1") for hh, c in zip(heights, cols))
    bump = 0
    for y in range(d):
        for x in range(w):
            hh = heights[y * w + x]
            if x + 1 < w:
                bump += abs(hh - heights[y * w + x + 1])
            if y + 1 < d:
                bump += abs(hh - heights[(y + 1) * w + x])
    pairs = 2 * n - w - d
    return [sum(heights) / n / h, max(heights) / h, holes / h, bump / pairs / h]


def placements(cols, w, d, h, cells):
    """Toutes les façons de poser la pièce : (rotations, x, y, colonnes après la pose).

    On vérifie aussi que la pièce peut GLISSER jusqu'à sa place en haut du puits
    (d'abord de gauche à droite, puis d'avant en arrière, comme l'IA le fera vraiment) :
    une tour trop haute peut bloquer le chemin.
    """
    x0, y0 = w // 2, d // 2   # là où la pièce apparaît
    for orient, ops in orientations(cells):
        xs = [c[0] for c in orient]
        ys = [c[1] for c in orient]
        zs = [c[2] for c in orient]
        start_z = h - 1 - max(zs)
        x_range = range(-min(xs), w - max(xs))
        y_range = range(-min(ys), d - max(ys))

        def free(px, py):
            """La pièce, en haut du puits à la position (px, py), touche-t-elle un cube ?"""
            return all(not (cols[(py + cy) * w + px + cx] >> (start_z + cz)) & 1 for cx, cy, cz in orient)

        sx = min(max(x0, x_range.start), x_range.stop - 1)
        sy = min(max(y0, y_range.start), y_range.stop - 1)
        if not free(sx, sy):
            continue
        for y in y_range:
            for x in x_range:
                step_x = 1 if x >= sx else -1
                if not all(free(px, sy) for px in range(sx, x + step_x, step_x)):
                    continue
                step_y = 1 if y >= sy else -1
                if not all(free(x, py) for py in range(sy, y + step_y, step_y)):
                    continue
                # La pièce tombe jusqu'à toucher la colonne la plus haute sous un de ses cubes
                z = -min(zs)
                for cx, cy, cz in orient:
                    top = cols[(y + cy) * w + x + cx].bit_length()
                    if top - cz > z:
                        z = top - cz
                if z > start_z:
                    continue   # ça dépasserait du puits
                new = cols[:]
                for cx, cy, cz in orient:
                    new[(y + cy) * w + x + cx] |= 1 << (z + cz)
                yield ops, x, y, new


class Choice:
    """Le résultat d'une réflexion de l'IA."""

    def __init__(self, ops, x, y, cols, cleared, phi, value, tested):
        self.ops, self.x, self.y = ops, x, y
        self.cols = cols          # le puits imaginé après la pose
        self.cleared = cleared    # plans effacés par ce coup
        self.phi = phi            # les 4 caractéristiques
        self.value = value        # la note de la position (sans les plans)
        self.tested = tested      # nombre de positions essayées


class Agent:
    """Une IA définie par ses poids."""

    def __init__(self, weights, bias=0.0):
        self.weights = list(weights)
        self.bias = bias

    def value(self, phi):
        """Note d'une position = somme des (poids x caractéristique) + constante."""
        return sum(wi * fi for wi, fi in zip(self.weights, phi)) + self.bias

    def choose(self, cols, w, d, h, cells, epsilon=0.0, rng=random):
        """Essaie toutes les positions et renvoie la meilleure (ou une au hasard avec la probabilité epsilon)."""
        options = []
        for ops, x, y, new in placements(cols, w, d, h, cells):
            after, n = clear_full(new)
            phi = features(after, w, d, h)
            options.append(Choice(ops, x, y, after, n, phi, self.value(phi), 0))
        if not options:
            return None
        if epsilon and rng.random() < epsilon:
            best = rng.choice(options)   # EXPLORATION : parfois l'IA essaie au hasard pour découvrir
        else:
            best = max(options, key=lambda c: c.cleared + c.value)
        best.tested = len(options)
        return best


HEURISTIC = Agent(HEURISTIC_WEIGHTS)


# =====================================================================
# L'IA qui joue dans une vraie partie (en faisant les mêmes actions qu'un joueur)
# =====================================================================
class AIController:
    def __init__(self, agent, name):
        self.agent = agent
        self.name = name
        self.plan_id = None
        self.ops = []
        self.target = None
        self.timer = 0
        self.choice = None

    def plan(self, game):
        cols = board_columns(game.board, game.w, game.d, game.h)
        p = game.current
        self.choice = self.agent.choose(cols, game.w, game.d, game.h, p.cells)
        self.plan_id = game.piece_id
        if self.choice is None:
            self.ops, self.target = [], (p.x, p.y)
        else:
            self.ops, self.target = list(self.choice.ops), (self.choice.x, self.choice.y)

    def update(self, game, dt):
        """Fait UNE action de temps en temps : tourner, puis se déplacer, puis lâcher."""
        if game.over or game.paused:
            return
        game.ai_used = True
        if game.piece_id != self.plan_id:
            self.plan(game)
        self.timer += dt
        if self.timer < AI_STEP_MS:
            return
        self.timer = 0
        p = game.current
        if self.ops:
            axis, sign = self.ops.pop(0)
            game.act(["rot", axis, sign])
            return
        tx, ty = self.target
        if p.x != tx:
            if not game.act(["move", 1 if tx > p.x else -1, 0]):
                self.target = (p.x, ty)   # bloqué : on renonce à ce déplacement
            return
        if p.y != ty:
            if not game.act(["move", 0, 1 if ty > p.y else -1]):
                self.target = (tx, p.y)
            return
        game.act(["drop"])


# =====================================================================
# L'entraînement par renforcement (sans affichage, très rapide)
# =====================================================================
class Trainer:
    ALPHA = 0.05        # vitesse d'apprentissage : la taille des corrections
    GAMMA = 0.95        # importance du futur (0 = seulement l'immédiat, 1 = tout le futur)
    GAME_OVER = -5.0    # "punition" quand la partie est perdue (essayé : -1 apprend moins bien)
    MAX_PIECES = 400    # on arrête une partie d'entraînement trop longue

    def __init__(self, size, saved=None):
        self.w = self.d = size
        self.h = H
        saved = saved or {}
        self.agent = Agent(saved.get("weights", [0.0] * 4), saved.get("bias", 0.0))
        self.games = saved.get("games", 0)
        self.pieces_total = saved.get("pieces", 0)
        self.epsilon = saved.get("epsilon", 0.2)
        self.history = saved.get("history", [])   # une entrée par partie : (plans, poids)
        self.best = saved.get("best", 0)
        self.last_error = 0.0
        self.rng = random.Random()
        self.new_game()

    def to_dict(self):
        return {"weights": self.agent.weights, "bias": self.agent.bias, "games": self.games,
                "pieces": self.pieces_total, "epsilon": self.epsilon, "best": self.best,
                "history": self.history[-400:]}

    def new_game(self):
        self.cols = [0] * (self.w * self.d)
        self.bag = []
        self.piece = self.next_name()
        self.planes = 0
        self.pieces = 0
        self.prev_phi = None

    def next_name(self):
        if not self.bag:
            self.bag = list(PIECES)
            self.rng.shuffle(self.bag)
        return self.bag.pop()

    def spawn_ok(self, name):
        """La pièce peut-elle apparaître en haut du puits ?"""
        cells = ALL_SHAPES[name]
        z0 = self.h - 1 - max(c[2] for c in cells)
        x0, y0 = self.w // 2, self.d // 2
        return all(not (self.cols[(y0 + cy) * self.w + x0 + cx] >> (z0 + cz)) & 1
                   for cx, cy, cz in cells)

    def learn(self, target):
        """La correction des poids : poids += vitesse x erreur x caractéristique."""
        error = target - self.agent.value(self.prev_phi)
        self.last_error = error
        for i, f in enumerate(self.prev_phi):
            self.agent.weights[i] += self.ALPHA * error * f
        self.agent.bias += self.ALPHA * error

    def step(self):
        """L'IA pose une pièce et apprend de ce qui s'est passé."""
        if not self.spawn_ok(self.piece):
            self.end_game(lost=True)
            return
        choice = self.agent.choose(self.cols, self.w, self.d, self.h, ALL_SHAPES[self.piece],
                                   self.epsilon, self.rng)
        if choice is None:
            self.end_game(lost=True)
            return
        if self.prev_phi is not None:
            # Ce qu'on prévoyait pour la position précédente doit ressembler à :
            # (plans gagnés maintenant) + GAMMA x (note de la nouvelle position)
            self.learn(choice.cleared + self.GAMMA * choice.value)
        self.prev_phi = choice.phi
        self.cols = choice.cols
        self.planes += choice.cleared
        self.pieces += 1
        self.pieces_total += 1
        self.piece = self.next_name()
        if self.pieces >= self.MAX_PIECES:
            self.end_game(lost=False)

    def end_game(self, lost):
        if lost and self.prev_phi is not None:
            self.learn(self.GAME_OVER)
        self.games += 1
        self.best = max(self.best, self.planes)
        self.history.append([self.planes, [round(wi, 4) for wi in self.agent.weights]])
        self.epsilon = max(0.02, self.epsilon * 0.97)   # de moins en moins de hasard
        self.new_game()

    def run(self, budget_ms):
        """Entraîne l'IA pendant budget_ms millisecondes."""
        end = time.perf_counter() + budget_ms / 1000
        n = 0
        while time.perf_counter() < end:
            self.step()
            n += 1
        return n


# --- Sauvegarde de ce que l'IA a appris (un fichier par taille de puits) ---
def load_all():
    try:
        with open(IA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_all(data):
    try:
        with open(IA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass


def learned_agent(size):
    """L'IA entraînée pour cette taille de puits, ou None si elle n'a jamais été entraînée."""
    saved = load_all().get(str(size))
    if not saved or saved.get("games", 0) == 0:
        return None
    return Agent(saved["weights"], saved.get("bias", 0.0))
