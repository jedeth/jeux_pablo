"""
LES RECORDS ET LES REPLAYS
Le meilleur résultat de chaque mode et taille est enregistré dans un
fichier JSON (un format texte très simple, lisible avec le Bloc-notes) :
    {"classique:5x5": 1520, "sprint:3x3": 84230}
Selon le mode, "meilleur" ne veut pas dire la même chose :
  - classique, zen, exotique : le plus GRAND score ;
  - sprint : le plus PETIT temps (en millisecondes) ;
  - défi : le plus PETIT nombre de pièces.
"""
import json

from .config import RECORDS_FILE, REPLAY_FILE

LOWER_IS_BETTER = {"sprint", "defi"}


def load():
    """Lit les records. S'il n'y a pas encore de fichier, on part de zéro."""
    try:
        with open(RECORDS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        records = {}
        for k, v in data.items():
            if ":" not in k:            # ancien format, d'avant les modes de jeu
                k = "classique:" + k
            records[k] = int(v)
        return records
    except (OSError, ValueError, AttributeError):
        return {}


def save(records):
    try:
        with open(RECORDS_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
    except OSError:
        pass


def key(mode, size):
    return f"{mode}:{size}x{size}"


def is_better(mode, value, old):
    if old is None:
        return True
    return value < old if mode in LOWER_IS_BETTER else value > old


def format_value(mode, value):
    """Écrit un record de façon lisible."""
    if value is None:
        return "—"
    if mode == "sprint":
        return format_time(value)
    if mode == "defi":
        return f"{value} pièces"
    return str(value)


def format_time(ms):
    minutes, rest = divmod(ms, 60000)
    return f"{minutes}:{rest / 1000:04.1f}"


# --- Replays ------------------------------------------------------------
def save_replay(game):
    """Enregistre la partie : il suffit de la graine du hasard et du journal des actions !"""
    data = {"size": game.w, "mode": game.mode, "seed": game.seed, "ticks": game.ticks,
            "score": game.score, "ai": game.ai_used, "log": game.log}
    try:
        with open(REPLAY_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except OSError:
        pass


def load_replay():
    try:
        with open(REPLAY_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None
