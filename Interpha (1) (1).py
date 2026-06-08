import tkinter as tk
import math, random, subprocess, os, sys
import database as db

# ── Pygame pour musique + manette
try:
    import pygame
    pygame.init()
    pygame.mixer.init()
    pygame.joystick.init()
    PYGAME_OK = True
except ImportError:
    PYGAME_OK = False

# ─────────────────────────────────────────────
#  CONFIGURATION
# ─────────────────────────────────────────────
DOSSIER  = os.path.dirname(os.path.abspath(__file__))
MUSIQUE  = os.path.join(DOSSIER, "bbb.mp3")
MUSIQUE2 = os.path.join(DOSSIER, "ccc.mp3")
MISSION1 = os.path.join(DOSSIER, "mission1.py")
MISSION2 = os.path.join(DOSSIER, "mission2.py")
SECOURS  = os.path.join(DOSSIER, "secours.py")
INSCRIPT = os.path.join(DOSSIER, "inscript.py")

BG          = "#010814"
NAVY        = "#050d2e"
BLUE        = "#0f2a8a"
BLUE_MID    = "#1a4acc"
BLUE_LIGHT  = "#3a6fd8"
BLUE_GLOW   = "#5aacff"
BLUE_BRIGHT = "#88ccff"
CYAN        = "#00e5ff"
CYAN_DIM    = "#009acc"
WHITE       = "#ffffff"
WHITE_DIM   = "#bdd4f0"
GOLD        = "#f0c040"
RED         = "#dd2233"
ORANGE      = "#ff7722"



# ─────────────────────────────────────────────
#  AVATARS DISPONIBLES
# ─────────────────────────────────────────────
AVATARS = [
    ("✈","PILOTE"),   ("⭐","ÉTOILE"),   ("🛩","AVION"),
    ("🚩","DRAPEAU"), ("⚡","ÉCLAIR"),   ("👑","COURONNE"),
    ("🛡","BOUCLIER"),("🔥","FEU"),      ("🦅","AIGLE"),
    ("🎯","CIBLE"),   ("💎","DIAMANT"),  ("🚀","FUSÉE"),
    ("🏆","TROPHÉE"), ("⚔","ÉPÉE"),     ("🌟","GLOIRE"),
    ("🦁","LION"),    ("🐉","DRAGON"),   ("☄","COMÈTE"),
    ("🎖","MÉDAILLE"),("🌙","LUNE"),
]

# ─────────────────────────────────────────────
#  FENETRE
# ─────────────────────────────────────────────
root = tk.Tk()
root.title("EIGSICA FLIGHT SIMULATOR")
root.configure(bg=BG)
root.state("zoomed")
root.update()
W = root.winfo_width()
H = root.winfo_height()

canvas = tk.Canvas(root, width=W, height=H, bg=BG, highlightthickness=0)
canvas.pack(fill="both", expand=True)
root.focus_set()

# ─────────────────────────────────────────────
#  MUSIQUE
# ─────────────────────────────────────────────
def start_music():
    if not PYGAME_OK:
        return
    try:
        pygame.mixer.music.load(MUSIQUE)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"⚠️ Musique : {e}")


def switch_music(fichier):
    """Change la musique en cours avec fondu."""
    if not PYGAME_OK:
        return
    try:
        pygame.mixer.music.fadeout(500)
        root.after(500, lambda: _play_music(fichier))
    except Exception as e:
        print(f"⚠️ Switch musique : {e}")

def _play_music(fichier):
    try:
        pygame.mixer.music.load(fichier)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"⚠️ Play musique : {e}")

# ─────────────────────────────────────────────
#  UTILITAIRES
# ─────────────────────────────────────────────
def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def lerp_color(c1, c2, t):
    r1,g1,b1 = hex_to_rgb(c1)
    r2,g2,b2 = hex_to_rgb(c2)
    return f"#{int(r1+(r2-r1)*t):02x}{int(g1+(g2-g1)*t):02x}{int(b1+(b2-b1)*t):02x}"

# ─────────────────────────────────────────────
#  ÉLÉMENTS VISUELS COMMUNS
# ─────────────────────────────────────────────
star_data = []
random.seed(42)

def draw_background():
    for i in range(80):
        t = i / 80
        c = lerp_color("#010408", "#040f30", t * 0.8)
        y0 = int(i * H / 80)
        y1 = int((i+1) * H / 80) + 1
        canvas.create_rectangle(0, y0, W, y1, fill=c, outline="")

def draw_stars():
    star_data.clear()
    random.seed(42)
    for i in range(200):
        x   = random.randint(0, W)
        y   = random.randint(0, int(H * 0.6))
        r   = random.choice([1, 1, 1, 2, 2])
        col = random.choice([WHITE_DIM, "#7799bb", "#aac8ee", WHITE, CYAN_DIM])
        tag = f"star_{i}"
        canvas.create_oval(x-r, y-r, x+r, y+r, fill=col, outline="", tags=tag)
        star_data.append(tag)

def draw_horizon():
    hy = int(H * 0.58)
    for i in range(50):
        t = i / 50
        c = lerp_color("#030c1a", "#010408", t)
        canvas.create_rectangle(0, hy+i*6, W, hy+(i+1)*6+1, fill=c, outline="")
    canvas.create_line(0, hy+2, W, hy+2, fill=BLUE,       width=3)
    canvas.create_line(0, hy,   W, hy,   fill=BLUE_LIGHT, width=1)
    canvas.create_line(0, hy-1, W, hy-1, fill=CYAN_DIM,   width=1)
    vp_x = W // 2
    for i in range(-12, 13):
        canvas.create_line(vp_x+i*80, hy, vp_x+i*400, H+60, fill=BLUE_MID, width=1)
    for j in range(1, 8):
        t     = (j/8)**1.6
        y_ln  = hy + int((H-hy+60)*t)
        x_spr = int(380*(j/8)**0.8)
        canvas.create_line(vp_x-x_spr, y_ln, vp_x+x_spr, y_ln, fill=BLUE, width=1)
    for gw in range(6, 0, -1):
        c = lerp_color(BG, CYAN, gw/6*0.35)
        canvas.create_line(W//2-300, hy, W//2+300, hy, fill=c, width=gw)

def draw_crt():
    pass  # Effet CRT désactivé

def draw_corners():
    for (x1,y1),(x2,y2) in [
        [(15,15),(45,15)], [(15,15),(15,45)],
        [(W-15,15),(W-45,15)], [(W-15,15),(W-15,45)],
        [(15,H-15),(45,H-15)], [(15,H-15),(15,H-45)],
        [(W-15,H-15),(W-45,H-15)], [(W-15,H-15),(W-15,H-45)],
    ]:
        canvas.create_line(x1,y1,x2,y2, fill=GOLD, width=2)

def draw_corner_labels():
    canvas.create_text(50,  20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50,20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,  H-18, text="B737-800 · EIGSICA", anchor="w", font=("Courier",8),        fill=RED)
    canvas.create_text(W-50,H-18, text="PS4 READY · 2025",  anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)

def draw_separator(y_pos):
    canvas.create_line(W//2-260, y_pos, W//2-10, y_pos, fill=GOLD, width=1)
    canvas.create_polygon(W//2-8,y_pos-4, W//2,y_pos-8, W//2+8,y_pos-4, W//2,y_pos, fill=GOLD)
    canvas.create_polygon(W//2-8,y_pos+4, W//2,y_pos+8, W//2+8,y_pos+4, W//2,y_pos, fill=GOLD)
    canvas.create_line(W//2+10, y_pos, W//2+260, y_pos, fill=GOLD, width=1)

def draw_dev_badge(y_top):
    bx1, bx2 = W//2-210, W//2+210
    by1, by2 = y_top, y_top+28
    canvas.create_rectangle(bx1, by1, bx2, by2, fill="#0a0820", outline=GOLD, width=2)
    for cx_, cy_ in [(bx1,by1),(bx2,by1),(bx1,by2),(bx2,by2)]:
        canvas.create_rectangle(cx_-3,cy_-3,cx_+3,cy_+3, fill=GOLD, outline="")
    canvas.create_text(W//2, by1+14, text="DEVELOPED BY KONATE CHECK",
                       font=("Courier",12,"bold"), fill=GOLD)

# ─────────────────────────────────────────────
#  RADAR ANIMÉ
# ─────────────────────────────────────────────
radar_angle = [0]
radar_dots  = [(random.uniform(0.2,0.85), random.uniform(0,360)) for _ in range(5)]
radar_running = [False]

def draw_radar_base(rx, ry, rr):
    canvas.create_oval(rx-rr,ry-rr,rx+rr,ry+rr, fill="#010c18", outline=CYAN_DIM, width=1, tags="radar_bg")
    for cr in [rr//4, rr//2, rr*3//4, rr]:
        canvas.create_oval(rx-cr,ry-cr,rx+cr,ry+cr, fill="", outline=BLUE, width=1, tags="radar_bg")
    canvas.create_line(rx-rr,ry,rx+rr,ry, fill=BLUE, width=1, tags="radar_bg")
    canvas.create_line(rx,ry-rr,rx,ry+rr, fill=BLUE, width=1, tags="radar_bg")
    canvas.create_text(rx, ry+rr+10, text="RADAR · CDG", font=("Courier",7), fill=CYAN_DIM, tags="radar_bg")

def animate_radar():
    if not radar_running[0]:
        return
    rx, ry, rr = W-80, H-80, 60
    canvas.delete("radar_sweep")
    a = radar_angle[0]
    for sw in range(40,0,-5):
        c = lerp_color(BG, CYAN, (1-sw/40)*0.55)
        canvas.create_arc(rx-rr,ry-rr,rx+rr,ry+rr,
                          start=a-sw, extent=5,
                          fill=c, outline="", style="pie", tags="radar_sweep")
    rad = math.radians(a)
    canvas.create_line(rx, ry, rx+math.cos(rad)*rr, ry-math.sin(rad)*rr,
                       fill=CYAN, width=2, tags="radar_sweep")
    for dist,ang in radar_dots:
        da   = math.radians(ang)
        diff = abs((ang-a)%360)
        if diff < 40:
            dc = lerp_color(BLUE_MID, CYAN, 1-diff/40)
            canvas.create_oval(
                rx+math.cos(da)*rr*dist-2, ry-math.sin(da)*rr*dist-2,
                rx+math.cos(da)*rr*dist+2, ry-math.sin(da)*rr*dist+2,
                fill=dc, outline="", tags="radar_sweep")
    radar_angle[0] = (a+2)%360
    root.after(30, animate_radar)


# ─────────────────────────────────────────────
#  ALTIMÈTRE ANIMÉ (coin bas-gauche)
# ─────────────────────────────────────────────
instrument_val  = [0]
alti_running    = [False]

def draw_alti_base():
    ix, iy, r = 110, H-110, 70
    canvas.create_oval(ix-r, iy-r, ix+r, iy+r,
                       fill="#010c18", outline=BLUE_LIGHT, width=1, tags="alti_bg")
    for deg in range(0, 360, 30):
        rad = math.radians(deg)
        x1  = ix + math.cos(rad)*(r-12)
        y1  = iy - math.sin(rad)*(r-12)
        x2  = ix + math.cos(rad)*(r-4)
        y2  = iy - math.sin(rad)*(r-4)
        canvas.create_line(x1,y1,x2,y2, fill=BLUE_LIGHT, width=1, tags="alti_bg")
    canvas.create_arc(ix-r+4, iy-r+4, ix+r-4, iy+r-4,
                      start=20, extent=50,
                      fill="", outline=RED, width=2, style="arc", tags="alti_bg")
    canvas.create_text(ix, iy+r+12, text="ALT · FT",
                       font=("Courier",8), fill=CYAN_DIM, tags="alti_bg")
    canvas.create_text(ix, iy-r-10, text="◈ ALTIMÈTRE",
                       font=("Courier",7,"bold"), fill=GOLD, tags="alti_bg")

def animate_alti():
    if not alti_running[0]:
        return
    ix, iy, r = 110, H-110, 70
    canvas.delete("alti_needle")
    v   = instrument_val[0]
    rad = math.radians(v)
    nx  = ix + math.cos(rad)*(r-15)
    ny  = iy - math.sin(rad)*(r-15)
    canvas.create_line(ix, iy, nx, ny, fill=CYAN, width=2, tags="alti_needle")
    canvas.create_oval(ix-4, iy-4, ix+4, iy+4,
                       fill=BLUE_GLOW, outline="", tags="alti_needle")
    alt = int((math.sin(math.radians(v*2))+1)*15000)
    canvas.create_text(ix, iy+20, text=f"{alt:,} ft",
                       font=("Courier",8,"bold"), fill=WHITE_DIM, tags="alti_needle")
    instrument_val[0] = (v+1.5)%360
    root.after(30, animate_alti)

# ─────────────────────────────────────────────
#  PARTICULES
# ─────────────────────────────────────────────
particles = [{'x': random.randint(0,W), 'y': random.randint(int(H*0.05),int(H*0.55)),
              'speed': random.uniform(0.5,2.5), 'length': random.randint(10,50),
              'color': random.choice([BLUE_LIGHT, CYAN_DIM, WHITE_DIM])} for _ in range(30)]
particles_running = [False]

def animate_particles():
    if not particles_running[0]:
        return
    canvas.delete("particle")
    for p in particles:
        p['x'] -= p['speed']
        if p['x'] + p['length'] < 0:
            p['x'] = W + random.randint(0,60)
            p['y'] = random.randint(int(H*0.05), int(H*0.55))
        canvas.create_line(p['x'], p['y'], p['x']+p['length'], p['y'],
                           fill=p['color'], width=1, tags="particle")
    root.after(30, animate_particles)

# ─────────────────────────────────────────────
#  SCINTILLEMENT ÉTOILES
# ─────────────────────────────────────────────
twinkle_running = [False]

def twinkle_stars():
    if not twinkle_running[0]:
        return
    for _ in range(4):
        if star_data:
            tag = random.choice(star_data)
            col = random.choice([WHITE, CYAN_DIM, WHITE_DIM, BLUE_BRIGHT])
            try:
                canvas.itemconfig(tag, fill=col)
            except:
                pass
    root.after(130, twinkle_stars)

# ─────────────────────────────────────────────
#  AVION
# ─────────────────────────────────────────────
def draw_plane(cx, cy, scale=1.0):
    s = scale
    def pt(dx, dy): return cx+dx*s, cy+dy*s
    canvas.create_oval(cx-110*s, cy+55*s, cx+110*s, cy+75*s, fill="#050d22", outline="")
    canvas.create_polygon([pt(-110,-8),pt(-60,-14),pt(40,-14),pt(78,-8),
                           pt(78,8),pt(40,14),pt(-60,14),pt(-110,8)],
                          fill=WHITE, outline=BLUE_LIGHT, width=1)
    nose = []
    for ang in range(-90,91,8):
        r = math.radians(ang)
        nose.append((cx+s*(78+26*math.cos(r)), cy+s*(8*math.sin(r))))
    canvas.create_polygon(nose, fill=WHITE, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(58,-8),pt(78,-5),pt(78,5),pt(58,8)],
                          fill=BLUE_GLOW, outline=CYAN_DIM, width=1)
    canvas.create_polygon([pt(-22,-14),pt(32,-14),pt(12,-70),pt(-42,-70),pt(-60,-30),pt(-22,-14)],
                          fill=WHITE_DIM, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(12,-70),pt(17,-70),pt(15,-80),pt(10,-78)],
                          fill=WHITE, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(-22,14),pt(32,14),pt(12,70),pt(-42,70),pt(-60,30),pt(-22,14)],
                          fill=WHITE_DIM, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(12,70),pt(17,70),pt(15,80),pt(10,78)],
                          fill=WHITE, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(-96,-8),pt(-70,-8),pt(-75,-36),pt(-99,-36)],
                          fill=WHITE_DIM, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(-96,8),pt(-70,8),pt(-75,36),pt(-99,36)],
                          fill=WHITE_DIM, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(-110,-8),pt(-88,-8),pt(-75,-48),pt(-107,-48)],
                          fill=WHITE, outline=BLUE_LIGHT, width=1)
    canvas.create_polygon([pt(-110,-3),pt(78,-3),pt(78,4),pt(-110,4)], fill=RED, outline="")
    canvas.create_polygon([pt(-110,-5),pt(78,-5),pt(78,-3),pt(-110,-3)], fill=GOLD, outline="")
    for hx in range(-42,55,15):
        ox, oy = pt(hx,-8)
        canvas.create_oval(ox-4,oy-3,ox+4,oy+3, fill=BLUE_GLOW, outline=CYAN_DIM, width=1)
    for side in [-52,52]:
        for ex in [-12,-36]:
            ex1,ey1 = pt(ex,side); ex2,_ = pt(ex+22,side)
            canvas.create_rectangle(ex1,ey1-6,ex2,ey1+6, fill="#1a2a44", outline=BLUE_LIGHT, width=1)
            canvas.create_oval(ex2-3,ey1-4,ex2+4,ey1+4, fill=ORANGE, outline=RED, width=1)
    canvas.create_polygon([pt(70,-6),pt(94,-4),pt(94,4),pt(70,6)], fill=ORANGE, outline=RED, width=1)
    canvas.create_text(*pt(-18,0), text="EIGSICA", font=("Courier",int(7*s),"bold"), fill=NAVY)

# ─────────────────────────────────────────────
#  MANETTE PS4
# ─────────────────────────────────────────────
joystick     = [None]
js_cooldown  = [0]
js_active    = [0]   # compteur de génération — invalide les anciens polls


def new_js_gen():
    """Incrémente la génération — invalide tous les anciens polls manette."""
    js_active[0] += 1
    return js_active[0]

def js_still_valid(gen):
    """Retourne True si ce poll est encore la version active."""
    return gen == js_active[0]

def init_joystick():
    if not PYGAME_OK:
        return
    if pygame.joystick.get_count() > 0:
        j = pygame.joystick.Joystick(0)
        j.init()
        joystick[0] = j
        print(f"🎮 {j.get_name()}")
    else:
        print("⚠️ Aucune manette")

# ═══════════════════════════════════════════════════════════════
#
#   ÉCRAN 1 — MENU D'ENTRÉE
#
# ═══════════════════════════════════════════════════════════════
menu_ready   = [False]
menu_btn_delay = [0]

def show_menu():
    # Arrêter les animations de l'écran précédent
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False
    canvas.delete("all")

    # ── Fond
    draw_background()
    draw_stars()
    draw_horizon()
    draw_corners()
    draw_corner_labels()

    # ── Séparateur + titres
    draw_separator(115)

    title_id = canvas.create_text(W//2, 82, text="",
                                   font=("Courier",26,"bold"), fill=WHITE)
    draw_dev_badge(120)
    canvas.create_text(W//2, 158, text="v2.0 · BOEING 737 · CDG LFPG",
                       font=("Courier",9), fill=BLUE_LIGHT)

    # ── Avion
    draw_plane(W//2, int(H*0.58)-25, scale=1.05)

    # ── Radar + Altimètre
    draw_radar_base(W-80, H-80, 60)
    draw_alti_base()

    # ── Bouton commencer
    btn_y = H - 48
    bx1, bx2 = W//2-180, W//2+180
    by1, by2 = btn_y-18, btn_y+18
    click_btn     = canvas.create_rectangle(bx1,by1,bx2,by2, fill=NAVY, outline=CYAN, width=1, tags="mbtn")
    click_btn_txt = canvas.create_text(W//2, btn_y, text="▶  COMMENCER  ◀",
                                        font=("Courier",12,"bold"), fill=CYAN, tags="mbtn")
    press_id = canvas.create_text(W//2, btn_y-32, text="",
                                   font=("Courier",10,"bold"), fill=CYAN)

    # ── Animations
    radar_running[0]     = True
    particles_running[0] = True
    twinkle_running[0]   = True
    alti_running[0]      = True
    root.after(30,  animate_radar)
    root.after(30,  animate_particles)
    root.after(30,  animate_alti)
    root.after(500, twinkle_stars)

    # ── Typewriter
    TITLE    = "EIGSICA FLIGHT SIMULATOR"
    typed    = [""]
    phase    = ["writing"]
    cur_vis  = [True]

    def blink():
        cur_vis[0] = not cur_vis[0]
        cur = "█" if cur_vis[0] else " "
        canvas.itemconfig(title_id, text=typed[0] + (cur if phase[0]=="writing" else ""))
        root.after(500, blink)

    def type_it(i=0):
        if i <= len(TITLE):
            typed[0] = TITLE[:i]
            canvas.itemconfig(title_id, text=typed[0])
            root.after(random.randint(50,110), lambda: type_it(i+1))
        else:
            phase[0] = "done"
            root.after(600, show_press)

    def show_press():
        menu_ready[0] = True
        _blink_press()

    blink_state = [False]
    def _blink_press():
        blink_state[0] = not blink_state[0]
        canvas.itemconfig(press_id,
                          text="[ ENTRÉE  OU  ✕ PS4  POUR  CONTINUER ]" if blink_state[0] else "",
                          fill=CYAN if blink_state[0] else BLUE_LIGHT)
        root.after(650, _blink_press)

    # Hover bouton souris
    def on_hover(e):
        canvas.itemconfig(click_btn, fill=CYAN_DIM)
        canvas.itemconfig(click_btn_txt, fill=WHITE)
    def on_leave(e):
        canvas.itemconfig(click_btn, fill=NAVY)
        canvas.itemconfig(click_btn_txt, fill=CYAN)

    canvas.tag_bind("mbtn", "<Enter>",    on_hover)
    canvas.tag_bind("mbtn", "<Leave>",    on_leave)
    canvas.tag_bind("mbtn", "<Button-1>", lambda e: go_to_connexion())

    root.bind("<Return>", lambda e: go_to_connexion())
    root.bind("<Escape>", lambda e: root.destroy())

    root.after(400, lambda: type_it(0))
    root.after(300, blink)

    # Poll manette écran menu
    _gen_menu = new_js_gen()
    def poll_menu(gen=_gen_menu):
        if not js_still_valid(gen):
            return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_menu(gen))
            return
        try:
            pygame.event.pump()
            j = joystick[0]
            if menu_ready[0] and menu_btn_delay[0] <= 0:
                if j.get_button(0):  # Croix X
                    menu_btn_delay[0] = 20
                    go_to_connexion()
            if menu_btn_delay[0] > 0:
                menu_btn_delay[0] -= 1
        except Exception as e:
            print(f"⚠️ {e}")
        if js_still_valid(gen):
            root.after(30, lambda: poll_menu(gen))

    root.after(500, lambda: poll_menu(_gen_menu))

# ═══════════════════════════════════════════════════════════════
#
#   TRANSITION — fondu entre les deux écrans
#
# ═══════════════════════════════════════════════════════════════
transitioning = [False]

def go_to_connexion():
    if transitioning[0]:
        return
    transitioning[0] = True

    # Désactiver bindings menu
    root.unbind("<Return>")
    canvas.tag_unbind("mbtn", "<Button-1>")

    # Arrêter animations
    radar_running[0]     = False
    particles_running[0] = False
    alti_running[0]      = False

    # Écran de transition
    canvas.delete("all")
    canvas.create_rectangle(0, 0, W, H, fill=BG, outline="")
    canvas.create_text(W//2, H//2-40, text="✈  EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",20,"bold"), fill=CYAN)
    canvas.create_text(W//2, H//2+5,  text="CONNEXION EN COURS...",
                       font=("Courier",13), fill=BLUE_GLOW)

    def progress(step=0):
        if step > 25:
            root.after(150, show_connexion)
            return
        canvas.delete("prog")
        bw = 340; bx = W//2-bw//2; by = H//2+50
        canvas.create_rectangle(bx,by,bx+bw,by+14, fill="#050d22", outline=BLUE_LIGHT, tags="prog")
        fw = int(bw*step/25)
        if fw > 0:
            canvas.create_rectangle(bx,by,bx+fw,by+14, fill=CYAN_DIM, outline="", tags="prog")
        canvas.create_text(W//2, by+24, text=f"{int(step/25*100)}%",
                           font=("Courier",8), fill=BLUE_GLOW, tags="prog")
        root.after(50, lambda: progress(step+1))

    root.after(200, progress)

# ═══════════════════════════════════════════════════════════════
#
#   ÉCRAN 2 — CONNEXION PILOTE
#
# ═══════════════════════════════════════════════════════════════
selected_btn  = [0]
conn_launched = [False]
BTN_COUNT     = 3
AXIS_Y        = 1
DPAD_UP       = 11
DPAD_DOWN     = 12

conn_widgets = []   # (outer, inner, btn)
hover_states = [False, False, False]

buttons_cfg = [
    ("✈  LOG IN",              None,    0),
    ("?  J'AI OUBLIÉ MON ID",  SECOURS, 1),
    ("✚  INSCRIPTION",          INSCRIPT,2),
]

def show_connexion():
    global conn_widgets, hover_states
    conn_widgets  = []
    hover_states  = [False, False, False]
    selected_btn[0]  = 0
    conn_launched[0] = False
    transitioning[0] = False

    # Arrêter anciennes animations
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False
    canvas.delete("all")

    # ── Fond
    draw_background()
    draw_stars()
    draw_horizon()
    draw_corners()
    draw_corner_labels()

    # ── En-tête
    canvas.create_text(W//2, 42, text="EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",22,"bold"), fill=WHITE)
    draw_separator(68)
    canvas.create_text(W//2, 88, text="◈  CONNEXION PILOTE  ◈",
                       font=("Courier",15,"bold"), fill=CYAN)
    draw_dev_badge(103)

    # ── Radar + Altimètre
    draw_radar_base(W-80, H-80, 60)
    draw_alti_base()

    # ── Label champ ID
    canvas.create_text(W//2, 220, text="ENTREZ VOTRE  ID  PILOTE",
                       font=("Courier",12,"bold"), fill=WHITE_DIM)
    canvas.create_text(W//2, 238, text="▼", font=("Courier",10), fill=CYAN_DIM)

    # ── Aide PS4
    canvas.create_text(W//2, H-15,
                       text="↑↓ Naviguer  ·  ✕ Confirmer  ·  Analogique gauche",
                       font=("Courier",8), fill=BLUE_LIGHT)

    # ── Champ ID Pilote (Tkinter par-dessus canvas)
    entry_frame = tk.Frame(root, bg=GOLD, bd=2)
    entry_frame.place(x=W//2-190, y=248, width=380, height=46)
    entry_inner = tk.Frame(entry_frame, bg="#050d22")
    entry_inner.pack(fill="both", expand=True, padx=2, pady=2)
    id_var   = tk.StringVar()
    id_entry = tk.Entry(entry_inner, textvariable=id_var,
                        font=("Courier",16,"bold"), bg="#050d22", fg=CYAN,
                        insertbackground=GOLD, relief="flat", justify="center")
    id_entry.pack(fill="both", expand=True, padx=8)

    # ── 3 Boutons Tkinter
    rely_y = [316, 376, 436]
    for txt, _, idx in buttons_cfg:
        outer = tk.Frame(root, bg=CYAN_DIM, bd=1)
        outer.place(x=W//2-190, y=rely_y[idx], width=380, height=42)
        inner = tk.Frame(outer, bg=NAVY)
        inner.pack(fill="both", expand=True, padx=1, pady=1)
        btn = tk.Button(inner, text=txt, font=("Courier",12,"bold"),
                        bg=NAVY, fg=CYAN, activebackground=CYAN_DIM,
                        activeforeground=WHITE, relief="flat", cursor="hand2",
                        command=lambda i=idx: launch_from_connexion(i))
        btn.pack(fill="both", expand=True)
        btn.bind("<Enter>", lambda e, i=idx: on_hover_conn(i, True))
        btn.bind("<Leave>", lambda e, i=idx: on_hover_conn(i, False))
        conn_widgets.append((outer, inner, btn))

    def refresh():
        for i,(outer,inner,btn) in enumerate(conn_widgets):
            if i == selected_btn[0]:
                outer.config(bg=GOLD); inner.config(bg="#0a1f4a"); btn.config(bg="#0a1f4a", fg=GOLD)
            elif hover_states[i]:
                outer.config(bg=CYAN); inner.config(bg=CYAN_DIM); btn.config(bg=CYAN_DIM, fg=WHITE)
            else:
                outer.config(bg=CYAN_DIM); inner.config(bg=NAVY); btn.config(bg=NAVY, fg=CYAN)

    def on_hover_conn(i, entering):
        hover_states[i] = entering
        refresh()

    def nav_up(event=None):
        selected_btn[0] = (selected_btn[0]-1) % BTN_COUNT
        refresh()

    def nav_down(event=None):
        selected_btn[0] = (selected_btn[0]+1) % BTN_COUNT
        refresh()

    refresh()

    # Bindings clavier
    root.bind("<Up>",     nav_up)
    root.bind("<Down>",   nav_down)
    root.bind("<Return>", lambda e: launch_from_connexion(selected_btn[0]))
    root.bind("<Escape>", lambda e: root.destroy())
    root.bind("<Tab>",    lambda e: id_entry.focus_set())

    id_entry.focus_set()

    # ── Animations
    radar_running[0]     = True
    particles_running[0] = True
    twinkle_running[0]   = True
    alti_running[0]      = True
    root.after(30,  animate_radar)
    root.after(30,  animate_particles)
    root.after(30,  animate_alti)
    root.after(500, twinkle_stars)

    # Poll manette écran connexion
    _gen_conn = new_js_gen()
    def poll_conn(gen=_gen_conn):
        if not js_still_valid(gen):
            return
        if conn_launched[0]:
            return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_conn(gen))
            return
        try:
            pygame.event.pump()
            j = joystick[0]
            if js_cooldown[0] > 0:
                js_cooldown[0] -= 1
            else:
                axis_y = j.get_axis(AXIS_Y) if j.get_numaxes() > AXIS_Y else 0
                moved  = False
                if axis_y < -0.5 or (j.get_numbuttons() > DPAD_UP   and j.get_button(DPAD_UP)):
                    nav_up(); moved = True
                elif axis_y > 0.5 or (j.get_numbuttons() > DPAD_DOWN and j.get_button(DPAD_DOWN)):
                    nav_down(); moved = True
                if moved:
                    js_cooldown[0] = 15
                if j.get_button(0):  # Croix X → confirmer
                    launch_from_connexion(selected_btn[0])
        except Exception as e:
            print(f"⚠️ {e}")
        if js_still_valid(gen):
            root.after(30, lambda: poll_conn(gen))

    root.after(300, lambda: poll_conn(_gen_conn))


# ═══════════════════════════════════════════════════════════════
#
#   ÉCRAN INSCRIPTION — NOM · PRÉNOM · AVATAR
#
# ═══════════════════════════════════════════════════════════════
insc_launched = [False]

def show_inscription():
    global conn_widgets, hover_states
    insc_launched[0] = False

    # ── Arrêter animations
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False

    # ── Effacer canvas + widgets
    canvas.delete("all")
    for w in root.winfo_children():
        if isinstance(w, (tk.Frame, tk.Entry)):
            try: w.place_forget()
            except: pass

    root.unbind("<Return>")
    root.unbind("<Up>")
    root.unbind("<Down>")
    root.unbind("<Tab>")

    # ── Fond commun
    draw_background()
    draw_stars()
    draw_horizon()
    draw_corners()

    # ── Infos coins
    canvas.create_text(50,   20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, 20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,   H-18, text="B737-800 · EIGSICA", anchor="w", font=("Courier",8),        fill=RED)
    canvas.create_text(W-50, H-18, text="NEW PILOT · 2025",  anchor="e", font=("Courier",8),        fill=GOLD)

    # ── Titre
    canvas.create_text(W//2, 42, text="EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",22,"bold"), fill=WHITE)
    draw_separator(68)
    canvas.create_text(W//2, 88, text="◈  ENREGISTREMENT PILOTE  ◈",
                       font=("Courier",15,"bold"), fill=CYAN)
    draw_dev_badge(103)

    # ── Radar
    draw_radar_base(W-80, H-80, 60)

    # ─────────────────────────────────────────────
    #  VARIABLES ÉTAT
    # ─────────────────────────────────────────────
    sel_avatar  = [0]          # index dans AVATARS
    avatar_btns = []           # liste des labels avatar
    nom_var     = tk.StringVar()
    prenom_var  = tk.StringVar()
    done        = [False]

    # ─────────────────────────────────────────────
    #  CADRE PRINCIPAL (centré)
    # ─────────────────────────────────────────────
    card_bg = "#050d22"
    card = tk.Frame(root, bg=card_bg,
                    highlightbackground=GOLD, highlightthickness=2)
    card.place(relx=0.5, rely=0.56, anchor="center")

    # ── Titre carte
    tk.Label(card, text="CRÉER VOTRE PROFIL PILOTE",
             font=("Courier",14,"bold"), bg=card_bg, fg=WHITE,
             pady=8).grid(row=0, column=0, columnspan=3, pady=(12,0))
    tk.Label(card, text="Renseignez vos informations pour rejoindre la flotte EIGSICA",
             font=("Courier",9), bg=card_bg, fg=BLUE_GLOW
             ).grid(row=1, column=0, columnspan=3, pady=(0,8))

    # Séparateur
    tk.Frame(card, bg=GOLD, height=1, width=700
             ).grid(row=2, column=0, columnspan=3, pady=(0,12))

    # ─────────────────────────────────────────────
    #  COLONNE GAUCHE — NOM + PRÉNOM
    # ─────────────────────────────────────────────
    left = tk.Frame(card, bg=card_bg)
    left.grid(row=3, column=0, padx=20, pady=0, sticky="n")

    def make_field(parent, label_txt, var, row_n):
        tk.Label(parent, text=label_txt, font=("Courier",10,"bold"),
                 bg=card_bg, fg=WHITE_DIM, anchor="w"
                 ).grid(row=row_n*2, column=0, sticky="w", pady=(10,2))
        frame_e = tk.Frame(parent, bg=GOLD, bd=0)
        frame_e.grid(row=row_n*2+1, column=0, sticky="ew")
        inner_e = tk.Frame(frame_e, bg="#0a1428")
        inner_e.pack(fill="both", expand=True, padx=2, pady=2)
        entry = tk.Entry(inner_e, textvariable=var,
                         font=("Courier",15,"bold"),
                         bg="#0a1428", fg=CYAN,
                         insertbackground=GOLD,
                         relief="flat", justify="center", width=22)
        entry.pack(fill="both", padx=8, pady=6)
        entry.bind("<FocusIn>",  lambda e: frame_e.config(bg=CYAN))
        entry.bind("<FocusOut>", lambda e: frame_e.config(bg=GOLD))
        return entry

    nom_entry    = make_field(left, "◈  NOM DU PILOTE",    nom_var,    0)
    prenom_entry = make_field(left, "◈  PRÉNOM DU PILOTE", prenom_var, 1)

    # Aperçu avatar (sous les champs)
    tk.Frame(left, bg=GOLD, height=1, width=320
             ).grid(row=4, column=0, pady=(16,8))

    preview_frame = tk.Frame(left, bg="#0a1020",
                              highlightbackground=GOLD, highlightthickness=2)
    preview_frame.grid(row=5, column=0)
    preview_icon = tk.Label(preview_frame, text=AVATARS[0][0],
                             font=("Segoe UI Emoji",36),
                             bg="#0a1020", fg=GOLD, width=4, pady=6)
    preview_icon.pack()
    preview_lbl = tk.Label(preview_frame,
                            text=f"BADGE : {AVATARS[0][1]}",
                            font=("Courier",9,"bold"),
                            bg="#0a1020", fg=GOLD)
    preview_lbl.pack(pady=(0,6))

    # ─────────────────────────────────────────────
    #  SÉPARATEUR VERTICAL
    # ─────────────────────────────────────────────
    tk.Frame(card, bg=BLUE_MID, width=1, height=360
             ).grid(row=3, column=1, padx=16, pady=8, sticky="ns")

    # ─────────────────────────────────────────────
    #  COLONNE DROITE — GRILLE AVATARS
    # ─────────────────────────────────────────────
    right = tk.Frame(card, bg=card_bg)
    right.grid(row=3, column=2, padx=20, pady=0, sticky="n")

    tk.Label(right, text="◈  CHOISISSEZ VOTRE AVATAR",
             font=("Courier",10,"bold"), bg=card_bg, fg=WHITE_DIM
             ).grid(row=0, column=0, columnspan=10, sticky="w", pady=(10,8))

    def refresh_avatars():
        for i, btn in enumerate(avatar_btns):
            if i == sel_avatar[0]:
                btn.config(bg="#0a2a4a", highlightbackground=GOLD,
                           highlightthickness=2, fg=GOLD)
            else:
                btn.config(bg="#0a1020", highlightbackground="#1a3060",
                           highlightthickness=1, fg=WHITE_DIM)

    def select_avatar(idx):
        sel_avatar[0] = idx % len(AVATARS)
        preview_icon.config(text=AVATARS[sel_avatar[0]][0])
        preview_lbl.config(text=f"BADGE : {AVATARS[sel_avatar[0]][1]}")
        refresh_avatars()

    avatar_grid = tk.Frame(right, bg=card_bg)
    avatar_grid.grid(row=1, column=0, columnspan=10)

    for i, (icon, label) in enumerate(AVATARS):
        r, c = divmod(i, 10)
        btn = tk.Label(avatar_grid, text=icon,
                       font=("Segoe UI Emoji",20),
                       bg="#0a1020", fg=WHITE_DIM,
                       width=3, pady=4,
                       highlightbackground="#1a3060",
                       highlightthickness=1,
                       cursor="hand2")
        btn.grid(row=r, column=c, padx=3, pady=3)
        avatar_btns.append(btn)
        btn.bind("<Button-1>", lambda e, idx=i: select_avatar(idx))
        btn.bind("<Enter>",    lambda e, b=btn, idx=i: b.config(
            bg="#0a2040" if idx != sel_avatar[0] else "#0a2a4a"))
        btn.bind("<Leave>",    lambda e, b=btn, idx=i: b.config(
            bg="#0a2a4a" if idx == sel_avatar[0] else "#0a1020"))

    refresh_avatars()

    # ─────────────────────────────────────────────
    #  BAS DE CARTE — BOUTONS
    # ─────────────────────────────────────────────
    tk.Frame(card, bg=GOLD, height=1, width=700
             ).grid(row=4, column=0, columnspan=3, pady=(16,8))

    btn_row = tk.Frame(card, bg=card_bg)
    btn_row.grid(row=5, column=0, columnspan=3, pady=(0,14))

    def make_card_btn(parent, text, color, border, cmd, side):
        outer = tk.Frame(parent, bg=border)
        outer.pack(side=side, padx=16)
        inner = tk.Frame(outer, bg=color)
        inner.pack(padx=2, pady=2)
        b = tk.Button(inner, text=text,
                      font=("Courier",12,"bold"),
                      bg=color, fg=WHITE,
                      activebackground=border,
                      activeforeground=WHITE,
                      relief="flat", cursor="hand2",
                      padx=30, pady=8,
                      command=cmd)
        b.pack()
        b.bind("<Enter>", lambda e: b.config(bg=border))
        b.bind("<Leave>", lambda e: b.config(bg=color))
        return b

    make_card_btn(btn_row, "✔  VALIDER L'INSCRIPTION", "#0a2a0a", "#2a8a2a",
                  lambda: valider(), "left")
    make_card_btn(btn_row, "✖  RETOUR CONNEXION",       "#2a0a0a", "#8a2a2a",
                  lambda: retour_connexion(), "left")

    # Aide navigation bas écran
    canvas.create_text(W//2, H-15,
                       text="[TAB] Champ suivant  ·  [Entrée] Valider  ·  [Échap] Retour",
                       font=("Courier",8), fill=BLUE_LIGHT)

    # ─────────────────────────────────────────────
    #  FONCTIONS
    # ─────────────────────────────────────────────
    err_lbl = tk.Label(card, text="", font=("Courier",10,"bold"),
                       bg=card_bg, fg=RED)
    err_lbl.grid(row=6, column=0, columnspan=3, pady=(0,8))

    def valider(event=None):
        if done[0]:
            return
        nom    = nom_var.get().strip().upper()
        prenom = prenom_var.get().strip().upper()
        if len(nom) < 2:
            err_lbl.config(text="⚠  LE NOM DOIT CONTENIR AU MOINS 2 CARACTÈRES")
            nom_entry.focus_set()
            return
        if len(prenom) < 2:
            err_lbl.config(text="⚠  LE PRÉNOM DOIT CONTENIR AU MOINS 2 CARACTÈRES")
            prenom_entry.focus_set()
            return
        icon, badge = AVATARS[sel_avatar[0]]
        # ── Enregistrement en base de données
        err_lbl.config(text="⏳  ENREGISTREMENT EN COURS...", fg="#5aacff")
        root.update()
        ok, result = db.inscrire_pilote(nom, prenom, icon, badge)
        if not ok:
            err_lbl.config(text=f"⚠  {result}", fg="#dd2233")
            return
        done[0] = True
        show_confirmation_insc(nom, prenom, icon, badge, result)

    def retour_connexion():
        if done[0]:
            return
        card.place_forget()
        show_connexion()

    # Navigation clavier
    root.bind("<Return>",  valider)
    root.bind("<Escape>",  lambda e: retour_connexion())
    root.bind("<Tab>",     lambda e: (_tab_focus(e), "break"))

    focus_order = [nom_entry, prenom_entry]
    focus_idx   = [0]

    def _tab_focus(e):
        focus_idx[0] = (focus_idx[0] + 1) % len(focus_order)
        focus_order[focus_idx[0]].focus_set()

    nom_entry.focus_set()

    # ── Animations
    radar_running[0] = True
    root.after(30, animate_radar)

    # ── Poll manette
    js_cd = [0]
    js_cd_btn = [60]

    def poll_insc():
        if done[0]:
            return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, poll_insc)
            return
        try:
            pygame.event.pump()
            j = joystick[0]

            # Naviguer avatars
            if js_cd[0] > 0:
                js_cd[0] -= 1
            else:
                ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
                ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
                dpad_r = j.get_button(14) if j.get_numbuttons() > 14 else 0
                dpad_l = j.get_button(13) if j.get_numbuttons() > 13 else 0
                dpad_d = j.get_button(12) if j.get_numbuttons() > 12 else 0
                dpad_u = j.get_button(11) if j.get_numbuttons() > 11 else 0
                moved = False
                if ax > 0.5  or dpad_r: select_avatar(sel_avatar[0]+1);  moved=True
                elif ax < -0.5 or dpad_l: select_avatar(sel_avatar[0]-1);  moved=True
                elif ay > 0.5  or dpad_d: select_avatar(sel_avatar[0]+10); moved=True
                elif ay < -0.5 or dpad_u: select_avatar(sel_avatar[0]-10); moved=True
                if moved:
                    js_cd[0] = 15

            # Boutons
            if js_cd_btn[0] > 0:
                js_cd_btn[0] -= 1
            else:
                if j.get_button(0):   # X → valider
                    js_cd_btn[0] = 40
                    root.after(0, valider)
                elif j.get_button(1): # O → retour
                    js_cd_btn[0] = 40
                    root.after(0, retour_connexion)
        except Exception as e:
            print(f"⚠️ {e}")
        root.after(30, poll_insc)

    _gen_insc = new_js_gen()
    def _poll_insc_wrap(gen=_gen_insc):
        if not js_still_valid(gen): return
        poll_insc()
        if not done[0] and js_still_valid(gen):
            root.after(30, lambda: _poll_insc_wrap(gen))

    # Redéfinir poll_insc pour utiliser la génération
    _orig_poll_insc = poll_insc
    def poll_insc():
        if done[0]: return
        if not PYGAME_OK or joystick[0] is None: return
        try:
            pygame.event.pump()
            j = joystick[0]
            if js_cd[0] > 0: js_cd[0] -= 1
            else:
                ax = j.get_axis(0) if j.get_numaxes() > 0 else 0
                ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
                dpad_r = j.get_button(14) if j.get_numbuttons() > 14 else 0
                dpad_l = j.get_button(13) if j.get_numbuttons() > 13 else 0
                dpad_d = j.get_button(12) if j.get_numbuttons() > 12 else 0
                dpad_u = j.get_button(11) if j.get_numbuttons() > 11 else 0
                moved = False
                if ax > 0.5  or dpad_r: select_avatar(sel_avatar[0]+1);  moved=True
                elif ax < -0.5 or dpad_l: select_avatar(sel_avatar[0]-1);  moved=True
                elif ay > 0.5  or dpad_d: select_avatar(sel_avatar[0]+10); moved=True
                elif ay < -0.5 or dpad_u: select_avatar(sel_avatar[0]-10); moved=True
                if moved: js_cd[0] = 15
            if js_cd_btn[0] > 0: js_cd_btn[0] -= 1
            else:
                if j.get_button(0): js_cd_btn[0] = 40; root.after(0, valider)
                elif j.get_button(1): js_cd_btn[0] = 40; root.after(0, retour_connexion)
        except Exception as e:
            print(f"⚠️ {e}")

    root.after(200, lambda: _poll_insc_wrap(_gen_insc))


# ═══════════════════════════════════════════════════════════════
#   ÉCRAN CONFIRMATION INSCRIPTION
# ═══════════════════════════════════════════════════════════════
def show_confirmation_insc(nom, prenom, icon, badge, id_pilote=""):
    # Effacer tout
    canvas.delete("all")
    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try: w.place_forget()
            except: pass

    root.unbind("<Return>")
    root.unbind("<Escape>")

    draw_background()
    draw_stars()
    draw_horizon()
    draw_corners()

    canvas.create_text(50,   20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, 20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,   H-18, text="B737-800 · EIGSICA", anchor="w", font=("Courier",8),        fill=RED)
    canvas.create_text(W-50, H-18, text="BIENVENUE À BORD",  anchor="e", font=("Courier",8),        fill=GOLD)

    # Titre
    canvas.create_text(W//2, 80,  text="✈  BIENVENUE À BORD  ✈",
                       font=("Courier",26,"bold"), fill=GOLD)
    draw_separator(115)

    # Badge avatar centré
    canvas.create_text(W//2, 200, text=icon,
                       font=("Segoe UI Emoji",72))
    canvas.create_text(W//2, 275, text=f"BADGE : {badge}",
                       font=("Courier",12,"bold"), fill=GOLD)

    # Infos pilote
    canvas.create_text(W//2, 325, text=f"PILOTE :  {prenom}  {nom}",
                       font=("Courier",20,"bold"), fill=WHITE)

    # Séparateur
    canvas.create_line(W//2-250, 355, W//2+250, 355, fill=BLUE_MID, width=1)

    canvas.create_text(W//2, 385, text="PROFIL CRÉÉ AVEC SUCCÈS",
                       font=("Courier",13), fill=CYAN)
    # Encadré ID Pilote
    id_bx1, id_bx2 = W//2-180, W//2+180
    id_by1, id_by2 = 440, 490
    canvas.create_rectangle(id_bx1, id_by1, id_bx2, id_by2,
                             fill="#0a0820", outline=GOLD, width=2)
    for cx_, cy_ in [(id_bx1,id_by1),(id_bx2,id_by1),(id_bx1,id_by2),(id_bx2,id_by2)]:
        canvas.create_rectangle(cx_-3,cy_-3,cx_+3,cy_+3, fill=GOLD, outline="")
    canvas.create_text(W//2, id_by1+14, text="VOTRE ID PILOTE",
                       font=("Courier",10,"bold"), fill=WHITE_DIM)
    canvas.create_text(W//2, id_by1+36, text=id_pilote,
                       font=("Courier",22,"bold"), fill=GOLD)
    canvas.create_text(W//2, id_by2+18,
                       text="⚠  NOTEZ BIEN CET ID — IL VOUS SERVIRA À VOUS CONNECTER",
                       font=("Courier",9,"bold"), fill=RED)

    # Bouton retour
    btn_y = H - 80
    bx1, bx2 = W//2-220, W//2+220
    by1, by2 = btn_y-20, btn_y+20
    rect = canvas.create_rectangle(bx1,by1,bx2,by2, fill=NAVY, outline=GOLD, width=2, tags="conf_btn")
    canvas.create_text(W//2, btn_y, text="▶  RETOUR À LA CONNEXION  ◀",
                       font=("Courier",13,"bold"), fill=GOLD, tags="conf_btn")

    done2 = [False]

    def go_back(event=None):
        if done2[0]: return
        done2[0] = True
        show_connexion()

    canvas.tag_bind("conf_btn", "<Button-1>", go_back)
    canvas.tag_bind("conf_btn", "<Enter>",
                    lambda e: canvas.itemconfig(rect, fill="#0a1f4a"))
    canvas.tag_bind("conf_btn", "<Leave>",
                    lambda e: canvas.itemconfig(rect, fill=NAVY))

    root.bind("<Return>",  go_back)
    root.bind("<Escape>",  go_back)

    # Aide
    canvas.create_text(W//2, H-15,
                       text="[Entrée] ou [X PS4] → Retour connexion",
                       font=("Courier",8), fill=BLUE_LIGHT)

    # Poll manette confirmation
    cd = [60]
    _gen_conf = new_js_gen()
    def poll_conf(gen=_gen_conf):
        if not js_still_valid(gen): return
        if done2[0]: return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_conf(gen)); return
        try:
            pygame.event.pump()
            j = joystick[0]
            if cd[0] > 0: cd[0] -= 1
            else:
                if j.get_button(0) or j.get_button(1):
                    cd[0] = 40
                    root.after(0, go_back)
        except: pass
        if js_still_valid(gen):
            root.after(30, lambda: poll_conf(gen))
    root.after(200, lambda: poll_conf(_gen_conf))

    # Animations
    radar_running[0] = True
    root.after(30, animate_radar)



# ═══════════════════════════════════════════════════════════════
#
#   LANCEMENT MISSION 1 — jeu intégré, retour menu après vol
#
# ═══════════════════════════════════════════════════════════════
def lancer_mission1(profil):
    """Lance mission1.py, puis revient au menu principal avec profil à jour."""
    pilot_id = profil.get("id_pilote", "")
    if not pilot_id or not os.path.isfile(MISSION1):
        canvas.delete("lock_msg")
        msg = "MISSION 1 INTROUVABLE" if not os.path.isfile(MISSION1) else "ID PILOTE MANQUANT"
        canvas.create_text(W//2, H-40, text=f"⚠  {msg}",
                           font=("Courier", 10, "bold"), fill=RED, tags="lock_msg")
        root.after(3000, lambda: canvas.delete("lock_msg"))
        return

    # Arrêter animations / manette de cet écran
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False
    new_js_gen()

    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try:
                w.place_forget()
            except Exception:
                pass

    if PYGAME_OK:
        try:
            pygame.mixer.music.fadeout(400)
        except Exception:
            pass

    root.update()
    root.withdraw()

    try:
        subprocess.run(
            [sys.executable, MISSION1, pilot_id, "--return-menu"],
            cwd=DOSSIER,
            check=False,
        )
    except Exception as e:
        print(f"⚠️ Mission 1 : {e}")

    root.deiconify()
    start_music()

    ok, result = db.connecter_pilote(pilot_id)
    show_menu_principal(result if ok else profil)



# ═══════════════════════════════════════════════════════════════
#
#   LANCEMENT MISSION 2 — requiert mission 1 terminée
#
# ═══════════════════════════════════════════════════════════════
def lancer_mission2(profil):
    """Lance mission2.py (pluie, 2min30), puis revient au menu principal."""
    pilot_id = profil.get("id_pilote", "")
    if not pilot_id or not os.path.isfile(MISSION2):
        canvas.delete("lock_msg")
        msg = "MISSION 2 INTROUVABLE" if not os.path.isfile(MISSION2) else "ID PILOTE MANQUANT"
        canvas.create_text(W//2, H-40, text=f"⚠  {msg}",
                           font=("Courier", 10, "bold"), fill=RED, tags="lock_msg")
        root.after(3000, lambda: canvas.delete("lock_msg"))
        return

    # Verifier que mission 1 est terminee
    if profil.get("score_mission1", 0) <= 0:
        canvas.delete("lock_msg")
        canvas.create_text(W//2, H-40,
                           text="🔒  TERMINEZ LA MISSION 1 AVANT D'ACCEDER A LA MISSION 2",
                           font=("Courier", 10, "bold"), fill=RED, tags="lock_msg")
        root.after(3000, lambda: canvas.delete("lock_msg"))
        return

    # Arreter animations / manette
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False
    new_js_gen()

    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try:
                w.place_forget()
            except Exception:
                pass

    if PYGAME_OK:
        try:
            pygame.mixer.music.fadeout(400)
        except Exception:
            pass

    # Ecran de chargement Mission 2
    canvas.delete("all")
    canvas.create_rectangle(0, 0, W, H, fill=BG, outline="")
    canvas.create_text(W//2, H//2 - 60, text="🌧  MISSION 2 — PLUIE & TEMPETE",
                       font=("Courier", 22, "bold"), fill=CYAN)
    canvas.create_text(W//2, H//2 - 15, text="CDG → AEROPORT NORD",
                       font=("Courier", 14), fill=WHITE_DIM)
    canvas.create_text(W//2, H//2 + 20, text="⏱  COMPTE A REBOURS : 2 MIN 30 SEC",
                       font=("Courier", 12, "bold"), fill=GOLD)
    canvas.create_text(W//2, H//2 + 55, text="Chargement en cours...",
                       font=("Courier", 11), fill=BLUE_GLOW)
    root.update()

    root.withdraw()

    try:
        import subprocess, sys as _sys
        subprocess.run(
            [_sys.executable, MISSION2, pilot_id, "--return-menu"],
            cwd=DOSSIER,
            check=False,
        )
    except Exception as e:
        print(f"⚠️ Mission 2 : {e}")

    root.deiconify()
    start_music()

    ok, result = db.connecter_pilote(pilot_id)
    show_menu_principal(result if ok else profil)


# ═══════════════════════════════════════════════════════════════
#
#   MENU PRINCIPAL — accessible après connexion réussie
#
# ═══════════════════════════════════════════════════════════════
profil_actif = [None]   # stocke le profil du pilote connecté

def show_menu_principal(profil):
    """Affiche le menu principal après connexion."""
    profil_actif[0] = profil

    # Arrêter toutes les animations
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False

    canvas.delete("all")
    for w in root.winfo_children():
        if isinstance(w, (tk.Frame, tk.Entry)):
            try: w.place_forget()
            except: pass

    root.unbind("<Return>")
    root.unbind("<Up>")
    root.unbind("<Down>")
    root.unbind("<Escape>")

    # ── Fond
    draw_background()
    draw_stars()
    draw_horizon()
    draw_corners()

    # ── Infos coins
    canvas.create_text(50,   20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, 20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,   H-18, text="B737-800 · EIGSICA", anchor="w", font=("Courier",8),        fill=RED)
    canvas.create_text(W-50, H-18, text=f"PS4 READY · {profil['id_pilote']}",
                       anchor="e", font=("Courier",8), fill=GOLD)

    # ── Titre
    canvas.create_text(W//2, 42, text="EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",22,"bold"), fill=WHITE)
    draw_separator(68)
    canvas.create_text(W//2, 88, text="◈  MENU PRINCIPAL  ◈",
                       font=("Courier",15,"bold"), fill=CYAN)
    draw_dev_badge(103)

    # ── Carte profil pilote (haut gauche)
    top_txt = f"TOP {profil['classement']}" if profil['classement'] > 0 else "NON CLASSÉ"
    profil_card = tk.Frame(root, bg="#050d22",
                            highlightbackground=GOLD, highlightthickness=2)
    profil_card.place(x=40, y=140)

    tk.Label(profil_card, text=profil['icone'],
             font=("Segoe UI Emoji",40),
             bg="#050d22", fg=GOLD,
             padx=10, pady=6).grid(row=0, column=0, rowspan=3, padx=(10,5))

    tk.Label(profil_card, text=f"  {profil['prenom']}  {profil['nom']}",
             font=("Courier",14,"bold"),
             bg="#050d22", fg=WHITE).grid(row=0, column=1, sticky="w", padx=(0,15))

    tk.Label(profil_card, text=f"  BADGE : {profil['badge']}",
             font=("Courier",9),
             bg="#050d22", fg=GOLD).grid(row=1, column=1, sticky="w")

    top_color = GOLD if profil['classement'] == 1 else (CYAN if profil['classement'] <= 3 else WHITE_DIM)
    tk.Label(profil_card, text=f"  CLASSEMENT : {top_txt}",
             font=("Courier",9,"bold"),
             bg="#050d22", fg=top_color).grid(row=2, column=1, sticky="w", pady=(0,6))

    # ── Scores
    score_card = tk.Frame(root, bg="#050d22",
                           highlightbackground=BLUE_MID, highlightthickness=1)
    score_card.place(x=40, y=270)

    tk.Label(score_card, text="  SCORES",
             font=("Courier",10,"bold"),
             bg="#050d22", fg=CYAN_DIM,
             pady=4).grid(row=0, column=0, columnspan=2, sticky="w")

    for i, (label, val, col) in enumerate([
        ("MISSION 1", profil['score_mission1'], BLUE_GLOW),
        ("MISSION 2", profil['score_mission2'], BLUE_GLOW),
        ("GLOBAL",    profil['score_global'],   GOLD),
    ]):
        tk.Label(score_card, text=f"  {label} :",
                 font=("Courier",9), bg="#050d22", fg=WHITE_DIM,
                 width=12, anchor="w").grid(row=i+1, column=0, padx=(8,0))
        tk.Label(score_card, text=f"{val} pts  ",
                 font=("Courier",9,"bold"), bg="#050d22", fg=col,
                 anchor="e").grid(row=i+1, column=1, padx=(0,8), pady=2)

    # ── Radar + Altimètre
    draw_radar_base(W-80, H-80, 60)
    draw_alti_base()

    # ─────────────────────────────────────────────
    #  4 BOUTONS PRINCIPAUX
    # ─────────────────────────────────────────────
    mission1_finie = profil['score_mission1'] > 0

    boutons = [
        ("✈  MISSION 1",   "DÉCOLLAGE · CDG → ORY",         True,            "#0a1f0a", "#1a6a1a", "#4adf8a"),
        ("🌧  MISSION 2",  "PLUIE · 2MIN30 · CDG→NORD",       mission1_finie,  "#030d1a", "#0e2850", CYAN),
        ("🏆  CLASSEMENT", "TOP PILOTES EIGSICA",             True,            "#1f1500", "#6a4a00", GOLD),
        ("❓  AIDE",        "MANUAL DE VOL EIGSICA",           True,            "#1a0a1a", "#5a1a5a", "#cc88ff"),
    ]

    selected_mp = [0]
    mp_btns     = []
    mp_done     = [False]

    btn_frame = tk.Frame(root, bg=BG)
    btn_frame.place(relx=0.62, rely=0.42, anchor="center")

    def refresh_mp():
        for i, (outer, inner, lbl, sub) in enumerate(mp_btns):
            _, _, unlocked, bg_n, border, fg = boutons[i]
            if i == selected_mp[0] and unlocked:
                outer.config(bg=fg)
                inner.config(bg=lerp_color(bg_n, "#ffffff", 0.12))
                lbl.config(bg=lerp_color(bg_n, "#ffffff", 0.12))
                sub.config(bg=lerp_color(bg_n, "#ffffff", 0.12))
            else:
                outer.config(bg=border if unlocked else "#333333")
                inner.config(bg=bg_n)
                lbl.config(bg=bg_n)
                sub.config(bg=bg_n)

    def nav_mp_up(event=None):
        selected_mp[0] = (selected_mp[0] - 1) % len(boutons)
        refresh_mp()

    def nav_mp_down(event=None):
        selected_mp[0] = (selected_mp[0] + 1) % len(boutons)
        refresh_mp()

    def action_mp(idx):
        if mp_done[0]:
            return
        _, _, unlocked, _, _, _ = boutons[idx]
        if not unlocked:
            # Flash message verrou
            canvas.delete("lock_msg")
            canvas.create_text(W//2, H-40,
                               text="🔒  TERMINEZ D'ABORD LA MISSION 1 POUR DÉBLOQUER CETTE MISSION",
                               font=("Courier",10,"bold"), fill=RED, tags="lock_msg")
            root.after(3000, lambda: canvas.delete("lock_msg"))
            return
        if idx == 0:
            lancer_mission1(profil)
        elif idx == 1:
            lancer_mission2(profil)
        elif idx == 2:
            show_classement()
        elif idx == 3:
            show_aide()

    for i, (titre, sous_titre, unlocked, bg_n, border, fg) in enumerate(boutons):
        outer = tk.Frame(btn_frame,
                         bg=border if unlocked else "#333333",
                         bd=0)
        outer.pack(fill="x", pady=6)

        inner = tk.Frame(outer, bg=bg_n)
        inner.pack(fill="both", expand=True, padx=2, pady=2)

        row_f = tk.Frame(inner, bg=bg_n)
        row_f.pack(fill="x", padx=16, pady=10)

        lbl = tk.Label(row_f, text=titre,
                       font=("Courier",15,"bold"),
                       bg=bg_n, fg=fg if unlocked else "#555555",
                       width=22, anchor="w",
                       cursor="hand2" if unlocked else "arrow")
        lbl.pack(side="left")

        sub = tk.Label(row_f, text=sous_titre,
                       font=("Courier",9),
                       bg=bg_n,
                       fg=WHITE_DIM if unlocked else "#444444",
                       anchor="e")
        sub.pack(side="right")

        # Cadenas visuel si verrouillé
        if not unlocked:
            tk.Label(row_f, text="🔒",
                     font=("Segoe UI Emoji",14),
                     bg=bg_n, fg="#555555").pack(side="right", padx=4)

        mp_btns.append((outer, inner, lbl, sub))

        if unlocked:
            lbl.bind("<Button-1>", lambda e, idx=i: action_mp(idx))
            sub.bind("<Button-1>", lambda e, idx=i: action_mp(idx))
            inner.bind("<Button-1>", lambda e, idx=i: action_mp(idx))

    refresh_mp()

    # Bindings clavier
    root.bind("<Up>",     nav_mp_up)
    root.bind("<Down>",   nav_mp_down)
    root.bind("<Return>", lambda e: action_mp(selected_mp[0]))
    root.bind("<Escape>", lambda e: deconnecter())

    # ── Bouton déconnexion (bas gauche)
    deco_bx1, deco_bx2 = 40, 280
    deco_by1, deco_by2 = H-55, H-25
    deco_rect = canvas.create_rectangle(deco_bx1, deco_by1, deco_bx2, deco_by2,
                                         fill="#1a0505", outline=RED, width=2,
                                         tags="deco_btn")
    canvas.create_text((deco_bx1+deco_bx2)//2, (deco_by1+deco_by2)//2,
                       text="⏻  SE DÉCONNECTER",
                       font=("Courier",11,"bold"), fill=RED,
                       tags="deco_btn")

    def deconnecter(event=None):
        if mp_done[0]: return
        mp_done[0] = True
        profil_actif[0] = None
        # Effacer tout et retourner à la connexion
        canvas.delete("all")
        for w in root.winfo_children():
            if isinstance(w, tk.Frame):
                try: w.place_forget()
                except: pass
        show_connexion()

    canvas.tag_bind("deco_btn", "<Button-1>", deconnecter)
    canvas.tag_bind("deco_btn", "<Enter>",
                    lambda e: canvas.itemconfig(deco_rect, fill="#3a0a0a"))
    canvas.tag_bind("deco_btn", "<Leave>",
                    lambda e: canvas.itemconfig(deco_rect, fill="#1a0505"))

    # Aide navigation
    canvas.create_text(W//2, H-15,
                       text="↑↓ Naviguer  ·  Entrée Sélectionner  ·  ✕ PS4  ·  Échap Se déconnecter",
                       font=("Courier",8), fill=BLUE_LIGHT)

    # Animations
    radar_running[0]     = True
    particles_running[0] = True
    twinkle_running[0]   = True
    alti_running[0]      = True
    root.after(30, animate_radar)
    root.after(30, animate_particles)
    root.after(30, animate_alti)
    root.after(500, twinkle_stars)

    # Poll manette menu principal
    js_cd_mp  = [60]
    js_nav_mp = [0]
    _gen_mp   = new_js_gen()

    def poll_mp(gen=_gen_mp):
        if not js_still_valid(gen): return
        if mp_done[0]: return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_mp(gen)); return
        try:
            pygame.event.pump()
            j = joystick[0]
            if js_nav_mp[0] > 0:
                js_nav_mp[0] -= 1
            else:
                ay = j.get_axis(1) if j.get_numaxes() > 1 else 0
                du = j.get_button(11) if j.get_numbuttons() > 11 else 0
                dd = j.get_button(12) if j.get_numbuttons() > 12 else 0
                if ay < -0.5 or du: nav_mp_up();   js_nav_mp[0] = 15
                elif ay > 0.5 or dd: nav_mp_down(); js_nav_mp[0] = 15
            if js_cd_mp[0] > 0:
                js_cd_mp[0] -= 1
            else:
                if j.get_button(0):
                    js_cd_mp[0] = 40
                    root.after(0, lambda: action_mp(selected_mp[0]))
        except Exception as e:
            print(f"⚠️ {e}")
        if js_still_valid(gen):
            root.after(30, lambda: poll_mp(gen))

    root.after(300, lambda: poll_mp(_gen_mp))


# ═══════════════════════════════════════════════════════════════
#   ÉCRAN CLASSEMENT
# ═══════════════════════════════════════════════════════════════
def show_classement():
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False

    canvas.delete("all")
    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try: w.place_forget()
            except: pass

    root.unbind("<Return>")
    root.unbind("<Up>")
    root.unbind("<Down>")

    # Changer musique → ccc.mp3
    switch_music(MUSIQUE2)

    # Fond
    draw_background()
    draw_stars()
    draw_corners()

    canvas.create_text(50,   20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, 20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,   H-18, text="🏆 HALL OF FAME",   anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, H-18, text="EIGSICA · 2025",    anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)

    # Titre
    canvas.create_text(W//2, 42, text="EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",22,"bold"), fill=WHITE)
    draw_separator(68)
    canvas.create_text(W//2, 88, text="🏆  CLASSEMENT GÉNÉRAL  🏆",
                       font=("Courier",16,"bold"), fill=GOLD)
    draw_dev_badge(103)

    # Tableau classement
    pilots = db.get_classement(limit=13)

    # En-tête tableau
    hdr_y = 148
    canvas.create_rectangle(W//2-440, hdr_y, W//2+440, hdr_y+30,
                             fill="#0a1f0a", outline=GOLD, width=1)
    for txt, x in [("TOP", W//2-360), ("ICONE", W//2-290),
                    ("PILOTE", W//2-130), ("M1", W//2+100),
                    ("M2", W//2+210), ("GLOBAL", W//2+330)]:
        canvas.create_text(x, hdr_y+15, text=txt,
                           font=("Courier",10,"bold"), fill=GOLD)

    if not pilots:
        canvas.create_text(W//2, H//2, text="AUCUN PILOTE ENREGISTRÉ",
                           font=("Courier",16,"bold"), fill=BLUE_GLOW)
    else:
        for i, p in enumerate(pilots):
            y = hdr_y + 40 + i * 36
            # Couleur de fond alternée
            if i == 0:
                row_bg = "#1a1000"
                row_fg = GOLD
            elif i == 1:
                row_bg = "#0f0f0f"
                row_fg = "#cccccc"
            elif i == 2:
                row_bg = "#0a0800"
                row_fg = "#cd7f32"
            else:
                row_bg = "#050d22" if i % 2 == 0 else "#040a1a"
                row_fg = WHITE_DIM

            canvas.create_rectangle(W//2-440, y, W//2+440, y+32,
                                     fill=row_bg, outline=BLUE, width=1)

            top_txt = f"TOP {p['classement']}" if p['classement'] > 0 else "—"
            nom_complet = f"{p['prenom']} {p['nom']}"
            est_moi = profil_actif[0] and p['id_pilote'] == profil_actif[0]['id_pilote']

            # Surligné si c'est le pilote connecté
            if est_moi:
                canvas.create_rectangle(W//2-440, y, W//2+440, y+32,
                                         fill="#0a2a1a", outline=CYAN, width=2)

            for txt, x in [
                (top_txt,                      W//2-360),
                (p['icone'],                   W//2-290),
                (nom_complet[:20],             W//2-130),
                (str(p['score_mission1']),     W//2+100),
                (str(p['score_mission2']),     W//2+210),
                (str(p['score_global']),       W//2+330),
            ]:
                font = ("Segoe UI Emoji",14) if txt == p['icone'] else ("Courier",10)
                canvas.create_text(x, y+16, text=txt,
                                   font=font, fill=row_fg)

            # Médaille pour TOP 3
            medal = {0:"🥇", 1:"🥈", 2:"🥉"}.get(i, "")
            if medal:
                canvas.create_text(W//2-440+14, y+16, text=medal,
                                   font=("Segoe UI Emoji",14))

    # Bouton retour
    btn_y = H - 60
    bx1, bx2 = W//2-200, W//2+200
    by1, by2 = btn_y-20, btn_y+20
    rect = canvas.create_rectangle(bx1,by1,bx2,by2,
                                    fill=NAVY, outline=GOLD, width=2, tags="ret_btn")
    canvas.create_text(W//2, btn_y, text="◀  RETOUR AU MENU",
                       font=("Courier",13,"bold"), fill=GOLD, tags="ret_btn")

    cl_done = [False]

    def retour_menu(event=None):
        if cl_done[0]: return
        cl_done[0] = True
        switch_music(MUSIQUE)
        root.after(600, lambda: show_menu_principal(profil_actif[0]))

    canvas.tag_bind("ret_btn", "<Button-1>", retour_menu)
    canvas.tag_bind("ret_btn", "<Enter>",
                    lambda e: canvas.itemconfig(rect, fill="#0a1f4a"))
    canvas.tag_bind("ret_btn", "<Leave>",
                    lambda e: canvas.itemconfig(rect, fill=NAVY))

    root.bind("<Escape>", retour_menu)
    root.bind("<Return>", retour_menu)

    canvas.create_text(W//2, H-15,
                       text="[Entrée] ou [O PS4] → Retour menu  ·  Musique : ccc.mp3",
                       font=("Courier",8), fill=BLUE_LIGHT)

    # Étoiles scintillantes
    twinkle_running[0] = True
    root.after(500, twinkle_stars)

    # Poll manette classement
    cd_cl   = [60]
    _gen_cl = new_js_gen()
    def poll_cl(gen=_gen_cl):
        if not js_still_valid(gen): return
        if cl_done[0]: return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_cl(gen)); return
        try:
            pygame.event.pump()
            j = joystick[0]
            if cd_cl[0] > 0: cd_cl[0] -= 1
            else:
                if j.get_button(0) or j.get_button(1):
                    cd_cl[0] = 40
                    root.after(0, retour_menu)
        except: pass
        if js_still_valid(gen):
            root.after(30, lambda: poll_cl(gen))
    root.after(200, lambda: poll_cl(_gen_cl))


# ═══════════════════════════════════════════════════════════════
#   ÉCRAN AIDE
# ═══════════════════════════════════════════════════════════════
def show_aide():
    radar_running[0]     = False
    particles_running[0] = False
    twinkle_running[0]   = False
    alti_running[0]      = False

    canvas.delete("all")
    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try: w.place_forget()
            except: pass

    root.unbind("<Return>")
    root.unbind("<Escape>")

    draw_background()
    draw_stars()
    draw_corners()

    canvas.create_text(50,   20,   text="EIGSICA·SIM v2.0", anchor="w", font=("Courier",8,"bold"), fill=GOLD)
    canvas.create_text(W-50, 20,   text="CDG · LFPG",        anchor="e", font=("Courier",8),        fill=BLUE_LIGHT)
    canvas.create_text(50,   H-18, text="MANUAL · EIGSICA",  anchor="w", font=("Courier",8),        fill=CYAN)
    canvas.create_text(W-50, H-18, text="KONATE · 2025",     anchor="e", font=("Courier",8),        fill=GOLD)

    canvas.create_text(W//2, 42, text="EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",22,"bold"), fill=WHITE)
    draw_separator(68)
    canvas.create_text(W//2, 88, text="❓  AIDE & MANUEL DE VOL  ❓",
                       font=("Courier",15,"bold"), fill=CYAN)
    draw_dev_badge(103)

    # Contenu placeholder
    aide_lines = [
        ("EIGSICAFLY — CODE PAR KONATE",                    GOLD,      18),
        ("",                                                 WHITE,     10),
        ("◈  BIENVENUE DANS LE SIMULATEUR DE VOL EIGSICA",  CYAN,      12),
        ("Ce manuel vous guidera dans votre carrière de pilote.", WHITE_DIM, 10),
        ("",                                                 WHITE,     10),
        ("◈  CONTRÔLES DE VOL",                             BLUE_GLOW, 11),
        ("W / S   →  Tangage  (Pitch)",                     WHITE_DIM, 10),
        ("A / D   →  Roulis   (Roll)",                      WHITE_DIM, 10),
        ("Q / E   →  Lacet    (Yaw)",                       WHITE_DIM, 10),
        ("Shift   →  Gaz +              Ctrl  →  Gaz -",    WHITE_DIM, 10),
        ("C       →  Changer caméra     R     →  Reset",    WHITE_DIM, 10),
        ("",                                                 WHITE,     10),
        ("◈  MISSIONS",                                     BLUE_GLOW, 11),
        ("MISSION 1 — Décollage CDG → ORY  (Débutant)",     WHITE_DIM, 10),
        ("MISSION 2 — Navigation avec waypoints (Expert)",   WHITE_DIM, 10),
        ("",                                                 WHITE,     10),
        ("◈  EIGSICAFLY EST DÉVELOPPÉ PAR KONATE CHECK",    GOLD,      10),
        ("Tous droits réservés · EIGSICA · 2025",           BLUE_LIGHT, 9),
    ]

    y_start = 155
    for line, col, size in aide_lines:
        canvas.create_text(W//2, y_start, text=line,
                           font=("Courier", size), fill=col)
        y_start += size + 10

    # Bouton retour
    btn_y = H - 60
    bx1, bx2 = W//2-200, W//2+200
    rect = canvas.create_rectangle(bx1, btn_y-20, bx2, btn_y+20,
                                    fill=NAVY, outline=CYAN, width=2, tags="aide_ret")
    canvas.create_text(W//2, btn_y, text="◀  RETOUR AU MENU",
                       font=("Courier",13,"bold"), fill=CYAN, tags="aide_ret")

    aide_done = [False]

    def retour_aide(event=None):
        if aide_done[0]: return
        aide_done[0] = True
        show_menu_principal(profil_actif[0])

    canvas.tag_bind("aide_ret", "<Button-1>", retour_aide)
    canvas.tag_bind("aide_ret", "<Enter>",
                    lambda e: canvas.itemconfig(rect, fill="#0a1f4a"))
    canvas.tag_bind("aide_ret", "<Leave>",
                    lambda e: canvas.itemconfig(rect, fill=NAVY))

    root.bind("<Escape>", retour_aide)
    root.bind("<Return>", retour_aide)

    canvas.create_text(W//2, H-15,
                       text="[Entrée] ou [O PS4] → Retour menu",
                       font=("Courier",8), fill=BLUE_LIGHT)

    twinkle_running[0] = True
    root.after(500, twinkle_stars)

    cd_aide    = [60]
    _gen_aide  = new_js_gen()
    def poll_aide(gen=_gen_aide):
        if not js_still_valid(gen): return
        if aide_done[0]: return
        if not PYGAME_OK or joystick[0] is None:
            root.after(50, lambda: poll_aide(gen)); return
        try:
            pygame.event.pump()
            j = joystick[0]
            if cd_aide[0] > 0: cd_aide[0] -= 1
            else:
                if j.get_button(0) or j.get_button(1):
                    cd_aide[0] = 40
                    root.after(0, retour_aide)
        except: pass
        if js_still_valid(gen):
            root.after(30, lambda: poll_aide(gen))
    root.after(200, lambda: poll_aide(_gen_aide))

# ─────────────────────────────────────────────
#  CONNEXION AVEC MESSAGE D'ERREUR
# ─────────────────────────────────────────────
def show_connexion_erreur(message="ID INTROUVABLE"):
    """Réaffiche l'écran connexion avec un message d'erreur en rouge."""
    show_connexion()
    # Après show_connexion, ajouter le message d'erreur
    root.after(100, lambda: canvas.create_text(
        W//2, H//2 + 10,
        text=f"⚠  {message}",
        font=("Courier", 12, "bold"),
        fill="#dd2233",
        tags="err_msg"
    ))

# ─────────────────────────────────────────────
#  LANCEMENT VERS ÉCRAN EXTERNE
# ─────────────────────────────────────────────
def launch_from_connexion(index):
    if conn_launched[0]:
        return
    conn_launched[0] = True

    root.unbind("<Return>")
    root.unbind("<Up>")
    root.unbind("<Down>")

    # Cacher widgets Tkinter
    for w in root.winfo_children():
        if isinstance(w, tk.Frame):
            try: w.place_forget()
            except: pass

    # Bouton INSCRIPTION (index 2) → écran interne
    if index == 2:
        canvas.delete("all")
        show_inscription()
        return

    # Bouton LOG IN (index 0) → vérifier ID en BDD
    if index == 0:
        # Récupérer l'ID saisi dans le champ
        id_saisi = ""
        for w in root.winfo_children():
            if isinstance(w, tk.Frame):
                for child in w.winfo_children():
                    if isinstance(child, tk.Frame):
                        for entry in child.winfo_children():
                            if isinstance(entry, tk.Entry):
                                id_saisi = entry.get().strip().upper()
        ok, result = db.connecter_pilote(id_saisi)
        if not ok:
            conn_launched[0] = False
            show_connexion_erreur(result)
            return
        # ID valide → aller au menu principal
        canvas.delete("all")
        for w in root.winfo_children():
            if isinstance(w, tk.Frame):
                try: w.place_forget()
                except: pass
        show_menu_principal(result)
        return

    target = buttons_cfg[index][1]
    labels = ["CONNEXION...", "RÉCUPÉRATION ID...", "CRÉATION COMPTE..."]

    canvas.delete("all")
    canvas.create_rectangle(0,0,W,H, fill=BG, outline="")
    canvas.create_text(W//2, H//2-40, text="✈  EIGSICA FLIGHT SIMULATOR",
                       font=("Courier",20,"bold"), fill=CYAN)
    canvas.create_text(W//2, H//2+5,  text=labels[index],
                       font=("Courier",13), fill=BLUE_GLOW)

    def progress(step=0):
        if step > 25:
            root.after(150, lambda: _do_launch(target))
            return
        canvas.delete("prog")
        bw = 340; bx = W//2-bw//2; by = H//2+50
        canvas.create_rectangle(bx,by,bx+bw,by+14, fill="#050d22", outline=BLUE_LIGHT, tags="prog")
        fw = int(bw*step/25)
        if fw > 0:
            canvas.create_rectangle(bx,by,bx+fw,by+14, fill=CYAN_DIM, outline="", tags="prog")
        canvas.create_text(W//2, by+24, text=f"{int(step/25*100)}%",
                           font=("Courier",8), fill=BLUE_GLOW, tags="prog")
        root.after(50, lambda: progress(step+1))

    root.after(100, progress)

def _do_launch(target):
    try:
        subprocess.Popen(["py", "-3.10", target, "--music-playing"])
    except Exception as e:
        print(f"⚠️ Erreur : {e}")
    if PYGAME_OK:
        pygame.mixer.music.fadeout(400)
    root.after(400, root.destroy)

# ═══════════════════════════════════════════════════════════════
#  LANCEMENT
# ═══════════════════════════════════════════════════════════════
start_music()
init_joystick()
show_menu()
root.mainloop()
