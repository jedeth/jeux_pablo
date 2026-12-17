"""
LE DESSIN
Tout ce qui s'affiche à l'écran pendant une partie est dessiné ici
(le Labo IA et le mode "sous le capot" ont leurs propres fichiers).

Pour faire de la 3D avec un outil de dessin 2D, on utilise la
"technique du peintre" : on dessine d'abord ce qui est LOIN, puis ce qui
est PROCHE par-dessus. On rassemble donc toutes les faces visibles des
cubes, on les trie selon leur distance à l'œil, et on les peint dans cet ordre.
"""
import pygame
import pygame.gfxdraw   # permet de dessiner des formes semi-transparentes

from . import records
from .boutons import title_places
from .config import (AXIS_COLORS, BG, DIM, FLOOR, GARBAGE_COLOR, GOLD, GRID, LAYER_COLORS,
                     LIGHT, MODE_DESC, MODE_NAMES, PANEL_BG, SPRINT_GOALS, TEXT)
from .ecran import E
from .effets import FLASH_TIME
from .ia import FEATURE_NAMES
from .pieces import ALL_SHAPES, PIECE_COLORS, PIECE_EDGES

# Les 6 faces d'un cube posé en (0, 0, 0) : la direction vers laquelle la face
# regarde (sa "normale"), et ses 4 coins.
CUBE_FACES = [
    ((-1, 0, 0), [(0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1)]),   # gauche
    ((1, 0, 0),  [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)]),   # droite
    ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)]),   # arrière
    ((0, 1, 0),  [(0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1)]),   # avant
    ((0, 0, 1),  [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]),   # dessus
    ((0, 0, -1), [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]),   # dessous
]

# LUMIÈRE DIRECTIONNELLE : une face est d'autant plus éclairée qu'elle est
# tournée vers la lumière (produit scalaire entre sa normale et la lumière).
FACE_LIGHT = {}
for normal, _ in CUBE_FACES:
    dot = sum(n * l for n, l in zip(normal, LIGHT))
    FACE_LIGHT[normal] = 0.4 + 0.65 * max(0.0, dot)


def shade(color, factor):
    """Assombrit (factor < 1) ou éclaircit (factor > 1) une couleur."""
    return tuple(max(0, min(255, int(c * factor))) for c in color)


def fill_poly(screen, pts, color, alpha=255):
    """Remplit un polygone, éventuellement transparent (alpha de 0 à 255)."""
    if alpha >= 255:
        pygame.draw.polygon(screen, color, pts)
    else:
        pygame.gfxdraw.filled_polygon(screen, [(int(x), int(y)) for x, y in pts], (*color, alpha))


def panel_box(screen, rect, alpha=215):
    """Un cadre sombre semi-transparent pour y écrire du texte par-dessus la 3D."""
    box = pygame.Surface(rect.size, pygame.SRCALPHA)
    box.fill((10, 10, 18, alpha))
    screen.blit(box, rect.topleft)
    pygame.draw.rect(screen, GRID, rect, 1, border_radius=6)


def wrap(text, font, width):
    """Coupe un texte en plusieurs lignes pour qu'il tienne dans "width" pixels."""
    lines, line = [], ""
    for word in text.split():
        test = (line + " " + word).strip()
        if font.size(test)[0] <= width:
            line = test
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


def cube_color(value, z):
    """Couleur d'un cube posé : gris en mode défi, sinon la couleur de son étage."""
    return GARBAGE_COLOR if value == 2 else LAYER_COLORS[z]


# =====================================================================
# Le puits, la grille et les axes
# =====================================================================
def draw_pit(screen, cam, w, d, h, font=None):
    P = cam.project
    pygame.draw.polygon(screen, FLOOR, [P(0, 0, 0), P(w, 0, 0), P(w, d, 0), P(0, d, 0)])
    for z in range(h + 1):
        pygame.draw.polygon(screen, GRID, [P(0, 0, z), P(w, 0, z), P(w, d, z), P(0, d, z)], 1)
    for x in range(w + 1):
        pygame.draw.line(screen, GRID, P(x, 0, 0), P(x, 0, h))
        pygame.draw.line(screen, GRID, P(x, d, 0), P(x, d, h))
        pygame.draw.line(screen, GRID, P(x, 0, 0), P(x, d, 0))
    for y in range(d + 1):
        pygame.draw.line(screen, GRID, P(0, y, 0), P(0, y, h))
        pygame.draw.line(screen, GRID, P(w, y, 0), P(w, y, h))
        pygame.draw.line(screen, GRID, P(0, y, 0), P(w, y, 0))
    # Repères colorés le long des 3 arêtes qui partent du coin (0, 0, 0)
    for axis, end in (("x", (w, 0, 0)), ("y", (0, d, 0)), ("z", (0, 0, h))):
        pygame.draw.line(screen, AXIS_COLORS[axis], P(0, 0, 0), P(*end), 3)
        if font:
            ex, ey = P(*end)
            screen.blit(font.render(axis.upper(), True, AXIS_COLORS[axis]), (ex + 5, ey + 2))


def draw_gizmo(screen, cam, font):
    """Petit repère en bas à gauche : il montre dans quel sens sont les axes X, Y, Z."""
    ox, oy = E.view.x + 60, E.view.bottom - 60
    pygame.gfxdraw.filled_circle(screen, ox, oy, 48, (30, 30, 46, 200))
    items = []
    for axis, v in (("x", (1, 0, 0)), ("y", (0, 1, 0)), ("z", (0, 0, 1))):
        a, b, c = cam.rotate_dir(*v)
        items.append((c, axis, a, b))
    for c, axis, a, b in sorted(items):
        color = AXIS_COLORS[axis]
        pygame.draw.line(screen, color, (ox, oy), (ox + a * 36, oy + b * 36), 3)
        pygame.draw.circle(screen, color, (int(ox + a * 36), int(oy + b * 36)), 4)
        label = font.render(axis.upper(), True, color)
        screen.blit(label, label.get_rect(center=(ox + a * 47, oy + b * 47)))


# =====================================================================
# Les cubes
# =====================================================================
def collect_cube(x, y, z, color, blocked, eye, cam, out, alpha=255, edge=None):
    """Ajoute à "out" les faces VISIBLES du cube placé en (x, y, z)."""
    for normal, corners in CUBE_FACES:
        nx, ny, nz = normal
        if (x + nx, y + ny, z + nz) in blocked:
            continue   # face collée à un autre cube : cachée
        fx, fy, fz = x + 0.5 + nx * 0.5, y + 0.5 + ny * 0.5, z + 0.5 + nz * 0.5
        if nx * (eye[0] - fx) + ny * (eye[1] - fy) + nz * (eye[2] - fz) <= 0:
            continue   # face tournée dans l'autre sens que l'œil : cachée
        pts = [cam.project(x + cx, y + cy, z + cz) for cx, cy, cz in corners]
        out.append((cam.depth(fx, fy, fz), pts, shade(color, FACE_LIGHT[normal]),
                    edge or shade(color, 0.3), alpha))


def draw_effects(screen, cam, effects, w, d):
    for z, t in effects.flashes:
        a = int(230 * (1 - t / FLASH_TIME))
        zz = z + 0.5
        pts = [cam.project(0, 0, zz), cam.project(w, 0, zz), cam.project(w, d, zz), cam.project(0, d, zz)]
        fill_poly(screen, pts, (255, 255, 255), max(0, a))
        pygame.draw.polygon(screen, (255, 255, 255), pts, 2)
    for x, y, z, _, _, _, life, max_life, color in effects.particles:
        depth = cam.depth(x, y, z)
        if depth < 0.5:
            continue
        sx, sy = cam.project(x, y, z)
        size = max(2, int(0.3 * E.scale / depth * (life / max_life) ** 0.5))
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (int(sx), int(sy))
        pygame.draw.rect(screen, color, rect)
        pygame.draw.rect(screen, shade(color, 0.4), rect, 1)


def draw_scene(screen, game, cam, effects, fonts):
    """Dessine la zone 3D : le puits, les cubes, l'ombre, les effets."""
    screen.set_clip(E.view)
    screen.fill(BG)
    g = game
    draw_pit(screen, cam, g.w, g.d, g.h, fonts["tiny"])

    eye = cam.eye()
    faces = []   # (distance, coins, couleur, couleur des arêtes, transparence)
    posed = [(x, y, z, v) for z in range(g.h) for y in range(g.d) for x in range(g.w)
             if (v := g.board[z][y][x])]
    posed_set = {(x, y, z) for x, y, z, _ in posed}
    show_piece = not g.over
    falling = g.current.blocks() if show_piece else []
    blocked = posed_set | set(falling)

    for x, y, z, v in posed:
        collect_cube(x, y, z, cube_color(v, z), blocked, eye, cam, faces)

    if show_piece:
        p = g.current
        color = p.color
        edge = PIECE_EDGES.get(p.name, shade(color, 1.4))
        # OMBRE DE PROJECTION : la pièce, transparente, là où elle va atterrir
        gz = g.ghost_z()
        if gz != p.z:
            ghost = p.blocks(z=gz)
            ghost_blocked = posed_set | set(ghost)
            for x, y, z in ghost:
                collect_cube(x, y, z, color, ghost_blocked, eye, cam, faces, alpha=55, edge=edge)
        for x, y, z in falling:
            collect_cube(x, y, z, color, blocked, eye, cam, faces, alpha=215, edge=edge)

    faces.sort(key=lambda f: f[0], reverse=True)   # du plus LOIN au plus PROCHE
    for _, pts, fill, edge, alpha in faces:
        fill_poly(screen, pts, fill, alpha)
        pygame.draw.polygon(screen, edge, pts, 1)

    draw_effects(screen, cam, effects, g.w, g.d)
    draw_gizmo(screen, cam, fonts["tiny"])
    screen.set_clip(None)


# =====================================================================
# Le panneau de droite
# =====================================================================
def draw_mini_piece(screen, name, bx, by, dim=False):
    """Dessine une pièce en petit, en vue isométrique (sans perspective)."""
    s = 15
    color = PIECE_COLORS[name]
    edge_color = PIECE_EDGES.get(name)
    if dim:
        color = shade(color, 0.45)

    def iso(x, y, z):
        return (bx + (x - y) * s * 0.87, by + (x + y) * s * 0.5 - z * s)

    for x, y, z in sorted(ALL_SHAPES[name], key=lambda c: c[0] + c[1] + c[2]):
        top = [iso(x, y, z + 1), iso(x + 1, y, z + 1), iso(x + 1, y + 1, z + 1), iso(x, y + 1, z + 1)]
        right = [iso(x + 1, y, z), iso(x + 1, y + 1, z), iso(x + 1, y + 1, z + 1), iso(x + 1, y, z + 1)]
        left = [iso(x, y + 1, z), iso(x + 1, y + 1, z), iso(x + 1, y + 1, z + 1), iso(x, y + 1, z + 1)]
        for pts, light in ((right, 0.65), (left, 0.5), (top, 1.0)):
            pygame.draw.polygon(screen, shade(color, light), pts)
            pygame.draw.polygon(screen, edge_color or shade(color, 0.3), pts, 1)


ARROWS = {"←": (-1, 0), "→": (1, 0), "↑": (0, -1), "↓": (0, 1)}


def draw_button(screen, b, font, active=False, pressed=False, sub=None, sub_font=None, label=None):
    base = (90, 80, 160) if active else (50, 50, 80)
    if pressed:
        base = shade(base, 1.5)
    pygame.draw.rect(screen, base, b.rect, border_radius=8)
    pygame.draw.rect(screen, (200, 190, 255) if active else (100, 100, 150), b.rect, 2, border_radius=8)
    cy = b.rect.centery - (9 if sub else 0)
    text = label or b.label
    if text in ARROWS:
        # Les flèches sont DESSINÉES (certaines polices, sur Android, n'ont pas ces caractères)
        dx, dy = ARROWS[text]
        cx, s = b.rect.centerx, 12
        tip = (cx + dx * s, cy + dy * s)
        base1 = (cx - dx * s + dy * s, cy - dy * s + dx * s)
        base2 = (cx - dx * s - dy * s, cy - dy * s - dx * s)
        pygame.draw.polygon(screen, TEXT, [tip, base1, base2])
        return
    t = font.render(text, True, TEXT)
    screen.blit(t, t.get_rect(center=(b.rect.centerx, cy)))
    if sub:
        s = sub_font.render(sub, True, DIM)
        screen.blit(s, s.get_rect(center=(b.rect.centerx, b.rect.centery + 15)))


def stats_lines(g, record_text):
    """Les informations affichées dans le panneau, selon le mode de jeu."""
    if g.mode == "sprint":
        return [("Temps", records.format_time(g.elapsed_ms())), ("Plans", f"{g.layers} / {g.goal}"),
                ("Record", record_text), ("Niveau", g.level)]
    if g.mode == "defi":
        return [("Pièces", g.pieces_used), ("Cubes gris", g.garbage_left()),
                ("Record", record_text), ("Plans", g.layers)]
    if g.mode == "zen":
        return [("Score", g.score), ("Plans", g.layers), ("Pièces", g.pieces_used), ("Game over", "jamais")]
    return [("Score", g.score), ("Record", record_text), ("Plans", g.layers), ("Niveau", g.level)]


def draw_panel_background(screen):
    """Le fond du panneau, et le trait qui le sépare de la zone 3D."""
    pygame.draw.rect(screen, PANEL_BG, E.panel)
    if E.portrait:
        pygame.draw.line(screen, GRID, E.panel.topleft, E.panel.topright, 2)
    else:
        pygame.draw.line(screen, GRID, E.panel.topleft, E.panel.bottomleft, 2)


def draw_panel(screen, game, cam, fonts, buttons, pressed, record_text, flags):
    g = game
    px, py = E.info   # coin en haut à gauche des informations
    draw_panel_background(screen)
    title = "REPLAY" if flags.get("replay") else MODE_NAMES[g.mode].upper()
    screen.blit(fonts["big"].render(title, True, GOLD if flags.get("replay") else TEXT), (px, py + 12))
    screen.blit(fonts["tiny"].render(f"Puits {g.w} × {g.d}   ·   Vue : {cam.view_name}", True, DIM),
                (px, py + 54))

    screen.blit(fonts["small"].render("Suivante", True, TEXT), (px, py + 80))
    screen.blit(fonts["small"].render("Réserve (C)", True, TEXT), (px + 140, py + 80))
    draw_mini_piece(screen, g.next.name, px + 55, py + 128)
    if g.held:
        draw_mini_piece(screen, g.held, px + 195, py + 128, dim=not g.can_hold)

    for i, (label, val) in enumerate(stats_lines(g, record_text)):
        screen.blit(fonts["small"].render(f"{label} : {val}", True, TEXT), (px, py + 180 + i * 26))

    # Jauge des étages occupés (le fond du puits est en bas)
    gx = px + 225
    screen.blit(fonts["tiny"].render("Étages", True, DIM), (gx - 6, py + 156))
    for z in range(g.h):
        rect = pygame.Rect(gx, py + 175 + (g.h - 1 - z) * 10, 30, 8)
        used = any(any(row) for row in g.board[z])
        pygame.draw.rect(screen, LAYER_COLORS[z] if used else FLOOR, rect)

    # Boutons (le texte de certains change selon l'état)
    labels = {"ai": f"IA : {flags.get('ai_short', 'non')}", "music": "Musique" if flags.get("music") else "Muet",
              "pause": "Reprendre" if flags.get("paused") else "Pause"}
    active = {"ai": flags.get("ai_short", "non") != "non", "capot": flags.get("capot"),
              "music": flags.get("music"), f"speed:{flags.get('replay_speed')}": True}
    for b in buttons:
        label = labels.get(b.action, b.label)
        font = fonts["small"] if len(label) > 2 else fonts["big"]   # les flèches en grand
        draw_button(screen, b, font, active=active.get(b.action, False), pressed=(b.action == pressed),
                    label=label)

    if E.portrait:
        return   # en portrait (téléphone), pas de place pour l'aide du clavier
    if flags.get("replay"):
        help_lines = ["Replay de la dernière partie.", "Souris : tourner la vue, molette : zoom",
                      "H : sous le capot   Échap : menu"]
        top = 470
    else:
        help_lines = [
            "Flèches : déplacer   Maj : accélérer",
            "A Z E / Q S D : tourner   Espace : chute",
            "C : réserve  P : pause  I : IA  H : capot",
            f"F1 F2 F3 / V : vues  M : sons {'oui' if flags.get('sound') else 'non'}  N : musique",
            "Glisser = tourner la vue  Molette : zoom",
        ]
        top = 622
    for i, line in enumerate(help_lines):
        screen.blit(fonts["tiny"].render(line, True, DIM), (px, top + i * 23))


def draw_ai_box(screen, fonts, ai):
    """Cadre en haut à droite de la 3D : ce que l'IA a calculé pour la pièce actuelle."""
    rect = pygame.Rect(E.view.right - 262, E.view.y + 10, 252, 212)
    panel_box(screen, rect)
    x, y = rect.x + 10, rect.y + 8
    screen.blit(fonts["bold"].render(f"Cerveau de l'IA ({ai.name})", True, TEXT), (x, y))
    c = ai.choice
    if c is None:
        screen.blit(fonts["tiny"].render("Aucune position possible.", True, DIM), (x, y + 28))
        return
    h = 12
    screen.blit(fonts["tiny"].render(f"{c.tested} positions essayées, la meilleure :", True, DIM), (x, y + 28))
    screen.blit(fonts["mono"].render("mesure          valeur  poids", True, DIM), (x, y + 52))
    rows = [("Plans effacés", f"{c.cleared:>6}", "  +1.0")]
    for name, f, wgt in zip(FEATURE_NAMES, c.phi, ai.agent.weights):
        rows.append((name, f"{f * h:6.2f}", f"{wgt:+6.1f}"))
    for i, (name, val, wgt) in enumerate(rows):
        screen.blit(fonts["mono"].render(f"{name:<15} {val}  {wgt}", True, TEXT), (x, y + 72 + i * 19))
    screen.blit(fonts["tiny"].render(f"Note = plans + somme(poids × mesure ÷ {h})", True, DIM), (x, y + 170))
    screen.blit(fonts["bold"].render(f"Note : {c.cleared + c.value:+.2f}", True, GOLD), (x, y + 186))


def draw_overlay(screen, fonts, title, lines):
    """Voile sombre sur la zone 3D avec un message (pause, perdu...)."""
    overlay = pygame.Surface(E.view.size, pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    screen.blit(overlay, E.view.topleft)
    t = fonts["huge"].render(title, True, TEXT)
    screen.blit(t, t.get_rect(center=(E.cx, E.cy - 50)))
    for i, (text, color) in enumerate(lines):
        s = fonts["small"].render(text, True, color)
        screen.blit(s, s.get_rect(center=(E.cx, E.cy + 15 + i * 30)))


def end_lines(g, new_record, replay):
    lines = []
    if g.mode == "sprint" and g.finished:
        lines.append((f"Temps : {records.format_time(g.elapsed_ms())}", TEXT))
    elif g.mode == "defi" and g.finished:
        lines.append((f"Puits vidé en {g.pieces_used} pièces", TEXT))
    else:
        lines.append((f"Score : {g.score}", TEXT))
    if new_record:
        lines.append(("Nouveau record !", GOLD))
    elif g.ai_used and not replay:
        lines.append(("(l'IA a joué : pas de record)", DIM))
    lines.append(("Échap : menu" if replay else "R : rejouer    Échap : menu", DIM))
    return lines


# =====================================================================
# L'écran titre
# =====================================================================
def draw_title(screen, cam, fonts, mode, size, recs, buttons, flags):
    screen.fill(BG)
    screen.set_clip(E.view)
    draw_pit(screen, cam, size, size, cam.h, fonts["tiny"])   # un puits vide qui tourne
    for dx, color in ((4, (90, 80, 160)), (0, TEXT)):
        t = fonts["huge"].render("BLOCS 3D", True, color)
        screen.blit(t, t.get_rect(center=(E.cx + dx, 80 + dx)))
    s = fonts["small"].render("Des cubes qui tombent dans un puits en 3D", True, DIM)
    screen.blit(s, s.get_rect(center=(E.cx, 135)))
    screen.set_clip(None)

    p = title_places()
    draw_panel_background(screen)
    screen.blit(fonts["bold"].render("Mode de jeu", True, TEXT), (p["mode_x"], p["mode_label"]))
    desc = MODE_DESC[mode].format(goal=SPRINT_GOALS[size])
    for i, line in enumerate(wrap(desc, fonts["tiny"], 260)[:2]):
        screen.blit(fonts["tiny"].render(line, True, GOLD), (p["mode_x"], p["desc"] + i * 18))
    screen.blit(fonts["bold"].render("Taille du puits", True, TEXT), (p["size_x"], p["size_label"]))
    for b in buttons:
        if b.action.startswith("mode:"):
            draw_button(screen, b, fonts["small"], active=(b.action[5:] == mode))
        elif b.action.startswith("size:"):
            s = int(b.action[5:])
            rec = recs.get(records.key(mode, s))
            draw_button(screen, b, fonts["small"], active=(s == size),
                        sub=records.format_value(mode, rec), sub_font=fonts["tiny"])
        elif b.action == "play":
            draw_button(screen, b, fonts["big"], active=True)
        elif b.action == "replay":
            draw_button(screen, b, fonts["small"], label="Revoir" if flags.get("has_replay") else "(aucun replay)")
        else:
            draw_button(screen, b, fonts["small"])

    if E.portrait:   # téléphone tenu en hauteur : pas de clavier, juste le but du jeu
        for i, line in enumerate(wrap("Remplis un plan entier pour l'effacer. Glisse le doigt sur "
                                      "la 3D pour tourner la vue.", fonts["tiny"], 260)):
            screen.blit(fonts["tiny"].render(line, True, DIM), (p["size_x"], p["help"] + i * 20))
        return
    help_lines = [
        ("Flèches haut/bas : mode, gauche/droite : taille", DIM),
        ("Entrée : jouer    L : labo IA    R : revoir", DIM),
        (f"M : sons {'oui' if flags.get('sound') else 'non'}    Échap : quitter", DIM),
        ("", DIM),
        ("En jeu : flèches, A Z E / Q S D, Espace,", DIM),
        ("Maj, C (réserve), P (pause), I (IA),", DIM),
        ("H (sous le capot), N (musique).", DIM),
        ("Souris : tourner la vue, molette : zoom.", DIM),
        ("", DIM),
        ("Remplis un plan entier pour l'effacer.", TEXT),
    ]
    for i, (line, color) in enumerate(help_lines):
        screen.blit(fonts["tiny"].render(line, True, color), (p["mode_x"], p["help"] + i * 22))
