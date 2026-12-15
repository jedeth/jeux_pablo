"""
LES BOUTONS
Des boutons qu'on peut cliquer à la souris ou toucher du doigt sur un
écran tactile. Chaque bouton a une zone (un rectangle), un texte, et une
"action" : un petit mot qui dit ce qu'il faut faire quand on appuie.
"""
import pygame

from .config import MODE_NAMES, MODES, SIZES, VIEW_W, WIN_H

PX = VIEW_W + 18   # bord gauche du panneau


class Button:
    def __init__(self, rect, label, action):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action


def grid(rows, top, cw=82, ch=46, gap=7):
    """Range des boutons en grille. rows = liste de lignes de (texte, action, nombre de colonnes)."""
    buttons = []
    for r, row in enumerate(rows):
        x = PX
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
    ], top=300)


def make_replay_buttons():
    return grid([
        [("× 1", "speed:1", 1), ("× 2", "speed:2", 1), ("× 4", "speed:4", 1)],
        [("Pause", "pause", 1), ("Capot", "capot", 1), ("Vue", "view", 1)],
        [("Menu", "menu", 3)],
    ], top=300)


def make_title_buttons():
    """Écran titre : modes de jeu, tailles, Jouer, Labo IA, Revoir."""
    buttons = []
    for i, mode in enumerate(MODES):
        buttons.append(Button((PX, 50 + i * 40, 260, 34), MODE_NAMES[mode], f"mode:{mode}"))
    for i, s in enumerate(SIZES):
        buttons.append(Button((PX + i * 90, 326, 80, 58), f"{s} × {s}", f"size:{s}"))
    buttons.append(Button((PX, 396, 260, 52), "JOUER", "play"))
    buttons.append(Button((PX, 458, 126, 40), "Labo IA", "lab"))
    buttons.append(Button((PX + 134, 458, 126, 40), "Revoir", "replay"))
    return buttons


def make_lab_buttons():
    labels = [("Pause", "pause"), ("Vitesse", "speed"), ("Puits", "size"),
              ("Regarder jouer", "watch"), ("Réinitialiser", "reset"), ("Menu", "menu")]
    return [Button((16 + i * 163, WIN_H - 56, 153, 42), label, action)
            for i, (label, action) in enumerate(labels)]


def button_at(buttons, pos):
    """Renvoie le bouton qui se trouve sous la souris (ou le doigt), ou None."""
    for b in buttons:
        if b.rect.collidepoint(pos):
            return b
    return None
