"""
Le dossier "jeu3d" est un PAQUET Python : un dossier qui regroupe plusieurs
fichiers (des "modules") qui travaillent ensemble.

Chaque module a UN rôle précis :
  config.py   : tous les réglages (tailles, couleurs, vitesses, modes de jeu...)
  pieces.py   : les formes des pièces et les MATRICES de rotation
  logique.py  : les règles du jeu et les modes (AUCUN dessin ici !)
  camera.py   : l'œil qui regarde le puits (rotation, zoom, perspective)
  rendu.py    : tout ce qui dessine la partie à l'écran
  capot.py    : le mode "sous le capot" (matrices, repères, tableau 3D)
  effets.py   : les animations (flash, explosion de cubes, tremblement)
  sons.py     : les bruitages, fabriqués par le programme lui-même
  musique.py  : la musique procédurale, inventée en direct
  ia.py       : les deux IA (heuristique, et par renforcement)
  labo.py     : l'écran où l'on regarde l'IA apprendre
  boutons.py  : les boutons cliquables / tactiles
  records.py  : les records et les replays
  main.py     : le chef d'orchestre qui fait tourner le tout

Pourquoi découper ? Quand on veut changer les couleurs, on sait qu'il faut
aller dans config.py ; pour changer une règle, dans logique.py. Le code
est plus facile à lire et à faire évoluer.

Ce fichier __init__.py est obligatoire pour que Python considère le
dossier comme un paquet.
"""
