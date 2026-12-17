"""
LA DISPOSITION DE L'ÉCRAN (paysage ou portrait)
Sur un téléphone, on peut tenir l'écran en largeur (PAYSAGE) ou en hauteur
(PORTRAIT). Le jeu se range différemment dans les deux cas :

  PAYSAGE                          PORTRAIT
  +-------------------+------+     +-------------+
  |                   |      |     |             |
  |     zone 3D       |panneau     |   zone 3D   |
  |                   |      |     |             |
  +-------------------+------+     +------+------+
                                   | infos|boutons
                                   +------+------+

Tous les autres fichiers demandent ici où dessiner : "E.view" est le
rectangle de la zone 3D, "E.panel" celui du panneau, etc. Quand on tourne
le téléphone, on appelle E.set(...) et tout se range tout seul.
"""
import pygame

from .config import SCALE, VIEW_W, WIN_H, WIN_W

PANEL_W = WIN_W - VIEW_W   # largeur du panneau en paysage (300 pixels)
PORTRAIT_W = 600           # largeur de l'image en portrait
PORTRAIT_PANEL_H = 340     # hauteur du panneau sous la zone 3D, en portrait


class Ecran:
    def __init__(self):
        self.set(False)

    def set(self, portrait, ratio=WIN_W / WIN_H):
        """Choisit la disposition. ratio = grand côté / petit côté de l'écran du téléphone :
        on adapte la taille de l'image pour qu'elle remplisse tout l'écran, sans bandes noires."""
        ratio = max(ratio, 1.0)
        self.portrait = portrait
        self.ratio = ratio
        if portrait:
            self.w = PORTRAIT_W
            self.h = max(1200, min(1400, round(PORTRAIT_W * ratio)))
            self.view = pygame.Rect(0, 0, self.w, self.h - PORTRAIT_PANEL_H)
            self.panel = pygame.Rect(0, self.view.bottom, self.w, PORTRAIT_PANEL_H)
            # Le panneau est coupé en deux colonnes : les infos à gauche, les boutons à droite
            self.info = (18, self.panel.y)
            self.buttons = (self.w // 2 + 12, self.panel.y + 12)
        else:
            self.h = WIN_H
            self.w = max(WIN_W, min(1700, round(WIN_H * ratio)))
            self.view = pygame.Rect(0, 0, self.w - PANEL_W, self.h)
            self.panel = pygame.Rect(self.view.right, 0, PANEL_W, self.h)
            self.info = (self.panel.x + 18, 0)
            self.buttons = (self.panel.x + 18, 300)
        # Le "zoom" de la 3D suit la largeur de la zone 3D (pour que le puits y tienne)
        self.scale = SCALE * min(1.0, self.view.w / VIEW_W)

    @property
    def size(self):
        return self.w, self.h

    @property
    def cx(self):
        return self.view.centerx

    @property
    def cy(self):
        return self.view.centery


E = Ecran()   # LA disposition actuelle, partagée par tous les fichiers
