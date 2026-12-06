# Interface web de supervision : connexion administrateur, tableau de bord,
# historique, seuils et alertes visuelles. Responsable : Rayane TALEB
import hmac
import os
import psycopg2

from flask import Flask, redirect, render_template, request, session, url_for
from psycopg2.extras import RealDictCursor
from commun import config

app = Flask(__name__)
app.secret_key = config.FLASK_CLE_SECRETE

REQUETE_AGENTS = """
SELECT a.identifiant AS nom, m.cpu, m.ram, m.disque,
       to_char(m.horodatage, 'HH24:MI:SS') AS derniere,
       COALESCE(m.horodatage > LOCALTIMESTAMP - %s * INTERVAL '1 second', FALSE) AS en_ligne
FROM agents a
LEFT JOIN LATERAL (
    SELECT cpu, ram, disque, horodatage FROM mesures
    WHERE agent_id = a.id ORDER BY horodatage DESC LIMIT 1
) m ON TRUE
ORDER BY a.identifiant
"""


def connexion():
    return psycopg2.connect(
        host=config.DB_HOTE, port=config.DB_PORT, dbname=config.DB_NOM,
        user=config.DB_UTILISATEUR, password=config.DB_MOT_DE_PASSE,
        connect_timeout=3,
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    erreur = None
    if request.method == "POST":
        # TEMPORAIRE : à remplacer par la vérification PBKDF2 en base (table administrateurs)
        user_ok = request.form.get("login", "") == os.getenv("ADMIN_USER", "")
        mdp_ok = hmac.compare_digest(request.form.get("mdp", ""), os.getenv("ADMIN_PASSWORD", ""))
        if user_ok and mdp_ok:
            session["admin"] = True
            return redirect(url_for("dashboard"))
        erreur = "Identifiant ou mot de passe incorrect"
    return render_template("login.html", erreur=erreur)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
def dashboard():
    if "admin" not in session:
        return redirect(url_for("login"))
    agents, seuils, erreur_base = [], {"cpu": 90, "ram": 90, "disque": 90}, None
    try:
        with connexion() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(REQUETE_AGENTS, (config.DELAI_HORS_LIGNE,))
            agents = cur.fetchall()
            cur.execute("SELECT metrique, valeur FROM seuils")
            seuils = {ligne["metrique"]: ligne["valeur"] for ligne in cur.fetchall()}
        conn.close()
    except psycopg2.Error:
        erreur_base = "Base de données indisponible"
    return render_template("dashboard.html", agents=agents, seuils=seuils, erreur_base=erreur_base)


if __name__ == "__main__":
    app.run(port=config.FLASK_PORT, debug=True)