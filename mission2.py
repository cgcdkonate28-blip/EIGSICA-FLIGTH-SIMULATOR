# -*- coding: utf-8 -*-
"""
EIGSICA FLIGHT SIMULATOR - MISSION 2 - v1.0
================================
Base : v0.8 (OpenGL 3D complet conserv?)

AM?LIORATIONS v1.0 (sans rien supprimer) :
  (1) Avion 3D plus d?taill? : fuselage arrondi, ailes ?largies, 4 r?acteurs,
     nacelles cylindriques propres, d?rive redessin?e, fen?tres passagers,
     livr?e EIGSICA bleu/rouge nette
  (2) A?roport CDG enrichi : taxiways, b?timents terminal 2 suppl?mentaires,
     tour de contr?le am?lior?e, camions de piste, v?hicules de service,
     personnels au sol anim?s, feux d'approche PAPI, marquages sol complets
  (3) HUD redesign? : vitesse en GRAND (rouge < 250 / cyan ? 250),
     countdown 4 minutes (remplace 2min30) affich? en gros,
     position X/Y en temps r?el, barre de vitesse avec seuil Vr marqu?
  (4) Physique inchang?e (lift/drag/stall/turbulence/alt-hold)
  (5) Bip GPWS d?collage : bip bitonale toutes les 0.6s si alt < 150m en vol
  (6) Bip alerte 30s : bip toutes les 1s quand timer ? 30s
  (7) Sons proc?duraux : engine, wind, stall, touchdown, crash, success,
     beep, ccc, terrain (gpws), warn (alerte 30s), ding

USAGE :
    py -3.10 mission2.py
    py -3.10 mission2.py EI42     (avec pilot_id -> save DB)

D?PENDANCES :
    pip install pygame PyOpenGL PyOpenGL_accelerate numpy
"""

import math, json, os, sys, time, random
import numpy as np
import pygame
from pygame.locals import *
from OpenGL.GL import *
# GLU replaced by modern shaders

# =============================================================
#  CONFIGURATION CENTRALE  --  tous les magic numbers ici
#  Modifier une valeur ici = impact partout dans le code
# =============================================================

# -- Fichiers
DOSSIER      = os.path.dirname(os.path.abspath(__file__))
PROFILE_FILE = os.path.join(DOSSIER, "pilot_profile.json")
RECORDS_FILE = os.path.join(DOSSIER, "records.json")

# -- Fenetre
WIN_W, WIN_H = 1280, 720
FPS          = 60

# -- Camera OpenGL
NEAR_CLIP    = 1.0
FAR_CLIP     = 140_000.0
CAM_FOV_DEG  = 62.0          # champ de vue (degrees)

# -- Camera chase
CAM_REAR_DIST   = 28.0       # distance derriere l'avion
CAM_REAR_HEIGHT = 7.0        # hauteur camera arriere
CAM_REAR_LOOK_FWD = 10.0     # point cible devant l'avion
CAM_LAG         = 0.06       # inertie camera (0=rigide, 1=flottant)

# -- Couleurs sol / rendu
SKY_TOP_DEFAULT  = (0.10, 0.12, 0.15)
SKY_BOT_DEFAULT  = (0.30, 0.32, 0.38)
GRASS    = (0.19, 0.41, 0.15)
ASPHALT  = (0.23, 0.23, 0.25)
MARK_W   = (0.92, 0.92, 0.92)

# -- Monde / pistes
PLANE_GROUND_Y  = 2.0        # hauteur avion sur la piste (m)
RUNWAY_HL_MAIN  = 6800.0     # demi-longueur piste principale (m)
RUNWAY_HW_MAIN  = 28.0       # demi-largeur piste principale (m)
RUNWAY_HL_PAR   = 6000.0     # demi-longueur piste parallele
RUNWAY_OFFSET_X = 228.0      # decalage X piste parallele
RUNWAY_HL_NORD  = 12000.0    # demi-longueur piste NORD (tres longue)
RUNWAY_HW_NORD  = 55.0       # demi-largeur piste NORD (large)
DEST_Z_OFFSET   = 9800.0     # position Z aeroport destination
LAND_HOLO_DIST  = 2800.0     # visibilite hologramme si Z > DZ - cette distance
WP_TOWER_H      = 220.0      # hauteur des balises (m)
WP_VIS_ALT      = 110.0      # altitude visuelle commune (comme balise 1)
WP_VIS_RADIUS   = 148.0      # rayon anneau commun (comme balise 1)
RUNWAY_CLEAR_X  = 130.0      # couloir piste degage (demi-largeur libre)
DESERT_Z_MIN    = 4500.0     # debut zone creatures
DESERT_Z_MAX    = 7100.0     # fin zone creatures
CREATURE_CHASE_MON = 14.0    # vitesse max monstres (m/s)
CREATURE_CHASE_BIRD = 9.0    # vitesse max oiseaux (m/s)
CREATURE_COUNT     = 15      # total creatures desert

# -- Mission / timer
RACE_TIME_LIMIT  = 150.0     # duree max mission (s) = 2 min 30
WARN_TIME_LIMIT  =  30.0     # bip alerte avant fin (s)
GPWS_ALT         = 150.0     # altitude declenchement GPWS (m)
GPWS_INTERVAL    =   0.6     # intervalle entre bips GPWS (s)
TERRAIN_WARN_ALT = 100.0     # altitude alerte terrain (m)

# -- Scoring mission (total / 1000)
SCORE_MAX          = 1000
SCORE_TAKEOFF      =   20    # decollage reussi
SCORE_BEACON       =  100    # par balise passee
SCORE_ALT_MIN      =    2    # altitude respectee (min)
SCORE_ALT_MAX      =   10    # altitude respectee (max)
SCORE_LANDING      =  150    # atterrissage piste + aeroport
SCORE_TIME_BONUS_MAX = SCORE_MAX - (SCORE_TAKEOFF + 5*SCORE_BEACON
                                    + 5*SCORE_ALT_MAX + SCORE_LANDING)  # 280
PENALTY_GPWS_PER_SEC =  1    # altitude basse (bip GPWS) : -1 pt/s
PENALTY_CREATURE_HIT =  5    # montagne / oiseau
PENALTY_OVERSHOOT    = 80    # depassement point final
PENALTY_CRASH        = 100   # crash = fin de partie
CRASH_VS_MAX         =  9.0  # vitesse verticale max atterrissage (m/s)

# -- Physique avion
SPOOL_UP_RATE    = 1.0 / 3.5  # montee gaz : 9 secondes full throttle
SPOOL_DOWN_RATE  = 1.0 / 6.0  # descente gaz : 6 secondes
V_ROTATE_MS      = 47.2       # vitesse de rotation (m/s) = 234 km/h
V_STALL_MS       = 55.0       # vitesse de decrochage (m/s)
V_MAX_MS         = 290.0      # vitesse structurelle max (m/s)
V_FLAP_MAX_MS    = 82.0       # vitesse max sortie volets (m/s)
PLANE_MASS_KG    = 42_000.0   # masse avion (kg)
MAX_THRUST_N     = 320_000.0  # poussee max (N) ~ 2x CFM56
WING_AREA_M2     = 128.0      # surface alaire (m2)
WING_SPAN_M      = 34.3       # envergure (m)
E_OSWALD         = 0.85       # facteur d'Oswald
CL_ALPHA         = 5.4        # pente de portance (/rad)
CL_0             = 0.24       # portance a AoA nul
CL_MAX           = 1.95       # portance maximale (avec volets)
ALPHA_STALL_DEG  = 16.0       # angle de decrochage (deg)
CD_0             = 0.022      # trainee parasite

# -- PID autopilot
# Regle par methode de Ziegler-Nichols simplifie :
# Kp trop fort  => oscillations, avion instable
# Ki trop fort  => windup, divergence lente
# Kd trop fort  => bruit amplifie, commandes saccadees
#
# PITCH  : dynamique rapide (~0.5s) => Kp eleve, Kd modere
PID_PITCH_KP  = 0.10   # 0.10 = reaction vive sans oscillation
PID_PITCH_KI  = 0.001  # tres faible : empeche windup, erreur nulle lente
PID_PITCH_KD  = 0.05   # amortit les tangage brusques
#
# ROLL   : dynamique moyenne (1-2s) => Kp modere
PID_ROLL_KP   = 0.07
PID_ROLL_KI   = 0.0005 # presque zero : roll revient seul avec aerodynamique
PID_ROLL_KD   = 0.035
#
# YAW    : dynamique lente (2-5s) => Kp faible, pas d integral en croisiere
PID_YAW_KP    = 0.06
PID_YAW_KI    = 0.0    # zero : l integral de lacet cause des virages non voulus
PID_YAW_KD    = 0.025
#
# ALTITUDE HOLD : controle indirect via pitch => tres doux
PID_ALT_KP    = 0.35   # trop fort = avion cabre/pique trop
PID_ALT_KD    = 0.18   # derive essentielle pour stabilite altitude
#
CRUISE_ALT_M  = 350.0  # altitude de croisiere autopilot (m)
AUTOSTAB_ALT  = 100.0  # altitude min pour auto-stabilisation (m)
# -- Guided Takeoff System
TAKEOFF_ACCEL_Z_START  = -5000.0   # debut zone acceleration (m)
TAKEOFF_ACCEL_Z_END    = -2000.0   # fin zone acceleration
TAKEOFF_ROTATE_Z_START = -2000.0   # debut zone rotation
TAKEOFF_ROTATE_SPEED   = 170.0   # km/h (tres accessible)
TAKEOFF_PITCH_TARGET   =   12.0   # assiette cible decollage (deg)
TAKEOFF_PITCH_GREEN    =    8.0   # seuil pitch "correct" (deg)
TAKEOFF_LIFTOFF_ALT    =   30.0   # altitude validation liftoff (m)
TAKEOFF_TURN_ALT       =  150.0   # altitude pour amorcer virage 180
TAKEOFF_TURN_DURATION  =    8.0   # duree virage 180 (s)

# -- Arrow markers on runway
RUNWAY_ARROW_COUNT     =  16      # nombre de fleches sur la piste
RUNWAY_ARROW_SPACING   = 220.0    # espacement entre fleches (m)
RUNWAY_ARROW_WIDTH     =   6.0    # largeur fleche (m)
RUNWAY_ARROW_LENGTH    =  24.0    # longueur fleche (m)

# -- Airport scene
NPC_COUNT_CDG          =   6      # nombre de personnels sol CDG
PARKED_PLANE_COUNT     =   4      # avions gares CDG
ATC_TOWER_HEIGHT       =  85.0    # hauteur tour de controle (m)
TERMINAL_WINDOW_ROWS   =   4      # rangees de fenetres terminal


# ---------------------------------------------
#  ZONES NARRATIVES
#  Chaque zone red?finit l'ambiance visuelle
#  et le message affich? ? l'entr?e.
# ---------------------------------------------
ZONES = [
    {
        "id": 0,
        "nom": "AEROPORT CDG - DECOLLAGE (PLUIE)",
        "z_start": -99999, "z_end": 500,
        "sky_top": (0.08, 0.09, 0.12), "sky_bot": (0.22, 0.25, 0.30),
        "fog_col": (0.18, 0.20, 0.25), "ground_tint": (0.12, 0.28, 0.10),
        "msg": "[PLUIE] Decollage sous la pluie - 250 km/h - Piste 08L",
        "ambient": (0.22, 0.26, 0.30),
    },
    {
        "id": 1,
        "nom": "ESPACE AERIEN - MONTEE (PLUIE)",
        "z_start": 500, "z_end": 2000,
        "sky_top": (0.06, 0.08, 0.12), "sky_bot": (0.20, 0.22, 0.28),
        "fog_col": (0.15, 0.18, 0.22), "ground_tint": (0.10, 0.24, 0.08),
        "msg": "[PLUIE] Montee dans les nuages - Balise 1 devant vous",
        "ambient": (0.18, 0.22, 0.28),
    },
    {
        "id": 2,
        "nom": "ZONE OCEANIQUE (TEMPETE)",
        "z_start": 2000, "z_end": 4500,
        "sky_top": (0.04, 0.06, 0.10), "sky_bot": (0.12, 0.15, 0.22),
        "fog_col": (0.08, 0.10, 0.18), "ground_tint": (0.06, 0.12, 0.30),
        "msg": "[TEMPETE] Zone oceanique sous tempete - Gardez 155 m",
        "ambient": (0.14, 0.18, 0.28),
    },
    {
        "id": 3,
        "nom": "ZONE DESERTIQUE (PLUIE)",
        "z_start": 4500, "z_end": 6800,
        "sky_top": (0.10, 0.10, 0.14), "sky_bot": (0.25, 0.24, 0.22),
        "fog_col": (0.20, 0.20, 0.18), "ground_tint": (0.45, 0.38, 0.22),
        "msg": "[PLUIE DESERT]  Pluie dans le desert - Balise 3",
        "ambient": (0.28, 0.26, 0.20),
    },
    {
        "id": 4,
        "nom": "SURVOL URBAIN (PLUIE NOCTURNE)",
        "z_start": 6800, "z_end": 9000,
        "sky_top": (0.04, 0.05, 0.08), "sky_bot": (0.18, 0.20, 0.28),
        "fog_col": (0.16, 0.18, 0.22), "ground_tint": (0.15, 0.15, 0.18),
        "msg": "[NUIT/PLUIE]  Survol urbain sous la pluie - Balise 4",
        "ambient": (0.22, 0.22, 0.30),
    },
    {
        "id": 5,
        "nom": "AEROPORT NORD - ATTERRISSAGE (PLUIE)",
        "z_start": 9000, "z_end": 99999,
        "sky_top": (0.07, 0.08, 0.12), "sky_bot": (0.20, 0.22, 0.28),
        "fog_col": (0.15, 0.18, 0.22), "ground_tint": (0.12, 0.28, 0.10),
        "msg": "[PLUIE] Piste en vue - Sortez le train, flaps 3 - ATTENTION visibilite reduite",
        "ambient": (0.22, 0.26, 0.30),
    },
]

def get_zone(z_pos):
    for z in ZONES:
        if z["z_start"] <= z_pos < z["z_end"]:
            return z
    return ZONES[-1]

# ---------------------------------------------
#  BOUTONS PS4
# ---------------------------------------------
BTN_X=0; BTN_O=1; BTN_CARRE=2; BTN_TRIANGLE=3
BTN_L1=9; BTN_R1=10; BTN_L3=11; BTN_R3=12
AXIS_LX=0; AXIS_LY=1; AXIS_RX=2; AXIS_L2=4; AXIS_R2=5

# ---------------------------------------------
#  PROFIL & RECORDS
# ---------------------------------------------
def load_profile():
    try:
        with open(PROFILE_FILE,"r",encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"nom":"PILOTE","avatar":"[plane]","score_total":0}

def save_profile(p):
    try:
        with open(PROFILE_FILE,"w",encoding="utf-8") as f:
            json.dump(p,f,ensure_ascii=False,indent=2)
    except: pass

def load_records():
    try:
        with open(RECORDS_FILE,"r",encoding="utf-8") as f:
            return json.load(f)
    except:
        return []

def save_records(recs):
    try:
        with open(RECORDS_FILE,"w",encoding="utf-8") as f:
            json.dump(recs,f,ensure_ascii=False,indent=2)
    except: pass

def add_record(nom, elapsed, score, success):
    recs = load_records()
    recs.append({
        "nom": nom,
        "temps": round(elapsed, 2),
        "score": score,
        "success": success,
        "date": time.strftime("%d/%m/%Y %H:%M")
    })
    recs = rank_records_by_score(recs)
    save_records(recs)
    return recs

# ---------------------------------------------
#  DATABASE (optionnel - eigsica.db)
# ---------------------------------------------
_DB_AVAILABLE = False
try:
    sys.path.insert(0, DOSSIER)
    import database as _db_module
    _DB_AVAILABLE = True
except Exception as e:
    print(f"[!] database.py non charge ({e}) - mode standalone")

def save_to_db(pilot_id, score):
    """Sauvegarde le meilleur score mission 1 dans eigsica.db si disponible."""
    if not _DB_AVAILABLE or not pilot_id:
        return False
    try:
        current = 0
        try:
            ok_c, data_c = _db_module.connecter_pilote(str(pilot_id))
            if ok_c and isinstance(data_c, dict):
                current = int(data_c.get('score_mission2', 0) or 0)
        except Exception:
            pass
        if score <= current:
            print(f'[DB] Score {score} <= record actuel ({current}) -- pas de maj')
            return False
        _db_module.maj_score(pilot_id, 2, score)
        print(f'[DB] Score {score} sauvegarde pour pilote {pilot_id}')
        return True
    except Exception as e:
        print(f"[!] DB error: {e}")
        return False


def load_profile_from_db(pilot_id):
    """Charge le profil pilote depuis la base EIGSICA."""
    if _DB_AVAILABLE and pilot_id:
        try:
            ok, data = _db_module.connecter_pilote(str(pilot_id))
            if ok and isinstance(data, dict):
                return {
                    "nom": f"{data.get('prenom', '')} {data.get('nom', 'PILOTE')}".strip(),
                    "avatar": data.get("icone", "[plane]"),
                    "score_total": int(data.get("score_mission2", 0) or 0),
                }
        except Exception as e:
            print(f"[!] Profil DB: {e}")
    return load_profile()


def load_classement_records(pilot_id=None):
    """Retourne le classement global (DB) pour l'ecran de fin."""
    if _DB_AVAILABLE:
        try:
            pilots = _db_module.get_classement(limit=18)
            records = []
            for p in pilots:
                records.append({
                    "nom": f"{p.get('prenom', '')} {p.get('nom', '')}".strip(),
                    "temps": 0.0,
                    "score": int(p.get("score_mission2", 0) or 0),
                    "success": int(p.get("score_mission2", 0) or 0) > 0,
                    "date": f"TOP {p.get('classement', 0)}",
                    "id_pilote": p.get("id_pilote", ""),
                    "icone": p.get("icone", ""),
                    "score_global": int(p.get("score_global", 0) or 0),
                    "is_me": pilot_id and p.get("id_pilote") == str(pilot_id).strip().upper(),
                })
            if records:
                return records
        except Exception as e:
            print(f"[!] Classement DB: {e}")
    return rank_records_by_score(load_records())

# ---------------------------------------------
#  SONS PROC?DURAUX
# ---------------------------------------------
SAMPLE_RATE = 22050

def _make_sound_array(freq_fn, duration, vol=0.5):
    n = int(SAMPLE_RATE * duration)
    t_arr = np.linspace(0, duration, n, endpoint=False)
    sig = np.array([freq_fn(ti, i, n) for i, ti in enumerate(t_arr)], dtype=np.float32)
    sig = np.clip(sig * vol, -1.0, 1.0)
    return (sig * 32767).astype(np.int16)

def _pcm_to_sound(pcm):
    stereo = np.column_stack([pcm, pcm])
    return pygame.sndarray.make_sound(stereo)

def build_sounds():
    sounds = {}

    # Moteur - grondement avec harmoniques
    def engine_fn(t, i, n):
        return ((random.random()*2-1)*0.4
                + math.sin(2*math.pi*80*t)*0.3
                + math.sin(2*math.pi*160*t)*0.15)
    sounds["engine"] = _pcm_to_sound(_make_sound_array(engine_fn, 1.0, 0.55))
    sounds["engine"].set_volume(0.0)

    # Vent
    def wind_fn(t, i, n):
        return (random.random()*2-1)*0.6 * math.sin(math.pi*i/n*4)
    sounds["wind"] = _pcm_to_sound(_make_sound_array(wind_fn, 1.5, 0.3))
    sounds["wind"].set_volume(0.0)

    # Sortie train
    def gear_fn(t, i, n):
        d = math.exp(-t*18)
        return math.sin(2*math.pi*220*t)*d + math.sin(2*math.pi*110*t)*d*0.5
    sounds["gear"] = _pcm_to_sound(_make_sound_array(gear_fn, 0.6, 0.8))

    # D?crochage
    def stall_fn(t, i, n):
        return math.sin(2*math.pi*880*t) * (1 if (t*4%1)<0.5 else 0)
    sounds["stall"] = _pcm_to_sound(_make_sound_array(stall_fn, 1.0, 0.9))

    # Touchdown
    def touch_fn(t, i, n):
        d = math.exp(-t*12)
        return (random.random()*2-1)*d*0.8 + math.sin(2*math.pi*55*t)*d*0.4
    sounds["touchdown"] = _pcm_to_sound(_make_sound_array(touch_fn, 0.8, 1.0))

    # Succ?s
    def success_fn(t, i, n):
        notes=[523,659,784,1047]; idx=int(t/0.25)%4
        return math.sin(2*math.pi*notes[idx]*t)*math.exp(-((t%0.25)*8))*0.7
    sounds["success"] = _pcm_to_sound(_make_sound_array(success_fn, 1.0, 0.9))

    # Volets
    def flaps_fn(t, i, n):
        return ((random.random()*2-1)*0.5*math.exp(-t*5)
                + math.sin(2*math.pi*150*t)*0.3*math.exp(-t*4))
    sounds["flaps"] = _pcm_to_sound(_make_sound_array(flaps_fn, 0.5, 0.7))

    # Crash
    def crash_fn(t, i, n):
        d=math.exp(-t*5)
        return (random.random()*2-1)*d + math.sin(2*math.pi*45*t)*d*0.6
    sounds["crash"] = _pcm_to_sound(_make_sound_array(crash_fn, 1.5, 1.0))

    # Musique record - m?lodie jazzy
    def ccc_fn(t, i, n):
        notes=[261,329,392,523,659,523,392,329]
        idx=int(t/0.38)%len(notes); freq=notes[idx]
        decay=math.exp(-((t%0.38)*4)); bass_freq=notes[idx]//2
        melody=math.sin(2*math.pi*freq*t)*decay*0.45
        bass=math.sin(2*math.pi*bass_freq*t)*0.25
        pad=math.sin(2*math.pi*freq*1.5*t)*math.exp(-((t%0.38)*2))*0.15
        shimmer=math.sin(2*math.pi*(freq*2+50)*t)*decay*0.08
        return melody+bass+pad+shimmer
    sounds["ccc"] = _pcm_to_sound(_make_sound_array(ccc_fn, 3.04, 0.7))

    # Bip compte ? rebours
    def beep_fn(t, i, n):
        return math.sin(2*math.pi*1200*t)*math.exp(-t*8)
    sounds["beep"] = _pcm_to_sound(_make_sound_array(beep_fn, 0.15, 0.9))

    # * NOUVEAU - Alerte terrain (bip grave + aigu altern?)
    def terrain_fn(t, i, n):
        freq = 1100 if (int(t*8)%2==0) else 550
        return math.sin(2*math.pi*freq*t)*math.exp(-t*6)*0.9
    sounds["terrain"] = _pcm_to_sound(_make_sound_array(terrain_fn, 0.4, 1.0))

    # * NOUVEAU - Checkpoint valid? (ding)
    def ding_fn(t, i, n):
        return (math.sin(2*math.pi*880*t)*math.exp(-t*5)*0.6
                + math.sin(2*math.pi*1320*t)*math.exp(-t*7)*0.3)
    sounds["ding"] = _pcm_to_sound(_make_sound_array(ding_fn, 0.5, 0.9))

    # * NOUVEAU - Son alerte 30s (bip aigu court)
    def warn_fn(t, i, n):
        return math.sin(2*math.pi*1400*t) * math.exp(-t*10) * 0.9
    sounds["warn"] = _pcm_to_sound(_make_sound_array(warn_fn, 0.12, 1.0))

    # * MISSION 2 - Son de pluie (bruit blanc filtre)
    def rain_fn(t, i, n):
        import random as _rr
        noise = (_rr.random()*2-1)
        # Envelope lente pour donner effet de vent + pluie
        wave = (math.sin(2*math.pi*0.8*t)*0.3 + math.sin(2*math.pi*2.1*t)*0.2 + 1.0) * 0.5
        return noise * wave * 0.35
    sounds["rain"] = _pcm_to_sound(_make_sound_array(rain_fn, 2.0, 0.4))
    sounds["rain"].set_volume(0.0)

    return sounds

# ---------------------------------------------
#  SCORING EIGSICA  (/ 1000)
# ---------------------------------------------
def compute_altitude_beacon_score(plane_alt, target_alt):
    """2-10 pts selon precision d'altitude a la balise."""
    err = abs(float(plane_alt) - float(target_alt))
    if err <=  8: return SCORE_ALT_MAX
    if err <= 20: return 8
    if err <= 40: return 6
    if err <= 70: return 4
    return SCORE_ALT_MIN

def compute_time_precision_bonus(elapsed, time_limit=RACE_TIME_LIMIT):
    """
    Recompense les meilleurs temps a la seconde pres.
    Chaque seconde restante vaut des points jusqu'a SCORE_TIME_BONUS_MAX.
    """
    remaining = max(0.0, float(time_limit) - float(elapsed))
    return int(round(remaining * SCORE_TIME_BONUS_MAX / time_limit))

def compute_mission_total_score(takeoff_pts, beacon_pts, alt_pts,
                                landing_pts, time_bonus, penalties):
    """Score total borne entre 0 et SCORE_MAX (1000)."""
    raw = (int(takeoff_pts) + int(beacon_pts) + int(alt_pts)
           + int(landing_pts) + int(time_bonus) - int(penalties))
    return max(0, min(SCORE_MAX, raw))

def rank_records_by_score(records):
    """Classement : succes d'abord, puis score desc, puis temps asc."""
    return sorted(records, key=lambda r: (
        0 if r.get("success") else 1,
        -r.get("score", 0),
        r.get("temps", 9999),
    ))

def score_grade(final_score):
    """Retourne le grade (S/A/B/C/D) selon le score / 1000."""
    if final_score >= 900: return "S", (255, 215, 0)
    if final_score >= 750: return "A", (80, 255, 140)
    if final_score >= 600: return "B", (80, 200, 255)
    if final_score >= 400: return "C", (255, 200, 80)
    return "D", (180, 80, 80)

# ---------------------------------------------
#  MISSION
# ---------------------------------------------
DZ = DEST_Z_OFFSET

MISSIONS = [{
    "nom":         "EIGSICA - MISSION 1 : CDG -> A?ROPORT NORD",
    "description": "Decollage 08L -> 5 balises -> Atterrissage Aeroport Nord",
    "waypoints": [
        (  0, 110,  -1500, WP_VIS_RADIUS, "BALISE 1 - Montee initiale"),
        (  0, 260,   1200, WP_VIS_RADIUS, "BALISE 2 - Zone oceanique (alt min 260m)"),
        (  0, 155,   5500, WP_VIS_RADIUS, "BALISE 3 - Zone desertique"),
        (  0, 120,   7200, WP_VIS_RADIUS, "BALISE 4 - Ville 2 / sortie desert"),
        (  0,  80, DZ-400, WP_VIS_RADIUS, "BALISE 5 - Approche finale NORD"),
    ],
    "landing_zone": {
        "x_min":-80, "x_max":80,
        "z_min": DZ-600, "z_max": DZ+RUNWAY_HL_NORD,
        "alt_max":12, "speed_max":340
    },
}]

class MissionManager:
    def __init__(self, md):
        self.data      = md
        self.waypoints = md["waypoints"]
        self.landing   = md["landing_zone"]
        self.wp_index  = 0
        self.wp_done   = []
        self.started   = False
        self.finished  = False
        self.start_time= 0.0
        self.elapsed   = 0.0
        self.score     = 0
        self.landed    = False
        self.landing_vspeed = 0.0
        # Score detaille / 1000
        self.takeoff_pts  = 0
        self.beacon_pts   = 0
        self.alt_pts      = 0
        self.landing_pts  = 0
        self.time_bonus   = 0
        self.penalties    = 0
        self.takeoff_scored = False
        self.bonus_msg      = ""
        self.bonus_timer    = 0.0
        self.score_saved    = False
        self.db_updated     = False
        self.failed         = False
        self.fail_reason    = ""
        self.display_score  = 0
        self._score_target  = 0
        self.congrats_msg   = ""
        self.crash_flash    = 0.0
        self.time_remaining = RACE_TIME_LIMIT
        self._beep_last     = 0.0
        self._terrain_last  = 0.0
        self._gpws_last     = 0.0
        self._warn_last     = 0.0
        self._gpws_penalty_acc = 0.0
        self._was_on_ground    = True
        # Zone courante
        self.current_zone   = ZONES[0]
        self.zone_entry_msg = ""
        self.zone_msg_timer = 0.0
        self._last_zone_id  = -1
        self.last_plane_z   = 0.0
        self.last_plane_z   = 0.0

    def _refresh_score(self):
        """Recalcule score courant (0-1000) et met a jour le HUD."""
        total = compute_mission_total_score(
            self.takeoff_pts, self.beacon_pts, self.alt_pts,
            self.landing_pts, self.time_bonus, self.penalties,
        )
        self.score         = total
        self._score_target = total
        self.display_score = total

    def _compute_display(self):
        return min(SCORE_MAX, self.display_score)

    def update(self, plane, dt, sounds=None):
        # Maj zone
        self.last_plane_z = float(plane.pos[2])
        self.last_plane_z = float(plane.pos[2])
        new_zone = get_zone(float(plane.pos[2]))
        if new_zone["id"] != self._last_zone_id:
            self.current_zone   = new_zone
            self.zone_entry_msg = new_zone["msg"]
            self.zone_msg_timer = 4.5
            self._last_zone_id  = new_zone["id"]

        if self.zone_msg_timer > 0:
            self.zone_msg_timer -= dt

        if self.finished:
            if self.crash_flash > 0:
                self.crash_flash -= dt
            if self.display_score < self._score_target:
                self.display_score = min(
                    self._score_target,
                    self.display_score + max(1, int(self._score_target / 80))
                )
            return

        # Demarrage : des que le joueur met les gaz
        if not self.started and plane.throttle_cmd > 0.05:
            self.started   = True
            self.start_time= time.time()

        if self.started and not self.finished:
            self.elapsed        = time.time() - self.start_time
            self.time_remaining = max(0.0, RACE_TIME_LIMIT - self.elapsed)

            if self.bonus_timer > 0:
                self.bonus_timer -= dt

            # Bip alerte 30s
            if sounds and self.time_remaining <= WARN_TIME_LIMIT:
                now_t = time.time()
                if now_t - self._warn_last > 1.0:
                    try: sounds["warn"].play()
                    except: pass
                    self._warn_last = now_t

            if sounds and self.time_remaining < 30.0:
                now_t = time.time()
                if now_t - self._beep_last > 1.0:
                    try: sounds["beep"].play()
                    except: pass
                    self._beep_last = now_t

            if self.time_remaining <= 0:
                self._fail("[T]  TEMPS ECOULE - VOUS AVEZ PERDU !", sounds)
                return

        # Decollage reussi : +20 pts
        if (self.started and not self.takeoff_scored
                and not plane.on_ground
                and plane.altitude_m >= TAKEOFF_LIFTOFF_ALT):
            self.takeoff_scored = True
            self.takeoff_pts    = SCORE_TAKEOFF
            self.bonus_msg      = f"DECOLLAGE REUSSI ! +{SCORE_TAKEOFF} pts"
            self.bonus_timer    = 3.0
            self._refresh_score()
            if sounds:
                try: sounds["ding"].play()
                except: pass

        # GPWS + penalite -1 pt/s en altitude basse (bip)
        gpws_active = (self.started and not self.finished
                       and not plane.on_ground
                       and plane.altitude_m < GPWS_ALT)
        if gpws_active:
            now_t = time.time()
            if now_t - self._gpws_last > GPWS_INTERVAL:
                if sounds:
                    try: sounds["terrain"].play()
                    except: pass
                self._gpws_last = now_t
            self._gpws_penalty_acc += dt
            while self._gpws_penalty_acc >= 1.0:
                self._gpws_penalty_acc -= 1.0
                self.penalties += PENALTY_GPWS_PER_SEC
                self.bonus_msg   = f"ALTITUDE BASSE ! -{PENALTY_GPWS_PER_SEC} pt/s"
                self.bonus_timer = 1.2
                self._refresh_score()

        # TERRAIN ALERT visuel (< 100m)
        if (self.started and not self.finished
                and not plane.on_ground
                and plane.altitude_m < TERRAIN_WARN_ALT):
            now_t = time.time()
            if now_t - self._terrain_last > 0.9:
                if sounds:
                    try: sounds["terrain"].play()
                    except: pass
                self._terrain_last = now_t

        # Balises : 100 pts + 2-10 pts altitude
        if self.started:
            for i, wp in enumerate(self.waypoints):
                if i in self.wp_done:
                    continue
                wx, wy, wz, wr, wlb = wp
                dx = plane.pos[0] - wx
                dz = plane.pos[2] - wz
                dh = math.sqrt(dx*dx + dz*dz)
                if dh < wr and plane.altitude_m >= wy - 25:
                    alt_gain = compute_altitude_beacon_score(plane.altitude_m, wy)
                    gain = SCORE_BEACON + alt_gain
                    self.beacon_pts += SCORE_BEACON
                    self.alt_pts     += alt_gain
                    self.bonus_msg   = f"+{gain} pts  {wlb}  (alt +{alt_gain})"
                    self.bonus_timer = 3.0
                    self.wp_done.append(i)
                    self._sync_wp_index()
                    self._refresh_score()
                    if sounds:
                        try: sounds["ding"].play()
                        except: pass

        # Detection crash au contact sol
        if self.started and plane.on_ground and not self._was_on_ground:
            self._check_touchdown_crash(plane, sounds)

        # Depassement point final d'atterrissage
        _final_wp = (len(self.waypoints) - 1) in self.wp_done
        lz = self.landing
        if (self.started and not self.finished and _final_wp
                and plane.pos[2] > lz["z_max"] + 120
                and plane.altitude_m < 80):
            self._fail("[!] DEPASSEMENT PISTE - FIN DE PARTIE !", sounds,
                       extra_penalty=PENALTY_OVERSHOOT)
            return

        # Atterrissage reussi : +150 pts
        _all_wp = len(self.wp_done) >= len(self.waypoints)
        if (self.started and not self.landed
                and (_all_wp or _final_wp)
                and plane.on_ground):
            in_x  = lz["x_min"] <= plane.pos[0] <= lz["x_max"]
            in_z  = lz["z_min"] <= plane.pos[2] <= lz["z_max"]
            alt_ok= plane.altitude_m <= lz["alt_max"]
            spd_ok= plane.speed_kmh  <= lz["speed_max"]
            if in_z and in_x and alt_ok and spd_ok:
                self._finish(plane, sounds)

        # Crash hors piste destination
        if (self.started and not self.finished
                and plane.on_ground and len(self.wp_done) > 0):
            in_dest_z = lz["z_min"] <= plane.pos[2] <= lz["z_max"]
            in_dest_x = lz["x_min"] <= plane.pos[0] <= lz["x_max"]
            if not in_dest_z or (not in_dest_x and plane.pos[2] > lz["z_min"]):
                if abs(plane.vspeed) > 3.0 or plane.speed_kmh > 40:
                    self._fail("[CRASH]  CRASH ! HORS PISTE !", sounds)

        self._was_on_ground = plane.on_ground

    def _check_touchdown_crash(self, plane, sounds):
        """Crash = jeu s'arrete (impact violent, sans train, etc.)."""
        td = getattr(plane, "_touchdown_vspeed", 0.0)
        lz = self.landing
        in_landing = (lz["x_min"] <= plane.pos[0] <= lz["x_max"]
                      and lz["z_min"] <= plane.pos[2] <= lz["z_max"])
        if not plane.gear_down and td > 1.5:
            self._fail("[CRASH]  ATTERRISSAGE SANS TRAIN !", sounds)
        elif td > CRASH_VS_MAX and not in_landing:
            self._fail(f"[CRASH]  IMPACT VIOLENT ({td:.1f} m/s) !", sounds)
        elif abs(plane.pitch) > 28 or abs(plane.roll) > 50:
            if not in_landing or td > 5.0:
                self._fail("[CRASH]  ATTERRISSAGE DE COTE !", sounds)

    def _fail(self, r, sounds=None, extra_penalty=None):
        self.finished    = True
        self.failed      = True
        self.fail_reason = r
        self.bonus_msg   = r
        self.bonus_timer = 9999.0
        self.crash_flash = 2.5
        if extra_penalty is None:
            extra_penalty = PENALTY_CRASH
        self.penalties  += extra_penalty
        self._refresh_score()
        if sounds:
            try: sounds["crash"].play()
            except: pass

    def _finish(self, plane, sounds=None):
        self.landed           = True
        self.finished         = True
        self.landing_vspeed   = abs(getattr(plane, "_touchdown_vspeed", plane.vspeed))
        v = self.landing_vspeed

        self.landing_pts = SCORE_LANDING
        self.time_bonus  = compute_time_precision_bonus(self.elapsed)
        self._refresh_score()

        if v < 1.5:
            self.congrats_msg = "* ATTERRISSAGE PARFAIT - BRAVO CAPITAINE ! *"
        elif v < 3.5:
            self.congrats_msg = "* BON ATTERRISSAGE - MISSION ACCOMPLIE ! *"
        else:
            self.congrats_msg = "* MISSION ACCOMPLIE - BIENVENUE NORD ! *"

        self.bonus_msg   = f"MISSION ACCOMPLIE !  {self.score}/{SCORE_MAX}"
        self.bonus_timer = 9999.0

        if sounds:
            try: sounds["success"].play()
            except: pass

    @property
    def time_left(self): return self.time_remaining

    def _sync_wp_index(self):
        """Prochaine balise suggeree (HUD) — sans bloquer les autres."""
        for i in range(len(self.waypoints)):
            if i not in self.wp_done:
                self.wp_index = i
                return
        self.wp_index = len(self.waypoints)

    @property
    def next_wp(self):
        if self.wp_index < len(self.waypoints):
            return self.waypoints[self.wp_index]
        return None

# ---------------------------------------------
#  PHYSIQUE AVION (conserv?e 100% v0.7)
# ---------------------------------------------
class Plane:
    SOUND_SPEED = 340.0

    def __init__(self):
        self.pos    = np.array([0.0, PLANE_GROUND_Y, -2000.0])
        self.vel    = np.zeros(3)
        self.yaw    = 0.0    # yaw=0 => nez vers +Z = sens du decollage
        self.pitch  = 0.0
        self.roll   = 0.0
        self.pitch_rate = 0.0
        self.roll_rate  = 0.0
        self.yaw_rate   = 0.0
        # throttle_cmd = ce que le pilote demande (0-1)
        # throttle     = poussee reelle (monte lentement comme un vrai reacteur)
        self.throttle_cmd = 0.0
        self.throttle     = 0.0
        self.aileron    = 0.0
        self.elevator   = 0.0
        self.rudder     = 0.0
        self.spoilers   = 0.0
        self.gear_down  = True
        self.flaps      = 0
        self.on_ground  = True
        self.airborne   = False
        self.stabilize_assist = False
        self.runway_align     = 0     # -1/0/+1 alignement axe piste
        # Alt hold
        self.alt_hold        = False
        self.alt_hold_target = 0.0
        # Telemetry
        self.speed_kmh  = 0.0
        self.altitude_m = 0.0
        self.heading    = 0.0
        self.vspeed     = 0.0
        self.mach       = 0.0
        self.aoa_deg    = 0.0
        self.g_load     = 1.0
        self._prev_on_ground = True
        self._prev_gear      = True
        self._prev_flaps     = 0
        self._touchdown_vspeed = 0.0
        self.rail_mode         = False
        self.rail_mode         = False
        self.rail_mode         = False  # rail x=0 actif en vol
        # Params aero - A320 realiste mais pilotable
        self.mass        = 32000.0
        self.max_thrust  = MAX_THRUST_N
        self.wing_area   = WING_AREA_M2
        self.wing_span   = WING_SPAN_M
        self.AR        = self.wing_span**2 / self.wing_area
        self.e_oswald  = 0.85
        self.Cl_alpha  = 7.2
        self.Cl0       = 0.28
        self.Cl_max    = 1.85
        self.alpha_stall = math.radians(17.0)
        self.Cd0       = 0.024
        self.v_rotate  = 44.0       # m/s = 234 km/h -- vitesse de rotation (accessible)
        self.v_stall_ref = 40.0     # m/s = 198 km/h - decrochage
        self.v_max     = 270.0      # m/s vitesse structurelle max
        self.v_flap_max= 82.0       # m/s vitesse max sortie volets
        # Spool-up reacteur: monte en 9s, descend en 6s
        self.spool_up_rate   = 1.0 / 9.0
        self.spool_down_rate = 1.0 / 6.0
        self._turb       = np.zeros(3)
        self._turb_phase = np.random.uniform(0, 2*math.pi, 6)
        self._wind_phase = 0.0

    def toggle_alt_hold(self):
        self.alt_hold = not self.alt_hold
        if self.alt_hold:
            self.alt_hold_target = self.altitude_m

    def forward(self):
        yr = math.radians(self.yaw)
        pr = math.radians(self.pitch)
        return np.array([
            math.sin(yr)*math.cos(pr),
            math.sin(pr),
            math.cos(yr)*math.cos(pr)
        ])

    def up_body(self):
        rr = math.radians(self.roll)
        pr = math.radians(self.pitch)
        yr = math.radians(self.yaw)
        return np.array([
            -math.sin(rr)*math.cos(yr) - math.cos(rr)*math.sin(pr)*math.sin(yr),
             math.cos(rr)*math.cos(pr),
             math.sin(rr)*math.sin(yr) - math.cos(rr)*math.sin(pr)*math.cos(yr)
        ])

    def _turbulence(self, dt, alt):
        self._wind_phase += dt * 0.03
        self._turb_phase += dt * np.array([0.31, 0.19, 0.27, 0.23, 0.17, 0.13])
        intensity = max(0.0, 1.0 - alt/2200.0) * 0.40 + 0.05
        wx = intensity * (math.sin(self._turb_phase[0])*0.4 + math.sin(self._turb_phase[3])*0.25)
        wy = intensity * (math.sin(self._turb_phase[1])*0.15) * 0.25
        wz = intensity * (math.sin(self._turb_phase[2])*0.4 + math.sin(self._turb_phase[5])*0.25)
        wm = np.array([0.30*math.sin(self._wind_phase), 0.0, 0.20*math.cos(self._wind_phase*0.65)])
        self._turb = wm + np.array([wx, wy, wz])
        return self._turb

    def update(self, dt, sounds=None):
        # -- Spool-up reacteur (inertie realiste)
        # Le throttle reel monte/descend lentement vers la commande pilote
        if self.throttle_cmd > self.throttle:
            self.throttle = min(self.throttle_cmd,
                                self.throttle + self.spool_up_rate * dt)
        else:
            self.throttle = max(self.throttle_cmd,
                                self.throttle - self.spool_down_rate * dt)

        rho_sl = 1.225
        g      = 9.81
        alt    = max(0.0, float(self.pos[1]))
        T      = 288.15 - 0.0065 * alt
        rho    = max(rho_sl * (T/288.15)**4.256, 0.01)
        speed  = float(np.linalg.norm(self.vel))
        self.speed_kmh  = speed * 3.6
        self.altitude_m = alt
        self.heading    = float(self.yaw) % 360.0
        self.vspeed     = float(self.vel[1])
        self.mach       = speed / self.SOUND_SPEED
        fwd  = self.forward()
        up_b = self.up_body()
        wind       = self._turbulence(dt, alt)
        vel_air    = self.vel - wind
        speed_air  = max(float(np.linalg.norm(vel_air)), 0.01)
        hspeed     = math.sqrt(vel_air[0]**2 + vel_air[2]**2)
        fp         = math.atan2(vel_air[1], max(hspeed, 0.01))
        aoa        = math.radians(self.pitch) - fp
        self.aoa_deg = math.degrees(aoa)
        eff_flap   = self.flaps if speed_air < self.v_flap_max else 0
        flap_Cl    = eff_flap * 0.22
        flap_Cd    = eff_flap * 0.052
        Cl_lin     = max(-0.35, min(self.Cl_max+flap_Cl, self.Cl0+self.Cl_alpha*aoa+flap_Cl))
        alpha_s    = self.alpha_stall * (1.0 + eff_flap*0.12)
        sr         = max(0.0, min(1.0, (abs(aoa)-alpha_s*0.82) / (alpha_s*0.38)))
        sa         = (sr*0.18*(1.0 if math.sin(time.time()*3.1)>0 else -1.2)
                     if sr>0.15 and not self.on_ground else 0.0)
        Cl         = Cl_lin * (1.0 - sr*0.72) + sa
        ge_h       = alt / max(self.wing_span, 0.1)
        ge         = 1.0 + 0.38*max(0.0, 1.0-ge_h)*math.exp(-ge_h*1.4)
        f_lift     = up_b * (0.5*rho*speed_air**2*self.wing_area*Cl*ge)
        Cd_ind     = max(0.0, Cl)**2 / (math.pi*self.AR*self.e_oswald)
        Cd_stall   = sr**2 * 0.55
        Cd_mach    = 0.028*(self.mach-0.72)**2*18.0 if self.mach > 0.72 else 0.0
        Cd         = (self.Cd0 + Cd_ind + flap_Cd + Cd_stall + Cd_mach
                      + self.spoilers*0.14 + (0.033 if self.gear_down else 0.0))
        f_drag     = -(vel_air/speed_air) * (0.5*rho*speed_air**2*self.wing_area*Cd)
        f_thrust   = (fwd * self.throttle * self.max_thrust
                      * min(1.0, rho/rho_sl)
                      * max(0.0, 1.0 - 0.35*max(0, self.mach-0.85)))
        f_grav     = np.array([0.0, -self.mass*g, 0.0])
        acc        = (f_thrust + f_lift + f_drag + f_grav) / self.mass
        self.g_load= float(np.dot(acc + np.array([0,g,0]), up_b) / g)

        # Alt hold
        if self.alt_hold and not self.on_ground and speed_air > 55:
            alt_err     = self.alt_hold_target - alt
            vspeed_tgt  = max(-10.0, min(10.0, alt_err*0.40))
            vspeed_err  = vspeed_tgt - self.vspeed
            acc[1]     += vspeed_err * 2.5
            if speed_air < 90 and self.throttle < 0.95:
                self.throttle = min(1.0, self.throttle + 0.015)

        self.vel += acc * dt
        self.pos += self.vel * dt
        s = float(np.linalg.norm(self.vel))
        if s > self.v_max:
            self.vel *= self.v_max / s

        # Sons moteur/vent
        if sounds:
            sounds["engine"].set_volume(min(1.0, self.throttle*0.85+0.10)*0.7)
            sounds["wind"].set_volume(min(1.0, (speed_air/150.0)**1.4)*0.45)
            if not self.on_ground and self.speed_kmh < self.v_stall_ref*3.6*0.90:
                if not pygame.mixer.Channel(3).get_busy():
                    pygame.mixer.Channel(3).play(sounds["stall"], loops=-1)
            else:
                pygame.mixer.Channel(3).stop()

        # Auto-rentrer le train apres decollage (reduit la trainee)
        # Un train sorti coute Cd +0.033 : sans ca l avion plafonne en vitesse
        if not self.on_ground and self.altitude_m > 15.0 and self.gear_down:
            self.gear_down = False

        # Sol
        self._prev_on_ground = self.on_ground
        if self.pos[1] <= PLANE_GROUND_Y:
            self.pos[1] = PLANE_GROUND_Y
            if self.vel[1] < 0:
                self._touchdown_vspeed = abs(float(self.vel[1]))
                if (sounds and "touchdown" in sounds
                        and not self._prev_on_ground and self._touchdown_vspeed > 0.5):
                    sounds["touchdown"].play()
                self.vel[1] = 0.0
            self.on_ground = True
            self.gear_down = True
            hv  = np.array([self.vel[0], 0.0, self.vel[2]])
            hs  = float(np.linalg.norm(hv))
            if hs > 0.01:
                dec = 0.038 * 9.81 * dt
                self.vel[0] -= (hv[0]/hs) * min(dec, hs)
                self.vel[2] -= (hv[2]/hs) * min(dec, hs)
            # Friction laterale : legere si alignement actif (Q/B ou D-pad)
            if self.runway_align != 0:
                self.vel[0] *= max(0.0, 1.0 - 2.5 * dt)
            else:
                self.vel[0] *= max(0.0, 1.0 - 16.0 * dt)
            self.pitch = max(-1.5, min(14.0, self.pitch))
            if self.runway_align == 0:
                self.roll  = 0.0
                self.roll_rate = 0.0
            else:
                self.roll = max(-28.0, min(28.0, self.roll))
            if self.alt_hold:
                self.alt_hold = False
        else:
            self.on_ground = False
            self.airborne  = True

        if sounds:
            if self.gear_down != self._prev_gear:
                sounds["gear"].play()
            if self.flaps != self._prev_flaps:
                sounds["flaps"].play()
        self._prev_gear  = self.gear_down
        self._prev_flaps = self.flaps

        # Dynamique rotation - molle et pilotable
        # eff: efficacite des gouvernes (quasi-nul au sol, max en vol)
        eff = min(1.0, speed_air / max(self.v_rotate * 0.85, 1.0))
        tau = 0.28    # inertie de rotation (plus grand = plus mou)

        # Amortissements naturels (stabilite)
        dp = -0.55 * self.pitch_rate - 0.20 * self.vspeed / max(speed_air, 1)
        dr = -0.82 * self.roll_rate
        dy = -0.92 * self.yaw_rate

        # Commandes pilote - sensibilite reduite pour etre pilotable
        rt = self.aileron  * 28.0 * eff + dr
        pt = -self.elevator * 8.0 * eff + dp   # elevator beaucoup moins brutal
        yt = self.rudder   * 10.0 * eff + dy

        if not self.on_ground:
            # Couplage aileron/lacet (virage coordonne)
            yt += self.aileron * 0.4
            rt += self.aileron * 1.8 - self.yaw_rate * 0.3
            # Stabilisation pitch neutre (empeche cabrage sauvage)
            # Seulement si pas d'input elevator
            if abs(self.elevator) < 0.05:
                pt += -self.pitch * 0.35 - self.vspeed * 0.28
            # Aide stabilisation (SHIFT / clic stick)
            if self.stabilize_assist:
                pt += -self.pitch * 1.0 - self.vspeed * 0.8
                rt += -self.roll  * 1.2
        else:
            # Au sol : rotation a partir de ~150 km/h (170*0.88)
            # Reponse VIVE pour qu'on voie le nez se lever des qu'on tire
            # l'analogue, mais pitch limite a 12 deg pour rester realiste.
            if self.speed_kmh >= 140.0:
                pt = -self.elevator * 16.0 * eff + dp
                pt = max(-12.0, min(12.0, pt))
                # Tenir l'assiette autour de 10-12 deg (pas de sur-cabrage)
                if self.pitch >= 12.5:
                    pt = (12.0 - self.pitch) * 2.5   # ramene vers 10.5
            else:
                pt = -self.pitch * 3.5
            rt = -self.roll * 3.0

        self.roll_rate  += (rt - self.roll_rate)  * dt / tau
        # Tangage : inertie plus courte au sol (rotation vive et visible)
        tau_pitch = 0.16 if self.on_ground else tau
        self.pitch_rate += (pt - self.pitch_rate) * dt / tau_pitch
        self.yaw_rate   += (yt - self.yaw_rate)   * dt / tau

        self.roll  += self.roll_rate  * dt
        self.pitch += self.pitch_rate * dt
        self.yaw   += self.yaw_rate   * dt

        self.pitch = max(-45.0, min(45.0, self.pitch))
        self.roll  = max(-70.0, min(70.0, self.roll))
        self.yaw   = self.yaw % 360.0

        # Retour au plat si aileron neutre
        if abs(self.aileron) < 0.04 and not self.on_ground and self.runway_align == 0:
            self.roll *= (1.0 - 0.55 * dt)

        # Alignement axe piste x=0 — effet visible (roulis + lacet + derive)
        if self.runway_align != 0:
            steer = float(self.runway_align)
            x_err = -float(self.pos[0])
            bank_target = steer * 24.0 + max(-14.0, min(14.0, x_err * 0.18))
            self.roll += (bank_target - self.roll) * min(1.0, 6.0 * dt)
            if abs(x_err) > 2.0:
                yaw_corr = max(-55.0, min(55.0, x_err * 0.42))
                self.yaw = (self.yaw + yaw_corr * dt) % 360.0
            if self.on_ground:
                pull = steer * 95.0 + x_err * 38.0
                self.vel[0] = self.vel[0] * 0.90 + pull * 0.40
            else:
                pull = steer * 62.0 + x_err * 24.0
                self.vel[0] = self.vel[0] * 0.94 + pull * 0.32
            pull = max(-160.0, min(160.0, pull))
            self.pos[0] += pull * dt

        # RAIL : pos[0]=0 vel[0]=0 apres tous les calculs aero
        if self.rail_mode and not self.on_ground:
            self.pos[0] = 0.0
            self.vel[0] = 0.0

        # RAIL : pos[0]=0 vel[0]=0 apres tous les calculs aero
        if self.rail_mode and not self.on_ground:
            self.pos[0] = 0.0
            self.vel[0] = 0.0

        # ═══════════════════════════════════════════════════
        #  RAIL PHYSIQUE  --  pos[0]=0, vel[0]=0
#  Place ICI = toute derniere instruction de update().
#  Tout le calcul aero precedent (portance laterale,
#  roulis, turbulences) se termine avant cette ligne.
#  On ecrase x apres coup dans le meme cycle.
#  Frame suivante : vel[0] = 0 => acc laterale = 0.
        # ═══════════════════════════════════════════════════
        if self.rail_mode and not self.on_ground:
            self.pos[0] = 0.0
            self.vel[0] = 0.0

# ---------------------------------------------
#  CAM?RA
# ---------------------------------------------
class ChaseCamera:
    """
    4 camera modes:
    REAR   - behind the plane (GT-style, default)
    FRONT  - in front, looking back
    LEFT   - left side profile
    RIGHT  - right side profile
    COCKPIT- first person inside cockpit
    """
    def __init__(self, plane):
        # Derriere l'avion : plane face +Z, donc derriere = z - 30
        self.pos    = np.array([0.0, 8.0, plane.pos[2]-30.0])
        self.target = plane.pos.copy()
        # Modes: REAR=behind, FRONT=facing plane, LEFT/RIGHT=profile, COCKPIT=FPS
        self.modes    = ["REAR","FRONT","LEFT","RIGHT","COCKPIT"]
        self.mode_idx = 0
        self.lag  = 0.06   # camera smoothing

    @property
    def mode(self): return self.modes[self.mode_idx]

    def next_mode(self): self.mode_idx = (self.mode_idx+1) % len(self.modes)

    def update(self, plane, dt):
        fwd   = plane.forward()
        up    = np.array([0.0, 1.0, 0.0])
        right = np.cross(fwd, up)
        right /= (np.linalg.norm(right) + 1e-8)

        mode = self.mode
        if mode == "REAR":
            # Derriere l'avion - la camera suit depuis l'arriere
            # fwd = direction vers laquelle l'avion avance (+Z quand yaw=0)
            # camera = en arriere de fwd, legere hauteur
            ip = plane.pos - fwd*28.0 + up*7.0
            it = plane.pos + fwd*10.0 + up*1.0
        elif mode == "FRONT":
            # In front of plane, looking backward toward cockpit
            ip = plane.pos + fwd*50.0 + up*8.0
            it = plane.pos - fwd*5.0  + up*2.0
        elif mode == "LEFT":
            # Left side profile
            ip = plane.pos - right*42.0 + up*8.0
            it = plane.pos + up*2.0
        elif mode == "RIGHT":
            # Right side profile
            ip = plane.pos + right*42.0 + up*8.0
            it = plane.pos + up*2.0
        elif mode == "COCKPIT":
            # First-person inside cockpit
            ip = plane.pos + up*2.8 + fwd*2.5
            it = plane.pos + fwd*500.0 + up*1.0

        a = 1.0 - math.exp(-dt / max(self.lag, 0.001))
        self.pos    += (ip - self.pos) * a
        self.target += (it - self.target) * a
        if self.pos[1] < 1.8: self.pos[1] = 1.8

    def apply(self):
        # Not used anymore (modern renderer uses lookat directly)
        pass

# ---------------------------------------------
#  UTILITAIRES RENDU 3D
# ---------------------------------------------

# -*- coding: ascii -*-
# RENDER_MODERN - OpenGL 3.3 shaders replacing legacy glBegin/glEnd
# Dropped in between part1 and part2 of mission1.py

import ctypes
from OpenGL.GL import shaders as _shaders

# ---------------------------------------------
#  SHADERS SOURCE  (pure ASCII, no accents)
# ---------------------------------------------

_VS_WORLD = (
    "#version 330 core\n"
    "layout(location=0) in vec3 aPos;\n"
    "layout(location=1) in vec3 aNorm;\n"
    "layout(location=2) in vec3 aCol;\n"
    "uniform mat4 uMVP;\n"
    "uniform mat4 uModel;\n"
    "out vec3 vNorm;\n"
    "out vec3 vCol;\n"
    "out vec3 vWorldPos;\n"
    "void main(){\n"
    "  vNorm     = mat3(transpose(inverse(uModel)))*aNorm;\n"
    "  vCol      = aCol;\n"
    "  vWorldPos = vec3(uModel*vec4(aPos,1.0));\n"
    "  gl_Position = uMVP*vec4(aPos,1.0);\n"
    "}\n"
)

_FS_WORLD = (
    "#version 330 core\n"
    "in vec3 vNorm;\n"
    "in vec3 vCol;\n"
    "in vec3 vWorldPos;\n"
    "out vec4 FragColor;\n"
    "uniform vec3 uSunDir;\n"
    "uniform vec3 uSunColor;\n"
    "uniform vec3 uAmbient;\n"
    "uniform vec3 uCamPos;\n"
    "uniform float uAlpha;\n"
    "void main(){\n"
    "  vec3 N = normalize(vNorm);\n"
    "  vec3 L = normalize(uSunDir);\n"
    "  vec3 V = normalize(uCamPos - vWorldPos);\n"
    "  vec3 H = normalize(L + V);\n"
    "  float d = max(dot(N, L), 0.0);\n"
    "  vec3 diff = vCol * uSunColor * d;\n"
    "  float sky = max(dot(N, vec3(0.0,1.0,0.0)), 0.0) * 0.35;\n"
    "  vec3 fill = vCol * vec3(0.45,0.55,0.70) * sky;\n"
    "  vec3 amb = vCol * uAmbient * 0.6;\n"
    "  float spec = pow(max(dot(N, H), 0.0), 24.0) * d;\n"
    "  vec3 specular = uSunColor * spec * 0.25;\n"
    "  vec3 col = amb + diff + fill + specular;\n"
    "  float lum = dot(col, vec3(0.299, 0.587, 0.114));\n"
    "  col = mix(vec3(lum), col, 1.25);\n"
    "  col = (col * (2.51*col + 0.03)) / (col * (2.43*col + 0.59) + 0.14);\n"
    "  col = pow(max(col, vec3(0.0)), vec3(1.0/2.2));\n"
    "  FragColor = vec4(col, uAlpha);\n"
    "}\n"
)

_VS_SKY = (
    "#version 330 core\n"
    "layout(location=0) in vec3 aPos;\n"
    "uniform mat4 uView;\n"
    "uniform mat4 uProj;\n"
    "out vec3 vDir;\n"
    "void main(){\n"
    "  vDir = aPos;\n"
    "  mat4 v = mat4(mat3(uView));\n"
    "  vec4 p = uProj*v*vec4(aPos,1.0);\n"
    "  gl_Position = p.xyww;\n"
    "}\n"
)

_FS_SKY = (
    "#version 330 core\n"
    "in vec3 vDir;\n"
    "out vec4 FragColor;\n"
    "uniform vec3 uSkyTop;\n"
    "uniform vec3 uSkyBot;\n"
    "uniform float uTime;\n"
    "void main(){\n"
    "  vec3 d = normalize(vDir);\n"
    "  float t = clamp(d.y*0.5+0.5, 0.0, 1.0);\n"
    "  vec3 col = mix(uSkyBot, uSkyTop, smoothstep(0.0,0.6,t));\n"
    "  col = mix(vec3(0.04,0.05,0.07), col, smoothstep(-0.05,0.08,d.y));\n"
    "  float sa = dot(d, normalize(vec3(0.4,0.2,0.9)));\n"
    "  col += vec3(1.0,0.9,0.7)*pow(max(sa,0.0),18.0)*0.5;\n"
    "  col = col/(col+vec3(1.0));\n"
    "  col = pow(max(col,vec3(0.0)), vec3(1.0/2.2));\n"
    "  FragColor = vec4(col, 1.0);\n"
    "}\n"
)

_VS_GROUND = (
    "#version 330 core\n"
    "layout(location=0) in vec3 aPos;\n"
    "layout(location=1) in vec3 aNorm;\n"
    "layout(location=2) in vec3 aCol;\n"
    "uniform mat4 uMVP;\n"
    "out vec3 vCol;\n"
    "out vec2 vUV;\n"
    "out float vDist;\n"
    "void main(){\n"
    "  vCol = aCol;\n"
    "  vUV  = aPos.xz * 0.02;\n"
    "  vDist= length(aPos.xz);\n"
    "  gl_Position = uMVP*vec4(aPos,1.0);\n"
    "}\n"
)

_FS_GROUND = (
    "#version 330 core\n"
    "in vec3 vCol;\n"
    "in vec2 vUV;\n"
    "in float vDist;\n"
    "out vec4 FragColor;\n"
    "uniform int   uZoneId;\n"
    "uniform float uTime;\n"
    "void main(){\n"
    "  vec3 col = vCol;\n"
    "  if(uZoneId == 0 || uZoneId == 1 || uZoneId == 5){\n"
    "    vec2 g = abs(fract(vUV-0.5)-0.5)/fwidth(vUV);\n"
    "    float line = min(g.x,g.y);\n"
    "    float grid = 1.0-min(line,1.0);\n"
    "    col = col + vec3(0.0,0.06,0.02)*grid*0.4;\n"
    "  } else if(uZoneId == 2){\n"
    "    float wave = sin(vUV.x*8.0+uTime*1.2)*sin(vUV.y*6.0+uTime*0.9)*0.04;\n"
    "    col = col + vec3(0.0, 0.04, 0.12)*wave + vec3(0.0,0.02,0.08);\n"
    "  } else if(uZoneId == 4){\n"
    "    vec2 g2 = abs(fract(vUV*10.0-0.5)-0.5)/fwidth(vUV*10.0);\n"
    "    float road = 1.0-min(min(g2.x,g2.y),1.0);\n"
    "    col = col + vec3(0.05,0.05,0.06)*road;\n"
    "  }\n"
    "  float fade = 1.0-smoothstep(18000.0,28000.0,vDist);\n"
    "  col = col/(col+vec3(1.0));\n"
    "  col = pow(max(col,vec3(0.0)), vec3(1.0/2.2));\n"
    "  FragColor = vec4(col, fade);\n"
    "}\n"
)

_VS_HUD = (
    "#version 330 core\n"
    "layout(location=0) in vec2 aPos;\n"
    "layout(location=1) in vec2 aUV;\n"
    "out vec2 vUV;\n"
    "void main(){\n"
    "  vUV = aUV;\n"
    "  gl_Position = vec4(aPos, 0.0, 1.0);\n"
    "}\n"
)

_FS_HUD = (
    "#version 330 core\n"
    "in vec2 vUV;\n"
    "out vec4 FragColor;\n"
    "uniform sampler2D uTex;\n"
    "void main(){\n"
    "  FragColor = texture(uTex, vUV);\n"
    "}\n"
)

# ---------------------------------------------
#  MATH HELPERS
# ---------------------------------------------

def _perspective(fov_deg, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov_deg) / 2.0)
    m = np.zeros((4,4), dtype=np.float32)
    m[0,0] = f / aspect
    m[1,1] = f
    m[2,2] = (far + near) / (near - far)
    m[2,3] = (2.0 * far * near) / (near - far)
    m[3,2] = -1.0
    return m

def _lookat(eye, center, up):
    f = center - eye; f /= np.linalg.norm(f)
    r = np.cross(f, up); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    m = np.eye(4, dtype=np.float32)
    m[0,:3]=r; m[1,:3]=u; m[2,:3]=-f
    m[0,3]=-np.dot(r,eye); m[1,3]=-np.dot(u,eye); m[2,3]=np.dot(f,eye)
    return m

def _translate(tx, ty, tz):
    m = np.eye(4, dtype=np.float32)
    m[0,3]=tx; m[1,3]=ty; m[2,3]=tz
    return m

def _rot_y(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float32)
    m[0,0]=c; m[0,2]=s; m[2,0]=-s; m[2,2]=c
    return m

def _rot_x(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float32)
    m[1,1]=c; m[1,2]=-s; m[2,1]=s; m[2,2]=c
    return m

def _rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4, dtype=np.float32)
    m[0,0]=c; m[0,1]=-s; m[1,0]=s; m[1,1]=c
    return m

def _scale(sx, sy, sz):
    m = np.eye(4, dtype=np.float32)
    m[0,0]=sx; m[1,1]=sy; m[2,2]=sz
    return m

def _u_mat4(prog, name, mat):
    glUniformMatrix4fv(glGetUniformLocation(prog, name), 1, GL_TRUE, mat)

def _u_vec3(prog, name, v):
    glUniform3f(glGetUniformLocation(prog, name), float(v[0]), float(v[1]), float(v[2]))

def _u_f(prog, name, v):
    glUniform1f(glGetUniformLocation(prog, name), float(v))

def _u_i(prog, name, v):
    glUniform1i(glGetUniformLocation(prog, name), int(v))

# ---------------------------------------------
#  MESH BUILDER
#  Each vertex = [x,y,z, nx,ny,nz, r,g,b]  (9 floats)
# ---------------------------------------------

def _make_vao(verts_np, indices_np):
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    ebo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, verts_np.nbytes, verts_np, GL_STATIC_DRAW)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices_np.nbytes, indices_np, GL_STATIC_DRAW)
    stride = 9 * 4
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(12))
    glEnableVertexAttribArray(1)
    glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(24))
    glEnableVertexAttribArray(2)
    glBindVertexArray(0)
    return vao, len(indices_np)

def _make_sky_vao():
    S = 1.0
    v = []
    faces = [
        [(-S,S,-S),(S,S,-S),(S,S,S),(-S,S,S)],
        [(-S,-S,-S),(S,-S,-S),(S,-S,S),(-S,-S,S)],
        [(-S,-S,S),(-S,-S,-S),(-S,S,-S),(-S,S,S)],
        [(S,-S,S),(S,-S,-S),(S,S,-S),(S,S,S)],
        [(-S,-S,-S),(S,-S,-S),(S,S,-S),(-S,S,-S)],
        [(-S,-S,S),(S,-S,S),(S,S,S),(-S,S,S)],
    ]
    verts = []; idx = []
    for fi, corners in enumerate(faces):
        b = fi * 4
        for (x,y,z) in corners:
            verts += [x,y,z, 0,1,0, 1,1,1]
        idx += [b,b+1,b+2, b,b+2,b+3]
    v = np.array(verts, dtype=np.float32)
    i = np.array(idx, dtype=np.uint32)
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    ebo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, v.nbytes, v, GL_STATIC_DRAW)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, i.nbytes, i, GL_STATIC_DRAW)
    stride = 9*4
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glBindVertexArray(0)
    return vao, len(idx)

class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.tris  = []
    def add_quad(self, p0, p1, p2, p3, col, normal=None):
        if normal is None:
            e1 = np.array(p1)-np.array(p0)
            e2 = np.array(p2)-np.array(p0)
            n  = np.cross(e1, e2)
            l  = np.linalg.norm(n)
            n  = (n/l).tolist() if l > 1e-8 else [0,1,0]
        else:
            n = list(normal)
        b = len(self.verts) // 9
        for p in [p0,p1,p2,p3]:
            self.verts += list(p) + n + list(col)
        self.tris += [b, b+1, b+2, b, b+2, b+3]
    def add_box(self, cx, cy, cz, w, h, d, col):
        x1,x2 = cx-w/2, cx+w/2
        y1,y2 = cy, cy+h
        z1,z2 = cz-d/2, cz+d/2
        faces = [
            ([0,0,-1],[(x1,y1,z1),(x2,y1,z1),(x2,y2,z1),(x1,y2,z1)]),
            ([0,0, 1],[(x2,y1,z2),(x1,y1,z2),(x1,y2,z2),(x2,y2,z2)]),
            ([-1,0,0],[(x1,y1,z2),(x1,y1,z1),(x1,y2,z1),(x1,y2,z2)]),
            ([1, 0,0],[(x2,y1,z1),(x2,y1,z2),(x2,y2,z2),(x2,y2,z1)]),
            ([0, 1,0],[(x1,y2,z1),(x2,y2,z1),(x2,y2,z2),(x1,y2,z2)]),
            ([0,-1,0],[(x1,y1,z2),(x2,y1,z2),(x2,y1,z1),(x1,y1,z1)]),
        ]
        for n, corners in faces:
            self.add_quad(*corners, col=col, normal=n)
    def add_cylinder(self, cx, cy, cz, r, h, col, n=16):
        for i in range(n):
            a1 = 2*math.pi*i/n
            a2 = 2*math.pi*(i+1)/n
            x1,z1 = r*math.cos(a1), r*math.sin(a1)
            x2,z2 = r*math.cos(a2), r*math.sin(a2)
            nx1,nz1 = x1/r, z1/r
            nx2,nz2 = x2/r, z2/r
            b = len(self.verts)//9
            self.verts += [cx+x1,cy,   cz+z1, nx1,0,nz1, *col]
            self.verts += [cx+x2,cy,   cz+z2, nx2,0,nz2, *col]
            self.verts += [cx+x2,cy+h, cz+z2, nx2,0,nz2, *col]
            self.verts += [cx+x1,cy+h, cz+z1, nx1,0,nz1, *col]
            self.tris  += [b,b+1,b+2, b,b+2,b+3]
        for yc, flip in [(cy,-1),(cy+h,1)]:
            ci = len(self.verts)//9
            self.verts += [cx,yc,cz, 0,flip,0, *col]
            for i in range(n):
                a = 2*math.pi*i/n
                self.verts += [cx+r*math.cos(a),yc,cz+r*math.sin(a), 0,flip,0, *col]
            for i in range(n):
                i0 = ci+1+i; i1 = ci+1+(i+1)%n
                if flip > 0: self.tris += [ci,i0,i1]
                else:        self.tris += [ci,i1,i0]
    def add_tube(self, pts_a, pts_b, col):
        """Connect two rings of points with quads - makes smooth tubes."""
        n = len(pts_a)
        for i in range(n):
            j = (i+1) % n
            p0 = pts_a[i]; p1 = pts_a[j]
            p2 = pts_b[j]; p3 = pts_b[i]
            self.add_quad(p0, p1, p2, p3, col=col)

    def make_oval_ring(self, z, cx, cy, rx, ry, n=16):
        """Generate an oval cross-section ring at position z."""
        pts = []
        for i in range(n):
            a = 2*math.pi*i/n
            x = cx + rx*math.cos(a)
            y = cy + ry*math.sin(a)
            pts.append((x, y, z))
        return pts

    def cap_ring(self, ring, col, flip=False):
        """Close a ring with a fan."""
        cx = sum(p[0] for p in ring)/len(ring)
        cy = sum(p[1] for p in ring)/len(ring)
        cz = sum(p[2] for p in ring)/len(ring)
        ci = len(self.verts)//9
        self.verts += [cx,cy,cz, 0,1 if not flip else -1,0, *col]
        for p in ring:
            self.verts += [*p, 0,1 if not flip else -1,0, *col]
        n = len(ring)
        for i in range(n):
            i0 = ci+1+i; i1 = ci+1+(i+1)%n
            if not flip: self.tris += [ci,i0,i1]
            else:        self.tris += [ci,i1,i0]

    def build(self):
        v = np.array(self.verts, dtype=np.float32)
        i = np.array(self.tris,  dtype=np.uint32)
        return _make_vao(v, i)

# ---------------------------------------------
#  SCENE GEOMETRY BUILDERS
# ---------------------------------------------


def _gen_apron_planes(name):
    """Avions gares sur les cotes du tarmac — jamais sur l'axe piste."""
    pos = []
    if name == "CDG":
        rows_l = [-165, -210, -265, -320, -385, -455, -530]
        rows_r = [165, 210, 265, 320, 385, 455, 530]
        for xi, x in enumerate(rows_l):
            for i in range(max(5, 13 - xi)):
                pos.append((x, -1750 - i * (36 + xi * 2)))
        for xi, x in enumerate(rows_r):
            for i in range(max(4, 10 - xi)):
                pos.append((x, -1720 - i * (36 + xi * 2)))
    else:
        # NORD : apron lateral uniquement (cote seuil d'approche, hors couloir)
        rows_l = [-175, -225, -285, -350, -420, -500, -590]
        rows_r = [175, 225, 285, 350, 420, 500, 590]
        for xi, x in enumerate(rows_l):
            for i in range(max(4, 11 - xi)):
                pos.append((x, -1100 - xi * 40 - i * 38))
        for xi, x in enumerate(rows_r):
            for i in range(max(4, 10 - xi)):
                pos.append((x, -1080 - xi * 38 - i * 36))
        # Quelques avions cote est/ouest loin du couloir final (+Z)
        for x in (-620, -480, 480, 620):
            for i in range(5):
                pos.append((x, 1800 + i * 90))
    return pos


def _runway_steer_inputs(plane, steer):
    """
    steer : -1 = gauche, +1 = droite, 0 = neutre
    Ramene l'avion vers l'axe central (x=0) — sol ET vol.
    """
    if steer == 0:
        return 0.0, 0.0
    x_err = -float(plane.pos[0])
    if plane.on_ground:
        ail = steer * 0.95 + max(-0.45, min(0.45, x_err * 0.022))
        rud = steer * 0.72 + max(-0.28, min(0.28, x_err * 0.014))
    else:
        ail = steer * 0.78 + max(-0.50, min(0.50, x_err * 0.016))
        rud = steer * 0.58 + max(-0.32, min(0.32, x_err * 0.010))
    return max(-1.0, min(1.0, ail)), max(-1.0, min(1.0, rud))


def _read_align_steer(keys):
    """AZERTY (Q/B) + QWERTY (A/D) — pygame utilise la position physique des touches."""
    if keys[K_q] or keys[K_a]:
        return -1
    if keys[K_b] or keys[K_d]:
        return 1
    return 0


def _in_desert_zone(z):
    return DESERT_Z_MIN <= float(z) < DESERT_Z_MAX


# =============================================================
#  AIRPORT SCENE SYSTEM
#  Regroupe tous les elements statiques de l aeroport dans
#  une classe reutilisable.
#  Avantage : on peut instancier CDG et NORD separement.
# =============================================================

class AirportScene:
    """
    Construit et maintient les meshes statiques d un aeroport :
    - piste amelioree (beton sombre, marquages)
    - fleches guidage decollage (bleues/vertes selon phase)
    - batiments terminal + tour de controle
    - avions gares
    - personnels au sol (NPCs statiques)
    - feux de piste

    Usage
    -----
    cdg  = AirportScene(offset_x=0,   offset_z=0,          name="CDG")
    nord = AirportScene(offset_x=0,   offset_z=DEST_Z_OFFSET, name="NORD")
    """

    def __init__(self, offset_x, offset_z, name="AIRPORT"):
        self.ox      = offset_x
        self.oz      = offset_z
        self.name    = name
        # VAOs des differents sous-elements
        self.vao_runway      = None; self.n_runway      = 0
        self.vao_arrows_blue = None; self.n_arrows_blue = 0
        self.vao_arrows_green= None; self.n_arrows_green= 0
        self.vao_buildings   = None; self.n_buildings   = 0
        self.vao_parked      = None; self.n_parked      = 0
        self.vao_npcs        = None; self.n_npcs        = 0
        self.vao_lights      = None; self.n_lights      = 0
        self._blink_t        = 0.0

    def build(self):
        """Construit tous les meshes (appeler une seule fois au demarrage)."""
        self._build_runway()
        self._build_arrows()
        self._build_buildings()
        self._build_parked_planes()
        self._build_npcs()
        self._build_runway_lights()

    def _build_runway(self):
        """
        Piste plus realiste :
        - beton sombre (0.18 gris au lieu de 0.23)
        - ligne centrale jaune
        - bandes laterales jaunes
        - seuils de piste (zebras)
        - zone de touchdown (bandes courtes)
        """
        mb  = MeshBuilder()
        ox  = self.ox
        oz  = self.oz
        if self.name == "NORD":
            HL, HW = RUNWAY_HL_NORD, RUNWAY_HW_NORD
        else:
            HL, HW = RUNWAY_HL_MAIN, RUNWAY_HW_MAIN

        # -- Beton sombre (plus realiste)
        DARK_ASP = [0.16, 0.16, 0.18]
        mb.add_quad(
            (ox-HW, 0.01, oz-HL), (ox+HW, 0.01, oz-HL),
            (ox+HW, 0.01, oz+HL), (ox-HW, 0.01, oz+HL),
            col=DARK_ASP, normal=[0,1,0]
        )

        # -- Ligne centrale blanche (tirets)
        WHITE = [0.90, 0.90, 0.90]
        z = oz - HL + 60.0
        while z < oz + HL - 60.0:
            mb.add_quad(
                (ox-0.6, 0.02, z), (ox+0.6, 0.02, z),
                (ox+0.6, 0.02, z+30), (ox-0.6, 0.02, z+30),
                col=WHITE, normal=[0,1,0]
            )
            z += 60.0

        # -- Bandes laterales jaunes
        YELLOW = [0.88, 0.80, 0.08]
        for side_x in [ox - HW + 0.5, ox + HW - 1.0]:
            mb.add_quad(
                (side_x, 0.015, oz-HL), (side_x+0.8, 0.015, oz-HL),
                (side_x+0.8, 0.015, oz+HL), (side_x, 0.015, oz+HL),
                col=YELLOW, normal=[0,1,0]
            )

        # -- Seuils de piste (zebras blancs epais)
        for threshold_z in [oz - HL + 20, oz + HL - 120]:
            for i in range(8):
                stripe_x = ox - HW + 5 + i * (HW * 2 - 10) / 7
                mb.add_quad(
                    (stripe_x, 0.02, threshold_z),
                    (stripe_x + 3.5, 0.02, threshold_z),
                    (stripe_x + 3.5, 0.02, threshold_z + 55),
                    (stripe_x, 0.02, threshold_z + 55),
                    col=WHITE, normal=[0,1,0]
                )

        # -- Zone de touchdown (bandes courtes de part et d autre)
        TD_ORANGE = [0.92, 0.65, 0.12]
        for td_z_off in [oz - HL + 300, oz - HL + 450, oz - HL + 600]:
            for side_x in [ox - HW + 2, ox + HW - 8]:
                mb.add_quad(
                    (side_x, 0.02, td_z_off),
                    (side_x + 5, 0.02, td_z_off),
                    (side_x + 5, 0.02, td_z_off + 22),
                    (side_x, 0.02, td_z_off + 22),
                    col=TD_ORANGE, normal=[0,1,0]
                )

        # -- Designation de piste (grande bande de debut)
        mb.add_quad(
            (ox-8, 0.02, oz-HL+80), (ox+8, 0.02, oz-HL+80),
            (ox+8, 0.02, oz-HL+200), (ox-8, 0.02, oz-HL+200),
            col=WHITE, normal=[0,1,0]
        )

        self.vao_runway, self.n_runway = mb.build()

    def _build_arrows(self):
        """
        Fleches directionnelles sur la piste :
        - Bleues = phase ACCEL (accelerer)
        - Vertes = phase ROTATE (cabrer)
        Chaque fleche = corps + pointe en triangle.
        """
        def make_arrow_set(col):
            mb = MeshBuilder()
            ox, oz = self.ox, self.oz
            # Fleches dans la premiere moitie de piste
            z_start = oz - RUNWAY_HL_MAIN + 100
            for i in range(RUNWAY_ARROW_COUNT):
                az = z_start + i * RUNWAY_ARROW_SPACING
                if az > oz:
                    break
                AW = RUNWAY_ARROW_WIDTH
                AL = RUNWAY_ARROW_LENGTH
                # Corps de la fleche (rectangle)
                mb.add_quad(
                    (ox-AW*0.4, 0.04, az),
                    (ox+AW*0.4, 0.04, az),
                    (ox+AW*0.4, 0.04, az + AL*0.65),
                    (ox-AW*0.4, 0.04, az + AL*0.65),
                    col=col, normal=[0,1,0]
                )
                # Pointe (triangle via 2 quads formes triangulaires)
                mb.add_quad(
                    (ox-AW*0.7, 0.04, az + AL*0.60),
                    (ox+AW*0.7, 0.04, az + AL*0.60),
                    (ox+AW*0.1, 0.04, az + AL),
                    (ox-AW*0.1, 0.04, az + AL),
                    col=col, normal=[0,1,0]
                )
            return mb.build()

        BLUE  = [0.10, 0.55, 1.00]   # bleu electrique vif
        GREEN = [0.10, 1.00, 0.25]   # vert fluo vif
        self.vao_arrows_blue,  self.n_arrows_blue  = make_arrow_set(BLUE)
        self.vao_arrows_green, self.n_arrows_green = make_arrow_set(GREEN)

    def _build_buildings(self):
        """
        Batiments autour de l aeroport :
        - Terminal principal (formes distinctes selon CDG ou NORD)
        - Tour de controle avec feux
        - Hangars
        - Batiments techniques
        """
        mb  = MeshBuilder()
        ox  = self.ox
        oz  = self.oz

        if self.name == "CDG":
            self._build_cdg_buildings(mb, ox, oz)
        else:
            self._build_nord_buildings(mb, ox, oz)

        self.vao_buildings, self.n_buildings = mb.build()

    def _build_cdg_buildings(self, mb, ox, oz):
        """Terminal CDG : grand hub avec terminaux, satellites, hangars."""
        C_TERMINAL = [0.78, 0.80, 0.86]
        C_GLASS    = [0.38, 0.62, 0.88]
        C_TOWER    = [0.65, 0.68, 0.74]
        C_HANGAR   = [0.52, 0.54, 0.58]
        C_TARMAC   = [0.20, 0.20, 0.22]
        C_AMBER    = [0.82, 0.55, 0.12]
        C_JETWAY   = [0.44, 0.52, 0.70]
        C_VEHICLE  = [0.95, 0.75, 0.05]

        # Terminal central (immense)
        mb.add_box(ox, 0, oz-640, 620, 42, 220, C_TERMINAL)
        mb.add_box(ox, 42, oz-640, 620, 8, 220, C_GLASS)
        mb.add_box(ox, 12, oz-555, 600, 24, 24, C_GLASS)

        # Satellites
        for sx in (-430, -170, 170, 430):
            mb.add_box(ox+sx, 0, oz-860, 140, 34, 190, C_TERMINAL)
            mb.add_box(ox+sx, 34, oz-860, 140, 6, 190, C_GLASS)
            mb.add_box(ox+sx, 0, oz-745, 8, 22, 240, C_HANGAR)

        # Terminaux lateraux
        mb.add_box(ox-780, 0, oz-420, 360, 36, 520, C_TERMINAL)
        mb.add_box(ox-780, 36, oz-420, 360, 6, 520, C_GLASS)
        mb.add_box(ox+780, 0, oz-420, 360, 36, 520, C_TERMINAL)
        mb.add_box(ox+780, 36, oz-420, 360, 6, 520, C_GLASS)

        # Tours de controle
        mb.add_box(ox-130, 0, oz-800, 18, 110, 18, C_TOWER)
        mb.add_box(ox-130, 110, oz-800, 46, 20, 46, C_GLASS)
        mb.add_box(ox+200, 0, oz-740, 12, 72, 12, C_TOWER)
        mb.add_box(ox+200, 72, oz-740, 32, 14, 32, C_GLASS)
        mb.add_box(ox+280, 0, oz-900, 8, 68, 8, C_TOWER)
        mb.add_box(ox+280, 68, oz-900, 30, 12, 30, C_GLASS)

        # Hangars des deux cotes
        for hx, hz, hw, hd in [
            (-1150, -280, 220, 400), (-1150, 200, 190, 340),
            (1150, -280, 220, 400), (1150, 200, 190, 340),
            (-1400, -100, 180, 500), (1400, -100, 180, 500),
        ]:
            mb.add_box(ox+hx, 0, oz+hz, hw, 58, hd, C_HANGAR)

        # Jetways (3 rangees)
        for i in range(-14, 15):
            mb.add_box(ox+i*38, 3, oz-562, 5, 18, 68, C_JETWAY)
        for i in range(-10, 11):
            mb.add_box(ox-780+i*36, 3, oz-180, 4, 15, 58, C_JETWAY)
            mb.add_box(ox+780+i*36, 3, oz-180, 4, 15, 58, C_JETWAY)

        # Tarmac etendu (toute l'aire de trafic)
        mb.add_quad(
            (ox-900, 0.01, oz-2900), (ox+900, 0.01, oz-2900),
            (ox+900, 0.01, oz-1200), (ox-900, 0.01, oz-1200),
            col=C_TARMAC, normal=[0,1,0]
        )
        mb.add_quad(
            (ox-900, 0.01, oz-1200), (ox+900, 0.01, oz-1200),
            (ox+900, 0.01, oz+400), (ox-900, 0.01, oz+400),
            col=C_TARMAC, normal=[0,1,0]
        )

        # Vehicules de service sur piste
        for i in range(-16, 17, 2):
            mb.add_box(ox+i*34, 1, oz-478, 11, 5, 17, C_VEHICLE)
            mb.add_box(ox+i*34+12, 1, oz-468, 9, 4, 14, [0.90, 0.12, 0.10])

    def _build_nord_buildings(self, mb, ox, oz):
        """Terminal NORD : batiments sur les COTES — couloir piste degage vers le fond."""
        C_TERMINAL = [0.72, 0.75, 0.82]
        C_GLASS    = [0.38, 0.60, 0.88]
        C_TOWER    = [0.62, 0.66, 0.72]
        C_HANGAR   = [0.50, 0.52, 0.56]
        C_JETWAY   = [0.44, 0.52, 0.70]
        C_TARMAC   = [0.20, 0.20, 0.22]
        C_VEHICLE  = [0.95, 0.75, 0.05]
        CX = RUNWAY_CLEAR_X + 80.0   # batiments a partir de x=210m

        # Terminaux GAUCHE et DROITE (pas sur l'axe)
        mb.add_box(ox-CX-280, 0, oz-720, 280, 44, 320, C_TERMINAL)
        mb.add_box(ox-CX-280, 44, oz-720, 280, 8, 320, C_GLASS)
        mb.add_box(ox+CX+280, 0, oz-720, 280, 44, 320, C_TERMINAL)
        mb.add_box(ox+CX+280, 44, oz-720, 280, 8, 320, C_GLASS)

        # Satellites lateraux
        for sx, sz in [(-CX-420, -1050), (-CX-180, -920), (CX+180, -920), (CX+420, -1050)]:
            mb.add_box(ox+sx, 0, oz+sz, 160, 36, 210, C_TERMINAL)
            mb.add_box(ox+sx, 36, oz+sz, 160, 6, 210, C_GLASS)

        # Extensions eloignees (loin du couloir)
        mb.add_box(ox-CX-520, 0, oz-480, 220, 34, 380, C_TERMINAL)
        mb.add_box(ox+CX+520, 0, oz-480, 220, 34, 380, C_TERMINAL)
        mb.add_box(ox-CX-620, 0, oz-200, 200, 30, 280, C_TERMINAL)
        mb.add_box(ox+CX+620, 0, oz-200, 200, 30, 280, C_TERMINAL)

        # Tours de controle sur les cotes (pas au centre)
        mb.add_box(ox-CX-120, 0, oz-880, 18, 118, 18, C_TOWER)
        mb.add_box(ox-CX-120, 118, oz-880, 48, 22, 48, C_GLASS)
        mb.add_box(ox+CX+120, 0, oz-880, 18, 118, 18, C_TOWER)
        mb.add_box(ox+CX+120, 118, oz-880, 48, 22, 48, C_GLASS)

        # Hangars tres lateraux
        for si in (-1, 1):
            for i in range(5):
                mb.add_box(ox+si*(CX+520+i*140), 0, oz-650+i*90, 130, 58, 280, C_HANGAR)

        # Jetways depuis terminaux lateraux uniquement
        for i in range(-8, 9):
            mb.add_box(ox-CX-60+i*32, 3, oz-580, 4, 18, 62, C_JETWAY)
            mb.add_box(ox+CX+60+i*32, 3, oz-580, 4, 18, 62, C_JETWAY)

        # Tarmac lateral (evite le couloir central)
        for side in (-1, 1):
            sx = side * (CX + 200)
            mb.add_quad(
                (ox+sx-200, 0.01, oz-1400), (ox+sx+200, 0.01, oz-1400),
                (ox+sx+200, 0.01, oz+600), (ox+sx-200, 0.01, oz+600),
                col=C_TARMAC, normal=[0, 1, 0]
            )

        # Vehicules sur apron lateral seulement
        for i in range(-10, 11, 2):
            mb.add_box(ox-CX-80+i*28, 1, oz-620, 11, 5, 17, C_VEHICLE)
            mb.add_box(ox+CX+80+i*28, 1, oz-620, 11, 5, 17, C_VEHICLE)

        # Bandes de guidage sur le couloir degage (vers le fond +Z)
        GUIDE = [0.92, 0.88, 0.10]
        for gz in range(int(oz - 400), int(oz + RUNWAY_HL_NORD - 400), 280):
            for side in (-RUNWAY_HW_NORD - 12, RUNWAY_HW_NORD + 4):
                mb.add_quad(
                    (ox+side, 0.03, gz), (ox+side+6, 0.03, gz),
                    (ox+side+6, 0.03, gz+120), (ox+side, 0.03, gz+120),
                    col=GUIDE, normal=[0, 1, 0]
                )

    def _build_parked_planes(self):
        """Avions gares (statiques) repartis sur tout le tarmac."""
        mb = MeshBuilder()
        positions = _gen_apron_planes(self.name)

        for px, pz in positions:
            # Fuselage simple (plus petit que le joueur)
            S = 0.55   # scale
            fx, fz = px + self.ox, pz + self.oz
            FUSE  = [0.88, 0.90, 0.94]
            BLUE  = [0.12, 0.32, 0.75]
            WING  = [0.80, 0.82, 0.88]

            # Corps
            mb.add_box(fx, PLANE_GROUND_Y, fz, 2.2*S, 1.1*S, 10.0*S, FUSE)
            # Ailes
            for ssx in [1, -1]:
                mb.add_box(fx+ssx*6*S, PLANE_GROUND_Y-0.1*S, fz,
                           5.5*S, 0.28*S, 6.5*S, WING)
            # Derive
            mb.add_box(fx, PLANE_GROUND_Y+1.2*S, fz+4.5*S,
                       0.3*S, 5.5*S, 3.8*S, WING)
            # Livr?e bleue
            mb.add_quad(
                (fx-1.12*S, PLANE_GROUND_Y-0.05*S, fz-4.8*S),
                (fx+1.12*S, PLANE_GROUND_Y-0.05*S, fz-4.8*S),
                (fx+1.12*S, PLANE_GROUND_Y-0.05*S, fz+4.8*S),
                (fx-1.12*S, PLANE_GROUND_Y-0.05*S, fz+4.8*S),
                col=BLUE, normal=[0,-1,0]
            )

        self.vao_parked, self.n_parked = mb.build()

    def _build_npcs(self):
        """
        Personnels au sol (NPCs statiques en silhouette simple).
        Chaque NPC = corps + tete (2 boites).
        """
        mb = MeshBuilder()
        SKIN = [0.78, 0.62, 0.50]
        jackets = [
            [0.88, 0.45, 0.08], [0.22, 0.28, 0.72], [0.22, 0.62, 0.22],
            [0.72, 0.60, 0.10], [0.88, 0.30, 0.12],
        ]
        if self.name == "CDG":
            positions = []
            for i in range(-22, 23):
                for j in range(6):
                    positions.append((
                        i * 22 + (j % 3) * 4,
                        -520 + j * 18 + (i % 4) * 3,
                        jackets[(i + j) % len(jackets)],
                    ))
        else:
            positions = []
            cx = RUNWAY_CLEAR_X + 60
            for side in (-1, 1):
                for i in range(-12, 13):
                    for j in range(4):
                        positions.append((
                            side * (cx + 40 + j * 18),
                            -900 + i * 22 + j * 8,
                            jackets[(i + j) % len(jackets)],
                        ))

        for nx, nz, jacket_col in positions:
            wx, wz = nx + self.ox, nz + self.oz
            # Jambes
            mb.add_box(wx-0.10, 0,    wz, 0.15, 0.60, 0.14, [0.18, 0.22, 0.32])
            mb.add_box(wx+0.10, 0,    wz, 0.15, 0.60, 0.14, [0.18, 0.22, 0.32])
            # Corps (veste coloree)
            mb.add_box(wx,      0.60, wz, 0.40, 0.55, 0.22, jacket_col)
            # Bras
            for arm_x in [-0.26, 0.26]:
                mb.add_box(wx+arm_x, 0.65, wz, 0.12, 0.45, 0.12,
                           [c*0.90 for c in jacket_col])
            # Tete
            mb.add_box(wx, 1.18, wz, 0.28, 0.28, 0.28, SKIN)
            # Casque de securite
            mb.add_box(wx, 1.42, wz, 0.32, 0.14, 0.32, [1.0, 0.80, 0.05])

        self.vao_npcs, self.n_npcs = mb.build()

    def _build_runway_lights(self):
        """Feux de piste (poles + lampes)."""
        mb  = MeshBuilder()
        ox  = self.ox
        oz  = self.oz
        if self.name == "NORD":
            HL, HW = RUNWAY_HL_NORD, RUNWAY_HW_NORD
        else:
            HL, HW = RUNWAY_HL_MAIN, RUNWAY_HW_MAIN

        POLE_COL  = [0.30, 0.31, 0.35]
        LIGHT_COL = [1.00, 0.94, 0.52]

        for lz in range(int(oz-HL), int(oz+HL), 115):
            for lx in [ox - HW - 2.5, ox + HW + 2.5]:
                mb.add_box(lx, 0, lz,   0.30, 5.5, 0.30, POLE_COL)
                mb.add_box(lx, 5.5, lz, 0.90, 0.22, 0.90, LIGHT_COL)

        # Feux PAPI (rouge/blanc selon angle de descente)
        for pi in range(4):
            papi_col = [0.95, 0.20, 0.20] if pi < 2 else [0.95, 0.95, 0.92]
            mb.add_box(ox + HW + 5 + pi*3, 0, oz - HL + 120,
                       0.80, 0.80, 0.80, papi_col)

        self.vao_lights, self.n_lights = mb.build()

    def render(self, draw_fn, MVP, model, sun_dir, sun_col, amb,
               takeoff_state=None, arrow_pulse=0.0):
        """
        Dessine tous les elements de l aeroport.

        draw_fn    : ModernRenderer._draw_mesh
        MVP        : matrice MVP courante
        takeoff_state : etat TakeoffSystem pour choisir couleur fleches
        arrow_pulse   : animation (0-1) pour le puls? des fleches
        """
        draw_fn(self.vao_runway,   self.n_runway,   MVP, model, sun_dir, sun_col, amb)
        draw_fn(self.vao_buildings,self.n_buildings, MVP, model, sun_dir, sun_col, amb)
        draw_fn(self.vao_parked,   self.n_parked,   MVP, model, sun_dir, sun_col, amb)
        draw_fn(self.vao_npcs,     self.n_npcs,     MVP, model, sun_dir, sun_col, amb)
        draw_fn(self.vao_lights,   self.n_lights,   MVP, model, sun_dir, sun_col, amb)

        # Fleches guidage (seulement sur CDG, seulement si pas encore decoll?)
        if self.name == "CDG" and takeoff_state is not None:
            alpha = 0.55 + 0.35 * arrow_pulse
            if takeoff_state in (TakeoffSystem.ACCEL, TakeoffSystem.IDLE):
                draw_fn(self.vao_arrows_blue, self.n_arrows_blue,
                        MVP, model, sun_dir, sun_col, amb,
                        alpha=alpha, blend=True)
            elif takeoff_state == TakeoffSystem.ROTATE:
                draw_fn(self.vao_arrows_green, self.n_arrows_green,
                        MVP, model, sun_dir, sun_col, amb,
                        alpha=alpha, blend=True)

def _build_ground_mesh(cam_x, cam_z, zone_id=0):
    R = 30000.0
    # Color varies by zone
    ZONE_COLORS = {
        0: [0.19, 0.41, 0.15],   # airport 1: grass
        1: [0.15, 0.38, 0.12],   # climb: darker grass
        2: [0.04, 0.14, 0.42],   # ocean: deep blue
        3: [0.76, 0.65, 0.40],   # desert: sable
        4: [0.20, 0.20, 0.24],   # city: urbain gris
        5: [0.19, 0.41, 0.15],   # airport 2: grass
    }
    col = ZONE_COLORS.get(zone_id, [0.19, 0.41, 0.15])
    mb = MeshBuilder()
    mb.add_quad(
        (-R+cam_x, 0, -R+cam_z),
        ( R+cam_x, 0, -R+cam_z),
        ( R+cam_x, 0,  R+cam_z),
        (-R+cam_x, 0,  R+cam_z),
        col=col, normal=[0,1,0]
    )
    # Ocean: extra lighter layer for depth
    if zone_id == 2:
        mb.add_quad(
            (-R+cam_x, 0.05, -R+cam_z),
            ( R+cam_x, 0.05, -R+cam_z),
            ( R+cam_x, 0.05,  R+cam_z),
            (-R+cam_x, 0.05,  R+cam_z),
            col=[0.06, 0.22, 0.58], normal=[0,1,0]
        )
    # City: road grid overlay
    elif zone_id == 4:
        road_col = [0.14, 0.14, 0.18]
        step = 800.0
        x = -R + cam_x
        while x < R + cam_x:
            mb.add_quad(
                (x-12, 0.02, -R+cam_z), (x+12, 0.02, -R+cam_z),
                (x+12, 0.02,  R+cam_z), (x-12, 0.02,  R+cam_z),
                col=road_col, normal=[0,1,0]
            )
            x += step
        z = -R + cam_z
        while z < R + cam_z:
            mb.add_quad(
                (-R+cam_x, 0.02, z-12), ( R+cam_x, 0.02, z-12),
                ( R+cam_x, 0.02, z+12), (-R+cam_x, 0.02, z+12),
                col=road_col, normal=[0,1,0]
            )
            z += step
    return mb.build()

def _build_runway_mesh(ox, HL, HW):
    col_asp  = [0.23, 0.23, 0.25]
    col_mark = [0.92, 0.92, 0.92]
    col_yel  = [0.85, 0.77, 0.08]
    mb = MeshBuilder()
    mb.add_quad(
        (ox-HW, 0.01, -HL), (ox+HW, 0.01, -HL),
        (ox+HW, 0.01,  HL), (ox-HW, 0.01,  HL),
        col=col_asp, normal=[0,1,0]
    )
    z = -HL + 12.0
    while z < HL - 12.0:
        mb.add_quad(
            (ox-0.55, 0.02, z), (ox+0.55, 0.02, z),
            (ox+0.55, 0.02, z+28), (ox-0.55, 0.02, z+28),
            col=col_mark, normal=[0,1,0]
        )
        z += 54.0
    for sx in [-HW-0.35, ox+HW-0.35]:
        mb.add_quad(
            (sx, 0.014, -HL), (sx+0.65, 0.014, -HL),
            (sx+0.65, 0.014, HL), (sx, 0.014, HL),
            col=col_yel, normal=[0,1,0]
        )
    return mb.build()

def _build_airport_buildings():
    DZ2 = DEST_Z_OFFSET
    mb = MeshBuilder()
    col_gray   = [0.72, 0.75, 0.80]
    col_blue   = [0.38, 0.62, 0.88]
    col_dark   = [0.28, 0.48, 0.72]
    col_light  = [0.80, 0.81, 0.85]
    col_med    = [0.76, 0.78, 0.83]
    col_tower  = [0.65, 0.68, 0.74]
    col_amber  = [0.82, 0.55, 0.12]
    col_nord1  = [0.74, 0.76, 0.82]
    col_nord2  = [0.60, 0.62, 0.70]
    col_conc   = [0.20, 0.20, 0.22]
    # CDG buildings
    mb.add_box(-88,  0, -2600, 22, 65, 22, col_gray)
    mb.add_box(-88, 65, -2600, 30, 14, 30, col_blue)
    mb.add_box(-88, 79, -2600, 34,  4, 34, col_dark)
    mb.add_box(-240, 0, -2300, 200, 35, 90, col_light)
    mb.add_box( 130, 0, -1900, 140, 28, 65, col_med)
    mb.add_box( 155, 0, -2700, 130, 26, 80, col_med)
    # Nord buildings
    mb.add_box( 120,  0, DZ2-2800, 18, 55, 18, col_tower)
    mb.add_box( 120, 55, DZ2-2800, 26, 10, 26, col_amber)
    mb.add_box( 120, 65, DZ2-2800, 28, 12, 28, col_blue)
    mb.add_box(-220,  0, DZ2-2400, 240, 32, 95, col_nord1)
    mb.add_box(-220, 32, DZ2-2400, 240, 10, 95, col_nord2)
    mb.add_box( 160,  0, DZ2-1850, 180, 28, 75, col_med)
    mb.add_box(-380,  0, DZ2-1200, 260, 22, 110, col_conc)
    return mb.build()

def _build_city1():
    """City 1: skyline z=7000-7700 (zone 4 - urbain)"""
    mb = MeshBuilder()
    buildings = [
        (-380, 7100, 120, 58, 50, 0.26, 0.28, 0.36),
        (-240, 7250,  90, 44, 40, 0.30, 0.32, 0.40),
        (-140, 7000, 155, 70, 60, 0.22, 0.24, 0.32),
        (  80, 7120, 100, 54, 47, 0.32, 0.28, 0.36),
        ( 240, 7200, 170, 80, 70, 0.24, 0.26, 0.34),
        ( 380, 7050,  82, 50, 44, 0.34, 0.30, 0.38),
        (-500, 7400, 115, 65, 57, 0.26, 0.28, 0.36),
        ( 480, 7350, 130, 75, 65, 0.22, 0.24, 0.30),
        (-300, 7600,  96, 52, 46, 0.28, 0.26, 0.34),
        ( 180, 7700,  92, 48, 42, 0.30, 0.28, 0.38),
    ]
    for x,z,h,w,d,r,g,b in buildings:
        mb.add_box(x, 0, z, w, h, d, [r,g,b])
        mb.add_box(x, h*0.7, z, w+0.5, h*0.28, d+0.5, [r+0.12, g+0.10, b+0.08])
    return mb.build()

def _build_city2():
    """City 2: skyline dense z=7800-8800 (zone 4 - urbain dense)"""
    mb = MeshBuilder()
    buildings = [
        (-360, 7900, 190, 60, 52, 0.18, 0.20, 0.30),
        (-220, 8100, 270, 75, 65, 0.14, 0.16, 0.26),
        (-100, 7900, 200, 88, 75, 0.22, 0.18, 0.28),
        ( 100, 8050, 225, 67, 58, 0.16, 0.18, 0.28),
        ( 280, 8200, 295, 82, 70, 0.12, 0.14, 0.24),
        ( 440, 7900, 215, 92, 80, 0.20, 0.22, 0.32),
        (-480, 8100, 135, 70, 60, 0.24, 0.22, 0.32),
        (-280, 8400, 180, 64, 56, 0.18, 0.20, 0.30),
        ( 160, 8500, 245, 76, 66, 0.14, 0.16, 0.26),
        (-100, 8650, 165, 58, 50, 0.22, 0.20, 0.30),
        ( 320, 8600, 200, 72, 62, 0.16, 0.18, 0.28),
        (-420, 8300, 150, 67, 58, 0.20, 0.22, 0.32),
    ]
    for x,z,h,w,d,r,g,b in buildings:
        mb.add_box(x, 0, z, w, h, d, [r,g,b])
        mb.add_box(x, h-8, z, w+1, 10, d+1, [0.8, 0.85, 1.0])
    return mb.build()

def _build_distant_landmarks():
    """Background hills and far structures"""
    mb = MeshBuilder()
    col_hill  = [0.16, 0.28, 0.16]
    col_bld   = [0.40, 0.44, 0.50]
    # Small distant buildings near CDG
    for x,z,h,w in [(-920,620,118,48),(-780,740,136,58),(840,920,125,52),(1000,800,148,65)]:
        mb.add_box(x, 0, z, w, h, w, col_bld)
    # Green hills (approximated as flat-topped boxes, very wide)
    for cx,cz,h,span in [(-1900,1900,45,820),(1750,DEST_Z_OFFSET-2000,38,800)]:
        mb.add_box(cx, 0, cz, span, h, span//2, col_hill)
    return mb.build()

def _build_clouds(cam_x, cam_z):
    mb = MeshBuilder()
    col_cloud = [0.9, 0.92, 0.95]
    nuages = [
        (-520,720,-820,420,105),(620,820,-1120,360,95),
        (-320,660,620,395,98),(820,760,-520,330,88),
        (100,680,DEST_Z_OFFSET-800,380,92),
        (400,720,DEST_Z_OFFSET+200,340,85),
        (-300,700,DEST_Z_OFFSET+600,420,100),
    ]
    for cx,cy,cz,cw,ch in nuages:
        mb.add_box(cx, cy, cz, cw*2, ch, 80, col_cloud)
    return mb.build()

def _build_plane_mesh(throttle, gear_down):
    """
    Avion propre sans bandes parasites.
    Fuselage tube oval, ailes profil aero, nacelles cylindriques.
    Nez vers -Z, ailes X, haut +Y.
    """
    mb = MeshBuilder()
    N = 16  # segments tube fuselage

    # -- Palette couleurs (3 couleurs seulement, propre)
    WHITE  = [0.94, 0.95, 0.97]   # fuselage blanc
    BLUE   = [0.10, 0.28, 0.72]   # livr?e EIGSICA
    RED    = [0.88, 0.12, 0.14]   # winglets + d?tails
    ENG    = [0.30, 0.32, 0.36]   # nacelles
    INLET  = [0.55, 0.58, 0.62]   # l?vre entr?e d'air
    BLACK  = [0.08, 0.08, 0.10]   # roues
    GEAR_C = [0.28, 0.29, 0.32]   # train
    WIN    = [0.50, 0.78, 0.96]   # fen?tres
    GLASS  = [0.82, 0.92, 1.00]   # cockpit

    # ?? FUSELAGE - tube oval lisse ??
    # (z, rx, ry, cy_center)  - profil du fuselage de nez ? queue
    fuse_profile = [
        (-15.5,  0.06, 0.05,  0.0),  # pointe nez
        (-14.2,  0.30, 0.24,  0.0),
        (-12.8,  0.68, 0.55,  0.0),
        (-11.2,  1.00, 0.80,  0.02),
        ( -9.0,  1.18, 0.94,  0.04),
        ( -5.0,  1.24, 0.98,  0.06),  # corps principal
        (  0.0,  1.24, 0.98,  0.06),
        (  4.5,  1.22, 0.96,  0.05),
        (  8.0,  1.10, 0.88,  0.04),
        ( 10.5,  0.88, 0.70,  0.02),
        ( 12.2,  0.62, 0.50,  0.00),  # c?ne queue
        ( 13.5,  0.35, 0.28,  0.05),
        ( 14.5,  0.15, 0.13,  0.10),
    ]
    rings = []
    for z, rx, ry, cy in fuse_profile:
        ring = mb.make_oval_ring(z, 0.0, cy, rx, ry, N)
        rings.append(ring)

    # Connecter en tube blanc - une seule couleur, pas de bandes
    for i in range(len(rings)-1):
        mb.add_tube(rings[i], rings[i+1], WHITE)

    # Boucher nez et queue
    mb.cap_ring(rings[0],  WHITE, flip=True)
    mb.cap_ring(rings[-1], WHITE, flip=False)

    # -- Livr?e bleue : 2 bandes propres sur les flancs
    # (pas de quads parasites - on utilise juste des bo?tes plates)
    for x_s in [-1.26, 1.26]:
        n_dir = [1 if x_s > 0 else -1, 0, 0]
        # Bande bleue milieu fuselage
        mb.add_quad(
            (x_s, 0.42, -11.0), (x_s, 0.42,  8.0),
            (x_s, 0.70,  8.0),  (x_s, 0.70, -11.0),
            col=BLUE, normal=n_dir
        )

    # Livr?e bleu ventre
    mb.add_quad(
        (-1.20, -0.30, -11.0), ( 1.20, -0.30, -11.0),
        ( 1.20, -0.30,   7.5), (-1.20, -0.30,   7.5),
        col=BLUE, normal=[0, -1, 0]
    )

    # -- Cockpit (vitrage)
    for x_s in [-0.85, 0.85]:
        n_dir = [1 if x_s > 0 else -1, 0, 0]
        mb.add_quad(
            (x_s, 0.56, -14.0), (x_s, 0.56, -12.0),
            (x_s, 0.90, -12.0), (x_s, 0.90, -14.0),
            col=GLASS, normal=n_dir
        )

    # -- Fen?tres passagers
    for wz_i in range(-95, 72, 15):
        wz = wz_i * 0.1
        for x_s in [-1.25, 1.25]:
            n_dir = [1 if x_s > 0 else -1, 0, 0]
            mb.add_quad(
                (x_s, 0.20, wz-0.16), (x_s, 0.20, wz+0.16),
                (x_s, 0.52, wz+0.16), (x_s, 0.52, wz-0.16),
                col=WIN, normal=n_dir
            )

    # ?? AILES - profil a?rodynamique ??
    for sx in [1, -1]:
        # Sections d'aile: (x_abs, z_bord_attaque, z_bord_fuite, y_dessus, y_dessous)
        wsections = [
            (  1.2,  -4.2,  4.2,  0.48, -0.08),
            (  5.5,  -3.0,  3.5,  0.38, -0.04),
            ( 10.0,  -1.8,  2.6,  0.28, -0.01),
            ( 15.0,  -0.9,  1.8,  0.18,  0.02),
            ( 20.5,  -0.3,  1.2,  0.11,  0.04),
            ( 24.0,   0.1,  0.8,  0.08,  0.05),  # saumon
        ]
        prev = None
        for (xa, zle, zte, yt, yb) in wsections:
            x_w = sx * xa
            ple_t = (x_w, yt, zle)  # bord att dessus
            pte_t = (x_w, yt, zte)  # bord fuite dessus
            pte_b = (x_w, yb, zte)  # bord fuite dessous
            ple_b = (x_w, yb, zle)  # bord att dessous
            cur = [ple_t, pte_t, pte_b, ple_b]
            if prev:
                # Extrados blanc
                mb.add_quad(prev[0], cur[0], cur[1], prev[1], col=WHITE)
                # Intrados blanc (m?me couleur, pas de gris)
                mb.add_quad(prev[3], prev[2], cur[2], cur[3], col=WHITE)
                # Bord de fuite
                mb.add_quad(prev[1], cur[1], cur[2], prev[2], col=WHITE)
                # Bord d'attaque
                mb.add_quad(cur[0], prev[0], prev[3], cur[3], col=WHITE)
            prev = cur
        # Saumon ferm?
        if prev:
            mb.add_quad(prev[0], prev[1], prev[2], prev[3], col=WHITE)

        # Winglet rouge (vertical au bout d'aile)
        tip_x = sx * 24.0
        for k in range(6):
            yb_w = k * 0.48
            yt_w = yb_w + 0.50
            xo   = tip_x + sx * k * 0.10
            xi   = xo + sx * 0.10
            mb.add_quad(
                (xo, yb_w, 0.6), (xi, yb_w, 0.6),
                (xi, yt_w, 0.6), (xo, yt_w, 0.6),
                col=RED
            )

        # -- 2 reacteurs par aile (taille realiste)
        for eng_xa, eng_z in [(9.5, 0.4), (16.2, 1.8)]:
            ex  = sx * eng_xa
            ey  = -0.55   # centre vertical nacelle (sous l'aile)
            ez  = eng_z
            RL  = 4.2     # longueur nacelle
            R   = 0.62    # rayon externe (plus petit)

            # Corps nacelle gris fonce
            mb.add_cylinder(ex, ey - R, ez - RL/2, R, RL, ENG, n=18)
            # Levre entree d'air
            mb.add_cylinder(ex, ey - R*1.04, ez - RL/2, R*1.04, 0.28, INLET, n=18)
            # Fond entree (noir)
            ring_in = mb.make_oval_ring(ez - RL/2 + 0.04, ex, ey, R*0.72, R*0.72, 18)
            mb.cap_ring(ring_in, [0.04,0.04,0.05], flip=True)
            # Tuyere arriere
            ring_nz = mb.make_oval_ring(ez + RL/2 + 0.04, ex, ey, R*0.76, R*0.76, 18)
            mb.cap_ring(ring_nz, ENG, flip=False)
            # Pylone fin
            mb.add_box(ex, ey + R, ez, 0.16, 0.75, 2.8, ENG)

            # Flammes -- seulement au-dessus de 55% de gaz
            if throttle > 0.55:
                flen   = (throttle - 0.55) * 12.0   # 0 a 55%, puis monte
                bright = 0.40 + throttle * 0.50
                # Flamme orange principale
                mb.add_cylinder(ex, ey - R*0.68, ez + RL/2,
                                R*0.58, flen,
                                [1.0, max(0.0, bright*0.65), 0.0], n=14)
                # Coeur jaune si > 75%
                if throttle > 0.75:
                    mb.add_cylinder(ex, ey - R*0.28, ez + RL/2,
                                    R*0.28, flen*0.55,
                                    [1.0, max(0.0, bright*0.90), 0.05], n=10)
                # Pointe blanche plein gaz > 90%
                if throttle > 0.90:
                    mb.add_cylinder(ex, ey - R*0.10, ez + RL/2,
                                    R*0.12, flen*0.30,
                                    [1.0, 0.98, 0.80], n=8)

    # ?? D?RIVE VERTICALE ??
    vtail = [
        # (z, y_bas, y_haut, demi-ep)
        ( 9.0,  1.15,  1.20, 0.18),
        ( 9.8,  1.15,  4.00, 0.16),
        (11.0,  1.15,  7.20, 0.13),
        (12.2,  1.15,  9.80, 0.10),
        (13.5,  1.15, 11.60, 0.08),
    ]
    pv = None
    for z_v, yb_v, yt_v, ep in vtail:
        cv = (z_v, yb_v, yt_v, ep)
        if pv:
            # Face gauche
            mb.add_quad(
                (-pv[3], pv[1], pv[0]), (-cv[3], cv[1], cv[0]),
                (-cv[3], cv[2], cv[0]), (-pv[3], pv[2], pv[0]),
                col=WHITE
            )
            # Face droite
            mb.add_quad(
                ( pv[3], pv[2], pv[0]), ( cv[3], cv[2], cv[0]),
                ( cv[3], cv[1], cv[0]), ( pv[3], pv[1], pv[0]),
                col=WHITE
            )
            # Bord de fuite (avant)
            mb.add_quad(
                (-pv[3], pv[2], pv[0]), (-cv[3], cv[2], cv[0]),
                ( cv[3], cv[2], cv[0]), ( pv[3], pv[2], pv[0]),
                col=WHITE
            )
        pv = cv

    # Logo EIGSICA bleu sur d?rive
    mb.add_quad(
        (-0.08,  2.5, 13.3), ( 0.08,  2.5, 13.3),
        ( 0.08, 11.0, 13.3), (-0.08, 11.0, 13.3),
        col=BLUE, normal=[0, 0, 1]
    )

    # ?? STABILISATEURS HORIZONTAUX ??
    for sx in [1, -1]:
        htsects = [
            ( 1.2,  9.5, 11.5, 0.90, 0.45),
            ( 5.0, 10.2, 12.2, 0.91, 0.46),
            ( 9.0, 10.8, 12.8, 0.92, 0.47),
            (11.5, 11.2, 13.2, 0.92, 0.48),
        ]
        prev_ht = None
        for xa, zle, zte, yt_h, yb_h in htsects:
            x_h = sx * xa
            p0 = (x_h, yt_h, zle); p1 = (x_h, yt_h, zte)
            p2 = (x_h, yb_h, zte); p3 = (x_h, yb_h, zle)
            cur_ht = [p0, p1, p2, p3]
            if prev_ht:
                mb.add_quad(prev_ht[0], cur_ht[0], cur_ht[1], prev_ht[1], col=WHITE)
                mb.add_quad(prev_ht[3], prev_ht[2], cur_ht[2], cur_ht[3], col=WHITE)
                mb.add_quad(prev_ht[1], cur_ht[1], cur_ht[2], prev_ht[2], col=WHITE)
                mb.add_quad(cur_ht[0], prev_ht[0], prev_ht[3], cur_ht[3], col=WHITE)
            prev_ht = cur_ht

    # TRAIN D'ATTERRISSAGE -- taille correcte, couleurs sobres
    if gear_down:
        # Trains principaux (sous les ailes)
        for gx in [-9.5, 9.5]:
            # Jambe (mince, grise)
            mb.add_cylinder(gx, -0.95, 1.4, 0.08, 0.92, GEAR_C, n=8)
            # 2 roues noires compactes
            for tx in [-0.30, 0.30]:
                mb.add_cylinder(gx+tx, -0.97, 1.15, 0.24, 0.36, BLACK, n=14)
            # Porte de train (panel plat, gris fonce)
            mb.add_box(gx, -0.08, 1.4, 1.8, 0.05, 0.7, GEAR_C)
        # Train avant (sous le nez)
        mb.add_cylinder(0.0, -0.95, -12.5, 0.07, 0.82, GEAR_C, n=8)
        for tx in [-0.20, 0.20]:
            mb.add_cylinder(tx, -0.97, -12.7, 0.20, 0.30, BLACK, n=12)
        mb.add_box(0.0, -0.08, -12.5, 0.8, 0.05, 0.6, GEAR_C)

    return mb.build()

def _add_wp_beacon(mb, wx, wz, col):
    """Balise identique pour toutes — pilier + 2 anneaux (meme taille que balise 1)."""
    r, y = WP_VIS_RADIUS, WP_VIS_ALT
    mb.add_cylinder(wx, 0, wz, r * 0.10, y + 55, col, n=20)
    mb.add_cylinder(wx, y, wz, r, 22.0, col, n=44)
    mb.add_cylinder(wx, y + 35, wz, r * 0.72, 14.0, col, n=36)


def _build_waypoint_rings(mission, plane_z=None):
    mb = MeshBuilder()
    col_active = [0.18, 1.0, 0.28]
    col_done   = [0.55, 0.78, 1.0]
    col_land   = [1.0, 0.05, 0.02]
    done_set = set(mission.wp_done)
    for i, wp in enumerate(mission.waypoints):
        if i in done_set:
            continue
        wx, wy, wz, wr, _ = wp
        col = col_active if i == mission.wp_index else col_done
        _add_wp_beacon(mb, wx, wz, col)

    # Hologramme d'atterrissage : visible seulement en approche finale
    show_land = (len(mission.waypoints) - 1) in done_set
    if plane_z is not None:
        show_land = show_land and plane_z > (DEST_Z_OFFSET - LAND_HOLO_DIST)
    if show_land:
        lz = mission.landing
        cx = (lz["x_min"] + lz["x_max"]) * 0.5
        # Fond de piste NORD (extremite +Z)
        cz = DEST_Z_OFFSET + RUNWAY_HL_NORD - 180.0
        t_anim = time.time() * 2.0
        pulse_r = 55.0 + 18.0 * math.sin(t_anim)
        mb.add_cylinder(cx, 0.5, cz, pulse_r, 6.0, col_land, n=48)
        _hcols = [[1.0, 0.0, 0.0], [1.0, 0.12, 0.0], [0.85, 0.0, 0.0]]
        for _hi in range(30):
            _hy = _hi * 29.0 + 0.5
            _ci = _hi % 3
            _hr = 95.0 + 42.0 * math.sin(t_anim * 1.4 + _hi * 0.44)
            mb.add_cylinder(cx, _hy, cz, _hr, 8.0, _hcols[_ci], n=28)
    return mb.build()

# ---------------------------------------------
#  HUD TEXTURE  (pygame surface -> OpenGL texture)
# ---------------------------------------------

_hud_tex_id   = None
_hud_vao      = None
_hud_prog     = None

def _init_hud_gl(prog):
    global _hud_vao, _hud_prog
    _hud_prog = prog
    verts = np.array([
        -1.0,-1.0, 0.0,0.0,
         1.0,-1.0, 1.0,0.0,
         1.0, 1.0, 1.0,1.0,
        -1.0, 1.0, 0.0,1.0,
    ], dtype=np.float32)
    idx = np.array([0,1,2, 0,2,3], dtype=np.uint32)
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    ebo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, verts.nbytes, verts, GL_STATIC_DRAW)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, idx.nbytes, idx, GL_STATIC_DRAW)
    stride = 4*4
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, stride, ctypes.c_void_p(8))
    glEnableVertexAttribArray(1)
    glBindVertexArray(0)
    _hud_vao = vao

def _upload_hud(surf):
    global _hud_tex_id
    raw = pygame.image.tostring(surf, "RGBA", True)
    W, H = surf.get_size()
    if _hud_tex_id is None:
        _hud_tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, _hud_tex_id)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, raw)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)

def _draw_hud_gl():
    glUseProgram(_hud_prog)
    glActiveTexture(GL_TEXTURE0)
    glBindTexture(GL_TEXTURE_2D, _hud_tex_id)
    _u_i(_hud_prog, "uTex", 0)
    glBindVertexArray(_hud_vao)
    glDrawElements(GL_TRIANGLES, 6, GL_UNSIGNED_INT, None)
    glBindVertexArray(0)
    glUseProgram(0)

# ---------------------------------------------
#  MODERN RENDERER  (state object)
# ---------------------------------------------

class ModernRenderer:
    def __init__(self, W, H):
        self.W = W; self.H = H
        self._compile_shaders()
        self.sky_vao, self.sky_n = _make_sky_vao()
        self._prev_throttle = 0.0
        self._prev_gear     = True
        self._plane_vao = None; self._plane_n = 0
        self._wp_vao    = None; self._wp_n    = 0
        self.proj = _perspective(62.0, W/H, 1.0, 140000.0)
        _init_hud_gl(self.prog_hud)

    def _compile_shaders(self):
        try:
            self.prog_world = _shaders.compileProgram(
                _shaders.compileShader(_VS_WORLD, GL_VERTEX_SHADER),
                _shaders.compileShader(_FS_WORLD, GL_FRAGMENT_SHADER))
            self.prog_sky = _shaders.compileProgram(
                _shaders.compileShader(_VS_SKY, GL_VERTEX_SHADER),
                _shaders.compileShader(_FS_SKY, GL_FRAGMENT_SHADER))
            self.prog_ground = _shaders.compileProgram(
                _shaders.compileShader(_VS_GROUND, GL_VERTEX_SHADER),
                _shaders.compileShader(_FS_GROUND, GL_FRAGMENT_SHADER))
            self.prog_hud = _shaders.compileProgram(
                _shaders.compileShader(_VS_HUD, GL_VERTEX_SHADER),
                _shaders.compileShader(_FS_HUD, GL_FRAGMENT_SHADER))
            print("Shaders modernes OK")
        except Exception as e:
            print("Erreur shader:", e)
            raise

    def _draw_mesh(self, vao, n, mvp, model, sun_dir, sun_col, ambient,
                   alpha=1.0, blend=False):
        if vao is None or n == 0:
            return
        glUseProgram(self.prog_world)
        _u_mat4(self.prog_world, "uMVP",   mvp)
        _u_mat4(self.prog_world, "uModel", model)
        _u_vec3(self.prog_world, "uSunDir",   sun_dir)
        _u_vec3(self.prog_world, "uSunColor", sun_col)
        _u_vec3(self.prog_world, "uAmbient",  ambient)
        _u_vec3(self.prog_world, "uCamPos",   getattr(self, "_cam_pos", (0.0, 50.0, 0.0)))
        _u_f(self.prog_world, "uAlpha", alpha)
        if blend:
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBindVertexArray(vao)
        glDrawElements(GL_TRIANGLES, n, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
        if blend:
            glDisable(GL_BLEND)
        glUseProgram(0)

    def rebuild_scene(self, cam_x, cam_z, zone):
        zone_id = zone.get("id", 0)
        # Ground (color changes per zone)
        gv, gi = _build_ground_mesh(cam_x, cam_z, zone_id)
        self.ground_vao, self.ground_n = gv, gi
        # Runways fallback (AirportScene les remplace si disponible)
        rv1, ri1 = _build_runway_mesh(0.0, RUNWAY_HL_MAIN, RUNWAY_HW_MAIN)
        self.rwy1_vao, self.rwy1_n = rv1, ri1
        rv2, ri2 = _build_runway_mesh(RUNWAY_OFFSET_X, RUNWAY_HL_PAR, 20.0)
        self.rwy2_vao, self.rwy2_n = rv2, ri2
        # Nord runway (at DEST_Z_OFFSET)
        DZ2 = DEST_Z_OFFSET
        rv3, ri3 = _build_runway_mesh(0.0, RUNWAY_HL_NORD, RUNWAY_HW_NORD)
        self.rwy3_vao, self.rwy3_n = rv3, ri3
        # Airport buildings (both CDG and Nord)
        bv, bi = _build_airport_buildings()
        self.bld_vao, self.bld_n = bv, bi
        # City 1 (zone 3)
        c1v, c1i = _build_city1()
        self.city1_vao, self.city1_n = c1v, c1i
        # City 2 (zone 4)
        c2v, c2i = _build_city2()
        self.city2_vao, self.city2_n = c2v, c2i
        # Distant landmarks
        lv, li = _build_distant_landmarks()
        self.land_vao, self.land_n = lv, li
        # Clouds
        cv, ci = _build_clouds(cam_x, cam_z)
        self.cloud_vao, self.cloud_n = cv, ci
        # Track last zone to only rebuild when zone changes
        self._last_zone_id = zone_id

    def rebuild_waypoints(self, mission):
        if not mission.finished:
            vao, n = _build_waypoint_rings(mission)
            self._wp_vao = vao
            self._wp_n   = n

    def render(self, plane, camera, mission, hud_surf, zone,
               airport_cdg=None, airport_nord=None, takeoff_sys=None):
        t_now = time.time()

        # View matrix from ChaseCamera
        eye = camera.pos.astype(np.float32)
        tgt = camera.target.astype(np.float32)
        view = _lookat(eye, tgt, np.array([0,1,0], dtype=np.float32))
        # Position camera pour le shader speculaire (relief)
        self._cam_pos = (float(eye[0]), float(eye[1]), float(eye[2]))

        # Rebuild plane mesh when throttle or gear changes
        if (not hasattr(self, '_plane_vao') or self._plane_vao is None
                or abs(plane.throttle - self._prev_throttle) > 0.05
                or plane.gear_down != self._prev_gear):
            vao, n = _build_plane_mesh(plane.throttle, plane.gear_down)
            self._plane_vao = vao
            self._plane_n   = n
            self._prev_throttle = plane.throttle
            self._prev_gear     = plane.gear_down

        # Rebuild waypoint rings every frame (they pulse)
        if not mission.finished:
            vao, n = _build_waypoint_rings(mission, float(plane.pos[2]))
            self._wp_vao = vao
            self._wp_n   = n

        # Rebuild scene geometry (ground color, cities) when zone changes
        zone_id = zone.get("id", 0)
        if not hasattr(self, '_last_zone_id') or self._last_zone_id != zone_id:
            self.rebuild_scene(camera.pos[0], camera.pos[2], zone)

        # Sun direction (animates slightly)
        sun_dir = np.array([0.45, 0.85, 0.35], dtype=np.float32)  # soleil plus bas = relief
        sun_dir /= np.linalg.norm(sun_dir)

        # Zone sky colors
        sky_top = np.array(zone.get("sky_top", (0.06,0.18,0.58)), dtype=np.float32)
        sky_bot = np.array(zone.get("sky_bot", (0.48,0.72,0.95)), dtype=np.float32)
        amb     = np.array(zone.get("ambient", (0.34,0.40,0.50)), dtype=np.float32)
        sun_col = np.array([1.0, 0.95, 0.82], dtype=np.float32)  # lumiere chaude

        MVP_id = self.proj @ view

        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

        # 1. Skybox
        glDepthMask(GL_FALSE)
        glUseProgram(self.prog_sky)
        _u_mat4(self.prog_sky, "uView", view)
        _u_mat4(self.prog_sky, "uProj", self.proj)
        _u_vec3(self.prog_sky, "uSkyTop", sky_top)
        _u_vec3(self.prog_sky, "uSkyBot", sky_bot)
        _u_f(self.prog_sky,   "uTime",  t_now)
        glBindVertexArray(self.sky_vao)
        glDrawElements(GL_TRIANGLES, self.sky_n, GL_UNSIGNED_INT, None)
        glDepthMask(GL_TRUE)
        glUseProgram(0)

        # 2. Ground (with zone-aware shader)
        glUseProgram(self.prog_ground)
        _u_mat4(self.prog_ground, "uMVP", MVP_id)
        _u_i(self.prog_ground, "uZoneId", zone.get("id", 0))
        _u_f(self.prog_ground, "uTime",   t_now)
        glBindVertexArray(self.ground_vao)
        glDrawElements(GL_TRIANGLES, self.ground_n, GL_UNSIGNED_INT, None)
        glUseProgram(0)

        ident = np.eye(4, dtype=np.float32)

        # 3. Runways (piste unique -- rwy2 supprimee)
        self._draw_mesh(self.rwy1_vao, self.rwy1_n, MVP_id, ident, sun_dir, sun_col, amb)
        # Nord runway
        nord_model = _translate(0, 0, DEST_Z_OFFSET)
        nord_mvp   = MVP_id @ nord_model
        # (rwy3 verts are relative to 0, translate to Nord)
        # Nord runway via AirportScene si disponible, sinon fallback
        if airport_nord is None:
            self._draw_mesh(self.rwy3_vao, self.rwy3_n, nord_mvp, nord_model, sun_dir, sun_col, amb)

        # 4. Buildings, cities & landmarks
        # -- Aeroports via AirportScene (piste + batiments + NPCs + fleches)
        if airport_cdg is not None:
            arrow_pulse = takeoff_sys.arrow_pulse if takeoff_sys else 0.0
            ts_state    = takeoff_sys.phase_name  if takeoff_sys else None
            airport_cdg.render(self._draw_mesh, MVP_id, ident,
                               sun_dir, sun_col, amb,
                               takeoff_state=ts_state,
                               arrow_pulse=arrow_pulse)
        else:
            # Fallback anciens meshes si AirportScene pas dispo
            self._draw_mesh(self.bld_vao, self.bld_n, MVP_id, ident, sun_dir, sun_col, amb)

        if airport_nord is not None:
            nord_model = _translate(0, 0, DEST_Z_OFFSET)
            nord_mvp   = MVP_id @ nord_model
            # Pour NORD on passe un modele translate
            airport_nord.render(self._draw_mesh, nord_mvp, nord_model,
                                sun_dir, sun_col, amb)
        else:
            self._draw_mesh(self.bld_vao, self.bld_n, MVP_id, ident, sun_dir, sun_col, amb)

        self._draw_mesh(self.city1_vao, self.city1_n, MVP_id, ident, sun_dir, sun_col, amb)
        self._draw_mesh(self.city2_vao, self.city2_n, MVP_id, ident, sun_dir, sun_col, amb)
        self._draw_mesh(self.land_vao,  self.land_n,  MVP_id, ident, sun_dir, sun_col, amb)
        if _GTA_PAD[0] is None: _GTA_PAD[0],_GTA_PAD[1]=_build_gta_pad()
        self._draw_mesh(_GTA_PAD[0],_GTA_PAD[1],MVP_id,ident,sun_dir,sun_col,amb)

        # 5. Clouds (slight transparency)
        self._draw_mesh(self.cloud_vao, self.cloud_n, MVP_id, ident,
                        sun_dir, sun_col, amb, alpha=0.82, blend=True)

        # 5.8 Creatures desert
        if _in_desert_zone(camera.pos[2]):
            _cv,_cn=_get_creatures_mesh(t_now, float(plane.altitude_m))
            if _cv and _cn>0:
                self._draw_mesh(_cv,_cn,MVP_id,ident,sun_dir,sun_col,amb)

        # 6. Waypoints (transparent rings)
        self._draw_mesh(self._wp_vao, self._wp_n, MVP_id, ident,
                        sun_dir, sun_col, amb, alpha=0.70, blend=True)

        # 7. Player plane
        # Mesh : nez vers -Z. forward()=+Z. Avion avance vers +Z.
        # rot_y(+180) : tourne le nez (-Z) vers +Z = sens du mouvement. OK.
        # MAIS apres ce +180, l'axe de tangage est inverse :
        # cabrer (pitch+) doit lever le nez => avec le +180 il faut +pitch
        # rouler (roll+) idem inverse.
        plane_model = (
            _translate(*plane.pos)       @
            _rot_y(plane.yaw + 180.0)    @
            _rot_x(plane.pitch)          @
            _rot_z(plane.roll)
        )
        plane_mvp = MVP_id @ plane_model
        self._draw_mesh(self._plane_vao, self._plane_n, plane_mvp, plane_model,
                        sun_dir, sun_col, amb)

        # 8. Parked planes (deja dans AirportScene - pas de doublons)
        cdg_parked = []
        for px, pz, pyaw in cdg_parked:
            pm = _translate(px, PLANE_GROUND_Y, pz) @ _rot_y(pyaw) @ _rot_y(180.0)
            pv, pn = _build_plane_mesh(0.0, True)
            self._draw_mesh(pv, pn, MVP_id @ pm, pm, sun_dir, sun_col, amb)

        # 9. HUD (pygame texture blit)
        _upload_hud(hud_surf)
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        _draw_hud_gl()
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)



# ---------------------------------------------
#  HUD PRINCIPAL (enrichi)
# ---------------------------------------------
def render_hud(surf, plane, cam, mission, profile, fl, fs, paused):
    W,H = surf.get_size()
    surf.fill((0,0,0,0))

    def t(txt, x, y, col=(140,255,150), f=None):
        surf.blit((f or fs).render(str(txt), True, col), (x,y))

    CV = (88,255,118); CL = (48,128,58); CW = (255,193,38)
    CE = (255,48,48);  CB = (88,148,255)

    # ==========================================
    #  PANEL VOL BAS-GAUCHE - redesign? v1.0
    # ==========================================
    bg = pygame.Surface((345,295), pygame.SRCALPHA); bg.fill((0,0,0,148))
    surf.blit(bg, (6,H-303))
    pygame.draw.rect(surf,(30,70,30),(6,H-303,345,295),1)

    # -- VITESSE en GRAND - rouge < 250 / cyan ? 250
    spd_col  = (0,220,255) if plane.speed_kmh >= 250 else CE
    font_spd = pygame.font.SysFont("Courier New",40,bold=True)
    spd_lbl  = fs.render("VITESSE", True, CL)
    spd_val  = font_spd.render(f"{plane.speed_kmh:6.1f}", True, spd_col)
    spd_unit = fl.render("km/h", True, (80,140,80))
    surf.blit(spd_lbl,(14, H-299))
    surf.blit(spd_val,(14, H-285))
    surf.blit(spd_unit,(14+spd_val.get_width()+4, H-268))
    # Barre vitesse avec rep?re Vr = 250 km/h
    bw_bar=318; bx_bar=14; by_bar=H-234
    pygame.draw.rect(surf,(15,25,15),(bx_bar,by_bar,bw_bar,11))
    fw_spd=int(bw_bar*min(1.0,plane.speed_kmh/950))
    if fw_spd>0:
        for bpx in range(fw_spd):
            ratio=bpx/max(bw_bar,1)
            rc=int(min(255,ratio*2*120)) if ratio<0.5 else int(120+(ratio-0.5)*2*135)
            gc=int(180+ratio*75)         if ratio<0.5 else int(255-(ratio-0.5)*200)
            pygame.draw.line(surf,(rc,gc,40),(bx_bar+bpx,by_bar+1),(bx_bar+bpx,by_bar+10))
    pygame.draw.rect(surf,(50,100,50),(bx_bar,by_bar,bw_bar,11),1)
    vr_x=bx_bar+int(bw_bar*250/950)
    pygame.draw.line(surf,CW,(vr_x,by_bar-5),(vr_x,by_bar+16),2)
    surf.blit(fs.render("Vr 250",True,CW),(vr_x-16,by_bar+16))

    # -- ALTITUDE color?e si GPWS
    alt_col = CE if (plane.altitude_m < GPWS_ALT and not plane.on_ground) else CV
    surf.blit(fs.render("ALT",True,CL),(14,H-212))
    surf.blit(fl.render(f"{plane.altitude_m:8.1f} m",True,alt_col),(80,H-212))

    # -- POSITION X / Z + alignement piste
    x_off = float(plane.pos[0])
    align_col = CV if abs(x_off) < 12 else CW if abs(x_off) < 35 else CE
    surf.blit(fs.render("POS X",True,CL),(14,H-188))
    surf.blit(fl.render(f"{x_off:+9.1f} m",True,align_col),(80,H-188))
    surf.blit(fs.render("POS Z",True,CL),(14,H-164))
    surf.blit(fl.render(f"{plane.pos[2]:+9.1f} m",True,CB),(80,H-164))
    # Indicateur alignement piste (centre x=0)
    bar_w_al = 120
    bar_x_al = 210
    bar_y_al = H - 188
    pygame.draw.rect(surf, (20, 30, 20), (bar_x_al, bar_y_al, bar_w_al, 14))
    cx_al = bar_x_al + bar_w_al // 2
    off_px = int(max(-bar_w_al//2 + 4, min(bar_w_al//2 - 4, x_off * 0.55)))
    pygame.draw.line(surf, (90, 90, 90), (cx_al, bar_y_al - 2), (cx_al, bar_y_al + 16), 2)
    ind_col = (80, 255, 120) if abs(x_off) < 12 else (255, 200, 60) if abs(x_off) < 35 else (255, 60, 60)
    pygame.draw.circle(surf, ind_col, (cx_al + off_px, bar_y_al + 7), 5)
    pygame.draw.rect(surf, (50, 80, 50), (bar_x_al, bar_y_al, bar_w_al, 14), 1)
    if plane.runway_align != 0:
        steer_lbl = "<< GAUCHE" if plane.runway_align < 0 else "DROITE >>"
        steer_col = (100, 220, 255) if int(time.time() * 8) % 2 == 0 else (60, 180, 255)
        al_bg = pygame.Surface((bar_w_al + 20, 22), pygame.SRCALPHA)
        al_bg.fill((0, 40, 80, 160))
        surf.blit(al_bg, (bar_x_al - 10, bar_y_al - 24))
        surf.blit(fs.render(f"PISTE {steer_lbl}", True, steer_col), (bar_x_al, bar_y_al - 22))
    elif abs(x_off) < 12:
        surf.blit(fs.render("CENTRE OK", True, (80, 200, 100)), (bar_x_al, bar_y_al - 22))

    # -- Donn?es secondaires
    rows_bot=[
        ("VIT.VERT.",f"{plane.vspeed:+7.1f} m/s",CV),
        ("GAZ CMD",  f"{plane.throttle_cmd*100:5.0f}% / THR:{plane.throttle*100:4.0f}%",CW),
        ("PITCH",    f"{plane.pitch:+6.1f} deg  AoA:{plane.aoa_deg:+5.1f}", CV if abs(plane.pitch)<20 else CE),
        ("VOLETS",   f"F{plane.flaps}  TRAIN:{'SORTI' if plane.gear_down else 'RENTR?'}",CV),
    ]
    for i,(lb,vl,vc) in enumerate(rows_bot):
        t(lb, 14, H-138+i*28, CL)
        t(vl,118, H-138+i*28, vc, fl)

    # Barre gaz
    bh = int(plane.throttle*145)
    pygame.draw.rect(surf, (22,32,22), (W-34,H-165,22,145))
    if bh > 0:
        pygame.draw.rect(surf, (38,218,58), (W-34,H-165+(145-bh),22,bh))
    t("GAZ", W-44,H-180, CL)

    # G-load
    g_col = CE if abs(plane.g_load)>3.5 else CW if abs(plane.g_load)>2.5 else CV
    t(f"G:{plane.g_load:+4.1f}", W-90, H-35, g_col, fl)

    # Mode cam?ra
    t(f"* {cam.mode}", W-138, 12, CB, fl)

    # Pilote
    nom=profile.get("nom","PILOTE"); ico=profile.get("avatar","[plane]")
    t(f"{ico} {nom}", 10, 10, (200,215,255), fl)

    # Alt Hold
    if plane.alt_hold:
        ah_bg = pygame.Surface((250,32), pygame.SRCALPHA); ah_bg.fill((0,60,0,185))
        surf.blit(ah_bg, (W//2-125, H-54))
        pygame.draw.rect(surf, (0,220,80), (W//2-125,H-54,250,32), 2)
        alt_txt = fl.render(f"[LOCK] ALT HOLD  {plane.alt_hold_target:.0f} m", True, (80,255,120))
        surf.blit(alt_txt, (W//2-alt_txt.get_width()//2, H-49))

    # Autopilot indicator
    # Viseur
    cx2,cy2 = W//2, H//2
    pygame.draw.line(surf,(68,208,88),(cx2-20,cy2),(cx2+20,cy2),1)
    pygame.draw.line(surf,(68,208,88),(cx2,cy2-20),(cx2,cy2+20),1)
    pygame.draw.circle(surf,(68,208,88),(cx2,cy2),24,1)
    rp = int(plane.roll*0.5)
    pygame.draw.line(surf,(255,198,58),(cx2-65+rp,cy2-5),(cx2+65+rp,cy2-5),1)

    # -- Panel mission haut-droite
    mp_w,mp_h = 420,260
    mb = pygame.Surface((mp_w,mp_h), pygame.SRCALPHA); mb.fill((0,0,0,160))
    surf.blit(mb, (W-mp_w-8, 8))
    pygame.draw.rect(surf,(40,80,40),(W-mp_w-8,8,mp_w,mp_h),1)
    t("[plane]  "+mission.data["nom"][:28], W-mp_w+8, 14, (255,228,98), fl)

    # * ZONE COURANTE
    zone_bg = pygame.Surface((mp_w-16,20), pygame.SRCALPHA)
    zone_bg.fill((0,0,80,140)); surf.blit(zone_bg,(W-mp_w,36))
    _zone_nom = mission.current_zone["nom"]
    t(f"[Z] {_zone_nom}", W-mp_w+4, 38, (120,160,255), fs)

    # Compte a rebours - 4 min 30, gros affichage
    tl = mission.time_left
    mm_t=int(tl)//60; ss_t=int(tl)%60; ms_t=int((tl%1)*100)
    if tl <= WARN_TIME_LIMIT:
        blink_t    = int(time.time()*4)%2==0
        chron_col  = (255,40,40) if blink_t else (255,160,160)
    elif tl < 60:
        chron_col  = (255,160,40)
    else:
        chron_col  = (60,240,120)
    chron_bg = pygame.Surface((mp_w-16,62), pygame.SRCALPHA)
    chron_bg.fill((0,0,0,130)); surf.blit(chron_bg,(W-mp_w,58))
    pygame.draw.rect(surf,(50,50,50),(W-mp_w,58,mp_w-16,62),1)
    font_big_t = pygame.font.SysFont("Courier New",38,bold=True)
    cs  = font_big_t.render(f"{mm_t:02d}:{ss_t:02d}", True, chron_col)
    ms_s= pygame.font.SysFont("Courier New",22,bold=True).render(f".{ms_t:02d}", True, chron_col)
    t("[T]", W-mp_w+4, 58+14, (70,100,70), fl)
    surf.blit(cs,  (W-mp_w+30, 58+6))
    surf.blit(ms_s,(W-mp_w+30+cs.get_width()+2, 58+26))
    # Barre timer visuelle
    tb_w=mp_w-16; tb_x=W-mp_w; tb_y=58+56
    pygame.draw.rect(surf,(15,25,15),(tb_x,tb_y,tb_w,8))
    tf_w=int(tb_w*max(0,tl)/RACE_TIME_LIMIT)
    if tf_w>0:
        tc=chron_col
        pygame.draw.rect(surf,tc,(tb_x,tb_y,tf_w,8))
    pygame.draw.rect(surf,(50,60,50),(tb_x,tb_y,tb_w,8),1)
    # Rep?re 30s sur la barre
    t30x=tb_x+int(tb_w*WARN_TIME_LIMIT/RACE_TIME_LIMIT)
    pygame.draw.line(surf,(200,60,60),(t30x,tb_y-3),(t30x,tb_y+11),1)
    if not mission.started:
        wait_s = pygame.font.SysFont("Courier New",13).render("D?collage pour d?marrer",True,(60,80,60))
        surf.blit(wait_s, (W-mp_w+220, 58+18))

    # Barre score - d?cal?e vers le bas (timer plus grand)
    score_disp = mission.display_score if mission.started else 0
    bar_y,bar_x,bar_w,bar_h = 132, W-mp_w, mp_w-16, 24
    pygame.draw.rect(surf,(12,20,12),(bar_x,bar_y,bar_w,bar_h))
    fill_w = int(bar_w * score_disp / SCORE_MAX)
    if fill_w > 0:
        for px in range(fill_w):
            ratio=px/max(bar_w,1)
            r=int(min(255,ratio*2*120)) if ratio<0.5 else int(120+(ratio-0.5)*2*135)
            g=int(180+ratio*2*75)       if ratio<0.5 else int(255-(ratio-0.5)*2*200)
            pygame.draw.line(surf,(r,g,40),(bar_x+px,bar_y+1),(bar_x+px,bar_y+bar_h-2))
    pygame.draw.rect(surf,(80,160,80),(bar_x,bar_y,bar_w,bar_h),2)
    s_col=(255,255,60) if score_disp>=800 else (200,255,140) if score_disp>=500 else (140,200,140)
    font_sc=pygame.font.SysFont("Courier New",14,bold=True)
    sl = font_sc.render(f"* SCORE  {score_disp} / {SCORE_MAX} *", True, s_col)
    surf.blit(sl, (bar_x+bar_w//2-sl.get_width()//2, bar_y+4))

    # Waypoints
    wp_y = bar_y + bar_h + 8
    done_set = set(mission.wp_done)
    for i, wp in enumerate(mission.waypoints):
        done = i in done_set
        cur  = (i == mission.wp_index) and not done
        col  = (68, 198, 68) if done else (255, 228, 78) if cur else (98, 118, 138)
        pfx  = "OK" if done else (">" if cur else "o")
        t(f"{pfx} {wp[4][:30]}", W-mp_w+8, wp_y+i*22, col, fs)

    t(f"{len(done_set)}/{len(mission.waypoints)} balises",
      W-mp_w+8, wp_y+len(mission.waypoints)*22+4, (120, 180, 120), fs)

    # Boussole WP
    if mission.next_wp and not mission.finished:
        wx2,_,wz2,_,_ = mission.next_wp
        dx2=wx2-plane.pos[0]; dz2=wz2-plane.pos[2]
        angle = math.atan2(dx2,dz2) - math.radians(plane.heading)
        ax2=cx2+int(82*math.sin(angle)); ay2=cy2+int(82*math.cos(angle))
        pygame.draw.circle(surf,(48,78,48),(cx2,cy2),84,1)
        pygame.draw.circle(surf,(98,198,98),(ax2,ay2),8,2)
        pygame.draw.line(surf,(98,198,98),(cx2,cy2),(ax2,ay2),1)
        dist=math.sqrt(dx2*dx2+dz2*dz2)
        t(f"{dist:.0f}m", cx2+90, cy2-10, (78,178,78), fs)

    # Fleche destination (visible seulement en approche finale)
    if (not mission.finished
            and (len(mission.waypoints) - 1) in set(mission.wp_done)
            and plane.pos[2] > DEST_Z_OFFSET - LAND_HOLO_DIST):
        lx_c = 0.0
        lz_c = DEST_Z_OFFSET + RUNWAY_HL_NORD - 180.0
        dx_l = lx_c - plane.pos[0]
        dz_l = lz_c - plane.pos[2]
        dist_l = math.sqrt(dx_l*dx_l + dz_l*dz_l)
        lz_bg = pygame.Surface((220, 28), pygame.SRCALPHA)
        lz_bg.fill((80, 0, 0, 160))
        surf.blit(lz_bg, (8, H//2-14))
        pygame.draw.rect(surf, (220, 30, 30), (8, H//2-14, 220, 28), 2)
        pulse_txt = int(time.time()*3) % 2 == 0
        t(f"[TARGET] PISTE NORD : {dist_l:.0f} m", 12, H//2-10,
          (255, 60, 60) if pulse_txt else (255, 140, 140), fl)

    # Message zone narrative
    if mission.zone_msg_timer > 0 and not mission.finished:
        alpha=min(1.0, mission.zone_msg_timer)
        fnt_zone=pygame.font.SysFont("Courier New",17,bold=True)
        zs=fnt_zone.render(mission.zone_entry_msg, True, (80,200,255))
        zb=pygame.Surface((zs.get_width()+24,zs.get_height()+10),pygame.SRCALPHA)
        zb.fill((0,20,60,int(200*alpha)))
        surf.blit(zb,(W//2-zs.get_width()//2-12, cy2-130))
        pygame.draw.rect(surf,(40,80,180),
                         (W//2-zs.get_width()//2-12,cy2-130,zs.get_width()+24,zs.get_height()+10),2)
        surf.blit(zs,(W//2-zs.get_width()//2, cy2-125))

    # Bonus msg waypoint
    if mission.bonus_timer > 0 and mission.bonus_msg and not mission.finished:
        bc = (255,238,58)
        fnt_big=pygame.font.SysFont("Courier New",20,bold=True)
        bs=fnt_big.render(mission.bonus_msg, True, bc)
        bsb=pygame.Surface((bs.get_width()+20,bs.get_height()+8),pygame.SRCALPHA)
        bsb.fill((0,0,0,180)); surf.blit(bsb,(W//2-bs.get_width()//2-10,H//2-80))
        surf.blit(bs,(W//2-bs.get_width()//2, H//2-76))

    # Flash crash
    if mission.crash_flash > 0:
        alpha=int(min(200, mission.crash_flash*160))
        flash=pygame.Surface((W,H),pygame.SRCALPHA); flash.fill((220,0,0,alpha))
        surf.blit(flash,(0,0))

    # * TERRAIN WARNING
    if (not plane.on_ground
            and plane.altitude_m < TERRAIN_WARN_ALT
            and not mission.finished):
        blink_w = int(time.time()*6)%2==0
        if blink_w:
            tw_bg=pygame.Surface((360,48),pygame.SRCALPHA); tw_bg.fill((180,0,0,210))
            surf.blit(tw_bg,(W//2-180,120))
            pygame.draw.rect(surf,(255,60,60),(W//2-180,120,360,48),3)
            tw_s=pygame.font.SysFont("Courier New",22,bold=True).render(
                "[!]  TERRAIN - PULL UP  [!]", True, (255,255,255))
            surf.blit(tw_s,(W//2-tw_s.get_width()//2,130))

    # Alertes d?crochage / rotate
    if not plane.on_ground and plane.speed_kmh < plane.v_stall_ref*3.6*0.92:
        s=fl.render("[!]  D?CROCHAGE  [!]", True, CE)
        surf.blit(s,(W//2-s.get_width()//2, 80))
    if plane.on_ground and plane.speed_kmh >= plane.v_rotate*3.6*0.90:
        s=fl.render("?  ROTATE - TIREZ !  ?", True, CW)
        surf.blit(s,(W//2-s.get_width()//2, 80))

    # Aide au d?marrage
    if not mission.started:
        aide = [
            "^/v = Gaz    S = Freins",
            "Q/A = Gauche  B/D = Droite (aligner piste) | D-pad",
            "W/S = Tangage    Fleches = Roulis (en vol)",
            "R = Train    F = Volets",
            "H / R1 = [LOCK] ALT HOLD",
            "SHIFT = Stabilisateur    C = Cam?ra",
        ]
        for i,ln in enumerate(aide):
            t(ln, W-320, H-120+i*23, (45,65,90))

    if paused:
        ps=fl.render("[PAUSE]  PAUSE  -  ESPACE pour reprendre", True, (255,212,48))
        surf.blit(ps,(W//2-ps.get_width()//2, H//2-18))

# ---------------------------------------------
#  ?CRAN RECORDS
# ---------------------------------------------
def draw_record_screen(surf, records, W, H, fonts, return_menu=False):
    fl, fs = fonts
    from_db = any(rec.get("id_pilote") for rec in records)
    if not from_db:
        records = rank_records_by_score(records)
    bg=pygame.Surface((W,H),pygame.SRCALPHA); bg.fill((0,0,8,230)); surf.blit(bg,(0,0))
    t_an=time.time()*1.5
    border_col=(int(200+55*math.sin(t_an)),int(170+40*math.sin(t_an*1.2)),20)
    for thick in range(3):
        pygame.draw.rect(surf,border_col,(thick,thick,W-thick*2,H-thick*2),1)
    font_title=pygame.font.SysFont("Courier New",40,bold=True)
    title=font_title.render("*  CLASSEMENT EIGSICA  *",True,(255,220,40))
    surf.blit(title,(W//2-title.get_width()//2,22))
    sub_txt = ("TOP pilotes  |  MISSION 1  |  Score global" if from_db else
               "Meilleur score d'abord  |  puis temps  |  MISSION 1 : CDG -> NORD  (/1000)")
    sub=pygame.font.SysFont("Courier New",14).render(sub_txt,True,(120,140,100))
    surf.blit(sub,(W//2-sub.get_width()//2,72))
    pygame.draw.line(surf,(80,80,40),(60,96),(W-60,96),2)
    font_hd=pygame.font.SysFont("Courier New",15,bold=True)
    if from_db:
        cols=[(60,"TOP"),(120,"ICONE"),(200,"PILOTE"),(500,"M1"),(620,"GLOBAL"),(760,"RANG")]
    else:
        cols=[(60,"#"),(90,"NOM"),(260,"TEMPS"),(430,"SCORE"),(580,"GRADE"),(700,"STATUT"),(860,"DATE")]
    for cx_h,lbl in cols:
        s=font_hd.render(lbl,True,(160,200,120)); surf.blit(s,(cx_h,104))
    pygame.draw.line(surf,(60,80,40),(60,120),(W-60,120),1)
    font_r  = pygame.font.SysFont("Courier New",16,bold=True)
    font_rs = pygame.font.SysFont("Courier New",14)
    try:
        font_ico = pygame.font.SysFont("Segoe UI Emoji", 18)
    except Exception:
        font_ico = font_r
    for rank,rec in enumerate(records[:18]):
        y=128+rank*30
        if y>H-90: break
        success=rec.get("success",False)
        is_me = rec.get("is_me", False)
        if is_me:
            row_bg=pygame.Surface((W-120,28),pygame.SRCALPHA)
            row_bg.fill((0,180,120,45)); surf.blit(row_bg,(60,y))
        elif rank%2==0:
            row_bg=pygame.Surface((W-120,28),pygame.SRCALPHA)
            row_bg.fill((255,255,255,10)); surf.blit(row_bg,(60,y))
        if rank==0 and success:   col=(255,215,0)
        elif rank==1 and success: col=(200,200,210)
        elif rank==2 and success: col=(210,140,60)
        elif success:             col=(100,220,140)
        else:                     col=(180,80,80)
        if is_me:
            col=(80,255,200)
        if from_db:
            surf.blit(font_r.render(rec.get("date", f"TOP {rank+1}"), True, col), (60, y+4))
            ico = rec.get("icone", "")
            if ico:
                surf.blit(font_ico.render(ico, True, col), (120, y+2))
            surf.blit(font_r.render(rec.get("nom","?")[:18], True, col), (200, y+4))
            raw_sc = rec.get("score", 0)
            surf.blit(font_r.render(f"{raw_sc}", True, col), (500, y+4))
            surf.blit(font_r.render(str(rec.get("score_global", 0)), True, col), (620, y+4))
            grd,gcol = score_grade(raw_sc) if raw_sc > 0 else ("-",(80,80,80))
            surf.blit(font_r.render(grd, True, gcol), (760, y+4))
        else:
            medal=["[BRONZE]","[SILVER]","?","  ","  "][min(rank,4)] if success else "[DEAD]"
            try: med_s=pygame.font.SysFont("Segoe UI Emoji",16).render(medal,True,col)
            except: med_s=font_r.render(str(rank+1),True,col)
            surf.blit(med_s,(60,y+4))
            mm=int(rec["temps"])//60; ss=int(rec["temps"])%60; ms=int((rec["temps"]%1)*100)
            temps_str=f"{mm:02d}:{ss:02d}.{ms:02d}"
            surf.blit(font_r.render(rec.get("nom","?")[:10],True,col),(90,y+4))
            surf.blit(font_r.render(temps_str,True,(255,240,150) if success else (200,120,120)),(260,y+4))
            raw_sc = rec.get("score", 0)
            surf.blit(font_r.render(f"{raw_sc}/{SCORE_MAX}", True, col), (430, y+4))
            grd,gcol = score_grade(raw_sc) if success else ("-",(80,80,80))
            surf.blit(font_r.render(grd,True,gcol),(580,y+4))
            stat="OK REUSSI" if success else "ECHEC"
            surf.blit(font_rs.render(stat,True,col),(700,y+6))
            surf.blit(font_rs.render(rec.get("date",""),True,(100,120,100)),(860,y+6))
    if not records:
        no_rec=pygame.font.SysFont("Courier New",22,bold=True).render(
            "Aucun pilote classe - soyez le premier !",True,(80,100,80))
        surf.blit(no_rec,(W//2-no_rec.get_width()//2,H//2))
    pygame.draw.line(surf,(80,80,40),(60,H-48),(W-60,H-48),1)
    foot_txt = ("[ X / ESC ]  Retour menu principal" if return_menu else
                "ESC = RETOUR AU JEU   |   Jouez pour battre votre record !")
    foot=pygame.font.SysFont("Courier New",15,bold=True).render(foot_txt,True,(80,120,80))
    surf.blit(foot,(W//2-foot.get_width()//2,H-38))

# ---------------------------------------------
#  ?CRAN FIN (redesign? EIGSICA)
# ---------------------------------------------
def draw_end_screen(surf, mission, nom, pilot_id, W, H, return_menu=False):
    """
    ?cran de fin EIGSICA v0.8 :
    - Crash : overlay rouge dramatique + explosion simul?e
    - Succ?s : overlay gold + grade A/B/C + score EIGSICA complet
    - Toujours : bouton X -> Records, ESPACE -> Restart, ESC -> Quit
    """
    t_now = time.time()

    # -- Overlay fond
    ov = pygame.Surface((W,H), pygame.SRCALPHA)
    if mission.failed:
        # Pulsation rouge
        pulse = 0.5 + 0.5*math.sin(t_now*3.0)
        ov.fill((int(60*pulse),0,0,210))
    else:
        ov.fill((0,12,0,200))
    surf.blit(ov,(0,0))

    # -- Explosion simul?e (crash) - particules al?atoires
    if mission.failed:
        rng = random.Random(42)  # seed fixe pour stabilit? visuelle
        for _ in range(38):
            px=W//2+rng.randint(-200,200); py=H//2+rng.randint(-120,120)
            r=rng.randint(4,24)
            pulse2=0.4+0.6*math.sin(t_now*4+rng.random()*6)
            alpha=int(180*pulse2)
            s_part=pygame.Surface((r*2,r*2),pygame.SRCALPHA)
            # pygame.draw ne supporte pas alpha dans la couleur -> on dessine opaque
            # puis on applique l'alpha via set_alpha sur la surface
            pygame.draw.circle(s_part,(255,int(100*pulse2),0),(r,r),r)
            s_part.set_alpha(alpha)
            surf.blit(s_part,(px-r,py-r))

    # -- Panneau central
    pw,ph = 740, 465
    px2,py2 = W//2-pw//2, H//2-ph//2
    panel=pygame.Surface((pw,ph), pygame.SRCALPHA)
    if mission.failed:
        panel.fill((55,4,4,235))
        border_col=(220,30,30)
        border2=(255,80,40)
    else:
        panel.fill((4,28,12,235))
        border_col=(40,200,80)
        border2=(180,255,100)
    surf.blit(panel,(px2,py2))
    pygame.draw.rect(surf,border_col,(px2,py2,pw,ph),3)
    pygame.draw.rect(surf,border2,(px2+3,py2+3,pw-6,ph-6),1)

    font_big=pygame.font.SysFont("Courier New",30,bold=True)
    font_med=pygame.font.SysFont("Courier New",18,bold=True)
    font_sm =pygame.font.SysFont("Courier New",15)

    if mission.failed:
        # -- CRASH
        blink_r=int(t_now*3)%2==0
        title_col=(255,40,40) if blink_r else (220,100,100)
        # Titre selon la cause de fin
        if '[T]' in mission.fail_reason or 'TEMPS' in mission.fail_reason:
            _fail_title = '  TEMPS ECOULE - VOUS AVEZ PERDU !  '
        else:
            _fail_title = '  CRASH - VOUS AVEZ PERDU !  '
        # Titre selon la cause de fin
        if '[T]' in mission.fail_reason or 'TEMPS' in mission.fail_reason:
            _fail_title = '  TEMPS ECOULE - VOUS AVEZ PERDU !  '
        else:
            _fail_title = '  CRASH - VOUS AVEZ PERDU !  '
        s=font_big.render(_fail_title, True, title_col)
        surf.blit(s,(W//2-s.get_width()//2,py2+18))
        rs=font_med.render(mission.fail_reason,True,(220,120,120))
        surf.blit(rs,(W//2-rs.get_width()//2,py2+60))
        # Conseil
        tip_s=font_sm.render("Conseil : r?duisez la vitesse ? l'approche et sortez le train.",
                              True,(140,80,80))
        surf.blit(tip_s,(W//2-tip_s.get_width()//2,py2+98))
        # GRADE en grand
        if mission.started:
            grd, gcol = score_grade(mission.score)
            _fg = pygame.font.SysFont('Courier New', 48, bold=True)
            _gs = _fg.render(f'GRADE  {grd}     {mission.score} / {SCORE_MAX} pts', True, gcol)
            surf.blit(_gs, (W//2 - _gs.get_width()//2, py2 + 120))
        # Distance restante aeroport Nord
        _pz   = float(getattr(mission, 'last_plane_z', 0.0))
        _dist = max(0.0, float(DEST_Z_OFFSET) - _pz)
        _dcol = (80,220,120) if _dist<500 else (220,200,80) if _dist<3000 else (220,140,100)
        _dl   = pygame.font.SysFont('Courier New', 15)
        _ds   = _dl.render(f'Distance aeroport Nord : {_dist:.0f} m', True, _dcol)
        surf.blit(_ds, (W//2 - _ds.get_width()//2, py2 + 178))
    else:
        # -- SUCC?S
        pulse=0.5+0.5*math.sin(t_now*2.0)
        col_title=(int(50+205*pulse),255,int(80+100*pulse))
        # Titre multi-ligne
        title_parts=mission.congrats_msg.split("-") if "-" in mission.congrats_msg else [mission.congrats_msg]
        for mi,ml in enumerate(title_parts):
            s=font_big.render(ml.strip(),True,col_title)
            surf.blit(s,(W//2-s.get_width()//2,py2+16+mi*36))

        # Grade
        if mission.started:
            grd,gcol=score_grade(mission.score)
            font_grade=pygame.font.SysFont("Courier New",60,bold=True)
            gs=font_grade.render(f"GRADE  {grd}",True,gcol)
            surf.blit(gs,(W//2-gs.get_width()//2,py2+90))
        # Distance restante aeroport Nord
        _pz   = float(getattr(mission, 'last_plane_z', 0.0))
        _dist = max(0.0, float(DEST_Z_OFFSET) - _pz)
        _dcol = (80,220,120) if _dist<500 else (220,200,80) if _dist<3000 else (220,140,100)
        _dl   = pygame.font.SysFont('Courier New', 15)
        _ds   = _dl.render(f'Distance aeroport Nord : {_dist:.0f} m', True, _dcol)
        surf.blit(_ds, (W//2 - _ds.get_width()//2, py2 + 165))

    # -- Ligne s?paratrice
    sep_y=py2+215 if mission.failed else py2+155
    pygame.draw.line(surf,border_col,(px2+40,sep_y),(px2+pw-40,sep_y),1)

    y_stats=sep_y+12

    # Temps de vol
    if mission.started:
        mm=int(mission.elapsed)//60; ss=int(mission.elapsed)%60; ms2=int((mission.elapsed%1)*100)
        ts=font_med.render(f"[T]  Temps de vol :  {mm:02d}:{ss:02d}.{ms2:02d}",True,(200,240,255))
        surf.blit(ts,(W//2-ts.get_width()//2,y_stats))

    # Stats scores / 1000
    y_det = y_stats + 32
    det_lines = []
    if mission.started:
        det_lines = [
            (f"Decollage       : +{mission.takeoff_pts} pts", (160, 220, 160)),
            (f"Balises         : +{mission.beacon_pts} pts", (160, 220, 160)),
            (f"Altitude        : +{mission.alt_pts} pts", (160, 220, 160)),
        ]
        if not mission.failed:
            det_lines.append((f"Atterrissage    : +{mission.landing_pts} pts", (160, 220, 160)))
            det_lines.append((f"Bonus temps     : +{mission.time_bonus} pts", (255, 215, 80)))
        if mission.penalties > 0:
            det_lines.append((f"Penalites       : -{mission.penalties} pts", (255, 120, 100)))
        for di, (txt, col) in enumerate(det_lines):
            surf.blit(font_sm.render(txt, True, col), (W//2 - 180, y_det + di * 22))

    y_total = y_det + len(det_lines) * 22 + 8
    eigsi_s = font_med.render(f"SCORE FINAL : {mission.score} / {SCORE_MAX}", True, (255, 220, 60))
    surf.blit(eigsi_s, (W//2 - eigsi_s.get_width() // 2, y_total))

    if pilot_id and getattr(mission, "db_updated", False):
        db_s = font_sm.render(f"Nouveau record sauvegarde : {pilot_id}", True, (80, 200, 120))
        surf.blit(db_s, (W//2 - db_s.get_width() // 2, y_total + 28))
    elif pilot_id and mission.started:
        db_s = font_sm.render("Score conserve (pas de nouveau record)", True, (140, 140, 100))
        surf.blit(db_s, (W//2 - db_s.get_width() // 2, y_total + 28))

    # Barre score normalis?e 0-1000
    pygame.draw.line(surf,border_col,(px2+40,py2+340),(px2+pw-40,py2+340),1)
    score_disp=mission.display_score
    bar_x,bar_y,bar_w,bar_h = px2+50,py2+352,pw-100,28
    pygame.draw.rect(surf,(15,30,15),(bar_x,bar_y,bar_w,bar_h))
    fill_w=int(bar_w*score_disp/SCORE_MAX)
    if fill_w>0:
        for bpx in range(fill_w):
            ratio=bpx/max(bar_w,1)
            r2=int(min(255,ratio*2*120)) if ratio<0.5 else int(120+(ratio-0.5)*2*135)
            g2=int(180+ratio*2*75)       if ratio<0.5 else int(255-(ratio-0.5)*2*200)
            pygame.draw.line(surf,(r2,g2,40),(bar_x+bpx,bar_y+1),(bar_x+bpx,bar_y+bar_h-2))
    pygame.draw.rect(surf,(80,160,80),(bar_x,bar_y,bar_w,bar_h),2)
    font_score=pygame.font.SysFont("Courier New",16,bold=True)
    s_col=(255,255,60) if score_disp>=800 else (200,255,140) if score_disp>=500 else (140,200,140)
    sc_lab=font_score.render(f"SCORE FINAL  {score_disp} / {SCORE_MAX}",True,s_col)
    surf.blit(sc_lab,(W//2-sc_lab.get_width()//2,bar_y+4))

    # Boutons
    pygame.draw.line(surf,border_col,(px2+40,py2+390),(px2+pw-40,py2+390),1)
    blink_b=int(t_now*2.5)%2==0
    col_x=(255,220,40) if blink_b else (200,170,30)
    rec_txt=font_med.render("[ X ]  -> Voir le CLASSEMENT EIGSICA",True,col_x)
    surf.blit(rec_txt,(W//2-rec_txt.get_width()//2,py2+400))
    if not return_menu:
        col_sp=(80,200,120) if blink_b else (60,150,90)
        play_txt=font_sm.render("[ ESPACE ]  -> Recommencer",True,col_sp)
        surf.blit(play_txt,(W//2-play_txt.get_width()//2,py2+426))
    esc_col=(210,100,80)
    esc_lbl="[ ECHAP ]  -> Retour Menu Principal" if return_menu else "[ ECHAP ]  -> Quitter"
    esc_txt=font_sm.render(esc_lbl,True,esc_col)
    surf.blit(esc_txt,(W//2-esc_txt.get_width()//2,py2+448 if not return_menu else py2+426))

# ---------------------------------------------
#  MANETTE PS4
# ---------------------------------------------
class Controller:
    def __init__(self):
        self.joy = None; self._d = {}
        if pygame.joystick.get_count() > 0:
            self.joy = pygame.joystick.Joystick(0); self.joy.init()
            print(f"[GAME] {self.joy.get_name()}")
        else:
            print("?  Clavier actif")
    def axis(self, idx, dz=0.08):
        if not self.joy: return 0.0
        v=self.joy.get_axis(idx); return v if abs(v)>dz else 0.0
    def trigger(self, idx): return (self.axis(idx, dz=0.02)+1.0)/2.0
    def btn(self, idx): return bool(self.joy and self.joy.get_button(idx))
    def btn_once(self, idx, delay=22):
        p=self.btn(idx); d=self._d.get(idx,0)
        if p and d<=0: self._d[idx]=delay; return True
        if d>0: self._d[idx]=d-1
        return False
    def tick(self):
        for k in list(self._d):
            if self._d[k]>0: self._d[k]-=1



# =============================================================
#  TAKEOFF GUIDED SYSTEM
#  Machine a etats pour guider le decollage pas a pas.
#
#  Etats (phases) :
#    IDLE     -> en attente, avion au sol, pas de gaz
#    ACCEL    -> Zone bleue : R2 pour accelerer jusqu a Vr
#    ROTATE   -> Zone verte : tirer analogue pour cabrer
#    LIFTOFF  -> Validation decollage, montee initiale
#    TURN_180 -> Virage 180 vers l ocean (PID yaw)
#    CRUISE   -> Remis a l autopilot principal
#
#  Le systeme NE pilote PAS l avion directement :
#  il GUIDE le joueur avec UI et modifie les multiplicateurs
#  de thrust / elevator selon l etat.
# =============================================================

class TakeoffSystem:
    """
    Guide le joueur pendant le decollage avec feedback visuel.
    Injecte des modificateurs dans process_input() mais ne
    remplace pas les entrees joueur -- il les amplifie ou les
    contrainte selon la phase.
    """

    # Etats de la machine
    IDLE     = "IDLE"
    ACCEL    = "ACCEL"
    ROTATE   = "ROTATE"
    LIFTOFF  = "LIFTOFF"
    TURN_180 = "TURN_180"
    CRUISE   = "CRUISE"

    def __init__(self):
        self.state         = self.IDLE
        self.phase_timer   = 0.0      # temps dans la phase courante
        self.turn_yaw_start = 0.0    # yaw au debut du virage 180
        self.arrow_pulse   = 0.0     # animation fleches (0-1)
        # pitch_ok_timer supprime -- vspeed utilise a la place
        self._turn_pid     = None    # PID yaw pour le virage 180
        self.completed     = False   # True quand sequence terminee

    def reset(self):
        self.__init__()

    def update(self, plane, ctrl, dt):
        """
        Machine a etats decollage -- transitions basees sur physique reelle.

        Toutes les conditions de transition utilisent des variables
        calculees par Plane.update() (speed_kmh, altitude_m, vspeed,
        on_ground, pos). Aucun timer n est utilise comme guard principal.

        Returns
        -------
        dict : modificateurs a appliquer dans process_logic()
               thrust_boost  : multiplicateur gaz (float)
               aileron       : override aileron (float, si override=True)
               elevator      : override elevator (float, si override=True)
               override       : bypass input joueur (bool)
        str  : message HUD courant
        """
        # Arrow pulse : animation sinusoidale independante des phases
        self.arrow_pulse = math.sin(time.time() * 3.0) * 0.5 + 0.5
        mods = {}
        msg  = ""

        # -- PHASE IDLE
        # Guard : on_ground confirme + premier input gaz du joueur
        # (on ne passe pas en ACCEL sur un simple bump de throttle_cmd)
        if self.state == self.IDLE:
            on_piste = plane.on_ground and plane.altitude_m <= 0.5
            if on_piste and plane.throttle_cmd > 0.08:
                self.state = self.ACCEL
            msg = "R2 pour accelerer  |  Cible : {:.0f} km/h".format(
                TAKEOFF_ROTATE_SPEED)

        # -- PHASE ACCEL
        # Guard -> ROTATE :
        #   (1) speed_kmh >= V_ROTATE reel (pas 92%) -- la physique dit quand
        #   (2) plane.on_ground -- l avion est encore sur la piste
        #   (3) pos[1] <= PLANE_GROUND_Y + 0.8 -- confirmation position Y
        # Ces trois conditions ensemble evitent les faux positifs
        # si speed_kmh est eleve mais l avion deja en l air.
        elif self.state == self.ACCEL:
            spd = plane.speed_kmh
            # R2 = gaz normal (plein). X+R2 = turbo (boost supplementaire).
            # On ne BRIDE JAMAIS les gaz : R2 seul donne deja 100%.
            if ctrl.joy:
                r2_held = ctrl.trigger(AXIS_R2) > 0.30
                x_held  = ctrl.btn(BTN_X)
                if r2_held and x_held:
                    mods["thrust_boost"] = 1.5   # TURBO : surpoussee
                    mods["turbo_active"] = True
                else:
                    mods["thrust_boost"] = 1.0   # gaz normal plein (jamais bride)
                    mods["turbo_active"] = False
            else:
                keys = pygame.key.get_pressed()
                if keys[K_x]:
                    mods["thrust_boost"] = 1.5
                    mods["turbo_active"] = True
                else:
                    mods["thrust_boost"] = 1.0
                    mods["turbo_active"] = False

            # Guard physique vers ROTATE
            at_vrotate  = spd >= TAKEOFF_ROTATE_SPEED
            still_ground = plane.on_ground
            ground_y_ok  = plane.pos[1] <= PLANE_GROUND_Y + 0.8
            if at_vrotate and still_ground and ground_y_ok:
                self.state = self.ROTATE

            pct = min(100, int(spd / TAKEOFF_ROTATE_SPEED * 100))
            turbo_lbl = "[TURBO]" if mods.get("turbo_active") else "[R2]"
            msg = f"ACCEL {turbo_lbl}  {spd:.0f} / {TAKEOFF_ROTATE_SPEED:.0f} km/h  [{pct}%]"

        # -- PHASE ROTATE
        # Guard -> LIFTOFF :
        #   (1) altitude_m > TAKEOFF_LIFTOFF_ALT  -- altitude physique reelle
        #   (2) vspeed > 0.8 m/s                  -- montee confirmee par les forces
        #   (3) NOT on_ground                       -- moteur physique a lache le sol
        # Le pitch_ok_timer est SUPPRIME. On utilise vspeed comme preuve
        # que la portance > poids, ce qui est la vraie definition du liftoff.
        elif self.state == self.ROTATE:
            pitch = plane.pitch
            # PAS d'auto-cabrage : le joueur DOIT tirer l'analogue gauche
            # vers lui pour cabrer. Le systeme guide seulement (couleur).
            # L'elevator vient de process_input (input joueur reel).
            climbing   = plane.vspeed > 0.5
            airborne   = not plane.on_ground
            min_alt    = plane.altitude_m > TAKEOFF_LIFTOFF_ALT

            if climbing and airborne and min_alt:
                self.state = self.LIFTOFF

            color = "VERT" if pitch >= TAKEOFF_PITCH_GREEN else "ROUGE"
            msg   = (f"ROTATE - TIRE L'ANALOGUE !  Pitch: {pitch:.1f} deg  [{color}]"
                     f"  Target: {TAKEOFF_PITCH_TARGET:.0f} deg")

        # -- PHASE LIFTOFF
        # Guard -> TURN_180 :
        #   altitude_m > TAKEOFF_TURN_ALT -- condition physique pure, inchangee
        # On ajoute : vspeed > 0 pour s assurer qu on monte encore
        elif self.state == self.LIFTOFF:
            safe_alt  = plane.altitude_m > TAKEOFF_TURN_ALT
            still_up  = plane.vspeed > 0.0   # toujours en montee
            if safe_alt and still_up:
                self.turn_yaw_start = plane.yaw
                self._turn_pid = PIDController(
                    kp=PID_YAW_KP * 1.2,
                    ki=0.0,
                    kd=PID_YAW_KD,
                    output_min=-0.55,
                    output_max= 0.55
                )
                self.state = self.TURN_180

            msg = (f"LIFTOFF !  Alt: {plane.altitude_m:.0f} m"
                   f"  Montez a {TAKEOFF_TURN_ALT:.0f} m"
                   f"  Vspeed: {plane.vspeed:+.1f} m/s")

        # -- PHASE TURN_180
        # Guard -> CRUISE : yaw_err < 3 deg (condition physique, inchangee)
        elif self.state == self.TURN_180:
            target_yaw = (self.turn_yaw_start + 180.0) % 360.0
            yaw_err    = (target_yaw - plane.yaw + 540.0) % 360.0 - 180.0

            if self._turn_pid and abs(yaw_err) > 3.0:
                aileron_cmd      = self._turn_pid.update(0.0, -yaw_err, dt)
                mods["aileron"]  = aileron_cmd
                mods["elevator"] = -0.10
                mods["override"] = True
            else:
                self.state     = self.CRUISE
                self.completed = True

            progress = max(0.0, min(1.0, 1.0 - abs(yaw_err) / 180.0))
            msg = f"VIRAGE 180  {progress*100:.0f}%  Relacher les commandes..."

        # -- PHASE CRUISE
        elif self.state == self.CRUISE:
            msg = "[G] Appuyer sur G pour activer le Pilote Automatique"

        return mods, msg

    @property
    def phase_name(self):
        return self.state

    @property
    def show_blue_arrows(self):
        return self.state == self.ACCEL

    @property
    def show_green_arrows(self):
        return self.state == self.ROTATE

    @property
    def in_auto_turn(self):
        return self.state == self.TURN_180

# =============================================================
#  PID CONTROLLER
#  Proportional-Integral-Derivative controller
#  Utilise pour : pitch hold, roll hold, yaw hold, altitude hold
# =============================================================

class PIDController:
    """
    PID generique : u(t) = Kp*e + Ki*integral(e) + Kd*de/dt

    Parametres
    ----------
    kp : gain proportionnel (reaction immediate a l'erreur)
    ki : gain integral      (elimine l'erreur statique)
    kd : gain derivee       (amortit les oscillations)
    output_min/max : saturation de la commande
    """

    def __init__(self, kp: float, ki: float, kd: float,
                 output_min: float = -1.0,
                 output_max: float =  1.0):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.out_min = output_min
        self.out_max = output_max
        # Etat interne
        self._integral   = 0.0
        self._prev_error = 0.0
        self._first      = True

    def reset(self):
        """Remet le PID a zero (changement de mode, reset jeu)."""
        self._integral   = 0.0
        self._prev_error = 0.0
        self._first      = True

    def update(self, setpoint: float, measurement: float, dt: float) -> float:
        """
        Calcule la commande pour amener measurement vers setpoint.

        Parameters
        ----------
        setpoint    : valeur cible (ex: pitch_cible = 3 deg)
        measurement : valeur actuelle (ex: plane.pitch)
        dt          : pas de temps (s)

        Returns
        -------
        float : commande entre out_min et out_max
        """
        if dt <= 0.0:
            return 0.0

        error = setpoint - measurement

        # Terme proportionnel
        p_term = self.kp * error

        # Terme integral avec anti-windup (clamp)
        self._integral += error * dt
        self._integral  = max(-10.0, min(10.0, self._integral))  # anti-windup
        i_term = self.ki * self._integral

        # Terme derive (evite le spike au premier appel)
        if self._first:
            d_term = 0.0
            self._first = False
        else:
            d_term = self.kd * (error - self._prev_error) / dt

        self._prev_error = error

        output = p_term + i_term + d_term
        return max(self.out_min, min(self.out_max, output))


# =============================================================
#  AUTOPILOT - utilise 4 PID pour voler tout seul
#  pitch_pid  : maintient l'assiette cible
#  roll_pid   : maintient les ailes a plat (ou virage)
#  yaw_pid    : maintient le cap vers la cible
#  alt_pid    : maintient l'altitude de croisiere
# =============================================================

class Autopilot:
    """
    Pilote automatique base sur PID.
    Prend en entree l'etat de l'avion et retourne les commandes.
    """

    def __init__(self):
        self.pitch_pid = PIDController(
            PID_PITCH_KP, PID_PITCH_KI, PID_PITCH_KD,
            output_min=-0.50, output_max=0.50
        )
        self.roll_pid  = PIDController(
            PID_ROLL_KP, PID_ROLL_KI, PID_ROLL_KD,
            output_min=-0.60, output_max=0.60
        )
        self.yaw_pid   = PIDController(
            PID_YAW_KP, PID_YAW_KI, PID_YAW_KD,
            output_min=-0.40, output_max=0.40
        )
        self.alt_pid   = PIDController(
            PID_ALT_KP, 0.0, PID_ALT_KD,
            output_min=-0.30, output_max=0.30
        )
        self.active    = False
        self._phase    = "GROUND"   # GROUND | CLIMB | CRUISE | DESCEND | APPROACH

    def reset(self):
        for pid in (self.pitch_pid, self.roll_pid, self.yaw_pid, self.alt_pid):
            pid.reset()
        self._phase = "GROUND"
        self.active = False

    def _desired_yaw(self, plane_pos) -> float:
        """Calcule le cap vers l'aeroport destination."""
        dx = 0.0 - plane_pos[0]
        dz = float(DEST_Z_OFFSET) - plane_pos[2]
        return math.degrees(math.atan2(dx, dz)) % 360.0

    def _yaw_error(self, desired: float, current: float) -> float:
        """Erreur de cap normalisee dans [-180, +180]."""
        return (desired - current + 540.0) % 360.0 - 180.0

    def compute(self, plane, dt: float) -> dict:
        """
        Calcule toutes les commandes autopilot.

        Returns
        -------
        dict avec : throttle_cmd, elevator, aileron, rudder, gear_down, flaps
        """
        if not self.active:
            return {}

        dx   = 0.0 - plane.pos[0]
        dz   = float(DEST_Z_OFFSET) - plane.pos[2]
        dist = math.sqrt(dx*dx + dz*dz)
        alt  = plane.altitude_m

        # -- Determination de la phase de vol
        if plane.on_ground:
            self._phase = "GROUND"
        elif dist > 3000 and alt < CRUISE_ALT_M * 0.85:
            self._phase = "CLIMB"
        elif dist > 3000:
            self._phase = "CRUISE"
        elif dist > 800:
            self._phase = "DESCEND"
        else:
            self._phase = "APPROACH"

        cmd = {}

        # -- PHASE SOL : decollage
        if self._phase == "GROUND":
            cmd["throttle_cmd"] = min(1.0, plane.throttle_cmd + 1.5 * dt)
            cmd["elevator"]     = 0.0
            cmd["aileron"]      = 0.0
            cmd["rudder"]       = 0.0
            cmd["gear_down"]    = True
            cmd["flaps"]        = 2
            # Cabrer quand vitesse de rotation atteinte
            if plane.speed_kmh >= V_ROTATE_MS * 3.6 * 0.92:
                cmd["elevator"] = -0.38

        # -- PHASE MONTEE : grimper vers altitude croisiere
        elif self._phase == "CLIMB":
            cmd["throttle_cmd"] = 0.88
            cmd["gear_down"]    = False
            cmd["flaps"]        = 0

            # PID pitch : viser 12 deg de montee
            pitch_target = 12.0
            cmd["elevator"] = self.pitch_pid.update(pitch_target, plane.pitch, dt)

            # PID cap
            desired_yaw = self._desired_yaw(plane.pos)
            yaw_err     = self._yaw_error(desired_yaw, plane.yaw)
            roll_target = max(-25.0, min(25.0, yaw_err * 1.2))
            cmd["aileron"] = self.roll_pid.update(roll_target, plane.roll, dt)
            cmd["rudder"]  = self.yaw_pid.update(0.0, plane.yaw_rate, dt)

        # -- PHASE CROISIERE : maintenir altitude + cap
        elif self._phase == "CRUISE":
            cmd["throttle_cmd"] = 0.55
            cmd["gear_down"]    = False
            cmd["flaps"]        = 0

            # PID altitude : ajuste le pitch pour maintenir altitude cible
            alt_err        = CRUISE_ALT_M - alt
            pitch_from_alt = self.alt_pid.update(0.0, -alt_err * 0.005, dt)
            pitch_target   = max(-5.0, min(8.0, alt_err * 0.025))
            cmd["elevator"] = self.pitch_pid.update(pitch_target, plane.pitch, dt)

            # PID cap
            desired_yaw = self._desired_yaw(plane.pos)
            yaw_err     = self._yaw_error(desired_yaw, plane.yaw)
            roll_target = max(-30.0, min(30.0, yaw_err * 1.5))
            cmd["aileron"] = self.roll_pid.update(roll_target, plane.roll, dt)
            cmd["rudder"]  = self.yaw_pid.update(0.0, plane.yaw_rate, dt)

        # -- PHASE DESCENTE : baisser vers 80m
        elif self._phase == "DESCEND":
            cmd["throttle_cmd"] = 0.38
            cmd["gear_down"]    = False
            cmd["flaps"]        = 1

            alt_target = 80.0
            pitch_target = max(-6.0, min(3.0, (alt_target - alt) * 0.04))
            cmd["elevator"] = self.pitch_pid.update(pitch_target, plane.pitch, dt)

            desired_yaw = self._desired_yaw(plane.pos)
            yaw_err     = self._yaw_error(desired_yaw, plane.yaw)
            roll_target = max(-20.0, min(20.0, yaw_err * 1.0))
            cmd["aileron"] = self.roll_pid.update(roll_target, plane.roll, dt)
            cmd["rudder"]  = self.yaw_pid.update(0.0, plane.yaw_rate, dt)

        # -- PHASE APPROCHE FINALE : poser l'avion
        elif self._phase == "APPROACH":
            cmd["throttle_cmd"] = max(0.12, 0.30 - dist * 0.0001)
            cmd["gear_down"]    = True
            cmd["flaps"]        = 3

            pitch_target = max(-4.0, -alt * 0.04)  # pente d'approche
            cmd["elevator"] = self.pitch_pid.update(pitch_target, plane.pitch, dt)
            cmd["aileron"]  = self.roll_pid.update(0.0, plane.roll, dt)
            cmd["rudder"]   = self.yaw_pid.update(0.0, plane.yaw_rate, dt)

        return cmd


# ---------------------------------------------
#  BOUCLE PRINCIPALE
# ---------------------------------------------


# =============================================================
#  HUD GUIDAGE DECOLLAGE
#  Affiche les instructions visuelles phase par phase.
#  Separee de render_hud() pour respecter SRP
#  (Single Responsibility Principle).
# =============================================================

def _draw_takeoff_hud(surf, plane, takeoff_sys, W, H):
    """
    Dessine les overlays de guidage decollage.
    Chaque phase a son propre feedback visuel.
    """
    state = takeoff_sys.state
    pulse = takeoff_sys.arrow_pulse
    f_big = pygame.font.SysFont("Courier New", 22, bold=True)
    f_med = pygame.font.SysFont("Courier New", 16, bold=True)
    f_sm  = pygame.font.SysFont("Courier New", 13)

    # -- Barre de progression en bas d ecran
    bar_w = int(W * 0.55)
    bar_x = W // 2 - bar_w // 2
    bar_y = H - 52
    bar_h = 18

    # Fond barre
    bg = pygame.Surface((bar_w + 20, bar_h + 28), pygame.SRCALPHA)
    bg.fill((0, 0, 0, 170))
    surf.blit(bg, (bar_x - 10, bar_y - 6))

    if state == TakeoffSystem.ACCEL:
        # -- Phase ACCEL : barre de vitesse bleue
        progress = min(1.0, plane.speed_kmh / TAKEOFF_ROTATE_SPEED)
        bar_col  = (30, 120, 255)
        pygame.draw.rect(surf, (20, 30, 60), (bar_x, bar_y, bar_w, bar_h))
        pygame.draw.rect(surf, bar_col, (bar_x, bar_y, int(bar_w * progress), bar_h))
        pygame.draw.rect(surf, (80, 160, 255), (bar_x, bar_y, bar_w, bar_h), 2)

        # Marqueur Vr
        vr_x = bar_x + int(bar_w * 0.92)
        pygame.draw.line(surf, (255, 220, 40), (vr_x, bar_y - 6), (vr_x, bar_y + bar_h + 4), 2)
        surf.blit(f_sm.render("Vr", True, (255, 220, 40)), (vr_x - 8, bar_y - 18))

        # Texte
        txt = f_big.render(
            f"ACCEL  {plane.speed_kmh:.0f} / {TAKEOFF_ROTATE_SPEED:.0f} km/h",
            True, (80, 180, 255))
        surf.blit(txt, (W//2 - txt.get_width()//2, bar_y + bar_h + 4))

        # Instruction clignotante
        if pulse > 0.5:
            inst = f_med.render("Maintenir R2 pour accelerer", True, (140, 200, 255))
            surf.blit(inst, (W//2 - inst.get_width()//2, bar_y - 28))

    elif state == TakeoffSystem.ROTATE:
        # -- Phase ROTATE : barre d assiette verte/rouge
        pitch     = plane.pitch
        progress  = max(0.0, min(1.0, pitch / TAKEOFF_PITCH_TARGET))
        is_ok     = pitch >= TAKEOFF_PITCH_GREEN
        bar_col   = (30, 220, 80) if is_ok else (220, 50, 50)
        txt_col   = (80, 255, 120) if is_ok else (255, 80, 80)

        pygame.draw.rect(surf, (20, 40, 20), (bar_x, bar_y, bar_w, bar_h))
        pygame.draw.rect(surf, bar_col, (bar_x, bar_y, int(bar_w * progress), bar_h))
        pygame.draw.rect(surf, txt_col, (bar_x, bar_y, bar_w, bar_h), 2)

        # Marqueur cible
        tgt_x = bar_x + int(bar_w * (TAKEOFF_PITCH_TARGET / TAKEOFF_PITCH_TARGET))
        pygame.draw.line(surf, (255, 220, 40), (bar_x + bar_w - 2, bar_y - 6),
                         (bar_x + bar_w - 2, bar_y + bar_h + 4), 2)

        status_lbl = "BON ANGLE" if is_ok else "ANGLE INSUFFISANT"
        txt = f_big.render(
            f"ROTATE  Pitch: {pitch:.1f} deg  [{status_lbl}]",
            True, txt_col)
        surf.blit(txt, (W//2 - txt.get_width()//2, bar_y + bar_h + 4))

        if pulse > 0.5:
            inst = f_med.render("Tirer analogue gauche vers le bas (PS4)", True, txt_col)
            surf.blit(inst, (W//2 - inst.get_width()//2, bar_y - 28))

        # Indicateur d angle visuel (arc)
        cx, cy = W // 2, H // 2 + 80
        angle_px = int(pitch / TAKEOFF_PITCH_TARGET * 50)
        pygame.draw.arc(surf, (40, 40, 40), (cx - 55, cy - 55, 110, 110),
                        math.radians(-10), math.radians(TAKEOFF_PITCH_TARGET + 10), 6)
        pygame.draw.arc(surf, bar_col, (cx - 55, cy - 55, 110, 110),
                        math.radians(0), math.radians(max(1, pitch)), 6)

    elif state == TakeoffSystem.LIFTOFF:
        txt = f_big.render(
            f"LIFTOFF !  Alt: {plane.altitude_m:.0f} m  Montez a {TAKEOFF_TURN_ALT:.0f} m",
            True, (80, 255, 140))
        surf.blit(txt, (W//2 - txt.get_width()//2, H - 80))

    elif state == TakeoffSystem.TURN_180:
        # Indicateur de virage
        txt = f_big.render("VIRAGE 180 - Relacher les commandes", True, (255, 200, 40))
        surf.blit(txt, (W//2 - txt.get_width()//2, H - 80))
        if pulse > 0.4:
            sub = f_med.render("Le pilote automatique effectue le virage", True, (200, 160, 40))
            surf.blit(sub, (W//2 - sub.get_width()//2, H - 52))

    elif state == TakeoffSystem.CRUISE:
        txt = f_big.render("[G] Appuyer sur G pour activer le Pilote Automatique",
                           True, (80, 180, 255))
        surf.blit(txt, (W//2 - txt.get_width()//2, H - 80))

# =============================================================
#  MODULE : INPUT  -- lit les peripheriques, retourne commandes
#  Entrees : controller, clavier, etat avion, autopilot
#  Sortie  : dict de commandes (throttle_cmd, elevator, etc.)
# =============================================================

def process_input(ctrl, plane, autopilot_obj, kb_thr, dt):
    """
    Lit le controller PS4 ou le clavier et retourne
    un dictionnaire de commandes brutes.

    Returns
    -------
    dict  : { throttle_cmd, elevator, aileron, rudder,
              spoilers, stabilize, brake }
    float : kb_thr mis a jour (persistant entre frames)
    """
    # -- Autopilot (prioritaire)
    if autopilot_obj.active:
        cmd = autopilot_obj.compute(plane, dt)
        if cmd:
            return cmd, kb_thr

    cmd = {
        "throttle_cmd": 0.0,
        "elevator":     0.0,
        "aileron":      0.0,
        "rudder":       0.0,
        "spoilers":     0.0,
        "stabilize":    False,
        "brake":        0.0,
        "runway_align": 0,
    }

    if ctrl.joy:
        # -- PS4 controller
        r2      = ctrl.trigger(AXIS_R2)
        ly      = ctrl.axis(AXIS_LY)
        lx      = ctrl.axis(AXIS_LX)
        rx      = ctrl.axis(AXIS_RX)
        hat_x, hat_y = ctrl.joy.get_hat(0) if ctrl.joy.get_numhats() > 0 else (0, 0)

        # Gaz
        cmd["throttle_cmd"] = r2

        # Elevator : analogue gauche Y
        # IMPORTANT convention : tirer le stick VERS SOI (ly negatif sur PS4)
        # doit CABRER (nez en haut). On inverse donc le signe : elevator negatif = cabrer.
        # ly > 0 (stick pouss?)  -> piquer  (elevator positif)
        # ly < 0 (stick tir?)    -> cabrer  (elevator negatif)
        if abs(ly) > 0.08:
            cmd["elevator"] = ly * 0.70
        elif hat_y != 0:
            # croix haut (hat_y=+1) = cabrer = elevator negatif
            cmd["elevator"] = -hat_y * 0.88
        # Au sol : le cabrage s'active des 145 km/h (170*0.85)
        # pour qu'on commence a lever le nez tot et progressivement
        if plane.on_ground and plane.speed_kmh < 140.0:
            cmd["elevator"] = 0.0

        # Aileron : D-pad G/D = alignement axe piste (sol ET altitude)
        cmd["runway_align"] = hat_x
        if hat_x != 0:
            cmd["aileron"], cmd["rudder"] = _runway_steer_inputs(plane, hat_x)
        elif abs(lx) > 0.08:
            cmd["aileron"] = lx * 0.65

        if hat_x == 0:
            cmd["rudder"] = rx * 0.15 + cmd.get("rudder", 0.0)
        else:
            cmd["rudder"] = cmd.get("rudder", 0.0)
        cmd["spoilers"]  = ctrl.trigger(AXIS_L2) if not plane.on_ground else 0.0
        cmd["stabilize"] = ctrl.btn(BTN_L3) or ctrl.btn(BTN_R3)

        # Auto-stabilisation : si le joueur lache l'analogue EN VOL,
        # l'avion revient doucement a plat (ailes + assiette neutre).
        # Ce n'est PAS une hauteur maximale : ca marche a toute altitude.
        # Ca n'empeche PAS de monter : ca neutralise juste les commandes
        # quand tu ne touches rien, pour que l'avion ne parte pas en vrille.
        if not plane.on_ground and abs(ly) < 0.08 and hat_y == 0:
            # Maintenir une legere assiette a cabrer (2 deg) = vol stable
            err_p = 2.0 - plane.pitch
            cmd["elevator"] = max(-0.15, min(0.15, err_p * 0.04))
        if not plane.on_ground and abs(lx) < 0.08 and hat_x == 0:
            cmd["aileron"] = max(-0.12, min(0.12, -plane.roll * 0.05))

    else:
        # -- Clavier
        keys = pygame.key.get_pressed()

        if keys[K_PAGEUP]:   kb_thr = min(1.0, kb_thr + 1.2 * dt)
        if keys[K_PAGEDOWN]: kb_thr = max(0.0, kb_thr - 1.2 * dt)
        if plane.on_ground:
            if keys[K_UP]:   kb_thr = min(1.0, kb_thr + 1.2 * dt)
            if keys[K_DOWN]: kb_thr = max(0.0, kb_thr - 1.2 * dt)
        cmd["throttle_cmd"] = kb_thr

        # AZERTY Q/B + QWERTY A/D = alignement axe piste (sol ET altitude)
        steer = _read_align_steer(keys)
        cmd["runway_align"] = steer
        if steer != 0:
            cmd["aileron"], cmd["rudder"] = _runway_steer_inputs(plane, steer)

        if not plane.on_ground:
            if   keys[K_UP]:    cmd["elevator"] = -0.55
            elif keys[K_DOWN]:  cmd["elevator"] =  0.55
            if steer == 0:
                if   keys[K_LEFT]:  cmd["aileron"]  = -0.60
                elif keys[K_RIGHT]: cmd["aileron"]  =  0.60
            if not keys[K_UP] and not keys[K_DOWN]:
                cmd["elevator"] = max(-0.15, min(0.15, (2.0 - plane.pitch) * 0.04))
            if steer == 0 and not keys[K_LEFT] and not keys[K_RIGHT]:
                cmd["aileron"] = max(-0.12, min(0.12, -plane.roll * 0.05))
        else:
            if plane.speed_kmh >= 140.0 and keys[K_UP]:
                cmd["elevator"] = -0.60

        if steer == 0:
            cmd["rudder"] = (-0.4 if keys[K_q] else 0.4 if keys[K_e] else cmd.get("rudder", 0.0))
        cmd["spoilers"]  = 0.4 if (keys[K_x] and not plane.on_ground) else 0.0
        cmd["stabilize"] = keys[K_LSHIFT] or keys[K_RSHIFT]
        cmd["brake"]     = 0.55 if keys[K_s] else 0.0  # S = freins (B = alignement)

    return cmd, kb_thr


def apply_input(plane, cmd, dt):
    """
    Applique les commandes calculees par process_input() sur l'avion.
    Separe la lecture des inputs de leur application.
    """
    plane.throttle_cmd     = cmd.get("throttle_cmd", plane.throttle_cmd)
    plane.elevator         = cmd.get("elevator",     0.0)
    plane.aileron          = cmd.get("aileron",      0.0)
    plane.rudder           = cmd.get("rudder",       0.0)
    plane.spoilers         = cmd.get("spoilers",     0.0)
    plane.stabilize_assist = cmd.get("stabilize",    False)
    plane.runway_align     = int(cmd.get("runway_align", 0))

    # Frein de roue au sol
    brake = cmd.get("brake", 0.0)
    if plane.on_ground and brake > 0.05:
        hv  = np.array([plane.vel[0], 0.0, plane.vel[2]])
        hs  = float(np.linalg.norm(hv))
        if hs > 0.01:
            dec = brake * 11.0 * dt
            plane.vel[0] -= (hv[0] / hs) * min(dec, hs)
            plane.vel[2] -= (hv[2] / hs) * min(dec, hs)


# =============================================================
#  MODULE : LOGIC  -- met a jour physique, mission, sons
# =============================================================

def process_logic(plane, camera, mission, sounds, dt,
                  takeoff_sys=None, ctrl=None):
    """
    Met a jour la simulation :
    - TakeoffSystem (machine a etats guidage)
    - physique avion (forces, integration)
    - camera
    - mission (waypoints, timer, zones)
    """
    # -- Guided takeoff : calcule les modificateurs avant physics
    takeoff_mods = {}
    if takeoff_sys is not None and not takeoff_sys.completed:
        mods, _ = takeoff_sys.update(plane, ctrl, dt)
        takeoff_mods = mods

    # Appliquer thrust_boost (phase ACCEL) -- TURBO peut depasser 100%
    if "thrust_boost" in takeoff_mods:
        boost = takeoff_mods["thrust_boost"]
        # throttle_cmd plafonne a 1.0 en mode normal,
        # mais le TURBO (boost > 1.0) autorise jusqu a 1.25 (surpoussee)
        if boost > 1.0:
            plane.throttle_cmd = min(1.25, plane.throttle_cmd * boost)
        else:
            plane.throttle_cmd = min(1.0, plane.throttle_cmd * boost)

    # Override total (virage 180 automatique)
    if takeoff_mods.get("override", False):
        plane.aileron  = takeoff_mods.get("aileron",  plane.aileron)
        plane.elevator = takeoff_mods.get("elevator", plane.elevator)

    plane.update(dt, sounds)
    camera.update(plane, dt)
    mission.update(plane, dt, sounds)
    # Creatures desert
    if _in_desert_zone(plane.pos[2]) and mission.started and not mission.finished:
        _update_creatures(dt, plane.pos)
        _check_creature_collision(plane, mission, sounds)


# =============================================================
#  MODULE : RENDER  -- dessine la frame
# =============================================================

def process_render(renderer, plane, camera, mission, profile,
                   hud_sf, WIN_W, WIN_H, fonts,
                   sounds, show_record, records,
                   paused, pilot_id, autopilot_obj,
                   airport_cdg=None, airport_nord=None, takeoff_sys=None,
                   return_menu=False, rain_sys=None):
    """
    Prepare le HUD pygame et delegue le rendu 3D au ModernRenderer.
    Separee de la logique pour permettre un futur rendu asynchrone.
    """
    fl, fs = fonts
    cur_zone = mission.current_zone

    # -- HUD 2D (surface pygame)
    hud_sf.fill((0, 0, 0, 0))

    if show_record:
        draw_record_screen(hud_sf, records, WIN_W, WIN_H, (fl, fs), return_menu)
    elif mission.finished:
        render_hud(hud_sf, plane, camera, mission, profile, fl, fs, False)
        draw_end_screen(hud_sf, mission, profile.get("nom", "PILOTE"),
                        pilot_id, WIN_W, WIN_H, return_menu)
    else:
        render_hud(hud_sf, plane, camera, mission, profile, fl, fs, paused)

    # -- Banner autopilot
    if autopilot_obj.active and not mission.finished:
        lz   = MISSIONS[0]["landing_zone"]
        tc_z = (lz["z_min"] + lz["z_max"]) * 0.5
        dist = abs(plane.pos[2] - tc_z)
        ap_bg = pygame.Surface((440, 38), pygame.SRCALPHA)
        ap_bg.fill((0, 0, 100, 200))
        hud_sf.blit(ap_bg, (WIN_W//2-220, WIN_H-102))
        pygame.draw.rect(hud_sf, (80, 120, 255),
                         (WIN_W//2-220, WIN_H-102, 440, 38), 2)
        ap_font = pygame.font.SysFont("Courier New", 17, bold=True)
        phase   = autopilot_obj._phase
        ap_txt  = ap_font.render(
            f"[G] AUTOPILOT {phase}  |  DIST NORD: {dist:.0f} m",
            True, (140, 180, 255))
        hud_sf.blit(ap_txt, (WIN_W//2 - ap_txt.get_width()//2, WIN_H-94))

    # -- Indicateur PILOTE AUTO (gros, visible)
    if autopilot_obj.active and not mission.finished and not plane.on_ground:
        _fa=pygame.font.SysFont("Courier New",28,bold=True)
        _bk=int(time.time()*2.5)%2==0
        _col=(60,255,160) if _bk else (30,180,110)
        _s=_fa.render("[G] PILOTE AUTOMATIQUE  CAP AEROPORT NORD",True,_col)
        _bg=pygame.Surface((_s.get_width()+28,48),pygame.SRCALPHA)
        _bg.fill((0,40,15,230)); hud_sf.blit(_bg,(WIN_W//2-_s.get_width()//2-14,WIN_H//2-80))
        pygame.draw.rect(hud_sf,_col,(WIN_W//2-_s.get_width()//2-14,WIN_H//2-80,_s.get_width()+28,48),2)
        hud_sf.blit(_s,(WIN_W//2-_s.get_width()//2,WIN_H//2-68))

    # -- HUD guidage decollage (TakeoffSystem)
    if takeoff_sys is not None and not takeoff_sys.completed and plane.on_ground:
        _draw_takeoff_hud(hud_sf, plane, takeoff_sys, WIN_W, WIN_H)
    elif plane.on_ground and not mission.started:
        hf   = pygame.font.SysFont("Courier New", 15, bold=True)
        hint = hf.render(
            "PS4: R2 + Analogue haut pour decoller  |  Clavier: FLECHE HAUT",
            True, (255, 200, 120))
        hy  = WIN_H // 2 + 70
        hbg = pygame.Surface((hint.get_width()+20, 30), pygame.SRCALPHA)
        hbg.fill((40, 20, 0, 180))
        hud_sf.blit(hbg, (WIN_W//2 - hint.get_width()//2 - 10, hy - 4))
        hud_sf.blit(hint, (WIN_W//2 - hint.get_width()//2, hy))

    # -- Pluie 2D overlay (Mission 2)
    if not show_record and rain_sys is not None:
        rain_sys.draw(hud_sf, plane.on_ground)

    # -- Eclair occasionnel (Mission 2 - pluie)
    _t_now = time.time()
    _flash_seed = int(_t_now * 0.15)  # change toutes les ~6.7s
    import random as _rfl
    _rfl.seed(_flash_seed * 99991 + 7)
    if _rfl.random() < 0.018 and not show_record:  # ~1.8% chance par frame a ce seed
        _flash_alpha = int(abs(math.sin(_t_now * 60.0)) * 55)
        if _flash_alpha > 8:
            _flash_sf = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
            _flash_sf.fill((240, 240, 255, _flash_alpha))
            hud_sf.blit(_flash_sf, (0, 0))

    # -- Rendu 3D + blit HUD (delegue au ModernRenderer)
    renderer.render(plane, camera, mission, hud_sf, cur_zone,
                    airport_cdg=airport_cdg,
                    airport_nord=airport_nord,
                    takeoff_sys=takeoff_sys)


# ════════════════════════════════════════════════════════════
#  CREATURES DU DESERT  (oiseaux + monstres volants)
#  + MARQUAGE GTA AEROPORT NORD
# ════════════════════════════════════════════════════════════
import random as _rnd_dc
_rnd_dc.seed(77)
DESERT_CREATURES = []
_n_mon = max(1, int(CREATURE_COUNT * 0.6))
_n_bird = CREATURE_COUNT - _n_mon
for _i in range(_n_mon):
    DESERT_CREATURES.append({
        "bx": _rnd_dc.uniform(-300, 300),
        "by": _rnd_dc.uniform(130, 230),
        "bz": _rnd_dc.uniform(4680, 6980),
        "spd": 1.0,
        "amp": _rnd_dc.uniform(8, 20),
        "freq": _rnd_dc.uniform(0.5, 1.0),
        "phase": _rnd_dc.uniform(0, 6.28),
        "type": "monster",
        "hit": False, "bonus": False,
    })
for _i in range(_n_bird):
    DESERT_CREATURES.append({
        "bx": _rnd_dc.uniform(-260, 260),
        "by": _rnd_dc.uniform(140, 240),
        "bz": _rnd_dc.uniform(4720, 6920),
        "spd": 1.0,
        "amp": _rnd_dc.uniform(5, 14),
        "freq": _rnd_dc.uniform(0.6, 1.4),
        "phase": _rnd_dc.uniform(0, 6.28),
        "type": "bird",
        "hit": False, "bonus": False,
    })
_rnd_dc.shuffle(DESERT_CREATURES)

def _reset_creatures():
    for c in DESERT_CREATURES: c["hit"]=False; c["bonus"]=False

def _update_creatures(dt, ppos=None):
    t = time.time()
    for c in DESERT_CREATURES:
        if c["hit"]:
            continue
        cx, cy, cz = _creature_pos(c, t)
        if ppos is not None and _in_desert_zone(ppos[2]):
            dx = float(ppos[0]) - cx
            dy = float(ppos[1]) - cy
            dz = float(ppos[2]) - cz
            dist = max(0.5, math.sqrt(dx*dx + dy*dy + dz*dz))
            vmax = CREATURE_CHASE_MON if c["type"] == "monster" else CREATURE_CHASE_BIRD
            # Loin : lents (temps de les voir venir). Proche : un peu plus rapides.
            if dist > 600.0:
                spd = vmax * 0.08
            elif dist > 350.0:
                spd = vmax * (0.08 + 0.30 * (600.0 - dist) / 250.0)
            else:
                spd = vmax * (0.38 + 0.35 * (350.0 - dist) / 350.0)
            c["bx"] += (dx / dist) * spd * dt
            c["by"] += (dy / dist) * spd * dt * 0.40
            c["bz"] += (dz / dist) * spd * dt
            if dist > 180.0:
                c["by"] = float(ppos[1]) + _rnd_dc.uniform(-25, 45)
            if dist < 12.0 or not _in_desert_zone(c["bz"]):
                # Respawn LOIN devant le joueur pour annoncer l'attaque
                c["bz"] = float(ppos[2]) + _rnd_dc.uniform(450, 900)
                c["bx"] = float(ppos[0]) + _rnd_dc.uniform(-280, 280)
                c["by"] = float(ppos[1]) + _rnd_dc.uniform(-20, 60)
                c["bonus"] = False
        else:
            c["bx"] += c["spd"] * dt * 9
            if abs(c["bx"]) > 400:
                c["spd"] *= -1

def _creature_pos(c, t):
    return (c["bx"]+c["amp"]*math.sin(t*c["freq"]+c["phase"]),
            c["by"]+18*math.sin(t*c["freq"]*1.35+c["phase"]),c["bz"])

_creature_mesh_cache=[None,0,-999.0]

def _get_creatures_mesh(t_now, plane_alt=180.0):
    if t_now - _creature_mesh_cache[2] > 0.06:
        mb = MeshBuilder()
        for c in DESERT_CREATURES:
            if c["hit"]:
                continue
            cx, cy, cz = _creature_pos(c, t_now)
            if c["type"] == "monster":
                W = 28.0 + 14.0 * abs(math.sin(t_now * 1.8 + c["phase"]))
                mb.add_box(cx, cy - 8, cz, 18.0, 14.0, 32.0, [0.45, 0.08, 0.05])
                mb.add_box(cx - W * 0.5, cy + 6, cz, W, 4.0, 16.0, [0.75, 0.18, 0.08])
                mb.add_box(cx + W * 0.5, cy + 6, cz, W, 4.0, 16.0, [0.75, 0.18, 0.08])
                mb.add_box(cx, cy + 18, cz + 14, 10.0, 10.0, 9.0, [1.0, 0.20, 0.12])
                # Yeux lumineux
                for ex in (-5.0, 5.0):
                    mb.add_box(cx + ex, cy + 20, cz + 20, 3.0, 3.0, 2.0, [1.0, 0.95, 0.10])
            else:
                W = 14.0 + 10.0 * abs(math.sin(t_now * 5.5 + c["phase"]))
                mb.add_box(cx, cy, cz, 4.0, 3.0, 8.0, [0.98, 0.95, 0.20])
                mb.add_box(cx - W, cy + 2, cz, W, 1.2, 6.0, [1.0, 0.85, 0.10])
                mb.add_box(cx + W, cy + 2, cz, W, 1.2, 6.0, [1.0, 0.85, 0.10])
        if mb.verts:
            _creature_mesh_cache[0], _creature_mesh_cache[1] = mb.build()
            _creature_mesh_cache[2] = t_now
    return _creature_mesh_cache[0], _creature_mesh_cache[1]

def _check_creature_collision(plane, mission, sounds):
    t = time.time()
    for c in DESERT_CREATURES:
        if c["hit"]:
            continue
        cx, cy, cz = _creature_pos(c, t)
        d = math.sqrt((plane.pos[0]-cx)**2 + (plane.pos[1]-cy)**2*0.4 + (plane.pos[2]-cz)**2)
        R = 45 if c["type"] == "monster" else 22
        if d < R:
            c["hit"] = True
            mission.penalties += PENALTY_CREATURE_HIT
            mission._refresh_score()
            nom = "MONSTRE" if c["type"] == "monster" else "OISEAU"
            mission.bonus_msg = f"COLLISION {nom} ! -{PENALTY_CREATURE_HIT} pts"
            mission.bonus_timer = 2.8
            if sounds:
                try: sounds["crash"].play()
                except: pass

_GTA_PAD=[None,0]

def _build_gta_pad():
    """Marquage sol geant au seuil d'atterrissage NORD."""
    mb = MeshBuilder()
    cx = 0.0
    cz = DEST_Z_OFFSET + RUNWAY_HL_NORD - 220.0
    YEL = [1.00, 0.90, 0.00]
    GRN = [0.00, 0.88, 0.28]
    WHT = [0.95, 0.95, 0.95]
    RED = [0.95, 0.08, 0.05]
    # H geant (3x plus large)
    mb.add_quad((-96, 0.04, cz-220), (-32, 0.04, cz-220), (-32, 0.04, cz+220), (-96, 0.04, cz+220), col=YEL, normal=[0,1,0])
    mb.add_quad((32, 0.04, cz-220), (96, 0.04, cz-220), (96, 0.04, cz+220), (32, 0.04, cz+220), col=YEL, normal=[0,1,0])
    mb.add_quad((-96, 0.04, cz-42), (96, 0.04, cz-42), (96, 0.04, cz+42), (-96, 0.04, cz+42), col=YEL, normal=[0,1,0])
    # Cercle d'approche rouge
    NS = 72
    for ro, ri, col in [(420, 390, RED), (320, 290, GRN), (200, 170, WHT)]:
        for i in range(NS):
            a1 = 2 * math.pi * i / NS
            a2 = 2 * math.pi * (i + 1) / NS
            mb.add_quad(
                (cx + ri*math.cos(a1), 0.03, cz + ri*math.sin(a1)),
                (cx + ri*math.cos(a2), 0.03, cz + ri*math.sin(a2)),
                (cx + ro*math.cos(a2), 0.03, cz + ro*math.sin(a2)),
                (cx + ro*math.cos(a1), 0.03, cz + ro*math.sin(a1)),
                col=col, normal=[0, 1, 0]
            )
    return mb.build()


# =============================================================
#  SYSTEME DE PLUIE  --  MISSION 2 EXCLUSIF
#  Overlay 2D sur la surface HUD pygame.
#  Independant du rendu OpenGL, fonctionne avec n importe
#  quelle camera ou mode de vue.
# =============================================================

RAIN_COUNT      = 280      # nombre de gouttes simultanees
RAIN_SPEED_MIN  = 700      # px/s vitesse min (vers le bas)
RAIN_SPEED_MAX  = 1100     # px/s vitesse max
RAIN_LEN_MIN    = 14       # longueur goutte min (px)
RAIN_LEN_MAX    = 32       # longueur goutte max
RAIN_WIND       = 80       # derive horizontale (px/s, positif = droite)
RAIN_ALPHA      = 155      # opacite gouttes (0-255)
RAIN_COLOR      = (180, 210, 240)  # couleur gouttes (bleu clair)

class RainSystem:
    """
    Systeme de pluie 2D simple, rendu en overlay sur la surface HUD.
    Les gouttes tombent de haut en bas avec une legere derive laterale
    et rebondissent en haut quand elles sortent par le bas.
    """
    def __init__(self, win_w, win_h):
        self.W = win_w
        self.H = win_h
        self._drops = []
        self._splash_surface = pygame.Surface((win_w, win_h), pygame.SRCALPHA)
        self._splashes = []   # [(x, y, age, max_age)]
        self._intensity = 1.0  # 0.0 = pas de pluie, 1.0 = pluie forte
        self._reset()

    def _reset(self):
        self._drops = []
        for _ in range(RAIN_COUNT):
            self._drops.append(self._new_drop(random_y=True))

    def _new_drop(self, random_y=False):
        import random as _r
        x = _r.uniform(0, self.W)
        y = _r.uniform(0, self.H) if random_y else _r.uniform(-60, 0)
        spd = _r.uniform(RAIN_SPEED_MIN, RAIN_SPEED_MAX)
        length = _r.randint(RAIN_LEN_MIN, RAIN_LEN_MAX)
        alpha = _r.randint(int(RAIN_ALPHA * 0.5), RAIN_ALPHA)
        return [x, y, spd, length, alpha]

    def update(self, dt, intensity=1.0):
        """Met a jour la position des gouttes."""
        self._intensity = max(0.0, min(1.0, intensity))
        if self._intensity < 0.01:
            return
        for drop in self._drops:
            drop[0] += RAIN_WIND * dt
            drop[1] += drop[2] * dt
            # Recyclage
            if drop[1] > self.H + drop[3] or drop[0] > self.W + 30:
                new = self._new_drop()
                drop[0] = new[0]
                drop[1] = new[1]
                drop[2] = new[2]
                drop[3] = new[3]
                drop[4] = new[4]
        # Mettre a jour splashes
        for sp in list(self._splashes):
            sp[2] += dt
            if sp[2] > sp[3]:
                self._splashes.remove(sp)

    def draw(self, surface, plane_on_ground=False):
        """
        Dessine la pluie sur la surface fournie.
        plane_on_ground : si True, ajoute des splashes au sol.
        """
        if self._intensity < 0.01:
            return

        # Surface temporaire pour les gouttes (avec transparence)
        rain_sf = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        rain_sf.fill((0, 0, 0, 0))

        alpha_scale = self._intensity
        r_col = RAIN_COLOR
        wind_angle = math.atan2(RAIN_WIND, 900)  # angle approx de la pluie

        for drop in self._drops:
            x, y, spd, length, alpha = drop
            # Calcul de la direction de la goutte
            dx = length * math.sin(wind_angle)
            dy = length * math.cos(wind_angle)
            a = int(alpha * alpha_scale)
            if a < 10:
                continue
            # Dessiner la goutte comme une ligne
            pygame.draw.line(
                rain_sf,
                (*r_col, a),
                (int(x), int(y)),
                (int(x + dx), int(y + dy)),
                1
            )

        # Brume de pluie (overlay translucide global)
        haze = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        haze_alpha = int(35 * self._intensity)
        haze.fill((160, 185, 210, haze_alpha))
        surface.blit(haze, (0, 0))

        # Blit les gouttes
        surface.blit(rain_sf, (0, 0))

        # Splashes au sol (si l avion est au sol)
        if plane_on_ground:
            for sp in self._splashes:
                age_ratio = sp[2] / sp[3]
                r = int(sp[4] * age_ratio)
                a = int(120 * (1.0 - age_ratio) * self._intensity)
                if r > 0 and a > 5:
                    sp_sf = pygame.Surface((r*2+2, r*2+2), pygame.SRCALPHA)
                    pygame.draw.ellipse(sp_sf, (*RAIN_COLOR, a), (0, 0, r*2, r//3*2+1), 1)
                    surface.blit(sp_sf, (int(sp[0])-r, int(sp[1])-r//3))

    def add_splash(self, x, y):
        """Ajoute un effet de splash a une position ecran."""
        import random as _r
        r = _r.randint(8, 22)
        life = _r.uniform(0.2, 0.5)
        self._splashes.append([x, y, 0.0, life, r])


def run_game(profile=None, pilot_id=None, return_menu=False):
    if profile is None:
        profile = load_profile_from_db(pilot_id) if pilot_id else load_profile()

    pygame.init()
    try:
        pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=2, buffer=512)
    except Exception as e:
        print(f"[!] Audio: {e}")

    screen = pygame.display.set_mode((WIN_W,WIN_H), DOUBLEBUF|OPENGL)
    pygame.display.set_caption(
        f"EIGSICA FLIGHT v0.8 - {profile.get('nom','PILOTE')}  |  MISSION 2 - PLUIE")
    clock    = pygame.time.Clock()
    hud_sf   = pygame.Surface((WIN_W,WIN_H), pygame.SRCALPHA)
    pygame.font.init()
    fl = pygame.font.SysFont("Courier New",17,bold=True)
    fs = pygame.font.SysFont("Courier New",13)

    sounds = {}
    try:
        sounds = build_sounds()
        pygame.mixer.Channel(0).play(sounds["engine"], loops=-1)
        pygame.mixer.Channel(1).play(sounds["wind"],   loops=-1)
        if "rain" in sounds:
            sounds["rain"].set_volume(0.55)
            pygame.mixer.Channel(5).play(sounds["rain"], loops=-1)
        print("[SOUND] Sons OK - Pluie Mission 2 active")
    except Exception as e:
        print(f"[!] Sons: {e}")

    # -- OpenGL moderne init
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LEQUAL)
    glClearColor(0.04, 0.04, 0.10, 1.0)
    renderer = ModernRenderer(WIN_W, WIN_H)

    def reset():
        p=Plane(); c=ChaseCamera(p); m=MissionManager(MISSIONS[0])
        return p,c,m,0.0

    plane,camera,mission,kb_thr = reset()
    ctrl = Controller()
    running=True; paused=False
    prev_ms=pygame.time.get_ticks()
    show_record=False; record_saved=False; db_saved=False
    records=load_records()
    ccc_playing=False
    # Pilote automatique PID (touche G)
    autopilot_obj = Autopilot()
    # Guided takeoff system
    takeoff_sys = TakeoffSystem()
    # Airport scenes (construites une seule fois)
    airport_cdg  = AirportScene(0, 0,              "CDG")
    airport_nord = AirportScene(0, DEST_Z_OFFSET,  "NORD")
    airport_cdg.build()
    airport_nord.build()
    print("[SCENE] AirportScene CDG + NORD construits")

    # -- Systeme de pluie (Mission 2)
    rain_sys = RainSystem(WIN_W, WIN_H)
    print("[RAIN] Systeme de pluie initialise")

    while running:
        now=pygame.time.get_ticks()
        dt=min((now-prev_ms)/1000.0, 0.05)
        prev_ms=now

        for event in pygame.event.get():
            if event.type == QUIT:
                running=False
            if event.type == KEYDOWN:
                if event.key == K_ESCAPE:
                    if show_record:
                        if return_menu:
                            running = False
                        else:
                            show_record=False
                            try: pygame.mixer.Channel(4).stop()
                            except: pass
                            ccc_playing=False
                    elif mission.finished or return_menu:
                        running=False
                    else:
                        running=False

                if event.key == K_SPACE:
                    if show_record:
                        pass
                    elif mission.finished and not return_menu:
                        plane,camera,mission,kb_thr=reset()
                        record_saved=False; db_saved=False
                        mission.db_updated = False
                        autopilot_obj.reset()
                        takeoff_sys.reset()
                        _reset_creatures()
                    else:
                        if not mission.finished:
                            paused=not paused

                # X -> Classement EIGSICA
                if event.key == K_x and mission.finished:
                    if show_record and return_menu:
                        running = False
                    elif not show_record:
                        show_record=True
                        records=load_classement_records(pilot_id)
                        try:
                            pygame.mixer.Channel(4).play(sounds["ccc"], loops=-1)
                            ccc_playing=True
                        except: pass

                # H -> Alt hold
                if event.key==K_h and not plane.on_ground and not mission.finished:
                    plane.toggle_alt_hold()

                # G -> Autopilot PID (vol vers Aeroport 2)
                if event.key == K_g and not mission.finished:
                    autopilot_obj.active = not autopilot_obj.active
                    if autopilot_obj.active:
                        autopilot_obj.reset()
                        print("[AUTOPILOT] ON - PID vers Aeroport Nord")
                    else:
                        print("[AUTOPILOT] OFF")

                if event.key==K_r: plane.gear_down=not plane.gear_down
                if event.key==K_f: plane.flaps=(plane.flaps+1)%4
                if event.key==K_c: camera.next_mode()

        ctrl.tick()

        # Auto-save record
        if mission.finished and not record_saved:
            nom=profile.get("nom","PILOTE")
            # Score brut EIGSICA dans records
            records=add_record(nom, mission.elapsed, mission.score, not mission.failed)
            record_saved=True

        # Save DB : meilleur score uniquement (victoire, crash ou temps ecoule)
        if mission.finished and not db_saved and pilot_id:
            mission.db_updated = save_to_db(pilot_id, mission.score)
            db_saved = True

        # Stop ccc si retour jeu
        if not show_record and ccc_playing:
            try: pygame.mixer.Channel(4).stop()
            except: pass
            ccc_playing=False


        # Pluie toujours active (meme en pause)
        if paused or mission.finished:
            rain_sys.update(dt, intensity=0.8)

        if not paused and not mission.finished:
            # -- MODULE INPUT : lecture peripheriques -> commandes
            cmd, kb_thr = process_input(ctrl, plane, autopilot_obj, kb_thr, dt)
            apply_input(plane, cmd, dt)

            # Gear / flaps via boutons discrets (hors process_input car one-shot)
            if ctrl.joy:
                if ctrl.btn_once(BTN_L1): plane.flaps = (plane.flaps + 1) % 4
                if ctrl.btn_once(BTN_R1):
                    if not plane.on_ground: plane.toggle_alt_hold()
                    else:                   plane.gear_down = not plane.gear_down
                if ctrl.btn_once(BTN_TRIANGLE): camera.next_mode()
                if ctrl.btn_once(BTN_O): running = False

            # Gear auto dans cmd autopilot
            if "gear_down" in cmd: plane.gear_down = cmd["gear_down"]
            if "flaps"     in cmd: plane.flaps     = cmd["flaps"]

            # RAIL : active des que l'avion est en l'air
            plane.rail_mode = not plane.on_ground

            plane.rail_mode = not plane.on_ground

            plane.rail_mode = not plane.on_ground

            # -- MODULE LOGIQUE : physique + mission + sons
            # Pluie : intensite totale, plus forte selon la vitesse
            rain_intensity = min(1.0, 0.7 + min(0.3, plane.speed_kmh / 900.0))
            rain_sys.update(dt, intensity=rain_intensity)
            process_logic(plane, camera, mission, sounds, dt,
                          takeoff_sys=takeoff_sys, ctrl=ctrl)

        elif not paused and mission.finished:
            mission.update(plane, dt, sounds)
            if ctrl.btn_once(BTN_X):
                if show_record and return_menu:
                    running = False
                elif not show_record:
                    show_record = True
                    records = load_classement_records(pilot_id)
                    try:
                        pygame.mixer.Channel(4).play(sounds["ccc"], loops=-1)
                        ccc_playing = True
                    except Exception:
                        pass
            if ctrl.btn_once(BTN_O) and (show_record or return_menu):
                running = False

        # -- Rendu 3D moderne
        # -- HUD 2D (pygame surface) -- fill BEFORE renderer.render
        hud_sf.fill((0,0,0,0))

        # -- MODULE RENDU : HUD + 3D
        process_render(renderer, plane, camera, mission, profile,
                       hud_sf, WIN_W, WIN_H, (fl, fs),
                       sounds, show_record, records,
                       paused, pilot_id, autopilot_obj,
                       airport_cdg=airport_cdg,
                       airport_nord=airport_nord,
                       takeoff_sys=takeoff_sys,
                       return_menu=return_menu,
                       rain_sys=rain_sys)

        pygame.display.flip(); clock.tick(FPS)

    try: pygame.mixer.stop()
    except: pass
    pygame.quit()

# ---------------------------------------------
#  POINT D'ENTR?E
# ---------------------------------------------
if __name__ == "__main__":
    pilot_id = None
    return_menu = False
    for arg in sys.argv[1:]:
        if arg == "--return-menu":
            return_menu = True
        elif not arg.startswith("-"):
            pilot_id = arg
    profile = load_profile_from_db(pilot_id) if pilot_id else load_profile()
    print("  [MISSION 2] Pluie activee - Compte a rebours : 2 min 30 sec")

    print("+==============================================================+")
    print("?    EIGSICA FLIGHT SIMULATOR v0.8  -  MISSION 2 : CDG->NORD (PLUIE)  ?")
    print("?==============================================================|")
    print(f"?  Pilote : {profile.get('nom','PILOTE'):<20}  Pilot ID : {str(pilot_id):<16}?")
    print("?==============================================================|")
    print("?  CLAVIER          | PS4        | ACTION                     ?")
    print("?  -----------------?------------?-------------------------  ?")
    print("?  ^/v  = Gaz       | R2         | Acc?l?ration moteur        ?")
    print("?  W/S  = Tangage   | Stick G V  | Monter / Descendre         ?")
    print("?  A/D  = Roulis    | Stick G H  | Virer gauche / droite      ?")
    print("?  Q/E  = Lacet     | Stick D H  | Direction fine             ?")
    print("?  S    = Freins    | Carr?      | Freins roue                ?")
    print("?  A/B  = Piste G/D | D-pad G/D  | Aligner sur la ligne       ?")
    print("?  R    = Train     | R1 (sol)   | Train atterrissage         ?")
    print("?  H    = ALT HOLD  | R1 (vol) * | Verrou altitude (toggle)  ?")
    print("?  F    = Volets    | L1         | Crans de volets (0->3)      ?")
    print("?  C    = Cam?ra    | ?          | Chase / Cockpit / Tour     ?")
    print("?  SHIFT= Stabilise | Clic stick | Aide au pilotage           ?")
    print("?  ESPACE = Pause / Recommencer                               ?")
    print("?  X      = Classement RECORDS (fin de mission)               ?")
    print("?  ESC    = Quitter / Retour                                  ?")
    print("?==============================================================|")
    print("?  MISSION 2 - PLUIE ACTIVEE                                   ?")
    print("?  ? 6 zones narratives (d?collage->oc?an->ville->atterrissage) ?")
    print("?  ? Sol/ciel dynamiques selon la zone courante              ?")
    print("?  ? B?timents 3D urbains en zones 3 et 4                    ?")
    print("?  ? TERRAIN ALERT : flash + bip si altitude < 100 m         ?")
    print("?  ? Scoring /1000 : decollage 20 | balise 100 | alt 2-10 | land 150 | bonus temps")
    print("?  ? Grade S/A/B/C/D selon score final                       ?")
    print("?  ? ?cran CRASH avec explosion anim?e                        ?")
    print("?  ? Sauvegarde automatique DB si pilot_id fourni            ?")
    print("?  ? Couleur vitesse : ROUGE < 250 km/h / CYAN ? 250         ?")
    print("+==============================================================+")
    print()

    if _DB_AVAILABLE:
        print("? Module database.py charg? - score sera sauvegard?.")
    else:
        print("?  database.py non trouv? - mode standalone (pas de sauvegarde DB).")
    print(f"?  Limite de temps : {int(RACE_TIME_LIMIT//60)} min {int(RACE_TIME_LIMIT%60)} s  (MISSION 2 - PLUIE)")
    print()

    run_game(profile, pilot_id, return_menu)
