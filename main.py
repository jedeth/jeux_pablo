"""
Point d'entrée pour la version ANDROID.
L'outil qui fabrique l'application Android (Buildozer) lance toujours un
fichier nommé main.py : celui-ci démarre simplement Blocs 3D.
Sur ordinateur, on peut aussi bien lancer "python main.py" que "python blocs3d.py".

Si le jeu plante, au lieu de se fermer sans rien dire, on affiche l'erreur
à l'écran et on l'enregistre dans le fichier blocs3d_erreur.txt.
"""
import os
import sys
import traceback


def error_file():
    base = os.environ.get("ANDROID_PRIVATE") or os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, "blocs3d_erreur.txt")


def show_error(text):
    """Affiche le message d'erreur à l'écran, jusqu'à ce qu'on touche l'écran."""
    import pygame
    if not pygame.get_init():
        pygame.init()
    screen = pygame.display.get_surface()
    if screen is None:
        flags = pygame.SCALED | pygame.FULLSCREEN if hasattr(sys, "getandroidapilevel") else 0
        screen = pygame.display.set_mode((1000, 760), flags)
    font = pygame.font.Font(None, 22)   # police intégrée à pygame : marche partout
    lines = ["Le jeu a rencontré une erreur. Touchez l'écran pour quitter.", ""]
    for line in text.splitlines():
        while len(line) > 110:
            lines.append(line[:110])
            line = "    " + line[110:]
        lines.append(line)
    clock = pygame.time.Clock()
    while True:
        screen.fill((40, 10, 10))
        for i, line in enumerate(lines[-36:]):
            screen.blit(font.render(line, True, (255, 230, 230)), (12, 10 + i * 20))
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type in (pygame.QUIT, pygame.MOUSEBUTTONDOWN, pygame.KEYDOWN):
                return
        clock.tick(20)


try:
    from jeu3d.main import main
    main()
except SystemExit:
    raise
except BaseException:
    err = traceback.format_exc()
    print(err)   # sur Android, ce texte apparaît aussi dans le journal du système
    try:
        with open(error_file(), "w", encoding="utf-8") as f:
            f.write(err)
    except OSError:
        pass
    try:
        show_error(err)
    except BaseException:
        traceback.print_exc()
