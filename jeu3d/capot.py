"""
LE MODE "SOUS LE CAPOT" (touche H)
Il montre en direct ce que l'ordinateur calcule pendant la partie :
  - la MATRICE de la dernière rotation, et un exemple de calcul ;
  - les coordonnées de chaque cube, dans le repère de la pièce et dans le
    repère du puits (on passe de l'un à l'autre en ajoutant l'origine) ;
  - les angles de la caméra, et comment les flèches de l'écran sont
    converties en directions dans le puits ;
  - le puits sous forme de TABLEAU 3D : board[z][y][x], étage par étage.
C'est un support de cours sur les matrices et les repères !
"""
import math

import pygame

from .config import DIM, FLOOR, GOLD, TEXT
from .pieces import apply_matrix, rotation_matrix
from .rendu import cube_color, panel_box


def matrix_lines(m, v, r):
    """Écrit "M x v = r" sur trois lignes, avec des barres verticales comme au tableau."""
    lines = []
    for i in range(3):
        prefix = "M = " if i == 1 else "    "
        op1 = " × " if i == 1 else "   "
        op2 = " = " if i == 1 else "   "
        row = " ".join(f"{n:2d}" for n in m[i])
        lines.append(f"{prefix}|{row} |{op1}|{v[i]:2d} |{op2}|{r[i]:2d} |")
    return lines


def draw_capot(screen, fonts, game, cam):
    g = game
    p = g.current
    mono, bold, tiny = fonts["mono"], fonts["bold"], fonts["tiny"]
    rect = pygame.Rect(10, 10, 420, 500)
    panel_box(screen, rect, 225)
    x, y = rect.x + 12, rect.y + 8
    lh = 17   # hauteur d'une ligne

    def line(text, color=TEXT, font=mono):
        nonlocal y
        screen.blit(font.render(text, True, color), (x, y))
        y += lh

    line("SOUS LE CAPOT", GOLD, bold)
    y += 4
    line(f"Pièce : {p.name}   origine (x, y, z) = ({p.x}, {p.y}, {p.z})")

    # --- La matrice de rotation ---
    if g.last_rot:
        axis, sign, before, after = g.last_rot
        m = rotation_matrix(axis, sign)
        v = next((c for c in before if c != (0, 0, 0)), before[0])   # un cube qui bouge, pour l'exemple
        line(f"Dernière rotation : axe {axis.upper()}, sens {'+' if sign > 0 else '-'} (90°)", DIM)
        for text in matrix_lines(m, v, apply_matrix(m, v)):
            line(text)
        line("Pour chaque cube : nouvelle position = M × ancienne", DIM)
    else:
        line("Aucune rotation pour l'instant (touches A Z E).", DIM)
    y += 4

    # --- Les deux repères ---
    line("Cubes : repère pièce  ->  repère puits (+ origine)", DIM)
    for c, b in list(zip(p.cells, p.blocks()))[:5]:
        line(f"  ({c[0]:2d},{c[1]:2d},{c[2]:2d})  ->  ({b[0]:2d},{b[1]:2d},{b[2]:2d})")
    y += 4

    # --- La caméra ---
    right, down = cam.screen_dirs()
    line(f"Caméra : yaw {math.degrees(cam.yaw) % 360:5.1f}°  pitch {math.degrees(cam.pitch):4.1f}°"
         f"  dist {cam.dist:4.1f}", DIM)
    line(f"Flèche droite -> (dx, dy) = {right}   bas -> {down}", DIM)
    y += 6

    # --- Le tableau 3D ---
    line("board[z][y][x], étage par étage (z = 0 : le fond)", DIM)
    piece_cells = set(p.blocks()) if not g.over else set()
    ghost_cells = set(p.blocks(z=g.ghost_z())) if not g.over else set()
    top = max([z for z in range(g.h) if any(any(r) for r in g.board[z])] +
              [c[2] for c in piece_cells] + [0])
    cell = 9 if g.w >= 5 else 11
    block_w = g.w * cell + 14
    for z in range(min(top, g.h - 1) + 1):
        col, row = z % 6, z // 6
        bx = x + col * block_w
        by = y + 4 + row * (g.d * cell + 20)
        screen.blit(tiny.render(f"z={z}", True, DIM), (bx, by))
        for yy in range(g.d):
            for xx in range(g.w):
                r = pygame.Rect(bx + xx * cell, by + 16 + yy * cell, cell - 1, cell - 1)
                v = g.board[z][yy][xx]
                if (xx, yy, z) in piece_cells:
                    pygame.draw.rect(screen, p.color, r)
                elif v:
                    pygame.draw.rect(screen, cube_color(v, z), r)
                else:
                    pygame.draw.rect(screen, FLOOR, r)
                    if (xx, yy, z) in ghost_cells:
                        pygame.draw.rect(screen, p.color, r, 1)
    legend_y = rect.bottom - 22
    screen.blit(tiny.render("0 = vide (sombre), 1 = cube, 2 = gris ; contour = ombre", True, DIM),
                (x, legend_y))
