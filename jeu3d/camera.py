"""
LA CAMÉRA
La caméra, c'est notre œil. Elle tourne autour du centre du puits, comme
si le puits était posé sur un plateau tournant. On la décrit avec :
  - yaw   : l'angle quand on tourne AUTOUR du puits
  - pitch : l'inclinaison (0 = on regarde tout droit vers le bas)
  - dist  : la distance entre l'œil et le centre du puits (le zoom)
Les angles sont en RADIANS : un tour complet = 2 x pi (environ 6,28).

Pour que les changements de vue soient doux, la caméra a une CIBLE
(t_yaw, t_pitch, t_dist) et s'en rapproche un peu à chaque image.
"""
import math

from .config import MAX_PITCH, MOUSE_SPEED, SCALE
from .ecran import E

# Vues prédéfinies : (yaw, pitch, distance). None = distance de la vue du dessus.
PRESETS = {
    "Dessus": (0.0, 0.0, None),
    "Face": (0.0, math.radians(68), 17.0),
    "3/4": (math.radians(-35), math.radians(50), 16.0),
}
VIEW_ORDER = ["Dessus", "Face", "3/4"]


class Camera:
    def __init__(self, w, d, h):
        self.w, self.d, self.h = w, d, h
        # Distance pour que, vu du dessus, le haut du puits fasse 560 pixels de large
        self.top_dist = h / 2 + w * SCALE / 560
        # On ne doit jamais entrer dans le puits : distance minimale
        radius = math.sqrt((w / 2) ** 2 + (d / 2) ** 2 + (h / 2) ** 2)
        self.min_dist = radius + 2.5
        self.max_dist = 34.0
        self.shake = (0.0, 0.0)   # décalage en pixels pour le tremblement
        self.yaw = self.pitch = 0.0
        self.dist = self.top_dist
        self.set_view("Dessus")
        self.snap()

    # --- Vues ------------------------------------------------------------
    def set_view(self, name):
        """Choisit une vue prédéfinie ; la caméra y glisse en douceur."""
        yaw, pitch, dist = PRESETS[name]
        self.view_name = name
        # On choisit le tour le plus court (inutile de faire un tour complet)
        two_pi = 2 * math.pi
        self.t_yaw = yaw + round((self.yaw - yaw) / two_pi) * two_pi
        self.t_pitch = pitch
        self.t_dist = max(self.min_dist, min(self.max_dist, dist or self.top_dist))

    def next_view(self):
        i = VIEW_ORDER.index(self.view_name) if self.view_name in VIEW_ORDER else -1
        self.set_view(VIEW_ORDER[(i + 1) % len(VIEW_ORDER)])

    def snap(self):
        """Saute directement à la cible, sans glissement."""
        self.yaw, self.pitch, self.dist = self.t_yaw, self.t_pitch, self.t_dist

    def update(self, seconds):
        """Rapproche doucement la caméra de sa cible."""
        k = 1 - math.exp(-seconds * 8)   # entre 0 et 1 : la part du chemin parcourue
        self.yaw += (self.t_yaw - self.yaw) * k
        self.pitch += (self.t_pitch - self.pitch) * k
        self.dist += (self.t_dist - self.dist) * k

    # --- Souris -----------------------------------------------------------
    def drag(self, dx, dy):
        """Clic gauche + glisser : on tourne la vue."""
        self.yaw -= dx * MOUSE_SPEED
        self.pitch = max(0.0, min(MAX_PITCH, self.pitch + dy * MOUSE_SPEED))
        self.t_yaw, self.t_pitch = self.yaw, self.pitch
        self.view_name = "Libre"

    def zoom(self, steps):
        """Molette (ou pincement sur écran tactile)."""
        self.t_dist = max(self.min_dist, min(self.max_dist, self.t_dist - steps))

    # --- Calculs 3D --------------------------------------------------------
    def rotate_dir(self, x, y, z):
        """Tourne un vecteur dans le repère de l'œil.

        Résultat (a, b, c) : a = vers la droite de l'écran,
        b = vers le bas de l'écran, c = vers l'œil.
        """
        cy, sy = math.cos(self.yaw), math.sin(self.yaw)
        a = x * cy + y * sy
        b1 = -x * sy + y * cy
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        return a, b1 * cp - z * sp, b1 * sp + z * cp

    def to_camera(self, x, y, z):
        """Position d'un point vu depuis l'œil (on part du centre du puits)."""
        return self.rotate_dir(x - self.w / 2, y - self.d / 2, z - self.h / 2)

    def project(self, x, y, z):
        """Point 3D -> point 2D à l'écran, avec la PERSPECTIVE :
        plus c'est loin, plus c'est petit (on divise par la distance)."""
        a, b, c = self.to_camera(x, y, z)
        depth = max(0.1, self.dist - c)
        return (E.cx + a * E.scale / depth + self.shake[0],
                E.cy + b * E.scale / depth + self.shake[1])

    def depth(self, x, y, z):
        """Distance entre l'œil et un point (pour trier du plus loin au plus proche)."""
        a, b, c = self.to_camera(x, y, z)
        return math.sqrt(a * a + b * b + (self.dist - c) ** 2)

    def eye(self):
        """Position de l'œil dans le puits."""
        b1 = self.dist * math.sin(self.pitch)
        pz = self.dist * math.cos(self.pitch)
        return (-b1 * math.sin(self.yaw) + self.w / 2,
                b1 * math.cos(self.yaw) + self.d / 2,
                pz + self.h / 2)

    def screen_dirs(self):
        """Quelles directions du puits correspondent à "droite" et "bas" à l'écran ?

        On arrondit au quart de tour le plus proche pour que les flèches
        déplacent toujours la pièce d'une case entière.
        """
        q = round(self.yaw / (math.pi / 2)) * (math.pi / 2)
        c, s = round(math.cos(q)), round(math.sin(q))
        return (c, s), (-s, c)
