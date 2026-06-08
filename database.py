# -*- coding: utf-8 -*-
"""Base de données EIGSICA — pilotes, scores et classement."""

import os
import sqlite3
from datetime import datetime

DOSSIER = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DOSSIER, "eigsica.db")


def _conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _init_db():
    with _conn() as c:
        c.execute("""
            CREATE TABLE IF NOT EXISTS pilotes (
                id_pilote      TEXT PRIMARY KEY,
                nom            TEXT NOT NULL,
                prenom         TEXT NOT NULL,
                icone          TEXT DEFAULT '✈',
                badge          TEXT DEFAULT 'PILOTE',
                score_mission1 INTEGER DEFAULT 0,
                score_mission2 INTEGER DEFAULT 0,
                score_global   INTEGER DEFAULT 0,
                date_creation  TEXT
            )
        """)
        c.commit()


def _next_id():
    with _conn() as c:
        rows = c.execute(
            "SELECT id_pilote FROM pilotes WHERE id_pilote LIKE 'EI%' ORDER BY id_pilote DESC"
        ).fetchall()
    if not rows:
        return "EI01"
    last = rows[0]["id_pilote"]
    try:
        num = int(last[2:]) + 1
    except ValueError:
        num = len(rows) + 1
    return f"EI{num:02d}"


def _row_to_profil(row, classement=0):
    return {
        "id_pilote": row["id_pilote"],
        "nom": row["nom"],
        "prenom": row["prenom"],
        "icone": row["icone"],
        "badge": row["badge"],
        "score_mission1": int(row["score_mission1"] or 0),
        "score_mission2": int(row["score_mission2"] or 0),
        "score_global": int(row["score_global"] or 0),
        "classement": classement,
    }


def _all_ranked():
    with _conn() as c:
        rows = c.execute("""
            SELECT * FROM pilotes
            ORDER BY score_global DESC, score_mission1 DESC, nom ASC, prenom ASC
        """).fetchall()
    return [_row_to_profil(r, i + 1) for i, r in enumerate(rows)]


def inscrire_pilote(nom, prenom, icone, badge):
    _init_db()
    nom = nom.strip().upper()
    prenom = prenom.strip().upper()
    if len(nom) < 2:
        return False, "LE NOM DOIT CONTENIR AU MOINS 2 CARACTÈRES"
    if len(prenom) < 2:
        return False, "LE PRÉNOM DOIT CONTENIR AU MOINS 2 CARACTÈRES"

    id_pilote = _next_id()
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    try:
        with _conn() as c:
            c.execute(
                """INSERT INTO pilotes
                   (id_pilote, nom, prenom, icone, badge, date_creation)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (id_pilote, nom, prenom, icone, badge, now),
            )
            c.commit()
        return True, id_pilote
    except sqlite3.IntegrityError:
        return False, "ERREUR LORS DE LA CRÉATION DU PROFIL"
    except Exception as e:
        return False, str(e).upper()


def connecter_pilote(id_pilote):
    _init_db()
    id_pilote = (id_pilote or "").strip().upper()
    if not id_pilote:
        return False, "ENTREZ VOTRE ID PILOTE"

    with _conn() as c:
        row = c.execute(
            "SELECT * FROM pilotes WHERE id_pilote = ?", (id_pilote,)
        ).fetchone()
    if not row:
        return False, "ID INTROUVABLE"

    ranked = _all_ranked()
    classement = 0
    for p in ranked:
        if p["id_pilote"] == id_pilote:
            classement = p["classement"]
            break
    return True, _row_to_profil(row, classement)


def get_classement(limit=20):
    _init_db()
    return _all_ranked()[:limit]


def maj_score(pilot_id, mission_num, score):
    """Met à jour le score d'une mission si le nouveau est meilleur."""
    _init_db()
    pilot_id = str(pilot_id).strip().upper()
    score = int(score)
    col = f"score_mission{int(mission_num)}"
    if col not in ("score_mission1", "score_mission2"):
        return False

    with _conn() as c:
        row = c.execute(
            "SELECT * FROM pilotes WHERE id_pilote = ?", (pilot_id,)
        ).fetchone()
        if not row:
            return False
        current = int(row[col] or 0)
        if score <= current:
            return False
        m1 = score if mission_num == 1 else int(row["score_mission1"] or 0)
        m2 = score if mission_num == 2 else int(row["score_mission2"] or 0)
        c.execute(
            f"UPDATE pilotes SET {col} = ?, score_global = ? WHERE id_pilote = ?",
            (score, m1 + m2, pilot_id),
        )
        c.commit()
    return True
