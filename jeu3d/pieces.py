"""
LES PIÈCES
Chaque pièce est une liste de cubes. Chaque cube est donné par sa position
(x, y, z) par rapport au CENTRE de la pièce, le cube (0, 0, 0).
C'est autour de ce cube central que la pièce tourne.

Les rotations sont faites avec des MATRICES : un tableau de 3 x 3 nombres.
Pour tourner un cube, on multiplie la matrice par sa position.
(Le mode "sous le capot", touche H, montre ces matrices pendant la partie.)
"""

# Les pièces normales (3 ou 4 cubes)
PIECES = {
    "Barre":   [(-1, 0, 0), (0, 0, 0), (1, 0, 0)],
    "Coin":    [(0, 0, 0), (1, 0, 0), (0, 1, 0)],
    "Carré":   [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)],
    "T":       [(-1, 0, 0), (0, 0, 0), (1, 0, 0), (0, 1, 0)],
    "L":       [(-1, 0, 0), (0, 0, 0), (1, 0, 0), (1, 1, 0)],
    "S":       [(-1, 0, 0), (0, 0, 0), (0, 1, 0), (1, 1, 0)],
    # Ces deux-là ont un cube en hauteur (z = 1) : elles n'existent qu'en 3D !
    "Trépied": [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)],
    "Vrille":  [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 1, 1)],
}

# Pièces "exotiques" à 5 cubes (mode Exotique)
PENTACUBES = {
    "Croix":    [(0, 0, 0), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0)],
    "U":        [(-1, 0, 0), (0, 0, 0), (1, 0, 0), (-1, 1, 0), (1, 1, 0)],
    "Tour":     [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1)],
    "Escalier": [(0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1), (0, 0, 1)],
}

# La pièce piégée : un seul cube qui explose en se posant
BOMB = "Bombe"

ALL_SHAPES = {**PIECES, **PENTACUBES, BOMB: [(0, 0, 0)]}

# Couleur de chaque pièce pendant qu'elle tombe
PIECE_COLORS = {
    "Barre": (64, 200, 224), "Coin": (240, 200, 60), "Carré": (245, 145, 50),
    "T": (170, 90, 220), "L": (70, 110, 230), "S": (90, 210, 110),
    "Trépied": (235, 80, 90), "Vrille": (255, 120, 190),
    "Croix": (120, 230, 200), "U": (255, 170, 120), "Tour": (200, 160, 255),
    "Escalier": (170, 225, 80), BOMB: (45, 45, 55),
}
# Couleur des arêtes, pour les pièces qui en ont une spéciale
PIECE_EDGES = {BOMB: (255, 90, 40)}


def bag_for(mode):
    """Les pièces qui peuvent sortir dans ce mode de jeu."""
    names = list(PIECES)
    if mode == "exotique":
        names += list(PENTACUBES) + [BOMB]
    return names


def rotation_matrix(axis, sign):
    """La matrice d'un quart de tour autour d'un axe (sign = 1 ou -1 pour le sens).

    Chaque ligne dit comment calculer une coordonnée de la nouvelle position :
    ligne 1 -> nouveau x, ligne 2 -> nouveau y, ligne 3 -> nouveau z.
    """
    s = sign
    if axis == "x":
        return [[1, 0, 0], [0, 0, -s], [0, s, 0]]
    if axis == "y":
        return [[0, 0, s], [0, 1, 0], [-s, 0, 0]]
    return [[0, -s, 0], [s, 0, 0], [0, 0, 1]]   # axe z


def apply_matrix(m, v):
    """Produit matrice x vecteur : chaque nouvelle coordonnée = ligne . vecteur."""
    return tuple(m[i][0] * v[0] + m[i][1] * v[1] + m[i][2] * v[2] for i in range(3))


def rotate_cells(cells, axis, sign):
    """Fait tourner tous les cubes d'une pièce d'un quart de tour."""
    m = rotation_matrix(axis, sign)
    return [apply_matrix(m, c) for c in cells]


class Piece:
    """Une pièce qui tombe : sa forme, sa couleur et sa position dans le puits."""

    def __init__(self, name, w, d, h):
        self.name = name
        self.cells = list(ALL_SHAPES[name])
        self.color = PIECE_COLORS[name]
        # Au départ : au milieu du puits, tout en haut.
        self.x, self.y = w // 2, d // 2
        self.z = h - 1 - max(c[2] for c in self.cells)

    def blocks(self, cells=None, x=None, y=None, z=None):
        """Position réelle de chaque cube dans le puits.

        On peut tester une autre forme ou position en les donnant en paramètre.
        """
        cells = self.cells if cells is None else cells
        x = self.x if x is None else x
        y = self.y if y is None else y
        z = self.z if z is None else z
        return [(x + cx, y + cy, z + cz) for cx, cy, cz in cells]
