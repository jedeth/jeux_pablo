"""
=====================================================================
  BLOCS - un jeu de blocs qui tombent, en couleur, écrit en Python
=====================================================================

Le principe du jeu :
  - Des pièces formées de petits carrés tombent du haut de l'écran.
  - On peut les déplacer à gauche/droite et les faire tourner.
  - Quand une ligne horizontale est complètement remplie, elle disparaît
    et on gagne des points.
  - Tous les 200 points, on passe au niveau suivant (10 niveaux en tout) :
    les pièces tombent plus vite et les pièces difficiles arrivent plus souvent.
  - Si les pièces s'empilent jusqu'en haut, la partie est perdue.
  - Le meilleur score (le "record") est gardé dans le fichier blocs_record.txt.
  - BONUS : parfois, une bombe (elle explose tout autour d'elle) ou un laser
    (il détruit toute sa colonne) tombe à la place d'une pièce.
  - 2e CHANCE : la première fois qu'on perd, les 10 lignes du haut se
    brisent et on continue à jouer !
  - Ctrl + Maj : l'IA joue à ta place (et on rappuie pour reprendre la main).

Commandes :
  Gauche / Droite : déplacer la pièce
  Haut / X        : tourner dans le sens des aiguilles d'une montre
  Z               : tourner dans l'autre sens
  Bas             : descendre plus vite
  Espace          : faire tomber la pièce d'un coup
  P               : pause
  R               : recommencer (après avoir perdu)
  Échap           : quitter

Ce texte entre triples guillemets s'appelle une "docstring" : c'est un
grand commentaire qui explique à quoi sert le fichier. Python l'ignore
quand il exécute le programme.

Astuce : toutes les lignes qui commencent par # sont des COMMENTAIRES.
Python ne les lit pas : elles servent uniquement aux humains pour
comprendre le code.
"""

# ---------------------------------------------------------------------
# IMPORTS : on "importe" des bibliothèques, c'est-à-dire du code déjà
# écrit par d'autres personnes, pour ne pas tout réinventer.
# ---------------------------------------------------------------------
import math     # les maths : cos et sin pour faire tourner les éclats de glace
import os       # pour trouver le dossier du jeu (où ranger le record)
import random   # pour tirer des choses au hasard (l'ordre des pièces)
import sys      # pour pouvoir quitter proprement le programme
from array import array   # un tableau de nombres, pour fabriquer les sons

import pygame   # la bibliothèque qui permet de faire des jeux :
                # ouvrir une fenêtre, dessiner, lire le clavier...


# =====================================================================
# 1) CONFIGURATION
# Ce sont des CONSTANTES : des valeurs qui ne changent pas pendant le
# jeu. Par convention, on les écrit en MAJUSCULES.
# Si tu veux modifier le jeu, c'est ici le plus simple : essaie de
# changer CELL ou COLS et relance le programme !
# =====================================================================
CELL = 30            # taille d'un petit carré, en pixels
COLS, ROWS = 15, 20  # le plateau fait 15 colonnes de large et 20 lignes de haut
PANEL = 200          # largeur (en pixels) du panneau d'infos à droite

# Taille de la fenêtre : la largeur du plateau + le panneau, et la hauteur du plateau
WIDTH, HEIGHT = COLS * CELL + PANEL, ROWS * CELL   # = 650 x 600 pixels
# Tout en haut de la fenêtre, un BANDEAU de 50 pixels pour les compliments.
# La fenêtre fait donc 650 x 650 pixels : le bandeau, puis le jeu en dessous.
BANDEAU = 50
FPS = 60             # "Frames Per Second" : l'écran est redessiné 60 fois par seconde

# Les couleurs sont écrites en (Rouge, Vert, Bleu), chaque valeur de 0 à 255.
# (0, 0, 0) = noir, (255, 255, 255) = blanc, (255, 0, 0) = rouge vif...
BG = (18, 18, 28)        # couleur du fond (bleu nuit très foncé)
GRID = (40, 40, 58)      # couleur des lignes de la grille
TEXT = (230, 230, 240)   # couleur du texte (presque blanc)

# ---------------------------------------------------------------------
# Les formes de pièces.
# C'est un DICTIONNAIRE : à chaque lettre (la "clé") on associe une forme
# (la "valeur").
# Chaque forme est une liste de lignes ; 1 = il y a un carré, 0 = vide.
# Par exemple la pièce "T" :
#     [0, 1, 0]        .#.
#     [1, 1, 1]   =>   ###
# ---------------------------------------------------------------------
SHAPES = {
    "I": [[1, 1, 1, 1]],                 # ####   (la barre)
    "O": [[1, 1], [1, 1]],               # le carré
    "T": [[0, 1, 0], [1, 1, 1]],         # le T
    "S": [[0, 1, 1], [1, 1, 0]],         # le S
    "Z": [[1, 1, 0], [0, 1, 1]],         # le Z
    "J": [[1, 0, 0], [1, 1, 1]],         # le J
    "L": [[0, 0, 1], [1, 1, 1]],         # le L
    "A": [[1, 1, 1], [1, 0, 1], [1,1,1]],  # le A
    "C": [[0, 1, 0], [1, 1, 1], [0, 1, 0]], # la croix
    # Les BONUS : des pièces d'un seul carré, avec un super-pouvoir (voir use_bonus)
    "B": [[1]],                          # la bombe
    "V": [[1]],                          # le laser vertical
    }

# Une couleur différente pour chaque forme (toujours en Rouge, Vert, Bleu)
COLORS = {
    "I": (64, 200, 224),   # cyan
    "O": (240, 200, 60),   # jaune
    "T": (170, 90, 220),   # violet
    "S": (90, 210, 110),   # vert
    "Z": (235, 80, 90),    # rouge
    "J": (70, 110, 230),   # bleu
    "L": (245, 145, 50),   # orange
    "A": (170,210,90),     # vert pistache
    "C": (240, 110, 180),  # rose
    "B": (60, 60, 75),     # la bombe : gris très foncé
    "V": (255, 70, 70),    # le laser : rouge vif
}

# Les pièces rangées de la plus facile à la plus difficile (voir next_kind).
ORDRE = ["O", "I", "T", "L", "J", "S", "Z", "C", "A"]
NIVEAU_MAX = 10   # dernier niveau du jeu (c'est là que les pièces difficiles sortent le plus)

POINTS_PAR_NIVEAU = 200   # on gagne un niveau tous les 200 points

# Points gagnés pour chaque ligne effacée.
# COMBO : si on casse plusieurs lignes EN MÊME TEMPS, les points sont
# multipliés par le nombre de lignes. Par exemple, 3 lignes d'un coup :
#   3 lignes x 100 points = 300, puis COMBO x3 = 900 points !
POINTS_PAR_LIGNE = 100

# Les messages de félicitations : le jeu en tire un AU HASARD.
# Pour en ajouter un, il suffit de l'écrire dans la liste !
FELICITATIONS = ["Bien joué !", "Excellent !", "Magnifique !", "Incroyable !",
                 "Perfect !", "Quel combo !"]
# Les couleurs possibles pour le message, elles aussi tirées au hasard.
FELICITATION_COLORS = [(255, 220, 80), (120, 230, 255), (255, 120, 200),
                       (140, 255, 140), (255, 160, 80)]
CHANCE_FELICITATION = 0.25 # pièce bien posée : 1 chance sur 4 d'être félicité
# Les effets possibles pour un message (voir la classe Message).
EFFETS = ["arc-en-ciel", "clignote", "pulse"]

# Tous les messages (félicitations, combo, niveau) s'affichent dans le
# bandeau en haut de l'écran, pour ne jamais cacher les pièces.
MESSAGE_MS = 2500          # durée d'affichage d'un message : 2,5 secondes
MESSAGE_MAX = 3            # au maximum 3 messages en même temps, côte à côte
# Où placer les messages dans le bandeau (en fraction de la largeur) :
# le plus récent au milieu, puis à gauche, puis à droite.
MESSAGE_PLACES = [0.5, 0.17, 0.83]

# Le fichier où on garde le meilleur score, rangé à côté de blocs.py.
# __file__ = le chemin de ce fichier ; dirname() garde seulement le dossier.
RECORD_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "blocs_record.txt")
FLASH_MS = 250             # durée de l'éclair glacé quand une ligne explose

# L'IA (Intelligence Artificielle) qui joue à ta place : Ctrl + Maj pour l'allumer/éteindre.
IA_DELAI_MS = 20           # temps entre deux actions de l'IA (plus petit = plus rapide)
# Petite TRICHE de l'IA : quand elle joue, elle ne reçoit que les 7 pièces
# classiques (pas la croix ni le A). Avec le A (qui laisse toujours un trou)
# et la croix, même la meilleure IA finit par perdre aux hauts niveaux.
# Mets False pour la voir jouer honnêtement... et perdre !
IA_TRICHE = True
PIECES_CLASSIQUES = ["O", "I", "T", "L", "J", "S", "Z"]
# Les "poids" de l'IA : ce qu'elle trouve bien (+) ou mal (-) quand elle note un coup.
# C'est la méthode de Pierre Dellacherie, un Français qui a créé l'une des
# meilleures IA de Tetris.
IA_POIDS_ATTERRISSAGE = -1   # poser la pièce haut, c'est dangereux
IA_POIDS_LIGNES = 1          # casser des lignes avec la pièce, c'est bien !
IA_POIDS_LIGNES_HACHEES = -1 # des lignes pleines de "vide-plein-vide" : mauvais
IA_POIDS_COLONNES_HACHEES = -1  # pareil dans les colonnes
IA_POIDS_TROUS = -4          # un trou sous des carrés, c'est TRÈS mauvais
IA_POIDS_PUITS = -1          # un puits profond (un couloir d'une case), c'est risqué

# Les BONUS : de temps en temps, la pièce suivante est un bonus spécial.
BOMBE = "B"                # quand elle se pose, elle fait exploser tout autour d'elle
LASER = "V"                # quand il se pose, il détruit toute sa colonne
CHANCE_BONUS = 0.06        # chaque nouvelle pièce a 6 chances sur 100 d'être un bonus
RAYON_BOMBE = 2            # la bombe détruit les cases à 2 cases ou moins d'elle
POINTS_PAR_CASE_DETRUITE = 10
EXPLOSION_MS = 450         # durée de l'animation d'explosion (bombe et laser)
# La 2e CHANCE : la première fois qu'on perd, on efface les 10 lignes du haut
# et on continue à jouer ! La deuxième fois, c'est vraiment perdu.
LIGNES_DEUXIEME_CHANCE = 10


# =====================================================================
# 2) PETITES FONCTIONS UTILES
# Une FONCTION est un morceau de code auquel on donne un nom, et qu'on
# peut réutiliser autant de fois qu'on veut. On la crée avec "def".
# =====================================================================

def rotate_cw(shape):
    """Tourne une forme d'un quart de tour dans le sens des aiguilles d'une montre.

    Astuce mathématique : on retourne la forme de haut en bas (shape[::-1]),
    puis on échange lignes et colonnes avec zip(*...).
    Exemple :
        [0, 1, 0]          [1, 0]
        [1, 1, 1]   ==>    [1, 1]
                           [1, 0]
    """
    return [list(row) for row in zip(*shape[::-1])]


def rotate_ccw(shape):
    """Tourne une forme d'un quart de tour dans le sens INVERSE des aiguilles d'une montre.

    Même idée, mais dans l'autre ordre : on échange lignes et colonnes
    d'abord, puis on retourne le résultat de haut en bas.
    """
    return [list(row) for row in zip(*shape)][::-1]


def shade(color, factor):
    """Rend une couleur plus foncée (factor < 1) ou plus claire (factor > 1).

    On multiplie chacune des 3 composantes (rouge, vert, bleu) par "factor",
    puis on s'assure que le résultat reste entre 0 et 255 avec min() et max().
    Exemple : shade((200, 100, 50), 0.5) donne (100, 50, 25), plus sombre.
    """
    return tuple(max(0, min(255, int(c * factor))) for c in color)


# --- Le meilleur score (le "record") ----------------------------------
def load_record():
    """Lit le record dans le fichier. S'il n'existe pas encore, le record vaut 0.

    "try / except" veut dire : essaie de faire ça, et SI ça rate (fichier
    absent, texte bizarre...), fais plutôt ce qui est dans "except".
    """
    try:
        with open(RECORD_FILE, encoding="utf-8") as f:
            return int(f.read())     # int() transforme le texte "1520" en nombre 1520
    except (OSError, ValueError):
        return 0


def save_record(score):
    """Écrit le nouveau record dans le fichier (str() transforme le nombre en texte)."""
    try:
        with open(RECORD_FILE, "w", encoding="utf-8") as f:
            f.write(str(score))
    except OSError:
        pass                         # impossible d'écrire : tant pis, le jeu continue


# --- Les sons ---------------------------------------------------------
# Aucun fichier audio : on FABRIQUE les sons avec des maths !
# Un son, c'est une onde : une valeur qui monte et descend très vite.
# La FRÉQUENCE (en hertz) donne la note : 440 Hz = le "la", plus c'est
# grand, plus c'est aigu. La carte son lit 22 050 valeurs par seconde.
SONS = {}    # dictionnaire nom -> son, rempli par make_sounds() au démarrage


def make_sound(notes, volume=0.15, bruit=False):
    """Fabrique un son à partir d'une liste de notes (fréquence en Hz, durée en secondes).

    On utilise une onde "carrée" (qui saute entre +1 et -1) : ça donne un
    son de vieille console de jeux. Avec bruit=True, on prend des valeurs
    au hasard à la place : ça fait "pschhh", parfait pour une explosion !
    """
    rate, _, channels = pygame.mixer.get_init()   # réglages de la carte son
    samples = array("h")    # "h" = nombres entiers entre -32768 et 32767
    for freq, duration in notes:
        n = int(rate * duration)              # nombre de valeurs pour cette note
        for i in range(n):
            phase = (freq * i / rate) % 1.0   # où on en est dans l'onde, entre 0 et 1
            v = 1 if phase < 0.5 else -1      # onde carrée
            if bruit:
                v = random.uniform(-1, 1)     # du bruit : n'importe quelle valeur
            fade = 1 - i / n                  # le son s'éteint petit à petit (sinon ça claque)
            value = int(32767 * volume * fade * v)
            for _ in range(channels):         # en stéréo : la même valeur à gauche et à droite
                samples.append(value)
    return pygame.mixer.Sound(buffer=samples.tobytes())


def make_sounds():
    """Prépare tous les sons du jeu. Sans carte son, le jeu marche quand même, en silence."""
    if not pygame.mixer.get_init():
        return
    SONS["pose"] = make_sound([(150, 0.08)], 0.25)                       # un "toc" grave
    SONS["ligne"] = make_sound([(523, 0.07), (659, 0.07), (784, 0.15)])  # do mi sol
    SONS["niveau"] = make_sound([(523, 0.08), (784, 0.08), (1047, 0.25)])
    # Des notes très aiguës et très courtes : ça tinte comme de la glace qui se brise.
    SONS["glace"] = make_sound([(2637, 0.03), (3520, 0.03), (2093, 0.04), (3136, 0.08)], 0.10)
    SONS["combo"] = make_sound([(784, 0.06), (988, 0.06), (1175, 0.06), (1568, 0.2)])  # ça monte !
    SONS["boum"] = make_sound([(1, 0.45)], 0.35, bruit=True)              # explosion
    SONS["laser"] = make_sound([(1800, 0.04), (1400, 0.04), (1000, 0.05), (700, 0.08)])  # piou !
    SONS["chance"] = make_sound([(392, 0.08), (523, 0.08), (659, 0.08), (784, 0.08), (1047, 0.3)])
    SONS["perdu"] = make_sound([(392, 0.18), (330, 0.18), (262, 0.18), (196, 0.4)])


def play(name):
    """Joue un son, s'il existe (s'il n'y a pas de carte son, on ne fait rien)."""
    if name in SONS:
        SONS[name].play()


# =====================================================================
# 3) LA CLASSE "Piece"
# Une CLASSE est comme un moule (un plan de fabrication). À partir de ce
# moule, on fabrique des OBJETS. Ici, chaque pièce qui tombe est un objet
# "Piece" avec sa forme, sa couleur et sa position.
# =====================================================================
class Piece:
    def __init__(self, kind):
        """__init__ est appelé automatiquement quand on crée une pièce.

        "kind" est la lettre de la forme : "I", "O", "T", etc.
        "self" désigne la pièce elle-même (l'objet qu'on est en train de créer).
        """
        self.kind = kind
        # On fait une COPIE de la forme (row[:] copie une ligne) pour pouvoir
        # la faire tourner sans abîmer le modèle original dans SHAPES.
        self.shape = [row[:] for row in SHAPES[kind]]
        self.color = COLORS[kind]
        # Position de la pièce sur le plateau (en cases, pas en pixels).
        # x = colonne (0 = tout à gauche), y = ligne (0 = tout en haut).
        # On la place au milieu horizontalement : // est la division entière.
        self.x = COLS // 2 - len(self.shape[0]) // 2
        self.y = 0

    def cells(self, shape=None, x=None, y=None):
        """Donne la position (colonne, ligne) de chacun des carrés de la pièce.

        On peut aussi demander "et si la pièce avait telle forme ou était
        à telle position ?" en donnant shape, x ou y. Si on ne les donne pas
        (ils valent None, c'est-à-dire "rien"), on prend les valeurs actuelles
        de la pièce.

        "yield" renvoie les positions une par une, au lieu de toutes d'un coup.
        """
        shape = shape if shape is not None else self.shape
        x = self.x if x is None else x
        y = self.y if y is None else y
        # enumerate() donne à la fois le numéro (r ou c) et la valeur.
        for r, row in enumerate(shape):        # r = numéro de ligne dans la forme
            for c, v in enumerate(row):        # c = numéro de colonne, v = 0 ou 1
                if v:                          # s'il y a un carré ici (v vaut 1)...
                    yield x + c, y + r         # ...on donne sa position sur le plateau


# =====================================================================
# 3 bis) LA CLASSE "Etoile" : les petites étoiles derrière la pièce
# Chaque étoile est un petit objet qui a une position, une vitesse, une
# couleur et une "vie". À chaque image, elle bouge un peu et sa vie
# diminue. Quand la vie arrive à 0, l'étoile disparaît.
# (Dans les jeux vidéo, on appelle ça des "particules".)
# =====================================================================
class Etoile:
    def __init__(self, x, y, color):
        """Crée une étoile à la position (x, y) en PIXELS, de la couleur donnée."""
        self.x = x
        self.y = y
        # uniform(a, b) donne un nombre à virgule au hasard entre a et b.
        # Vitesse en pixels par seconde : un peu à gauche ou à droite,
        # et vers le HAUT (négatif), comme si la pièce semait des étincelles.
        self.vx = random.uniform(-40, 40)
        self.vy = random.uniform(-60, -15)
        self.color = color
        self.life = self.max_life = random.uniform(500, 900)   # durée de vie en ms
        self.size = random.uniform(6, 10)                      # taille en pixels

    def update(self, dt):
        """Fait vivre l'étoile pendant dt millisecondes. Renvoie False quand elle est morte."""
        self.x += self.vx * dt / 1000      # dt / 1000 = le temps en secondes
        self.y += self.vy * dt / 1000
        self.life -= dt
        return self.life > 0

    def draw(self, surf):
        """Dessine une étoile à 4 branches qui rapetisse et s'éteint en vieillissant."""
        f = self.life / self.max_life      # 1 = toute neuve, 0 = presque morte
        s = self.size * f                  # elle rapetisse...
        # ...et sa couleur se mélange petit à petit avec le fond, comme si elle s'éteignait.
        color = tuple(int(c * f + b * (1 - f)) for c, b in zip(shade(self.color, 1.5), BG))
        x, y, p = self.x, self.y, s / 3    # p = largeur du creux entre deux branches
        pygame.draw.polygon(surf, color, [
            (x, y - s), (x + p, y - p), (x + s, y), (x + p, y + p),
            (x, y + s), (x - p, y + p), (x - s, y), (x - p, y - p),
        ])


# =====================================================================
# 3 ter) LA CLASSE "Eclat" : les morceaux de glace quand une ligne explose
# Quand une ligne disparaît, chaque carré se brise comme de la glace en
# plusieurs éclats. Un éclat est un petit triangle qui est projeté, tourne
# sur lui-même et retombe à cause de la GRAVITÉ.
# =====================================================================
GLACE = (200, 235, 255)   # bleu très clair, la couleur de la glace
GRAVITE = 900             # en pixels par seconde, chaque seconde : ça fait retomber les éclats


class Eclat:
    def __init__(self, x, y, color, glace=True):
        """Crée un éclat au point (x, y) en pixels, à partir de la couleur du carré brisé.

        glace=False : l'éclat garde la couleur donnée (pour le feu de la bombe).
        """
        self.x = x
        self.y = y
        # L'explosion projette les éclats dans tous les sens, plutôt vers le haut.
        self.vx = random.uniform(-260, 260)
        self.vy = random.uniform(-380, -60)
        # La couleur : moitié couleur du carré, moitié glace (on fait la moyenne).
        self.color = tuple((c + g) // 2 for c, g in zip(color, GLACE)) if glace else color
        self.angle = random.uniform(0, 2 * math.pi)   # angle de départ (en radians)
        self.spin = random.uniform(-12, 12)          # vitesse de rotation
        self.life = self.max_life = random.uniform(700, 1100)   # durée de vie en ms
        # Un triangle irrégulier : 3 pointes à des distances et des angles un peu au hasard.
        self.points = [(random.uniform(4, 10), k * 2.1 + random.uniform(-0.4, 0.4))
                       for k in range(3)]

    def update(self, dt):
        """Fait bouger l'éclat. Renvoie False quand il est mort ou sorti de l'écran."""
        t = dt / 1000                      # le temps en secondes
        self.vy += GRAVITE * t             # la gravité accélère la chute
        self.x += self.vx * t
        self.y += self.vy * t
        self.angle += self.spin * t        # l'éclat tourne
        self.life -= dt
        return self.life > 0 and self.y < HEIGHT + 20

    def draw(self, surf):
        """Dessine le triangle, avec un bord blanc comme un reflet sur la glace."""
        f = self.life / self.max_life      # 1 = tout neuf, 0 = presque mort
        # cos et sin servent à placer chaque pointe autour du centre, selon l'angle.
        pts = [(self.x + d * f * math.cos(self.angle + a), self.y + d * f * math.sin(self.angle + a))
               for d, a in self.points]
        color = tuple(int(c * f + b * (1 - f)) for c, b in zip(self.color, BG))
        edge = tuple(int(255 * f + b * (1 - f)) for b in BG)   # blanc qui s'éteint
        pygame.draw.polygon(surf, color, pts)
        pygame.draw.polygon(surf, edge, pts, 1)                # 1 = juste le contour


# =====================================================================
# 3 quater) LA CLASSE "Message" : les félicitations qui bougent et brillent
# Un message a un texte, une couleur, un EFFET et un âge (en ms).
# Selon son âge, on le dessine différemment :
#   - au début, il APPARAÎT en grossissant puis revient à sa taille ("pop") ;
#   - pendant sa vie, il fait son effet (arc-en-ciel, clignote ou pulse) ;
#   - à la fin, il devient transparent et disparaît (fondu).
# =====================================================================
class Message:
    def __init__(self, texte, color, effet):
        self.texte = texte
        self.color = color
        self.effet = effet
        self.age = 0                       # depuis combien de ms le message existe

    def update(self, dt):
        """Fait vieillir le message. Renvoie False quand il a fini sa vie."""
        self.age += dt
        return self.age < MESSAGE_MS

    def current_color(self):
        """La couleur du message à cet instant, selon son effet."""
        if self.effet == "arc-en-ciel":
            # Le "hsva" décrit une couleur par sa TEINTE (0 à 360, le tour de
            # l'arc-en-ciel). En faisant tourner la teinte avec le temps,
            # la couleur passe par toutes les couleurs !
            c = pygame.Color(0, 0, 0)
            c.hsva = ((self.age * 0.36) % 360, 60, 100, 100)
            return c
        if self.effet == "clignote":
            # // 150 : le résultat change toutes les 150 ms ; % 2 donne 0 ou 1.
            # Une fois sur deux, on dessine en blanc : ça clignote.
            return (255, 255, 255) if (self.age // 150) % 2 else self.color
        return self.color                  # "pulse" : la couleur ne change pas

    def draw(self, surf, font, cx, cy):
        """Dessine le message centré sur le point (cx, cy)."""
        # 1. La taille : "pop" au début (de 1,4 fois à 1 fois en 200 ms)...
        taille = 1.4 - 0.4 * self.age / 200 if self.age < 200 else 1
        # ...et l'effet "pulse" fait grossir et rapetisser doucement (sin fait une vague).
        if self.effet == "pulse":
            taille += 0.08 * math.sin(self.age / 90)
        # 2. La transparence : opaque, puis fondu pendant les 600 dernières ms.
        opacite = min(1, (MESSAGE_MS - self.age) / 600)
        # 3. On dessine une ombre noire décalée, puis le texte en couleur par-dessus.
        for couleur, decalage in (((0, 0, 0), 2), (self.current_color(), 0)):
            t = font.render(self.texte, True, couleur)
            t = pygame.transform.rotozoom(t, 0, taille)   # rotozoom change la taille
            t.set_alpha(int(255 * opacite))
            surf.blit(t, t.get_rect(center=(cx + decalage, cy + decalage)))


# =====================================================================
# 4) LA CLASSE "Game" : toutes les règles du jeu
# =====================================================================
class Game:
    def __init__(self):
        """Quand on crée une partie, on la met dans son état de départ."""
        self.record = load_record()   # le meilleur score, lu une seule fois au lancement
        self.ia = False               # True quand l'IA joue (elle reste allumée si on rejoue)
        self.reset()

    def reset(self):
        """Remet tout à zéro pour commencer une nouvelle partie."""
        # Le plateau est une liste de 20 lignes, chacune contenant 15 cases.
        # Une case vaut None si elle est vide, ou une couleur si un carré y est posé.
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.lines = 0          # nombre total de lignes effacées
        self.level = 1          # +1 niveau tous les 200 points, jusqu'au niveau 10
        # Le niveau doit exister AVANT de tirer les pièces : next_kind() s'en sert.
        self.current = Piece(self.next_kind())    # la pièce qui tombe en ce moment
        self.next = Piece(self.next_kind())       # la pièce suivante (affichée à droite)
        self.fall_timer = 0     # compte le temps écoulé depuis la dernière descente
        self.game_over = False  # True quand la partie est perdue
        self.paused = False     # True quand le jeu est en pause
        self.new_record = False # True si on vient de battre le record
        self.messages = []      # les messages affichés dans le panneau (le plus récent en premier)
        self.etoiles_bandeau = []    # les étoiles qui jaillissent autour des messages
        self.ia_plan = None     # ce que l'IA a décidé pour la pièce actuelle : (forme, colonne)
        self.ia_timer = 0       # temps écoulé depuis la dernière action de l'IA
        self.ia_used = False    # True si l'IA a joué pendant cette partie
        self.deuxieme_chance = True   # True tant qu'on n'a pas utilisé sa 2e chance
        self.explosions = []    # les boules de feu des bombes : [x, y, temps restant]
        self.lasers = []        # les rayons laser : [colonne, temps restant]
        self.etoiles = []       # les petites étoiles qui brillent derrière la pièce
        self.eclats = []        # les éclats de glace des lignes qui explosent
        self.flashes = []       # les lignes qui brillent juste avant d'exploser : [ligne, temps restant]

    def next_kind(self):
        """Choisit la lettre de la prochaine pièce (idée de William).

        Chaque pièce reçoit un "poids" : plus le poids est grand, plus la
        pièce a de chances de sortir. Au niveau 1, les pièces faciles ont
        un gros poids et les difficiles un petit. Plus le niveau monte,
        plus ça s'inverse : au niveau NIVEAU_MAX, ce sont les pièces
        difficiles qui sortent le plus souvent.
        """
        # D'abord, les BONUS : quelques chances sur 100 d'avoir une bombe ou un laser.
        if random.random() < CHANCE_BONUS:
            return random.choice([BOMBE, LASER])
        # t va de 0 (niveau 1) à 1 (niveau NIVEAU_MAX et au-delà)
        t = min(self.level - 1, NIVEAU_MAX - 1) / (NIVEAU_MAX - 1)
        poids = []
        for rang in range(len(ORDRE)):        # rang 0 = la pièce la plus facile
            debut = len(ORDRE) - rang         # au niveau 1 : O pèse 8 ... A pèse 1
            fin = rang + 1                    # au niveau max : O pèse 1 ... A pèse 8
            # On passe petit à petit du poids "debut" au poids "fin"
            poids.append((1 - t) * debut + t * fin)
        # La triche de l'IA : si elle joue, les pièces non classiques ont un poids 0
        # (elles ne peuvent donc jamais sortir).
        if self.ia and IA_TRICHE:
            poids = [p if k in PIECES_CLASSIQUES else 0 for p, k in zip(poids, ORDRE)]
        # random.choices tire au hasard en tenant compte des poids ;
        # il renvoie une liste, d'où le [0] pour prendre la lettre.
        return random.choices(ORDRE, weights=poids)[0]

    def fall_delay(self):
        """Temps (en millisecondes) entre deux descentes automatiques.

        Niveau 1 : 800 ms (un peu moins d'une seconde). Chaque niveau retire
        70 ms, donc ça va de plus en plus vite, mais jamais plus vite que 60 ms.
        """
        return max(60, 800 - (self.level - 1) * 70)

    def valid(self, piece, shape=None, x=None, y=None):
        """Vérifie si une pièce PEUT être à cette position.

        Renvoie True (vrai) si c'est possible, False (faux) si :
          - un carré sortirait du plateau à gauche, à droite ou en bas,
          - ou un carré tomberait sur une case déjà occupée.
        """
        for cx, cy in piece.cells(shape, x, y):
            if cx < 0 or cx >= COLS or cy >= ROWS:   # en dehors du plateau ?
                return False
            # cy >= 0 : un carré peut dépasser en haut au moment où la pièce apparaît
            if cy >= 0 and self.board[cy][cx]:       # case déjà occupée ?
                return False
        return True   # aucun problème trouvé : la position est valide

    def move(self, dx, dy):
        """Essaie de déplacer la pièce de dx colonnes et dy lignes.

        Exemples : move(-1, 0) = un cran à gauche, move(1, 0) = à droite,
        move(0, 1) = un cran vers le bas.
        Renvoie True si le déplacement a réussi, False s'il était bloqué.
        """
        p = self.current
        if self.valid(p, x=p.x + dx, y=p.y + dy):   # on teste AVANT de bouger
            p.x += dx                                # += veut dire "ajouter à"
            p.y += dy
            if dy > 0:                               # la pièce vient de descendre :
                self.add_stars()                     # elle sème des étoiles
            return True
        return False

    def add_stars(self, chance=0.6):
        """Fait apparaître des étoiles juste au-dessus de la pièce, de sa couleur.

        On regarde chaque carré du HAUT de la pièce (ceux qui n'ont pas
        d'autre carré au-dessus d'eux) : c'est par là que la pièce "laisse
        une trace" en descendant. "chance" = probabilité qu'une étoile y
        apparaisse (0.6 = 6 fois sur 10).
        """
        p = self.current
        cells = set(p.cells())     # un "set" (ensemble) : on peut vite demander "est-ce dedans ?"
        for cx, cy in cells:
            if (cx, cy - 1) in cells or cy < 0:   # un carré au-dessus, ou hors de l'écran
                continue
            if random.random() < chance:          # random() = nombre au hasard entre 0 et 1
                # Position en pixels : quelque part sur le bord du haut du carré
                x = cx * CELL + random.uniform(4, CELL - 4)
                y = cy * CELL + random.uniform(-4, 4)
                self.etoiles.append(Etoile(x, y, p.color))

    def rotate(self, clockwise=True):
        """Fait tourner la pièce (clockwise=True : sens des aiguilles d'une montre)."""
        p = self.current
        # On calcule la nouvelle forme, sans encore l'appliquer.
        new = rotate_cw(p.shape) if clockwise else rotate_ccw(p.shape)
        # Si la pièce est collée à un mur, la rotation pourrait la faire sortir.
        # On essaie donc plusieurs petits décalages : sur place, 1 case à gauche,
        # 1 à droite, 2 à gauche, 2 à droite, 1 vers le haut.
        # On garde le premier qui marche.
        for dx, dy in [(0, 0), (-1, 0), (1, 0), (-2, 0), (2, 0), (0, -1)]:
            if self.valid(p, new, p.x + dx, p.y + dy):
                p.shape, p.x, p.y = new, p.x + dx, p.y + dy
                return   # rotation réussie, on s'arrête là
        # Si aucun décalage ne marche, on ne fait rien : la pièce ne tourne pas.

    def ghost_y(self):
        """Calcule jusqu'où la pièce tomberait si on la lâchait.

        Sert à dessiner la pièce "fantôme" (le contour en bas) qui montre
        où la pièce va atterrir.
        """
        p = self.current
        y = p.y
        # Tant que la ligne d'en dessous est libre, on descend d'un cran.
        while self.valid(p, y=y + 1):
            y += 1
        return y

    def hard_drop(self):
        """Fait tomber la pièce d'un coup tout en bas (touche Espace)."""
        dist = self.ghost_y() - self.current.y   # nombre de lignes parcourues
        # On fait descendre la pièce case par case pour semer des étoiles
        # tout le long du trajet : ça fait une belle traînée !
        for _ in range(dist):
            self.current.y += 1
            self.add_stars(chance=0.35)
        self.score += dist * 2                   # petit bonus : 2 points par ligne
        self.lock()                              # la pièce se pose immédiatement

    def lock(self):
        """Pose définitivement la pièce sur le plateau, puis passe à la suivante."""
        cases = list(self.current.cells())
        if any(cy < 0 for cx, cy in cases):
            # Un carré dépasse en haut du plateau : la pile est trop haute, perdu !
            # (sauf s'il reste la 2e chance : alors la pièce continue de tomber)
            self.end_game()
            return
        if self.current.kind in (BOMBE, LASER):
            self.use_bonus(*cases[0])            # un bonus n'a qu'un seul carré
            bien_pose = False
        else:
            for cx, cy in cases:
                # On "peint" la case du plateau avec la couleur de la pièce.
                self.board[cy][cx] = self.current.color
            play("pose")
            bien_pose = self.no_hole()           # la pièce est-elle bien posée ?
        lignes_avant = self.lines
        self.clear_lines()                       # des lignes sont-elles complètes ?
        cassees = self.lines - lignes_avant      # combien de lignes on vient de casser
        # Félicitations : TOUJOURS si on a cassé des lignes, et de temps en
        # temps (1 fois sur 4) si la pièce est simplement bien posée.
        if cassees > 0:
            self.congratulate(combo=cassees >= 2)
        elif bien_pose and random.random() < CHANCE_FELICITATION:
            self.congratulate(combo=False)
        # Un niveau de plus tous les 200 points (// = division sans virgule),
        # mais min(...) bloque le niveau à 10 au maximum.
        old_level = self.level
        self.level = min(self.score // POINTS_PAR_NIVEAU + 1, NIVEAU_MAX)
        if self.level > old_level:               # on vient de passer un niveau !
            self.add_message(f"Niveau {self.level} !", (255, 220, 80), "pulse")
            play("niveau")
        self.current = self.next                 # la pièce suivante devient la pièce actuelle
        self.next = Piece(self.next_kind())      # et on en prépare une nouvelle
        self.ia_plan = None                      # nouvelle pièce : l'IA devra réfléchir à nouveau
        # Si la nouvelle pièce n'a même pas la place d'apparaître : perdu !
        if not self.valid(self.current):
            self.end_game()

    def no_hole(self):
        """Renvoie True si la pièce qu'on vient de poser ne laisse AUCUN trou en dessous.

        Pour chaque carré de la pièce, on regarde la case juste en dessous.
        Si elle fait partie de la pièce, ou si c'est le fond, ou si elle est
        déjà pleine : pas de trou. Si elle est vide : on vient de créer un trou !
        """
        cells = set(self.current.cells())
        for cx, cy in cells:
            dessous = (cx, cy + 1)
            if dessous in cells or cy + 1 >= ROWS:   # un carré de la pièce, ou le fond
                continue
            if self.board[cy + 1][cx] is None:       # une case vide sous la pièce
                return False
        return True

    def congratulate(self, combo):
        """Choisit un message de félicitations AU HASARD et une couleur au hasard.

        random.choice(liste) pioche un élément au hasard dans une liste.
        "Quel combo !" est réservé aux vrais combos (au moins 2 lignes d'un coup).
        """
        choix = [m for m in FELICITATIONS if combo or m != "Quel combo !"]
        # Le texte, la couleur ET l'effet sont tirés au hasard.
        self.add_message(random.choice(choix), random.choice(FELICITATION_COLORS),
                         random.choice(EFFETS))

    def add_message(self, texte, color, effet):
        """Ajoute un message au milieu du bandeau, avec une gerbe d'étoiles."""
        self.messages.insert(0, Message(texte, color, effet))   # insert(0, ...) = au début
        del self.messages[MESSAGE_MAX:]    # on oublie les plus vieux s'il y en a trop
        # Des étoiles de la couleur du message jaillissent tout autour.
        cx = WIDTH * MESSAGE_PLACES[0]     # là où le nouveau message s'affiche
        for _ in range(14):
            x = cx + random.uniform(-90, 90)
            y = BANDEAU // 2 + random.uniform(-10, 16)
            self.etoiles_bandeau.append(Etoile(x, y, color))

    # -----------------------------------------------------------------
    # L'IA : le "cerveau" qui joue tout seul
    # Son idée est simple : pour la pièce qui tombe, elle ESSAIE en pensée
    # toutes les rotations et toutes les colonnes. Pour chaque essai, elle
    # imagine le plateau obtenu et lui donne une NOTE. Puis elle joue
    # le coup qui a la meilleure note.
    # -----------------------------------------------------------------
    def rate_board(self, board, hauteur_pose, lignes_x_cases):
        """Donne une note à un coup imaginé (plus c'est grand, mieux c'est).

        hauteur_pose   = à quelle hauteur la pièce s'est posée
        lignes_x_cases = lignes cassées x carrés de la pièce dans ces lignes
        """
        # 1. Lignes "hachées" : on compte chaque passage vide <-> plein
        #    en parcourant une ligne de gauche à droite (les murs comptent comme pleins).
        lignes_hachees = 0
        for r in range(ROWS):
            avant = True                              # le mur de gauche
            for c in range(COLS):
                plein = board[r][c] is not None
                if plein != avant:
                    lignes_hachees += 1
                avant = plein
            if not avant:                             # le mur de droite
                lignes_hachees += 1
        # 2. Colonnes "hachées" et trous : on parcourt chaque colonne de haut en bas.
        colonnes_hachees = 0
        trous = 0
        for c in range(COLS):
            avant = False                             # au-dessus du plateau : vide
            vu_un_carre = False
            for r in range(ROWS):
                plein = board[r][c] is not None
                if plein != avant:
                    colonnes_hachees += 1
                if plein:
                    vu_un_carre = True
                elif vu_un_carre:
                    trous += 1                        # une case vide SOUS un carré : un trou
                avant = plein
            if not avant:                             # le fond compte comme plein
                colonnes_hachees += 1
        # 3. Les puits : une case vide avec un mur ou un carré à gauche ET à droite.
        #    Plus le puits est profond, plus il compte (1 + 2 + 3...).
        puits = 0
        for c in range(COLS):
            profondeur = 0
            for r in range(ROWS):
                gauche = c == 0 or board[r][c - 1] is not None
                droite = c == COLS - 1 or board[r][c + 1] is not None
                if board[r][c] is None and gauche and droite:
                    profondeur += 1
                    puits += profondeur
                else:
                    profondeur = 0
        return (IA_POIDS_ATTERRISSAGE * hauteur_pose + IA_POIDS_LIGNES * lignes_x_cases
                + IA_POIDS_LIGNES_HACHEES * lignes_hachees
                + IA_POIDS_COLONNES_HACHEES * colonnes_hachees
                + IA_POIDS_TROUS * trous + IA_POIDS_PUITS * puits)

    def best_move(self):
        """Cherche le meilleur coup pour la pièce actuelle. Renvoie (forme, colonne)."""
        p = self.current
        # Les différentes rotations de la pièce (sans doublons : le carré O n'en a qu'une).
        formes = []
        s = p.shape
        for _ in range(4):
            if s not in formes:
                formes.append(s)
            s = rotate_cw(s)
        meilleur = None
        for forme in formes:
            for x in range(-2, COLS):              # chaque colonne (même un peu dehors à gauche)
                if not self.valid(p, forme, x, p.y):
                    continue                       # la pièce ne rentre pas ici
                y = p.y                            # on la fait tomber en pensée...
                while self.valid(p, forme, x, y + 1):
                    y += 1
                cases = list(p.cells(forme, x, y))
                if any(cy < 0 for cx, cy in cases):
                    continue                       # elle dépasserait en haut : perdu, on oublie
                board = [row[:] for row in self.board]   # une COPIE du plateau, pour imaginer
                if p.kind in (BOMBE, LASER):
                    # Un bonus ne se pose pas : il DÉTRUIT. L'IA imagine l'explosion.
                    for cx, cy in self.bonus_zone(p.kind, *cases[0]):
                        board[cy][cx] = None
                else:
                    for cx, cy in cases:
                        board[cy][cx] = p.color
                pleines = [r for r in range(ROWS) if all(board[r])]
                # combien de carrés de la pièce disparaissent avec ces lignes ?
                cases_cassees = sum(1 for cx, cy in cases if cy in pleines)
                for r in pleines:                  # on efface les lignes pleines
                    del board[r]
                    board.insert(0, [None] * COLS)
                hauteur_pose = ROWS - (y + len(forme) / 2)   # hauteur du milieu de la pièce
                note = self.rate_board(board, hauteur_pose, len(pleines) * cases_cassees)
                if meilleur is None or note > meilleur[0]:
                    meilleur = (note, forme, x)
        if meilleur is None:                       # aucun coup possible : on lâche la pièce
            return p.shape, p.x
        return meilleur[1], meilleur[2]

    def ia_step(self):
        """L'IA fait UNE action : tourner, aller à gauche, à droite, ou lâcher la pièce."""
        if self.ia_plan is None:                   # nouvelle pièce : on réfléchit
            self.ia_plan = self.best_move()
            self.ia_tours = 0                      # nombre de rotations essayées
        forme, x = self.ia_plan
        p = self.current
        if p.shape != forme and self.ia_tours < 4:
            self.rotate(True)                      # pas encore la bonne rotation : on tourne
            self.ia_tours += 1
        elif p.x < x and self.move(1, 0):          # trop à gauche : on va à droite
            pass
        elif p.x > x and self.move(-1, 0):         # trop à droite : on va à gauche
            pass
        else:                                      # bien placée (ou bloquée) : on lâche !
            self.hard_drop()
            self.ia_plan = None

    def bonus_zone(self, kind, x, y):
        """La liste des cases (dans le plateau) que détruit un bonus posé en (x, y)."""
        zone = []
        if kind == BOMBE:
            # Toutes les cases à RAYON_BOMBE ou moins : on utilise Pythagore !
            # (distance au carré = dx² + dy², à comparer avec le rayon au carré)
            for dy in range(-RAYON_BOMBE, RAYON_BOMBE + 1):
                for dx in range(-RAYON_BOMBE, RAYON_BOMBE + 1):
                    if dx * dx + dy * dy <= RAYON_BOMBE * RAYON_BOMBE:
                        zone.append((x + dx, y + dy))
        else:                                    # le laser : toute la colonne x
            zone = [(x, r) for r in range(ROWS)]
        # On ne garde que les cases qui sont DANS le plateau.
        return [(cx, cy) for cx, cy in zone if 0 <= cx < COLS and 0 <= cy < ROWS]

    def use_bonus(self, x, y):
        """Déclenche le super-pouvoir du bonus qui vient de se poser en (x, y)."""
        detruites = self.bonus_zone(self.current.kind, x, y)
        if self.current.kind == BOMBE:
            # La boule de feu, au centre de la case de la bombe (en pixels)
            self.explosions.append([x * CELL + CELL // 2, y * CELL + CELL // 2, EXPLOSION_MS])
            play("boum")
            self.add_message("BOUM !", (255, 150, 40), "clignote")
        else:                                    # le laser
            self.lasers.append([x, EXPLOSION_MS])
            play("laser")
            self.add_message("LASER !", (255, 80, 80), "arc-en-ciel")
        compte = 0
        for cx, cy in detruites:
            if self.board[cy][cx]:               # on ne détruit que les cases pleines
                case = self.board[cy][cx]        # la couleur de la case détruite
                for _ in range(3):               # chaque case part en 3 éclats
                    couleur = case
                    if self.current.kind == BOMBE:   # des éclats de FEU : orange, jaune ou la case
                        couleur = random.choice([(255, 150, 40), (255, 220, 80), case])
                    self.eclats.append(Eclat(cx * CELL + CELL // 2, cy * CELL + CELL // 2,
                                             couleur, glace=self.current.kind != BOMBE))
                self.board[cy][cx] = None        # la case est détruite
                compte += 1
        self.score += compte * POINTS_PAR_CASE_DETRUITE

    def use_second_chance(self):
        """La 2e chance : les lignes du haut se brisent comme de la glace, et on continue !"""
        self.deuxieme_chance = False
        for r in range(LIGNES_DEUXIEME_CHANCE):
            self.flashes.append([r, FLASH_MS])
            for c in range(COLS):
                if self.board[r][c]:
                    for _ in range(2):
                        self.eclats.append(Eclat(c * CELL + CELL // 2, r * CELL + CELL // 2,
                                                 self.board[r][c]))
                    self.board[r][c] = None
        play("chance")
        self.add_message("2e chance !", (255, 120, 200), "arc-en-ciel")

    def end_game(self):
        """La partie est perdue... sauf s'il reste la 2e chance !

        Sinon : on joue un son et on enregistre le record s'il est battu.
        """
        if self.deuxieme_chance:
            self.use_second_chance()
            return
        self.game_over = True
        play("perdu")
        # Un record ne compte que si c'est TOI qui as joué toute la partie, pas l'IA !
        if self.score > self.record and not self.ia_used:
            self.record = self.score
            self.new_record = True
            save_record(self.score)

    def clear_lines(self):
        """Efface les lignes complètes et donne des points."""
        # On fait la liste des numéros des lignes pleines.
        # all(...) vaut True si TOUTES les cases de la ligne sont occupées.
        full = [r for r in range(ROWS) if all(self.board[r])]
        if not full:      # aucune ligne pleine : rien à faire
            return
        # Effet de glace : AVANT d'effacer les lignes, chaque carré se brise
        # en 4 éclats, et la ligne brille d'un éclair glacé.
        for r in full:
            self.flashes.append([r, FLASH_MS])
            for c in range(COLS):
                for _ in range(4):
                    x = c * CELL + random.uniform(4, CELL - 4)
                    y = r * CELL + random.uniform(4, CELL - 4)
                    self.eclats.append(Eclat(x, y, self.board[r][c]))
        play("glace")
        for r in full:
            del self.board[r]                      # on supprime la ligne pleine...
            self.board.insert(0, [None] * COLS)    # ...et on ajoute une ligne vide en haut
            # Résultat : tout ce qui était au-dessus descend d'un cran.
        n = len(full)                              # combien de lignes d'un coup ?
        self.lines += n
        combo = n                                  # le multiplicateur = le nombre de lignes cassées
        # Les points : (lignes x 100) x combo x niveau. Plus le niveau est haut, plus ça rapporte.
        self.score += n * POINTS_PAR_LIGNE * combo * self.level
        if combo >= 2:                             # vrai combo : on l'annonce, en arc-en-ciel !
            self.add_message(f"COMBO x{combo} !", (255, 140, 60), "arc-en-ciel")
            play("combo")
        play("ligne")

    def update(self, dt):
        """Appelée 60 fois par seconde. "dt" = millisecondes écoulées depuis la dernière fois.

        On additionne ce temps dans fall_timer. Quand on a attendu assez
        longtemps, la pièce descend d'un cran toute seule.
        """
        if self.game_over or self.paused:   # rien ne bouge si perdu ou en pause
            return
        # On fait vivre chaque message, chaque étoile, chaque éclat...
        # ...et on ne garde que ceux qui sont encore en vie.
        self.messages = [m for m in self.messages if m.update(dt)]
        self.etoiles_bandeau = [e for e in self.etoiles_bandeau if e.update(dt)]
        self.etoiles = [e for e in self.etoiles if e.update(dt)]
        self.eclats = [e for e in self.eclats if e.update(dt)]
        for f in self.flashes:
            f[1] -= dt                       # le temps restant de l'éclair diminue
        self.flashes = [f for f in self.flashes if f[1] > 0]
        for e in self.explosions + self.lasers:
            e[-1] -= dt                      # [-1] = le dernier élément : le temps restant
        self.explosions = [e for e in self.explosions if e[-1] > 0]
        self.lasers = [e for e in self.lasers if e[-1] > 0]
        if self.ia:                         # l'IA joue : une action tous les IA_DELAI_MS
            self.ia_used = True
            self.ia_timer += dt
            if self.ia_timer >= IA_DELAI_MS:
                self.ia_timer = 0
                self.ia_step()
            if self.game_over:              # l'IA vient de poser la dernière pièce
                return
        self.fall_timer += dt
        if self.fall_timer >= self.fall_delay():
            self.fall_timer = 0             # on remet le chronomètre à zéro
            if not self.move(0, 1):         # on essaie de descendre...
                self.lock()                 # ...si c'est bloqué, la pièce se pose


# =====================================================================
# 5) LE DESSIN À L'ÉCRAN
# Attention : à l'écran, on compte en PIXELS. Le point (0, 0) est en HAUT
# à gauche ; x augmente vers la droite, y augmente vers le BAS.
# Pour passer d'une case à des pixels, on multiplie par CELL.
# =====================================================================
def draw_cell(surf, x, y, color, ghost=False):
    """Dessine un petit carré à la position (x, y) en pixels.

    surf  = la surface (l'image) sur laquelle on dessine
    ghost = True pour dessiner seulement le contour (la pièce fantôme)
    """
    rect = pygame.Rect(x, y, CELL, CELL)   # un rectangle : position + largeur + hauteur
    if ghost:
        # Pièce fantôme : juste un contour (épaisseur 2), un peu plus sombre.
        # inflate(-4, -4) rétrécit le rectangle de 4 pixels.
        pygame.draw.rect(surf, shade(color, 0.6), rect.inflate(-4, -4), 2, border_radius=4)
        return
    # Pour donner un effet de relief, on dessine 3 couches :
    # 1. un carré foncé (la bordure)
    pygame.draw.rect(surf, shade(color, 0.55), rect, border_radius=4)
    # 2. un carré un peu plus petit, de la vraie couleur
    pygame.draw.rect(surf, color, rect.inflate(-4, -4), border_radius=4)
    # 3. un petit trait clair en haut, comme un reflet de lumière
    hl = pygame.Rect(x + 5, y + 5, CELL - 14, 5)
    pygame.draw.rect(surf, shade(color, 1.35), hl, border_radius=2)


def draw_block(surf, x, y, kind, color, ghost=False):
    """Dessine un carré de pièce : normal, ou avec un dessin spécial pour les bonus."""
    if kind not in (BOMBE, LASER):
        draw_cell(surf, x, y, color, ghost)
        return
    if ghost:
        return       # pour les bonus, le "fantôme" est dessiné à part (la zone visée)
    cx, cy = x + CELL // 2, y + CELL // 2   # le centre de la case
    if kind == BOMBE:
        # Une boule noire avec un reflet, une mèche et une étincelle qui clignote.
        pygame.draw.circle(surf, color, (cx, cy + 2), CELL // 2 - 3)
        pygame.draw.circle(surf, (130, 130, 150), (cx - 4, cy - 2), 3)       # le reflet
        pygame.draw.line(surf, (200, 170, 120), (cx + 4, cy - 8), (cx + 8, cy - 13), 2)  # la mèche
        # get_ticks() = le temps depuis le lancement (ms) : l'étincelle change toutes les 100 ms
        etincelle = (255, 230, 80) if (pygame.time.get_ticks() // 100) % 2 else (255, 120, 40)
        pygame.draw.circle(surf, etincelle, (cx + 9, cy - 14), 3)
    else:
        # Le laser : un carré rouge avec un trait blanc et une flèche vers le bas.
        draw_cell(surf, x, y, color)
        pygame.draw.line(surf, (255, 255, 255), (cx, y + 5), (cx, y + CELL - 11), 3)
        pygame.draw.polygon(surf, (255, 255, 255),
                            [(cx - 5, y + CELL - 12), (cx + 5, y + CELL - 12), (cx, y + CELL - 5)])


def draw_bonus_aim(surf, game, gy):
    """Montre la zone que le bonus va détruire, là où il va tomber (pour bien viser)."""
    p = game.current
    zone = pygame.Surface((COLS * CELL, HEIGHT), pygame.SRCALPHA)   # un calque transparent
    if p.kind == BOMBE:
        centre = (p.x * CELL + CELL // 2, gy * CELL + CELL // 2)
        rayon = int((RAYON_BOMBE + 0.5) * CELL)
        pygame.draw.circle(zone, (255, 150, 40, 50), centre, rayon)      # disque orange transparent
        pygame.draw.circle(zone, (255, 150, 40, 160), centre, rayon, 2)  # et son contour
    else:
        pygame.draw.rect(zone, (255, 70, 70, 45), (p.x * CELL, 0, CELL, HEIGHT))  # la colonne visée
    surf.blit(zone, (0, 0))


def draw(screen, game, fonts):
    """Redessine TOUT l'écran. Appelée 60 fois par seconde.

    C'est comme un dessin animé : on efface tout et on redessine à chaque
    image, assez vite pour que ça paraisse fluide.
    """
    big, small, mid = fonts   # trois polices : grande, petite et moyenne (pour les messages)
    screen.fill(BG)       # 1. on efface tout en remplissant avec la couleur de fond

    # La fenêtre est coupée en deux "sous-surfaces" (des morceaux de la fenêtre) :
    #   - le bandeau des compliments, tout en haut ;
    #   - le jeu, juste en dessous.
    # Dessiner en (0, 0) dans "screen" dessine donc juste SOUS le bandeau :
    # tout le reste du dessin n'a pas besoin de savoir que le bandeau existe !
    bandeau = screen.subsurface((0, 0, WIDTH, BANDEAU))
    screen = screen.subsurface((0, BANDEAU, WIDTH, HEIGHT))

    # 2. La grille : un contour (épaisseur 1) pour chacune des 200 cases
    for r in range(ROWS):
        for c in range(COLS):
            pygame.draw.rect(screen, GRID, (c * CELL, r * CELL, CELL, CELL), 1)

    # 3. Les carrés déjà posés sur le plateau
    for r, row in enumerate(game.board):
        for c, color in enumerate(row):
            if color:     # si la case n'est pas vide (None compte comme "faux")
                draw_cell(screen, c * CELL, r * CELL, color)

    if not game.game_over:
        # 4. La pièce fantôme : la pièce actuelle, mais à sa position d'atterrissage
        gy = game.ghost_y()
        if game.current.kind in (BOMBE, LASER):
            draw_bonus_aim(screen, game, gy)     # un bonus montre la zone qu'il va détruire
        for cx, cy in game.current.cells(y=gy):
            if cy >= 0:
                draw_cell(screen, cx * CELL, cy * CELL, game.current.color, ghost=True)
        # Les petites étoiles (dessinées avant la pièce, pour qu'elle passe devant)
        screen.set_clip(pygame.Rect(0, 0, COLS * CELL, HEIGHT))   # rester dans le plateau
        for e in game.etoiles:
            e.draw(screen)
        screen.set_clip(None)
        # 5. La pièce qui tombe (dessinée APRÈS le fantôme pour passer par-dessus)
        for cx, cy in game.current.cells():
            if cy >= 0:   # on ne dessine pas les carrés qui dépassent en haut
                draw_block(screen, cx * CELL, cy * CELL, game.current.kind, game.current.color)

    # L'effet de glace. set_clip() interdit de dessiner en dehors du plateau :
    # les éclats ne viendront pas salir le panneau de droite.
    screen.set_clip(pygame.Rect(0, 0, COLS * CELL, HEIGHT))
    # D'abord l'éclair sur les lignes qui explosent...
    for r, temps in game.flashes:
        lumiere = pygame.Surface((COLS * CELL, CELL), pygame.SRCALPHA)   # SRCALPHA = transparence
        lumiere.fill((*GLACE, int(220 * temps / FLASH_MS)))   # de moins en moins opaque
        screen.blit(lumiere, (0, r * CELL))
    # Les rayons laser : un large halo rouge et un cœur blanc, qui s'affinent et s'éteignent.
    for col, temps in game.lasers:
        f = temps / EXPLOSION_MS                  # 1 au début, 0 à la fin
        rayon = pygame.Surface((CELL * 2, HEIGHT), pygame.SRCALPHA)
        largeur = int(CELL * 2 * f) + 2
        pygame.draw.rect(rayon, (255, 60, 60, int(150 * f)), (CELL - largeur // 2, 0, largeur, HEIGHT))
        pygame.draw.rect(rayon, (255, 255, 255, int(255 * f)), (CELL - largeur // 6, 0, largeur // 3, HEIGHT))
        screen.blit(rayon, (col * CELL - CELL // 2, 0))
    # Les boules de feu des bombes : un disque qui grandit et devient transparent.
    for x, y, temps in game.explosions:
        f = temps / EXPLOSION_MS
        r = int(CELL * (RAYON_BOMBE + 0.5) * (1.2 - f))     # elle grandit...
        feu = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
        pygame.draw.circle(feu, (255, 150, 40, int(200 * f)), (r + 1, r + 1), r)
        pygame.draw.circle(feu, (255, 240, 150, int(255 * f)), (r + 1, r + 1), r // 2)
        screen.blit(feu, (x - r - 1, y - r - 1))
    # ...puis les éclats par-dessus tout le reste.
    for e in game.eclats:
        e.draw(screen)
    screen.set_clip(None)   # None = on peut de nouveau dessiner partout

    # 6. Le panneau d'informations à droite
    px = COLS * CELL + 20   # position x du panneau : juste après le plateau, + 20 px de marge
    pygame.draw.line(screen, GRID, (COLS * CELL, 0), (COLS * CELL, HEIGHT), 2)  # trait de séparation
    # render() transforme un texte en image ; blit() colle cette image sur l'écran.
    screen.blit(big.render("BLOCS", True, TEXT), (px, 20))

    # Aperçu de la pièce suivante
    screen.blit(small.render("Suivante :", True, TEXT), (px, 80))
    nxt = game.next
    for r, row in enumerate(nxt.shape):
        for c, v in enumerate(row):
            if v:
                draw_block(screen, px + c * CELL, 110 + r * CELL, nxt.kind, nxt.color)

    # Score, lignes, niveau, record et 2e chance, l'un sous l'autre (29 pixels d'écart).
    # f"..." est une "f-string" : ce qui est entre {} est remplacé par sa valeur.
    for i, (label, val) in enumerate(
        [("Score", game.score), ("Lignes", game.lines), ("Niveau", game.level),
         ("Record", game.record), ("2e chance", "oui" if game.deuxieme_chance else "non")]
    ):
        screen.blit(small.render(f"{label} : {val}", True, TEXT), (px, 215 + i * 29))
    if game.ia:   # on rappelle que c'est l'IA qui joue, en bleu
        screen.blit(small.render("IA en marche", True, (120, 230, 255)), (px, 365))

    # Petit rappel des touches, en gris
    help_lines = ["<- -> : bouger", "Haut/X/Z : tourner", "Bas : accélérer",
                  "Espace : chute", "P : pause", "Ctrl+Maj : IA"]
    for i, t in enumerate(help_lines):
        screen.blit(small.render(t, True, (150, 150, 170)), (px, 400 + i * 26))

    # 7. Le bandeau des compliments, en haut de l'écran : un fond un peu plus
    #    clair, un trait en dessous, puis les étoiles et les messages.
    bandeau.fill((26, 26, 42))
    pygame.draw.line(bandeau, GRID, (0, BANDEAU - 1), (WIDTH, BANDEAU - 1), 2)
    for e in game.etoiles_bandeau:
        e.draw(bandeau)
    for i, m in enumerate(game.messages):  # le plus récent au milieu, puis à gauche, puis à droite
        m.draw(bandeau, mid, int(WIDTH * MESSAGE_PLACES[i]), BANDEAU // 2)

    # 8. Si on est en pause ou si la partie est perdue : voile sombre + message
    if game.paused or game.game_over:
        # SRCALPHA permet la transparence. Le 4e nombre (170) est l'opacité :
        # 0 = invisible, 255 = complètement opaque.
        overlay = pygame.Surface((COLS * CELL, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 170))
        screen.blit(overlay, (0, 0))
        title = "PAUSE" if game.paused else "PERDU !"
        t = big.render(title, True, TEXT)
        # get_rect(center=...) sert à centrer le texte au milieu du plateau
        screen.blit(t, t.get_rect(center=(COLS * CELL // 2, HEIGHT // 2 - 20)))
        if game.game_over:
            s = small.render("R pour rejouer", True, TEXT)
            screen.blit(s, s.get_rect(center=(COLS * CELL // 2, HEIGHT // 2 + 25)))
            if game.new_record:
                s = big.render("Nouveau record !", True, (255, 220, 80))
                screen.blit(s, s.get_rect(center=(COLS * CELL // 2, HEIGHT // 2 - 80)))

    # 9. On affiche enfin à l'écran tout ce qu'on vient de dessiner.
    #    (Avant cette ligne, tout était dessiné "en coulisses", invisible.)
    pygame.display.flip()


# =====================================================================
# 6) LE PROGRAMME PRINCIPAL ET LA "BOUCLE DE JEU"
# Tous les jeux vidéo fonctionnent avec une boucle qui se répète sans fin :
#   1. lire ce que fait le joueur (clavier, souris)
#   2. mettre à jour le jeu (faire tomber la pièce...)
#   3. dessiner l'écran
# et on recommence, 60 fois par seconde.
# =====================================================================
def main():
    pygame.init()                                          # démarre pygame
    make_sounds()                                          # fabrique les sons du jeu
    screen = pygame.display.set_mode((WIDTH, BANDEAU + HEIGHT))   # ouvre la fenêtre (bandeau + jeu)
    pygame.display.set_caption("Blocs")                    # titre de la fenêtre
    clock = pygame.time.Clock()                            # une horloge pour régler la vitesse
    # Trois polices : une grande en gras (36) pour les titres, une petite (20) pour
    # le reste, et une moyenne en gras (26) pour les messages de félicitations.
    fonts = (pygame.font.SysFont("arial", 36, bold=True), pygame.font.SysFont("arial", 20),
             pygame.font.SysFont("arial", 26, bold=True))
    # Répétition des touches : si on garde une flèche appuyée, au bout de
    # 170 ms elle se répète toutes les 50 ms (la pièce glisse toute seule).
    pygame.key.set_repeat(170, 50)

    game = Game()   # on crée une nouvelle partie

    while True:     # boucle infinie : elle tourne jusqu'à ce qu'on quitte
        # tick(FPS) attend juste ce qu'il faut pour ne pas dépasser 60 images
        # par seconde, et renvoie le temps écoulé (en ms) depuis l'image précédente.
        dt = clock.tick(FPS)

        # --- 1. Lire les ÉVÉNEMENTS (touches appuyées, clic sur la croix...) ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:      # clic sur la croix de la fenêtre
                pygame.quit()
                sys.exit()                     # on arrête le programme
            if event.type != pygame.KEYDOWN:   # on ne s'intéresse qu'aux touches appuyées
                continue                       # "continue" = passer à l'événement suivant
            if event.key == pygame.K_ESCAPE:   # touche Échap : quitter
                pygame.quit()
                sys.exit()
            # Ctrl + Maj ensemble : on allume ou on éteint l'IA.
            # get_mods() dit quelles touches "spéciales" sont enfoncées en ce moment ;
            # le & sert à tester si Ctrl (ou Maj) en fait partie.
            mods = pygame.key.get_mods()
            if (event.key in (pygame.K_LCTRL, pygame.K_RCTRL, pygame.K_LSHIFT, pygame.K_RSHIFT)
                    and mods & pygame.KMOD_CTRL and mods & pygame.KMOD_SHIFT):
                game.ia = not game.ia
                game.ia_plan = None
                if game.ia:
                    game.add_message("L'IA joue !", (120, 230, 255), "clignote")
                else:
                    game.add_message("À toi !", (140, 255, 140), "pulse")
                continue
            if game.game_over:                 # partie perdue : seule la touche R fonctionne
                if event.key == pygame.K_r:
                    game.reset()
                continue
            if event.key == pygame.K_p:        # touche P : pause / reprise
                game.paused = not game.paused  # "not" inverse : True devient False et inversement
                continue
            if game.paused or game.ia:         # en pause, ou si l'IA joue : on ignore les autres touches
                continue
            # Les touches de jeu. "elif" veut dire "sinon, si..."
            if event.key == pygame.K_LEFT:
                game.move(-1, 0)               # un cran à gauche
            elif event.key == pygame.K_RIGHT:
                game.move(1, 0)                # un cran à droite
            elif event.key == pygame.K_DOWN:
                if game.move(0, 1):            # un cran vers le bas...
                    game.score += 1            # ...+1 point pour avoir accéléré
                    game.fall_timer = 0
            elif event.key in (pygame.K_UP, pygame.K_x):
                game.rotate(True)              # rotation dans le sens des aiguilles d'une montre
            elif event.key == pygame.K_z:
                game.rotate(False)             # rotation dans l'autre sens
            elif event.key == pygame.K_SPACE:
                game.hard_drop()               # chute instantanée

        # --- 2. Mettre à jour le jeu (descente automatique de la pièce) ---
        game.update(dt)
        # --- 3. Dessiner l'écran ---
        draw(screen, game, fonts)


# Cette ligne veut dire : "si on lance CE fichier directement (python blocs.py),
# alors on démarre le jeu". Si un autre programme importe ce fichier, le jeu
# ne se lance pas tout seul.
if __name__ == "__main__":
    main()
