"""
LES BOUTONS
Des boutons qu'on peut cliquer à la souris ou toucher du doigt sur un
écran tactile. Chaque bouton a une zone (un rectangle), un texte, et une
"action" : un petit mot qui dit ce qu'il faut faire quand on appuie.

La place des boutons dépend de la disposition (paysage ou portrait, voir
ecran.py) : quand on tourne le téléphone, on refabrique les boutons.
"""
import pygame

from .config import MODE_NAMES, MODES, SIZES
from .ecran import E


class Button:
    def __init__(self, rect, label, action):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action


def grid(rows, cw=82, ch=46, gap=7):
    """Range des boutons en grille. rows = liste de lignes de (texte, action, nombre de colonnes)."""
    left, top = E.buttons   # coin en haut à gauche de la grille
    buttons = []
    for r, row in enumerate(rows):
        x = left
        for label, action, span in row:
            width = cw * span + gap * (span - 1)
            buttons.append(Button((x, top + r * (ch + gap), width, ch), label, action))
            x += width + gap
    return buttons


def make_play_buttons():
    """Les boutons de jeu, dans le panneau de droite."""
    return grid([
        [("Rot. A", "rot_h+", 1), ("Rot. Z", "rot_v+", 1), ("Rot. E", "rot_z+", 1)],
        [("Réserve", "hold", 1), ("↑", "up", 1), ("Vue", "view", 1)],
        [("←", "left", 1), ("↓", "down", 1), ("→", "right", 1)],
        [("Accélérer", "soft", 1), ("Chute !", "drop", 2)],
        [("IA", "ai", 1), ("Capot", "capot", 1), ("Musique", "music", 1)],
        [("Pause", "pause", 1), ("Rejouer", "restart", 1), ("Menu", "menu", 1)],   # utiles sans clavier
    ])


def make_replay_buttons():
    return grid([
        [("× 1", "speed:1", 1), ("× 2", "speed:2", 1), ("× 4", "speed:4", 1)],
        [("Pause", "pause", 1), ("Capot", "capot", 1), ("Vue", "view", 1)],
        [("Menu", "menu", 3)],
    ])


def title_places():
    """Où se trouvent les éléments du panneau de l'écran titre.
    En paysage : tout en une colonne. En portrait : deux colonnes sous la 3D."""
    if E.portrait:
        top = E.panel.y
        left, right = 18, E.w // 2 + 12
        return {"mode_x": left, "mode_label": top + 14, "mode_top": top + 42, "desc": top + 250,
                "size_x": right, "size_label": top + 14, "size_top": top + 42, "play": top + 112,
                "lab": top + 176, "help": top + 232}
    px = E.panel.x + 18
    return {"mode_x": px, "mode_label": 18, "mode_top": 50, "desc": 254,
            "size_x": px, "size_label": 298, "size_top": 326, "play": 396, "lab": 458, "help": 512}


def make_title_buttons():
    """Écran titre : modes de jeu, tailles, Jouer, Labo IA, Revoir."""
    p = title_places()
    mx, sx = p["mode_x"], p["size_x"]
    buttons = []
    for i, mode in enumerate(MODES):
        buttons.append(Button((mx, p["mode_top"] + i * 40, 260, 34), MODE_NAMES[mode], f"mode:{mode}"))
    for i, s in enumerate(SIZES):
        buttons.append(Button((sx + i * 90, p["size_top"], 80, 58), f"{s} × {s}", f"size:{s}"))
    buttons.append(Button((sx, p["play"], 260, 52), "JOUER", "play"))
    buttons.append(Button((sx, p["lab"], 126, 40), "Labo IA", "lab"))
    buttons.append(Button((sx + 134, p["lab"], 126, 40), "Revoir", "replay"))
    return buttons


def make_lab_buttons():
    labels = [("Pause", "pause"), ("Vitesse", "speed"), ("Puits", "size"),
              ("Regarder jouer", "watch"), ("Réinitialiser", "reset"), ("Menu", "menu")]
    if E.portrait:   # deux rangées de trois boutons, en bas de l'écran
        return [Button((16 + (i % 3) * 192, E.h - 110 + (i // 3) * 52, 184, 44), label, action)
                for i, (label, action) in enumerate(labels)]
    return [Button((16 + i * 163, E.h - 56, 153, 42), label, action)
            for i, (label, action) in enumerate(labels)]


def button_at(buttons, pos):
    """Renvoie le bouton qui se trouve sous la souris (ou le doigt), ou None."""
    for b in buttons:
        if b.rect.collidepoint(pos):
            return b
    return None
