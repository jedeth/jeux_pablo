"""
Recette python-for-android pour pygame, légèrement modifiée.

1) La recette d'origine télécharge pygame depuis GitHub : ces sources n'ont pas les
   fichiers C déjà générés, et la compilation réclame alors l'outil Cython.
   Ici on télécharge le paquet officiel publié sur PyPI, qui contient ces fichiers.

2) Le fichier de configuration Android de pygame 2.6.1 (Setup.Android.SDL2.in)
   oublie deux fichiers du module "surface" (simd_blitters_*.c). Sans eux, le jeu
   plante au démarrage sur le téléphone ("cannot locate symbol alphablit_...").
   On les rajoute avant la compilation.

Tout le reste de la recette d'origine est réutilisé.
"""
import importlib.util
import os

import pythonforandroid

_path = os.path.join(os.path.dirname(pythonforandroid.__file__), "recipes", "pygame", "__init__.py")
_spec = importlib.util.spec_from_file_location("p4a_recette_pygame_origine", _path)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)


MISSING = "src_c/simd_blitters_sse2.c src_c/simd_blitters_avx2.c "


class PygamePyPIRecipe(type(_base.recipe)):
    version = "2.6.1"
    url = "https://files.pythonhosted.org/packages/source/p/pygame/pygame-{version}.tar.gz"

    def prebuild_arch(self, arch):
        setup_in = os.path.join(self.get_build_dir(arch.arch), "buildconfig", "Setup.Android.SDL2.in")
        with open(setup_in, encoding="utf-8") as f:
            text = f.read()
        if "simd_blitters_sse2" not in text:
            text = text.replace("surface src_c/surface.c", "surface " + MISSING + "src_c/surface.c")
            with open(setup_in, "w", encoding="utf-8") as f:
                f.write(text)
        super().prebuild_arch(arch)


recipe = PygamePyPIRecipe()
