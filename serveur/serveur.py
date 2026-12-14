# Serveur de supervision : reçoit les mesures de plusieurs agents en TCP
# (un thread par agent), applique le protocole et enregistre en base.
# Responsable : Aymen BARGHA
import logging
import socket
import threading

import psycopg2

from bdd import bdd
from commun import config
from commun.protocole import (TAILLE_MAX, ErreurProtocole, decoder, encoder,
                              message_erreur, message_ok)
from serveur import auth_agents

# Journal : affiché dans la console et enregistré dans serveur.log
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(), logging.FileHandler("serveur.log", encoding="utf-8")],
)
journal = logging.getLogger("serveur")


def envoyer(conn, message):
    # Envoie un dictionnaire à l'agent, encodé selon le protocole
    conn.sendall(encoder(message))


def traiter_message(message, etat):
    # Traite un message déjà vérifié par decoder.
    # etat contient "identifiant" et "agent_id" de cette connexion (None avant l'AUTH).
    # Lève ErreurProtocole si quelque chose ne va pas.
    if message["type"] == "AUTH":
        if etat["agent_id"] is not None:
            raise ErreurProtocole(400, "agent déjà authentifié sur cette connexion")
        # Lève ErreurProtocole(401) si mauvais secret, (409) si déjà connecté
        try:
            etat["agent_id"] = auth_agents.authentifier(message["agent"], message["secret"])
        except psycopg2.OperationalError:
            raise ErreurProtocole(503, "base de données indisponible") from None
        etat["identifiant"] = message["agent"]
        journal.info("%s authentifié", etat["identifiant"])

    elif message["type"] == "MESURE":
        if etat["agent_id"] is None:
            raise ErreurProtocole(403, "authentification requise")
        
        # Actualiser l'heure du dernier message reçu de l'agent
        auth_agents.actualiser_dernier_message(etat["identifiant"])

        try:
            bdd.ajouter_mesure(etat["agent_id"], message["cpu"], message["ram"], message["disque"])
        except psycopg2.OperationalError:
            raise ErreurProtocole(503, "base de données indisponible") from None

    else:
        # OK et ERREUR sont des réponses du serveur, un agent ne doit pas les envoyer
        raise ErreurProtocole(400, "type de message non accepté par le serveur")


def gerer_agent(conn, adresse):
    # Tourne dans un thread à part : s'occupe d'un seul agent
    nom = adresse[0] + ":" + str(adresse[1])
    journal.info("Connexion de %s", nom)
    # Fermer la connexion si l'agent reste silencieux trop longtemps
    conn.settimeout(config.DELAI_HORS_LIGNE)
    fichier = conn.makefile("r", encoding="utf-8", newline="\n")
    etat = {"identifiant": None, "agent_id": None}
    try:
        while True:
            ligne = fichier.readline(TAILLE_MAX + 1)
            if ligne == "":
                break
            if len(ligne) > TAILLE_MAX:
                # Message trop long : on refuse et on coupe, pour protéger le serveur
                envoyer(conn, message_erreur(400, "message trop long"))
                break
            try:
                message = decoder(ligne)
                traiter_message(message, etat)
                envoyer(conn, message_ok())
            except ErreurProtocole as erreur:
                journal.warning("%s : erreur %d (%s)", etat["identifiant"] or nom,
                                erreur.code, erreur.message)
                envoyer(conn, message_erreur(erreur.code, erreur.message))
                # 401 et 409 : on ferme la connexion
                if erreur.code in (401, 409):
                    break
    except socket.timeout:
        journal.info("%s : rien reçu depuis %d s, connexion fermée", etat["identifiant"] or nom, config.DELAI_HORS_LIGNE)
    except OSError:
        journal.info("%s : connexion coupée", etat["identifiant"] or nom)
    finally:
        # Libère l'identifiant pour qu'il puisse se reconnecter plus tard
        if etat["identifiant"] is not None:
            auth_agents.deconnecter(etat["identifiant"])
        fichier.close()
        conn.close()
        journal.info("Déconnexion de %s", etat["identifiant"] or nom)


def main():
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((config.SERVEUR_HOTE, config.SERVEUR_PORT))
    serveur.listen()
    serveur.settimeout(1.0)
    journal.info("Serveur en écoute sur le port %d", config.SERVEUR_PORT)

    try:
        while True:
            try:
                conn, adresse = serveur.accept()
            except socket.timeout:
                continue
            fil = threading.Thread(target=gerer_agent, args=(conn, adresse), daemon=True)
            fil.start()
    except KeyboardInterrupt:
        journal.info("Arrêt du serveur")
    finally:
        serveur.close()


if __name__ == "__main__":
    main()