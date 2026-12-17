"""
=====================================================================
  BLOCS - un jeu de blocs qui tombent, en couleur, écrit en Python
=====================================================================

Le principe du jeu :
  - Des pièces formées de 4 carrés tombent du haut de l'écran.
  - On peut les déplacer à gauche/droite et les faire tourner.
  - Quand une ligne horizontale est complètement remplie, elle disparaît
    et on gagne des points.
  - Si les pièces s'empilent jusqu'en haut, la partie est perdue.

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
import random   # pour tirer des choses au hasard (l'ordre des pièces)
import sys      # pour pouvoir quitter proprement le programme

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
FPS = 60             # "Frames Per Second" : l'écran est redessiné 60 fois par seconde

# Les couleurs sont écrites en (Rouge, Vert, Bleu), chaque valeur de 0 à 255.
# (0, 0, 0) = noir, (255, 255, 255) = blanc, (255, 0, 0) = rouge vif...
BG = (18, 18, 28)        # couleur du fond (bleu nuit très foncé)
GRID = (40, 40, 58)      # couleur des lignes de la grille
TEXT = (230, 230, 240)   # couleur du texte (presque blanc)

# ---------------------------------------------------------------------
# Les 7 formes de pièces.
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
    "A": [[1, 1, 1], [1, 0, 1], [1,1,1]]   # le A  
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
    "A": (170,210,90)      # vert pistache
}

# Les pièces rangées de la plus facile à la plus difficile (voir next_kind).
ORDRE = ["O", "I", "T", "L", "J", "S", "Z", "A"]
NIVEAU_MAX = 10   # niveau où les pièces difficiles sortent le plus souvent

# Points gagnés selon le nombre de lignes effacées EN MÊME TEMPS.
# Effacer 4 lignes d'un coup rapporte beaucoup plus que 4 fois 1 ligne !
LINE_POINTS = {1: 100, 2: 300, 3: 500, 4: 800}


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
# 4) LA CLASSE "Game" : toutes les règles du jeu
# =====================================================================
class Game:
    def __init__(self):
        """Quand on crée une partie, on la met dans son état de départ."""
        self.reset()

    def reset(self):
        """Remet tout à zéro pour commencer une nouvelle partie."""
        # Le plateau est une liste de 20 lignes, chacune contenant 15 cases.
        # Une case vaut None si elle est vide, ou une couleur si un carré y est posé.
        self.board = [[None] * COLS for _ in range(ROWS)]
        self.score = 0
        self.lines = 0          # nombre total de lignes effacées
        self.level = 1          # le niveau augmente toutes les 10 lignes
        # Le niveau doit exister AVANT de tirer les pièces : next_kind() s'en sert.
        self.current = Piece(self.next_kind())    # la pièce qui tombe en ce moment
        self.next = Piece(self.next_kind())       # la pièce suivante (affichée à droite)
        self.fall_timer = 0     # compte le temps écoulé depuis la dernière descente
        self.game_over = False  # True quand la partie est perdue
        self.paused = False     # True quand le jeu est en pause

    def next_kind(self):
        """Choisit la lettre de la prochaine pièce (idée de William).

        Chaque pièce reçoit un "poids" : plus le poids est grand, plus la
        pièce a de chances de sortir. Au niveau 1, les pièces faciles ont
        un gros poids et les difficiles un petit. Plus le niveau monte,
        plus ça s'inverse : au niveau NIVEAU_MAX, ce sont les pièces
        difficiles qui sortent le plus souvent.
        """
        # t va de 0 (niveau 1) à 1 (niveau NIVEAU_MAX et au-delà)
        t = min(self.level - 1, NIVEAU_MAX - 1) / (NIVEAU_MAX - 1)
        poids = []
        for rang in range(len(ORDRE)):        # rang 0 = la pièce la plus facile
            debut = len(ORDRE) - rang         # au niveau 1 : O pèse 8 ... A pèse 1
            fin = rang + 1                    # au niveau max : O pèse 1 ... A pèse 8
            # On passe petit à petit du poids "debut" au poids "fin"
            poids.append((1 - t) * debut + t * fin)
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
            return True
        return False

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
        self.current.y += dist
        self.score += dist * 2                   # petit bonus : 2 points par ligne
        self.lock()                              # la pièce se pose immédiatement

    def lock(self):
        """Pose définitivement la pièce sur le plateau, puis passe à la suivante."""
        for cx, cy in self.current.cells():
            if cy < 0:
                # Un carré dépasse en haut du plateau : la pile est trop haute, perdu !
                self.game_over = True
                return
            # On "peint" la case du plateau avec la couleur de la pièce.
            self.board[cy][cx] = self.current.color
        self.clear_lines()                       # des lignes sont-elles complètes ?
        self.current = self.next                 # la pièce suivante devient la pièce actuelle
        self.next = Piece(self.next_kind())      # et on en prépare une nouvelle
        # Si la nouvelle pièce n'a même pas la place d'apparaître : perdu !
        if not self.valid(self.current):
            self.game_over = True

    def clear_lines(self):
        """Efface les lignes complètes et donne des points."""
        # On fait la liste des numéros des lignes pleines.
        # all(...) vaut True si TOUTES les cases de la ligne sont occupées.
        full = [r for r in range(ROWS) if all(self.board[r])]
        if not full:      # aucune ligne pleine : rien à faire
            return
        for r in full:
            del self.board[r]                      # on supprime la ligne pleine...
            self.board.insert(0, [None] * COLS)    # ...et on ajoute une ligne vide en haut
            # Résultat : tout ce qui était au-dessus descend d'un cran.
        n = len(full)                              # combien de lignes d'un coup ?
        self.lines += n
        self.score += LINE_POINTS[n] * self.level  # plus le niveau est haut, plus ça rapporte
        self.level = self.lines // 10 + 1          # un niveau de plus toutes les 10 lignes

    def update(self, dt):
        """Appelée 60 fois par seconde. "dt" = millisecondes écoulées depuis la dernière fois.

        On additionne ce temps dans fall_timer. Quand on a attendu assez
        longtemps, la pièce descend d'un cran toute seule.
        """
        if self.game_over or self.paused:   # rien ne bouge si perdu ou en pause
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


def draw(screen, game, fonts):
    """Redessine TOUT l'écran. Appelée 60 fois par seconde.

    C'est comme un dessin animé : on efface tout et on redessine à chaque
    image, assez vite pour que ça paraisse fluide.
    """
    big, small = fonts    # deux tailles de police : grande et petite
    screen.fill(BG)       # 1. on efface tout en remplissant avec la couleur de fond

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
        for cx, cy in game.current.cells(y=gy):
            if cy >= 0:
                draw_cell(screen, cx * CELL, cy * CELL, game.current.color, ghost=True)
        # 5. La pièce qui tombe (dessinée APRÈS le fantôme pour passer par-dessus)
        for cx, cy in game.current.cells():
            if cy >= 0:   # on ne dessine pas les carrés qui dépassent en haut
                draw_cell(screen, cx * CELL, cy * CELL, game.current.color)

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
                draw_cell(screen, px + c * CELL, 110 + r * CELL, nxt.color)

    # Score, lignes et niveau, l'un sous l'autre (35 pixels d'écart).
    # f"..." est une "f-string" : ce qui est entre {} est remplacé par sa valeur.
    for i, (label, val) in enumerate(
        [("Score", game.score), ("Lignes", game.lines), ("Niveau", game.level)]
    ):
        screen.blit(small.render(f"{label} : {val}", True, TEXT), (px, 220 + i * 35))

    # Petit rappel des touches, en gris
    help_lines = ["<- -> : bouger", "Haut/X/Z : tourner", "Bas : accélérer",
                  "Espace : chute", "P : pause"]
    for i, t in enumerate(help_lines):
        screen.blit(small.render(t, True, (150, 150, 170)), (px, 400 + i * 26))

    # 7. Si on est en pause ou si la partie est perdue : voile sombre + message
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

    # 8. On affiche enfin à l'écran tout ce qu'on vient de dessiner.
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
    screen = pygame.display.set_mode((WIDTH, HEIGHT))      # ouvre la fenêtre
    pygame.display.set_caption("Blocs")                    # titre de la fenêtre
    clock = pygame.time.Clock()                            # une horloge pour régler la vitesse
    # Deux polices : une grande en gras (36) pour les titres, une petite (20) pour le reste
    fonts = (pygame.font.SysFont("arial", 36, bold=True), pygame.font.SysFont("arial", 20))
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
            if game.game_over:                 # partie perdue : seule la touche R fonctionne
                if event.key == pygame.K_r:
                    game.reset()
                continue
            if event.key == pygame.K_p:        # touche P : pause / reprise
                game.paused = not game.paused  # "not" inverse : True devient False et inversement
                continue
            if game.paused:                    # en pause, on ignore les autres touches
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
