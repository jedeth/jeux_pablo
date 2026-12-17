"""
LE CHEF D'ORCHESTRE
Ce module fait tourner le jeu : il lit le clavier, la souris et l'écran
tactile, demande à la logique de bouger les pièces, déclenche les sons,
la musique et les effets, puis demande au rendu de tout dessiner.

Le jeu est découpé en "écrans" (on dit aussi des ÉTATS) :
  - TitleState : l'écran titre (mode de jeu, taille du puits)
  - PlayState  : une partie (jouée par un humain, par l'IA, ou rejouée en replay)
  - LabState   : le Labo IA, où l'on regarde l'IA apprendre
Chaque écran sait lire les événements (handle), avancer (update) et se dessiner (draw),
et se ranger autrement quand on tourne le téléphone (relayout).
"""
import math
import os
import sys

import pygame

from . import boutons, capot, ia, labo, records, rendu
from .camera import Camera
from .config import DEFAULT_SIZE, FPS, H, IS_ANDROID, LAYER_COLORS, MODES, SIZES, TICK_MS, WIN_H, WIN_W
from .ecran import E
from .effets import Effects
from .logique import Game
from .musique import Music
from .sons import Sounds

# Touche -> action. Sur un clavier AZERTY, A Z E sont sur la rangée du haut,
# et Q S D juste en dessous : chaque colonne tourne dans les deux sens.
KEY_ACTIONS = {
    pygame.K_LEFT: "left", pygame.K_RIGHT: "right", pygame.K_UP: "up", pygame.K_DOWN: "down",
    pygame.K_a: "rot_h+", pygame.K_q: "rot_h-",
    pygame.K_z: "rot_v+", pygame.K_s: "rot_v-",
    pygame.K_e: "rot_z+", pygame.K_d: "rot_z-",
    pygame.K_SPACE: "drop", pygame.K_c: "hold",
}
VIEW_KEYS = {pygame.K_F1: "Dessus", pygame.K_F2: "Face", pygame.K_F3: "3/4",
             pygame.K_KP1: "Dessus", pygame.K_KP2: "Face", pygame.K_KP3: "3/4"}
SCREEN_MOVES = {"left": (-1, 0), "right": (1, 0), "up": (0, -1), "down": (0, 1)}
AI_CYCLE = [None, "heuristique", "apprise"]
# Événements envoyés quand la fenêtre perd le focus ou que l'appli Android passe en arrière-plan
BACKGROUND_EVENTS = {getattr(pygame, name) for name in ("APP_WILLENTERBACKGROUND", "WINDOWFOCUSLOST")
                     if hasattr(pygame, name)}
# Événements envoyés quand la taille de la fenêtre change (par exemple : on tourne le téléphone)
RESIZE_EVENTS = {getattr(pygame, name) for name in ("VIDEORESIZE", "WINDOWSIZECHANGED", "WINDOWRESIZED")
                 if hasattr(pygame, name)}


# =====================================================================
# Commandes relatives à la caméra : "gauche" reste la gauche de l'écran
# =====================================================================
def world_move(cam, sx, sy):
    """Convertit un déplacement À L'ÉCRAN en déplacement DANS LE PUITS."""
    right, down = cam.screen_dirs()
    return sx * right[0] + sy * down[0], sx * right[1] + sy * down[1]


def world_rotation(cam, which, sign):
    """which : "h" = axe horizontal de l'écran, "v" = axe vertical, "z" = à plat.
    Renvoie l'axe du puits et le sens à utiliser."""
    if which == "z":
        return "z", sign
    right, down = cam.screen_dirs()
    vec = right if which == "h" else down   # l'axe de l'écran, exprimé dans le puits
    if vec[0] != 0:
        return "x", sign * vec[0]           # si l'axe pointe à l'envers, on inverse le sens
    return "y", sign * vec[1]


# =====================================================================
# L'écran titre
# =====================================================================
class TitleState:
    def __init__(self, app):
        self.app = app
        self.buttons = boutons.make_title_buttons()
        self.cam = None
        self.make_cam()
        self.has_replay = records.load_replay() is not None

    def relayout(self):
        self.buttons = boutons.make_title_buttons()

    def make_cam(self):
        s = self.app.size
        yaw = self.cam.yaw if self.cam else 0.0
        self.cam = Camera(s, s, H)
        self.cam.set_view("3/4")
        self.cam.t_dist = 21   # un peu plus loin, pour laisser la place au titre
        self.cam.snap()
        self.cam.yaw = yaw

    def leave(self):
        pass

    def background(self):
        pass

    def choose(self, mode=None, size_index=None):
        app = self.app
        if mode and mode != app.mode:
            app.mode = mode
            app.sounds.play("click")
        if size_index is not None:
            size_index = max(0, min(len(SIZES) - 1, size_index))
            if size_index != app.size_index:
                app.size_index = size_index
                self.make_cam()
                app.sounds.play("click")

    def do(self, action):
        app = self.app
        if action == "play":
            app.switch(PlayState(app, app.size, app.mode))
        elif action == "lab":
            app.switch(LabState(app, app.size))
        elif action == "replay":
            data = records.load_replay()
            if data:
                app.switch(PlayState(app, data["size"], data["mode"], replay=data))
        elif action.startswith("mode:"):
            self.choose(mode=action[5:])
        elif action.startswith("size:"):
            self.choose(size_index=SIZES.index(int(action[5:])))

    def handle(self, event):
        app = self.app
        if event.type == pygame.KEYDOWN:
            i = MODES.index(app.mode)
            keys = {pygame.K_UP: lambda: self.choose(mode=MODES[(i - 1) % len(MODES)]),
                    pygame.K_DOWN: lambda: self.choose(mode=MODES[(i + 1) % len(MODES)]),
                    pygame.K_LEFT: lambda: self.choose(size_index=app.size_index - 1),
                    pygame.K_RIGHT: lambda: self.choose(size_index=app.size_index + 1),
                    pygame.K_RETURN: lambda: self.do("play"), pygame.K_KP_ENTER: lambda: self.do("play"),
                    pygame.K_SPACE: lambda: self.do("play"), pygame.K_l: lambda: self.do("lab"),
                    pygame.K_r: lambda: self.do("replay"), pygame.K_m: app.sounds.toggle,
                    pygame.K_ESCAPE: app.quit}
            if event.key in keys:
                keys[event.key]()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            b = boutons.button_at(self.buttons, event.pos)
            if b:
                self.do(b.action)

    def update(self, dt):
        self.cam.yaw += 0.3 * dt / 1000   # le puits tourne tout seul
        self.cam.t_yaw = self.cam.yaw

    def draw(self, screen):
        app = self.app
        rendu.draw_title(screen, self.cam, app.fonts, app.mode, app.size, app.records, self.buttons,
                         {"sound": app.sounds.enabled, "has_replay": self.has_replay})


# =====================================================================
# Une partie (ou un replay)
# =====================================================================
class PlayState:
    def __init__(self, app, size, mode, replay=None, ai_kind=None):
        self.app = app
        self.replay = replay
        if replay:
            self.game = Game(replay["size"], replay["mode"], replay["seed"])
            self.replay_log = replay["log"]
            self.log_i = 0
            self.speed = 1
            self.replay_paused = False
            self.buttons = boutons.make_replay_buttons()
        else:
            self.game = Game(size, mode)
            self.buttons = boutons.make_play_buttons()
        g = self.game
        self.cam = Camera(g.w, g.d, H)
        self.effects = Effects()
        self.acc = 0.0              # temps en attente de "ticks"
        self.new_record = False
        self.saved = False
        self.capot = False
        self.ai = None
        self.ai_kind = None
        self.message, self.message_t = "", 0
        self.dragging = False       # clic gauche maintenu dans la zone 3D
        self.pressed = None         # action du bouton sur lequel on appuie
        self.fingers = {}           # doigts posés sur l'écran tactile
        self.pinch = None           # écart entre deux doigts (pour le zoom)
        if ai_kind:
            self.set_ai(ai_kind)
        app.sounds.play("start")

    # --- Fin de partie : record et replay -----------------------------------
    def leave(self):
        self.finish()

    def background(self):
        """L'application passe en arrière-plan (téléphone) : on met en pause."""
        if self.replay:
            self.replay_paused = True
        elif not self.game.over:
            self.game.paused = True

    def finish(self):
        """Enregistre le replay et, si c'est mérité, le record."""
        if self.saved or self.replay:
            return
        self.saved = True
        g = self.game
        if not g.log and g.pieces_used == 0:
            return
        records.save_replay(g)
        self.new_record = self.try_record()

    def try_record(self):
        g, app = self.game, self.app
        if g.ai_used:
            return False
        if g.mode in ("sprint", "defi") and not g.finished:
            return False
        value = {"sprint": g.elapsed_ms(), "defi": g.pieces_used}.get(g.mode, g.score)
        if g.mode not in records.LOWER_IS_BETTER and value <= 0:
            return False
        k = records.key(g.mode, g.w)
        if records.is_better(g.mode, value, app.records.get(k)):
            app.records[k] = value
            records.save(app.records)
            return True
        return False

    def relayout(self):
        """On a tourné le téléphone : les boutons changent de place."""
        self.buttons = boutons.make_replay_buttons() if self.replay else boutons.make_play_buttons()
        self.dragging = False
        self.pressed = None
        self.fingers.clear()
        self.pinch = None

    # --- L'IA ----------------------------------------------------------------
    def say(self, text):
        self.message, self.message_t = text, 3000

    def set_ai(self, kind):
        self.ai, self.ai_kind = None, None
        if kind == "heuristique":
            self.ai = ia.AIController(ia.HEURISTIC, "heuristique")
        elif kind == "apprise":
            agent = ia.learned_agent(self.game.w)
            if agent is None:
                self.say("L'IA apprise n'existe pas encore : entraîne-la dans le Labo IA.")
                return
            self.ai = ia.AIController(agent, "apprise")
        self.ai_kind = kind if self.ai else None
        if self.ai:
            self.say(f"L'IA {kind} prend les commandes (I pour changer).")

    def cycle_ai(self):
        """Touche I : personne -> IA heuristique -> IA apprise -> personne..."""
        nxt = AI_CYCLE[(AI_CYCLE.index(self.ai_kind) + 1) % len(AI_CYCLE)]
        self.set_ai(nxt)   # si l'IA apprise n'existe pas, set_ai affiche pourquoi
        if nxt is None:
            self.say("C'est toi qui joues.")

    # --- Actions ---------------------------------------------------------------
    def do_action(self, action):
        g, cam, app = self.game, self.cam, self.app
        if action == "view":
            cam.next_view()
        elif action == "capot":
            self.capot = not self.capot
        elif action == "music":
            app.music.toggle()
        elif action == "menu":
            app.switch(TitleState(app))
        elif self.replay:
            if action.startswith("speed:"):
                self.speed = int(action[6:])
            elif action == "pause":
                self.replay_paused = not self.replay_paused
        elif action == "ai":
            self.cycle_ai()
        elif action == "restart":
            app.switch(PlayState(app, g.w, g.mode, ai_kind=self.ai_kind))
        elif action == "pause":
            if not g.over:
                g.paused = not g.paused
        elif g.over or g.paused or self.ai:
            return
        elif action in SCREEN_MOVES:
            g.act(["move", *world_move(cam, *SCREEN_MOVES[action])])
        elif action.startswith("rot_"):
            g.act(["rot", *world_rotation(cam, action[4], 1 if action.endswith("+") else -1)])
        elif action == "drop":
            g.act(["drop"])
        elif action == "hold":
            g.act(["hold"])

    def handle_key(self, key):
        g, app = self.game, self.app
        if key == pygame.K_ESCAPE:
            app.switch(TitleState(app))
        elif key == pygame.K_m:
            app.sounds.toggle()
        elif key == pygame.K_n:
            app.music.toggle()
        elif key == pygame.K_h:
            self.capot = not self.capot
        elif key in VIEW_KEYS:
            self.cam.set_view(VIEW_KEYS[key])
        elif key == pygame.K_v:
            self.cam.next_view()
        elif self.replay:
            if key in (pygame.K_p, pygame.K_SPACE):
                self.replay_paused = not self.replay_paused
            elif key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                self.speed = min(4, self.speed * 2)
            elif key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.speed = max(1, self.speed // 2)
        elif key == pygame.K_i:
            self.cycle_ai()
        elif g.over:
            if key in (pygame.K_r, pygame.K_RETURN):
                app.switch(PlayState(app, g.w, g.mode, ai_kind=self.ai_kind))
        elif key == pygame.K_p:
            g.paused = not g.paused
        elif key in KEY_ACTIONS:
            self.do_action(KEY_ACTIONS[key])

    def handle(self, event):
        t = event.type
        if t == pygame.KEYDOWN:
            self.handle_key(event.key)
        elif t == pygame.MOUSEBUTTONDOWN:
            if event.button == 1:
                if not E.view.collidepoint(event.pos):   # clic dans le panneau : un bouton ?
                    b = boutons.button_at(self.buttons, event.pos)
                    if b:
                        self.pressed = b.action
                        if b.action != "soft":
                            self.do_action(b.action)
                else:                        # clic dans la zone 3D : on tourne la vue
                    self.dragging = True
            elif event.button == 3:
                self.cam.set_view("Dessus")
        elif t == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False
            self.pressed = None
        elif t == pygame.MOUSEMOTION:
            if self.dragging and len(self.fingers) < 2:
                self.cam.drag(*event.rel)
        elif t == pygame.MOUSEWHEEL:
            self.cam.zoom(event.y)
        # Écran tactile : deux doigts qui s'écartent ou se rapprochent = zoom
        elif t == pygame.FINGERDOWN:
            self.fingers[event.finger_id] = (event.x * E.w, event.y * E.h)
            self.pinch = None
        elif t == pygame.FINGERUP:
            self.fingers.pop(event.finger_id, None)
            self.pinch = None
        elif t == pygame.FINGERMOTION:
            self.fingers[event.finger_id] = (event.x * E.w, event.y * E.h)
            if len(self.fingers) == 2:
                (x1, y1), (x2, y2) = list(self.fingers.values())
                dist = math.hypot(x2 - x1, y2 - y1)
                if self.pinch is not None:
                    self.cam.zoom((dist - self.pinch) / 25)
                self.pinch = dist

    # --- Avancer dans le temps ------------------------------------------------
    def apply_due_actions(self):
        """Replay : refait les actions du journal dont le tick est arrivé."""
        g = self.game
        while self.log_i < len(self.replay_log) and self.replay_log[self.log_i][0] <= g.ticks:
            g.act(self.replay_log[self.log_i][1:])
            self.log_i += 1

    def run_ticks(self, dt):
        g = self.game
        self.acc = min(self.acc + dt, 250)   # après un gros ralentissement, on ne rattrape pas tout
        while self.acc >= TICK_MS and not g.over:
            self.acc -= TICK_MS
            if self.replay:
                self.apply_due_actions()
                if g.over:
                    break
            g.step()
        if self.replay:
            self.apply_due_actions()

    def update(self, dt):
        s = dt / 1000
        g, app = self.game, self.app
        self.cam.update(s)
        self.effects.update(s)
        self.cam.shake = self.effects.shake_offset()
        self.message_t = max(0, self.message_t - dt)

        if self.replay:
            if not self.replay_paused:
                self.run_ticks(dt * self.speed)
        else:
            soft = (bool(pygame.key.get_mods() & pygame.KMOD_SHIFT) or self.pressed == "soft") and not self.ai
            if soft != g.soft and not g.over and not g.paused:
                g.act(["soft", int(soft)])
            if self.ai:
                self.ai.update(g, dt)
            if not g.paused:
                self.run_ticks(dt)

        for event in g.pop_events():
            name = event[0]
            if name == "clear":
                self.effects.layer_cleared(event[1], g.w, g.d, LAYER_COLORS)
            elif name == "bomb":
                self.effects.burst([(x, y, z, rendu.cube_color(v, z)) for x, y, z, v in event[2]], 12, 7)
            elif name == "zenreset":
                self.effects.burst([(x, y, z, rendu.cube_color(v, z)) for x, y, z, v in event[1]], 8, 4)
            elif name in ("gameover", "win"):
                self.finish()
            app.sounds.play(name)

        playing = not g.over and not g.paused and not (self.replay and self.replay_paused)
        if playing:
            app.music.update(dt, g.level, g.mode == "zen")

    # --- Dessin -------------------------------------------------------------
    def draw(self, screen):
        g, app = self.game, self.app
        fonts = app.fonts
        rendu.draw_scene(screen, g, self.cam, self.effects, fonts)
        if self.ai and not g.over:
            rendu.draw_ai_box(screen, fonts, self.ai)
        if self.capot:
            capot.draw_capot(screen, fonts, g, self.cam)
        if self.message_t > 0:
            m = fonts["small"].render(self.message, True, (255, 210, 90))
            r = m.get_rect(midbottom=(E.cx, E.view.bottom - 16))
            rendu.panel_box(screen, r.inflate(20, 10))
            screen.blit(m, r)
        record = app.records.get(records.key(g.mode, g.w))
        flags = {"sound": app.sounds.enabled, "music": app.music.on, "capot": self.capot,
                 "ai_short": {"heuristique": "heur.", "apprise": "apprise"}.get(self.ai_kind, "non"),
                 "replay": bool(self.replay), "paused": g.paused}
        if self.replay:
            flags.update(replay_speed=self.speed, paused=self.replay_paused)
        rendu.draw_panel(screen, g, self.cam, fonts, self.buttons, self.pressed,
                         records.format_value(g.mode, record), flags)
        if g.over:
            title = "FIN DU REPLAY" if self.replay else ("BRAVO !" if g.finished else "PERDU !")
            rendu.draw_overlay(screen, fonts, title, rendu.end_lines(g, self.new_record, bool(self.replay)))
        elif g.paused or (self.replay and self.replay_paused):
            rendu.draw_overlay(screen, fonts, "PAUSE", [("P pour reprendre", (150, 150, 170))])


# =====================================================================
# Le Labo IA
# =====================================================================
class LabState:
    SPEEDS = ["lente", "normale", "max"]

    def __init__(self, app, size):
        self.app = app
        self.size = size
        self.data = ia.load_all()
        self.trainer = ia.Trainer(size, self.data.get(str(size)))
        self.paused = False
        self.speed_i = 1
        self.frame = 0
        self.save_timer = 0
        self.message = ""
        self.buttons = boutons.make_lab_buttons()

    def relayout(self):
        self.buttons = boutons.make_lab_buttons()

    def speed_name(self):
        return self.SPEEDS[self.speed_i]

    def save(self):
        self.data[str(self.size)] = self.trainer.to_dict()
        ia.save_all(self.data)

    def leave(self):
        self.save()

    def background(self):
        self.paused = True
        self.save()

    def do(self, action):
        app = self.app
        if action == "pause":
            self.paused = not self.paused
        elif action == "speed":
            self.speed_i = (self.speed_i + 1) % len(self.SPEEDS)
        elif action == "size":
            self.save()
            self.size = SIZES[(SIZES.index(self.size) + 1) % len(SIZES)]
            self.trainer = ia.Trainer(self.size, self.data.get(str(self.size)))
        elif action == "reset":
            self.trainer = ia.Trainer(self.size)
            self.save()
            self.message = "Mémoire effacée : l'IA repart de zéro."
        elif action == "watch":
            self.save()
            if self.trainer.games == 0:
                self.message = "Laisse-la d'abord jouer au moins une partie !"
                return
            app.switch(PlayState(app, self.size, "classique", ai_kind="apprise"))
        elif action == "menu":
            app.switch(TitleState(app))
        if action != "watch" and action != "reset":
            self.message = ""

    def handle(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.do("menu")
            elif event.key in (pygame.K_SPACE, pygame.K_p):
                self.do("pause")
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            b = boutons.button_at(self.buttons, event.pos)
            if b:
                self.do(b.action)

    def update(self, dt):
        self.frame += 1
        if not self.paused:
            speed = self.speed_name()
            if speed == "lente":
                if self.frame % 8 == 0:
                    self.trainer.step()
            elif speed == "normale":
                self.trainer.step()
            else:
                self.trainer.run(25)
        self.save_timer += dt
        if self.save_timer > 10000:   # sauvegarde automatique toutes les 10 secondes
            self.save_timer = 0
            self.save()

    def draw(self, screen):
        labo.draw_lab(screen, self.app.fonts, self)


# =====================================================================
# L'application : la fenêtre et la boucle principale
# =====================================================================
class App:
    def __init__(self):
        if IS_ANDROID:
            # On dit à Android que le jeu accepte les DEUX orientations : paysage et portrait.
            # (Il faut aussi une fenêtre "redimensionnable", sinon Android bloque l'écran.)
            os.environ["SDL_IOS_ORIENTATIONS"] = "LandscapeLeft LandscapeRight Portrait"
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        self.state = None
        self.screen = None
        # Sur téléphone : plein écran, et l'image est agrandie pour remplir l'écran
        self.flags = pygame.SCALED | pygame.FULLSCREEN | pygame.RESIZABLE if IS_ANDROID else 0
        self.set_layout(False)
        self.check_orientation()   # le téléphone est peut-être déjà tenu en hauteur
        pygame.display.set_caption("Blocs 3D")
        self.clock = pygame.time.Clock()
        self.fonts = {
            "huge": pygame.font.SysFont("arial", 64, bold=True),
            "big": pygame.font.SysFont("arial", 30, bold=True),
            "bold": pygame.font.SysFont("arial", 18, bold=True),
            "small": pygame.font.SysFont("arial", 18),
            "tiny": pygame.font.SysFont("arial", 15),
            "mono": pygame.font.SysFont("consolas,couriernew,monospace", 13),
        }
        pygame.key.set_repeat(170, 60)
        # Fabriquer les sons et la musique prend un moment (surtout sur téléphone)
        self.screen.fill((14, 14, 22))
        t = self.fonts["big"].render("Chargement des sons...", True, (230, 230, 240))
        self.screen.blit(t, t.get_rect(center=(E.w // 2, E.h // 2)))
        pygame.display.flip()
        self.sounds = Sounds()
        self.music = Music(self.sounds)
        self.records = records.load()
        self.mode = "classique"
        self.size_index = SIZES.index(DEFAULT_SIZE)
        self.state = TitleState(self)

    # --- Paysage ou portrait ----------------------------------------------------
    def set_layout(self, portrait, ratio=None):
        """Range le jeu en paysage ou en portrait, et refait la fenêtre à la bonne taille."""
        E.set(portrait, E.ratio if ratio is None else ratio)
        self.screen = pygame.display.set_mode(E.size, self.flags)
        if self.state:
            self.state.relayout()

    def check_orientation(self):
        """Sur téléphone : regarde si l'écran est en largeur ou en hauteur, et suit le mouvement."""
        if not IS_ANDROID:
            return
        w, h = pygame.display.get_window_size()
        if w <= 0 or h <= 0:
            return
        portrait = h > w
        ratio = max(w, h) / min(w, h)
        if portrait != E.portrait or abs(ratio - E.ratio) > 0.01:
            self.set_layout(portrait, ratio)

    def toggle_orientation(self):
        """Touche F12 (sur ordinateur) : essayer la disposition portrait sans téléphone."""
        self.set_layout(not E.portrait, 2.0 if not E.portrait else WIN_W / WIN_H)

    @property
    def size(self):
        return SIZES[self.size_index]

    def switch(self, state):
        if self.state:
            self.state.leave()
        self.state = state

    def quit(self):
        if self.state:
            self.state.leave()
        pygame.quit()
        sys.exit()

    def run(self):
        while True:
            dt = self.clock.tick(FPS)
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.quit()
                if event.type in BACKGROUND_EVENTS:
                    self.state.background()
                    continue
                if event.type in RESIZE_EVENTS:
                    self.check_orientation()
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_F12:
                    self.toggle_orientation()
                    continue
                if event.type == pygame.KEYDOWN and event.key == pygame.K_AC_BACK:
                    # Bouton "retour" d'Android : il fait comme la touche Échap
                    event = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_ESCAPE, mod=0,
                                               unicode="", scancode=0)
                self.state.handle(event)
            self.state.update(dt)
            self.state.draw(self.screen)
            pygame.display.flip()


def main():
    App().run()
