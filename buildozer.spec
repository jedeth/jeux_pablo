# Réglages de Buildozer, l'outil qui transforme le jeu Python en application Android (APK).
# La compilation se fait automatiquement sur les serveurs de GitHub :
# voir .github/workflows/android.yml

[app]
title = Blocs 3D
package.name = blocs3d
package.domain = org.jedeth
source.dir = .
source.include_exts = py
source.exclude_dirs = .github, .buildozer, bin, __pycache__, p4a-recipes
source.exclude_patterns = blocs.py
version = 1.0

# Versions fixées à la main : Python 3.11 et pygame 2.6.1 vont bien ensemble.
requirements = python3==3.11.9,hostpython3==3.11.9,pygame==2.6.1

# Le jeu marche en paysage ET en portrait : il se range autrement quand on tourne le téléphone
orientation = landscape, portrait, landscape-reverse
fullscreen = 1

android.api = 34
android.minapi = 24
# arm64-v8a : les téléphones ; x86_64 : le téléphone simulé qui teste l'APK sur GitHub
android.archs = arm64-v8a, x86_64
android.accept_sdk_license = True
# Le kit Android (SDK) déjà installé sur les serveurs de GitHub, préparé par le workflow
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True
p4a.bootstrap = sdl2
# Recette pygame personnalisée (voir le dossier p4a-recipes)
p4a.local_recipes = ./p4a-recipes

[buildozer]
log_level = 2
warn_on_root = 0
