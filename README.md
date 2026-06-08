# ✈ EIGSICA FLIGHT SIMULATOR

**Simulateur de vol 3D académique — Python / Pygame / PyOpenGL**

---

## 👨🏾‍💻 Auteur

> **KONATE Check Chris**
> Étudiant Ingénieur — Promo 28
> **EIGSICA — École d'Ingénieurs, Casablanca**
> Projet réalisé dans le cadre du module **Coding Week**

---

## 🎮 Présentation du projet

EIGSICA Flight Simulator est un simulateur de vol 3D développé entièrement en Python. Il met en scène un Boeing 737 décollant de l'aéroport Charles de Gaulle (CDG) pour rejoindre un aéroport NORD à travers 6 zones narratives distinctes. Le joueur est guidé, scoré, et classé en temps réel.

Le projet est composé de :

- `mission1.py` — Mission principale (ciel clair, 4 min 30)
- `mission2.py` — Mission difficile (pluie et tempête, 2 min 30)
- `Interpha.py` — Interface de lancement (menu graphique Tkinter)
- `database.py` — Base de données SQLite des pilotes et scores

---

## 🛠️ Choix techniques

### Langage & bibliothèques

| Outil | Rôle |
|---|---|
| **Python 3.10** | Langage principal |
| **Pygame** | Fenêtre, sons procéduraux, HUD 2D, inputs clavier/manette PS4 |
| **PyOpenGL 3.3** | Rendu 3D moderne (shaders GLSL vertex + fragment) |
| **NumPy** | Calculs physiques (vecteurs, matrices, aérodynamique) |
| **SQLite** | Persistance des scores et profils pilotes |
| **Tkinter** | Interface de lancement (menu, inscription, classement) |

### Architecture

Le code est organisé en **modules fonctionnels** bien séparés :

- `process_input()` — Lecture des périphériques (clavier / PS4)
- `apply_input()` — Application des commandes sur l'avion
- `process_logic()` — Physique, mission, zones, créatures
- `process_render()` — HUD pygame + rendu 3D OpenGL

---

## ✈️ Mécanique de vol

La physique de l'avion est simulée de façon réaliste :

**Forces modélisées :**
- Poussée des réacteurs (spool-up réaliste sur 9 secondes)
- Portance aérodynamique (coefficient Cl avec profil d'aile)
- Traînée (parasite, induite, volets, train, Mach)
- Gravité
- Turbulences procédurales (vent variable selon l'altitude)

**Effets avancés :**
- Décrochage (stall) avec perte de portance et son d'alerte
- Effet de sol (ground effect) à l'atterrissage
- Compressibilité (traînée de Mach au-delà de 0.72)
- PID autopilot (pitch, roll, yaw, altitude hold)

---

## 🗺️ Structure de la mission

```
DÉCOLLAGE CDG  →  BALISE 1  →  BALISE 2 (Océan)
→  BALISE 3 (Désert)  →  BALISE 4 (Ville)
→  BALISE 5 (Approche)  →  ATTERRISSAGE NORD
```

6 zones narratives avec ciel, sol et ambiance sonore distincts.

---

## 🏆 Système de score (/ 1000)

| Élément | Points |
|---|---|
| Décollage réussi | +20 |
| Chaque balise | +100 |
| Précision d'altitude | +2 à +10 |
| Atterrissage | +150 |
| Bonus temps | jusqu'à +280 |
| Pénalités (altitude basse, créatures, crash) | -variable |

Grade final : **S / A / B / C / D** selon le score obtenu.

---

## 🌧️ Ambiance Mission 2

La mission 2 introduit un système de **pluie procédurale 2D** (overlay sur le HUD) avec :
- Gouttes animées avec dérive latérale (vent)
- Brume pluvieuse translucide
- Éclairs aléatoires
- Son de pluie généré algorithmiquement
- Ciel et sol sombres dans toutes les zones

---

## 🕹️ Contrôles

| Clavier | PS4 | Action |
|---|---|---|
| Haut / Bas | R2 | Gaz |
| W / S | Stick G | Tangage |
| Gauche / Droite | Stick G | Roulis |
| Q / E | Stick D | Lacet |
| S | Carré | Freins |
| R | R1 (sol) | Train d'atterrissage |
| H | R1 (vol) | Alt Hold |
| F | L1 | Volets |
| G | — | Pilote automatique PID |
| C | Triangle | Changer caméra |
| SHIFT | Clic stick | Stabilisateur |

---

## 🚀 Lancement

```bash
# Interface graphique (recommandé)
py -3.10 Interpha.py

# Mission 1 directement
py -3.10 mission1.py

# Mission 2 directement
py -3.10 mission2.py

# Avec ID pilote
py -3.10 mission1.py EI01
```

**Dépendances :**
```bash
pip install pygame PyOpenGL PyOpenGL_accelerate numpy
```

---

## 📁 Structure du projet

```
EIGSICA FLIGTH SIMULATOR/
├── mission1.py        # Mission 1 — ciel clair
├── mission2.py        # Mission 2 — pluie
├── Interpha.py        # Menu de lancement Tkinter
├── database.py        # Base de données SQLite
├── eigsica.db         # Fichier base de données
├── records.json       # Records locaux
├── bbb.mp3            # Musique menu
├── ccc.mp3            # Musique classement
└── LOGOEIGSI.png      # Logo EIGSICA
```

---

## 🎓 Contexte académique

Ce projet a été réalisé dans le cadre du module **Coding Week** à l'**EIGSICA Casablanca** (Promo 28). Il illustre l'application concrète de concepts d'ingénierie numérique : simulation physique, rendu 3D temps réel, gestion de base de données, et développement d'interfaces utilisateur.

---

*EIGSICA Flight Simulator — Développé par KONATE Check Chris — Promo 28 EIGSICA Casablanca — 2025*
