"""
RÉGLAGES DU JEU
C'est le fichier à modifier en premier pour expérimenter :
tailles, couleurs, vitesses, modes de jeu...
"""
import colorsys   # pour fabriquer des couleurs à partir d'une "teinte"
import math
import os
import sys

# Le jeu tourne-t-il sur un téléphone Android ? (Python y ajoute une fonction spéciale)
IS_ANDROID = hasattr(sys, "getandroidapilevel") or "ANDROID_ARGUMENT" in os.environ

# --- Le puits ---------------------------------------------------------
H = 12                 # profondeur du puits (nombre d'étages)
SIZES = [3, 4, 5]      # tailles proposées au menu : 3x3, 4x4 ou 5x5
DEFAULT_SIZE = 5       # taille choisie au départ

# --- La fenêtre -------------------------------------------------------
WIN_W, WIN_H = 1000, 760   # taille de la fenêtre en pixels
VIEW_W = 700               # largeur de la zone 3D (le reste = panneau de droite)
CX, CY = VIEW_W // 2, WIN_H // 2   # centre de la zone 3D
FPS = 60                   # images par seconde

# --- Le temps du jeu --------------------------------------------------
# La logique avance par petits pas réguliers de 10 ms (des "ticks").
# Comme ça, une partie rejouée (replay) se déroule EXACTEMENT pareil.
TICK_MS = 10

# --- La caméra --------------------------------------------------------
SCALE = 672                     # "zoom" de la perspective
MOUSE_SPEED = 0.008             # sensibilité de la souris
MAX_PITCH = math.radians(80)    # inclinaison maximale de la vue (80 degrés)

# --- Vitesses ---------------------------------------------------------
SOFT_DROP_DELAY = 40   # millisecondes entre deux descentes en "descente rapide"
ZEN_DELAY = 1200       # en mode zen, la pièce descend lentement et toujours à la même vitesse
AI_STEP_MS = 70        # l'IA fait une action toutes les 70 ms (pour qu'on la voie jouer)

# --- Modes de jeu -----------------------------------------------------
MODES = ["classique", "sprint", "defi", "zen", "exotique"]
MODE_NAMES = {"classique": "Classique", "sprint": "Sprint", "defi": "Défi",
              "zen": "Zen", "exotique": "Exotique"}
MODE_DESC = {
    "classique": "Le jeu normal : tiens le plus longtemps possible.",
    "sprint": "Fais {goal} plans le plus vite possible.",
    "defi": "Vide le puits pré-rempli (cubes gris) en un minimum de pièces.",
    "zen": "Pas de game over, musique calme. Détends-toi.",
    "exotique": "Pièces à 5 cubes et bombes qui détruisent les cubes voisins.",
}
SPRINT_GOALS = {3: 40, 4: 20, 5: 10}   # 40 plans en 5x5 prendrait près d'une demi-heure
DEFI_LAYERS = {3: 3, 4: 4, 5: 4}       # nombre d'étages pré-remplis en mode défi

# --- Couleurs (Rouge, Vert, Bleu) de 0 à 255 --------------------------
BG = (14, 14, 22)          # fond de la zone 3D
PANEL_BG = (20, 20, 32)    # fond du panneau de droite
FLOOR = (28, 28, 44)       # fond du puits
GRID = (70, 70, 110)       # lignes du puits
TEXT = (230, 230, 240)     # texte
DIM = (150, 150, 170)      # texte secondaire (gris)
GOLD = (255, 210, 90)      # pour "Nouveau record !"
GARBAGE_COLOR = (120, 120, 135)   # cubes gris du mode défi

# Couleurs des courbes du Labo IA (une par poids, toujours dans cet ordre)
SERIES_COLORS = [(0x33, 0x8C, 0xED), (0xE7, 0x66, 0x24), (0x00, 0xA8, 0x88), (0xD2, 0x8E, 0x05)]

# Les axes ont chacun leur couleur, comme dans les logiciels 3D :
# X = rouge, Y = vert, Z = bleu (facile à retenir : X Y Z = R V B).
AXIS_COLORS = {"x": (235, 80, 80), "y": (90, 210, 110), "z": (80, 140, 240)}

# Une couleur par étage, comme un arc-en-ciel (aide à voir la profondeur)
LAYER_COLORS = []
for i in range(H):
    r, g, b = colorsys.hsv_to_rgb(i * 300 / H / 360, 0.7, 0.95)
    LAYER_COLORS.append((int(r * 255), int(g * 255), int(b * 255)))

# --- Lumière ----------------------------------------------------------
# Direction d'où vient la lumière (un peu à gauche, vers l'arrière, et d'en haut).
# On la "normalise" : on la ramène à une longueur de 1, c'est plus simple pour les calculs.
_l = (-0.3, -0.5, 0.85)
_n = math.sqrt(sum(c * c for c in _l))
LIGHT = tuple(c / _n for c in _l)

# --- Fichiers de sauvegarde (créés à côté de blocs3d.py) --------------
# Sur Android, on les range dans le dossier privé de l'application.
_ROOT = (os.environ.get("ANDROID_PRIVATE") if IS_ANDROID else None) or \
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECORDS_FILE = os.path.join(_ROOT, "blocs3d_records.json")      # meilleurs scores
IA_FILE = os.path.join(_ROOT, "blocs3d_ia.json")                # ce que l'IA a appris
REPLAY_FILE = os.path.join(_ROOT, "blocs3d_derniere_partie.json")   # la dernière partie
