"""
Point d'entrée pour la version ANDROID.
L'outil qui fabrique l'application Android (Buildozer) lance toujours un
fichier nommé main.py : celui-ci démarre simplement Blocs 3D.
Sur ordinateur, on peut aussi bien lancer "python main.py" que "python blocs3d.py".
"""
from jeu3d.main import main

main()
