"""
LE LABO IA : on regarde une IA apprendre à jouer, en direct.

À gauche : l'explication, les 4 POIDS de l'IA (des barres qui bougent au fur
et à mesure qu'elle apprend), ses statistiques, et la courbe de ses résultats.
À droite : la partie d'entraînement en cours, et l'évolution des poids au fil
des parties. (Téléphone tenu en hauteur : tout est empilé de haut en bas.)

L'entraînement tourne sans affichage 3D, beaucoup plus vite qu'une vraie
partie : l'IA peut jouer des dizaines de pièces par seconde.
"""
import pygame

from .config import BG, DIM, FLOOR, GOLD, GRID, LAYER_COLORS, SERIES_COLORS, TEXT
from .ecran import E
from .ia import FEATURE_NAMES, Trainer
from .rendu import draw_button, panel_box, shade, wrap

EXPLANATION = (
    "L'IA note chaque position possible avec 4 mesures multipliées par des POIDS. "
    "Au début, tous les poids valent 0 : elle joue n'importe comment. Après chaque pièce, "
    "elle compare la note qu'elle avait prévue avec ce qui s'est vraiment passé "
    "(plans gagnés + note de la position suivante), puis corrige chaque poids un peu "
    "dans le bon sens. Quand elle perd, elle reçoit une punition. "
    "C'est l'apprentissage par renforcement (méthode TD)."
)


def moving_average(values, n=20):
    out, total = [], 0.0
    for i, v in enumerate(values):
        total += v
        if i >= n:
            total -= values[i - n]
        out.append(total / min(i + 1, n))
    return out


def sample(values, max_points=300):
    """Garde au plus max_points valeurs, régulièrement espacées (pour dessiner vite)."""
    if len(values) <= max_points:
        return list(enumerate(values))
    step = len(values) / max_points
    return [(int(i * step), values[int(i * step)]) for i in range(max_points)] + [(len(values) - 1, values[-1])]


def draw_chart(screen, fonts, rect, title, series, y_label, x_count, zero_line=False):
    """Graphique en lignes. series = [(nom, couleur, valeurs)]. Une seule échelle verticale."""
    panel_box(screen, rect, 160)
    screen.blit(fonts["bold"].render(title, True, TEXT), (rect.x + 10, rect.y + 6))
    plot = pygame.Rect(rect.x + 48, rect.y + 54, rect.w - 120, rect.h - 84)
    all_vals = [v for _, _, vals in series for v in vals]
    if not all_vals:
        screen.blit(fonts["tiny"].render("Pas encore de partie terminée.", True, DIM), (plot.x, plot.centery))
        return
    lo, hi = min(all_vals), max(all_vals)
    if zero_line:
        lo, hi = min(lo, 0), max(hi, 0)
    if hi - lo < 1e-6:
        hi, lo = hi + 1, lo - 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    if not zero_line and min(all_vals) >= 0:
        lo = 0.0   # des plans ne sont jamais négatifs : l'axe commence à 0

    def to_px(i, v):
        x = plot.x + (i / max(1, x_count - 1)) * plot.w
        y = plot.bottom - (v - lo) / (hi - lo) * plot.h
        return (x, y)

    # Grille discrète : 4 lignes horizontales avec leurs valeurs
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        y = plot.bottom - plot.h * k / 4
        pygame.draw.line(screen, (40, 40, 60), (plot.x, y), (plot.right, y))
        lab = fonts["tiny"].render(f"{v:.1f}", True, DIM)
        screen.blit(lab, (plot.x - 6 - lab.get_width(), y - 8))
    if zero_line and lo < 0 < hi:
        y0 = to_px(0, 0)[1]
        pygame.draw.line(screen, DIM, (plot.x, y0), (plot.right, y0), 1)
    pygame.draw.line(screen, DIM, (plot.x, plot.bottom), (plot.right, plot.bottom))
    screen.blit(fonts["tiny"].render(f"{y_label}   (axe horizontal : parties, 1 à {x_count})", True, DIM),
                (plot.x, plot.bottom + 6))

    # Légende sur une ligne, sous le titre
    if len(series) > 1:
        lx = rect.x + 10
        for name, color, _ in series:
            pygame.draw.line(screen, color, (lx, rect.y + 38), (lx + 14, rect.y + 38), 2)
            t = fonts["tiny"].render(name, True, TEXT)
            screen.blit(t, (lx + 18, rect.y + 30))
            lx += 18 + t.get_width() + 14

    # Les courbes (2 pixels) + l'étiquette à leur extrémité
    ends = []
    for name, color, vals in series:
        pts = [to_px(i, v) for i, v in sample(vals)]
        if len(pts) >= 2:
            pygame.draw.lines(screen, color, False, pts, 2)
        elif pts:
            pygame.draw.circle(screen, color, (int(pts[0][0]), int(pts[0][1])), 4)
        if pts:
            ends.append([pts[-1][1], name, color, vals[-1]])
    ends.sort()
    for i in range(1, len(ends)):            # écarte les étiquettes qui se chevauchent
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 15)
    for y, name, color, last in ends:
        pygame.draw.circle(screen, color, (plot.right + 8, int(y)), 4)
        screen.blit(fonts["tiny"].render(f"{last:+.2f}" if zero_line else f"{last:.1f}", True, TEXT),
                    (plot.right + 15, y - 8))


def draw_sim_pit(screen, trainer, bx, by, s):
    """Dessine le puits de la partie d'entraînement, en vue isométrique."""
    w, d, h = trainer.w, trainer.d, trainer.h

    def iso(x, y, z):
        return (bx + (x - y) * s * 0.87, by + (x + y) * s * 0.5 - z * s)

    # Le contour du puits
    floor = [iso(0, 0, 0), iso(w, 0, 0), iso(w, d, 0), iso(0, d, 0)]
    pygame.draw.polygon(screen, FLOOR, floor)
    for a, b in ((0, 0), (w, 0), (0, d)):
        pygame.draw.line(screen, GRID, iso(a, b, 0), iso(a, b, h))
    for z in (0, h):
        pygame.draw.polygon(screen, GRID, [iso(0, 0, z), iso(w, 0, z), iso(w, d, z), iso(0, d, z)], 1)
    # Les cubes, du fond vers l'avant (technique du peintre)
    cubes = []
    for y in range(d):
        for x in range(w):
            col = trainer.cols[y * w + x]
            z = 0
            while col >> z:
                if (col >> z) & 1:
                    cubes.append((x, y, z))
                z += 1
    for x, y, z in sorted(cubes, key=lambda c: (c[0] + c[1], c[2])):
        color = LAYER_COLORS[min(z, h - 1)]
        top = [iso(x, y, z + 1), iso(x + 1, y, z + 1), iso(x + 1, y + 1, z + 1), iso(x, y + 1, z + 1)]
        right = [iso(x + 1, y, z), iso(x + 1, y + 1, z), iso(x + 1, y + 1, z + 1), iso(x + 1, y, z + 1)]
        left = [iso(x, y + 1, z), iso(x + 1, y + 1, z), iso(x + 1, y + 1, z + 1), iso(x, y + 1, z + 1)]
        for pts, light in ((right, 0.65), (left, 0.5), (top, 1.0)):
            pygame.draw.polygon(screen, shade(color, light), pts)
            pygame.draw.polygon(screen, shade(color, 0.3), pts, 1)
    for a, b in ((w, d),):
        pygame.draw.line(screen, GRID, iso(a, b, 0), iso(a, b, h))


def draw_lab(screen, fonts, lab):
    t: Trainer = lab.trainer
    screen.fill(BG)
    title = "LABO IA" if E.portrait else "LABO IA : apprentissage par renforcement"
    screen.blit(fonts["big"].render(title, True, TEXT), (20, 12))
    state = "en pause" if lab.paused else f"vitesse {lab.speed_name()}"
    screen.blit(fonts["small"].render(f"Puits {t.w} × {t.d}   ·   entraînement {state}", True, GOLD), (22, 50))

    # --- Explication ---
    y = 80
    for line in wrap(EXPLANATION, fonts["tiny"], 450):
        screen.blit(fonts["tiny"].render(line, True, DIM), (22, y))
        y += 19

    # --- Les poids (barres centrées sur zéro) ---
    y += 10
    screen.blit(fonts["bold"].render("Les poids de l'IA", True, TEXT), (22, y))
    y += 28
    scale = max(4.0, max(abs(wi) for wi in t.agent.weights) * 1.1)
    zero_x, half = 22 + 140 + 130, 130
    for i, (name, wi) in enumerate(zip(FEATURE_NAMES, t.agent.weights)):
        yy = y + i * 28
        screen.blit(fonts["small"].render(name, True, TEXT), (22, yy))
        pygame.draw.rect(screen, (34, 34, 52), (zero_x - half, yy + 2, 2 * half, 18), border_radius=4)
        length = int(abs(wi) / scale * half)
        bar = pygame.Rect(zero_x if wi >= 0 else zero_x - length, yy + 2, length, 18)
        pygame.draw.rect(screen, SERIES_COLORS[i], bar, border_radius=4)
        pygame.draw.line(screen, DIM, (zero_x, yy), (zero_x, yy + 22))
        screen.blit(fonts["small"].render(f"{wi:+.2f}", True, TEXT), (zero_x + half + 10, yy))
    y += 4 * 28 + 6
    screen.blit(fonts["tiny"].render("Négatif = l'IA évite cette situation. Positif = elle la recherche.",
                                     True, DIM), (22, y))

    # --- Statistiques ---
    y += 28
    recent = [p for p, _ in t.history[-20:]]
    avg = sum(recent) / len(recent) if recent else 0
    stats = [("Parties jouées", t.games), ("Pièces posées", t.pieces_total),
             ("Moyenne récente", f"{avg:.1f} plans"), ("Meilleure partie", f"{t.best} plans"),
             ("Hasard (exploration)", f"{t.epsilon * 100:.0f} %"), ("Dernière erreur", f"{t.last_error:+.3f}")]
    for i, (label, val) in enumerate(stats):
        col, row = i % 2, i // 2
        screen.blit(fonts["tiny"].render(f"{label} : {val}", True, TEXT), (22 + col * 240, y + row * 21))

    # --- Courbe des résultats ---
    planes = [p for p, _ in t.history]
    # Où placer les trois cadres : à droite en paysage, en dessous en portrait
    if E.portrait:
        w = E.w - 32
        chart1 = pygame.Rect(16, 470, w, 220)
        box = pygame.Rect(16, 700, w, 200)
        chart2 = pygame.Rect(16, 910, w, E.h - 140 - 910)
    else:
        chart1 = pygame.Rect(16, 470, 470, 220)
        box = pygame.Rect(500, 50, 484, 270)
        chart2 = pygame.Rect(500, 330, 484, 360)
    draw_chart(screen, fonts, chart1, "Plans effacés par partie",
               [("moyenne sur 20 parties", SERIES_COLORS[0], moving_average(planes))],
               "plans", max(2, len(planes)))

    # --- La partie d'entraînement en cours ---
    panel_box(screen, box, 160)
    screen.blit(fonts["bold"].render("Partie d'entraînement en cours", True, TEXT), (box.x + 10, box.y + 6))
    screen.blit(fonts["tiny"].render(f"{t.pieces} pièces posées, {t.planes} plans effacés", True, DIM),
                (box.x + 10, box.y + 30))
    s = 10 if E.portrait else 12   # en portrait, le cadre est moins haut
    draw_sim_pit(screen, t, box.centerx + 8, box.bottom - 18 - (t.w + t.d) * s * 0.5, s)

    # --- L'évolution des poids ---
    series = [(FEATURE_NAMES[i], SERIES_COLORS[i], [h[1][i] for h in t.history]) for i in range(4)]
    draw_chart(screen, fonts, chart2, "Évolution des poids", series,
               "poids", max(2, len(t.history)), zero_line=True)

    # --- Boutons ---
    labels = {"pause": "Reprendre" if lab.paused else "Pause", "speed": f"Vitesse : {lab.speed_name()}",
              "size": f"Puits {t.w} × {t.d}"}
    for b in lab.buttons:
        draw_button(screen, b, fonts["small"], label=labels.get(b.action))
    if lab.message:
        m = fonts["small"].render(lab.message, True, GOLD)
        if E.portrait:
            screen.blit(m, m.get_rect(midbottom=(E.w // 2, E.h - 114)))
        else:
            screen.blit(m, m.get_rect(topright=(E.w - 18, 52)))
