"""
Recette python-for-android pour pygame, légèrement modifiée.

La recette d'origine télécharge pygame depuis GitHub : ces sources n'ont pas les
fichiers C déjà générés, et la compilation réclame alors l'outil Cython.
Ici on télécharge le paquet officiel publié sur PyPI, qui contient ces fichiers :
plus besoin de Cython. Tout le reste de la recette d'origine est réutilisé.
"""
import importlib.util
import os

import pythonforandroid

_path = os.path.join(os.path.dirname(pythonforandroid.__file__), "recipes", "pygame", "__init__.py")
_spec = importlib.util.spec_from_file_location("p4a_recette_pygame_origine", _path)
_base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_base)


class PygamePyPIRecipe(type(_base.recipe)):
    version = "2.6.1"
    url = "https://files.pythonhosted.org/packages/source/p/pygame/pygame-{version}.tar.gz"


recipe = PygamePyPIRecipe()
