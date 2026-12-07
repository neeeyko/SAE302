# Agent de supervision : relève le CPU, la RAM et le disque de la machine
# et envoie les mesures au serveur, avec reconnexion automatique
# Responsable : Bilel MEZRARE
#
# Lancement, depuis la racine du dépôt :
#   python -m agent.agent --id pc-01 --secret LE_SECRET
import argparse
import os
import socket
import sys
import time

import psutil

from commun import protocole

# Secondes d'attente avant de retenter une connexion
DELAI_RECONNEXION = 5


def relever_mesures():
    # Disque système : C:\ sous Windows (variable SystemDrive), / sous Linux
    if os.name == "nt":
        racine = os.environ.get("SystemDrive", "C:") + "\\"
    else:
        racine = "/"
    # cpu_percent mesure l'utilisation du processeur pendant 1 seconde
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent
    disque = psutil.disk_usage(racine).percent
    return {"cpu": round(cpu, 1), "ram": round(ram, 1), "disque": round(disque, 1)}


def lire_arguments():
    # Lit les réglages donnés sur la ligne de commande
    analyseur = argparse.ArgumentParser(description="Agent de supervision SAÉ 3.02")
    analyseur.add_argument("--serveur", default="127.0.0.1", help="adresse du serveur")
    analyseur.add_argument("--port", type=int, default=9000, help="port TCP du serveur")
    analyseur.add_argument("--id", required=True, help="identifiant de l'agent, par exemple pc-01")
    analyseur.add_argument("--secret", required=True, help="secret de l'agent")
    analyseur.add_argument("--intervalle", type=int, default=10, help="secondes entre deux mesures")
    return analyseur.parse_args()


def lire_reponse(fichier):
    # Lit une ligne envoyée par le serveur et la transforme en dictionnaire
    ligne = fichier.readline(protocole.TAILLE_MAX + 1)
    if ligne == "":
        # Une ligne vide veut dire que le serveur a fermé la connexion
        raise ConnectionError("le serveur a fermé la connexion")
    try:
        # decoder vérifie que la réponse respecte le protocole (OK ou ERREUR)
        return protocole.decoder(ligne)
    except protocole.ErreurProtocole:
        raise ConnectionError("réponse illisible du serveur")


def connecter(args):
    # Ouvre la connexion TCP, envoie l'AUTH et vérifie la réponse du serveur
    sock = socket.create_connection((args.serveur, args.port), timeout=10)
    fichier = sock.makefile("r", encoding="utf-8", newline="\n")
    try:
        message = {"type": "AUTH", "agent": args.id, "secret": args.secret}
        sock.sendall(protocole.encoder(message))
        reponse = lire_reponse(fichier)
    except OSError:
        # L'envoi ou la lecture a échoué : on ferme avant de signaler l'erreur
        fichier.close()
        sock.close()
        raise

    if reponse.get("type") == "OK":
        return sock, fichier

    # Le serveur a refusé : on ferme la connexion
    fichier.close()
    sock.close()
    if reponse.get("code") == 401:
        # Mauvais identifiant ou mauvais secret : réessayer ne sert à rien
        print("secret refusé : vérifie --id et --secret")
        sys.exit(1)
    if reponse.get("code") == 400:
        # Identifiant mal formé (accents, espaces, trop long) : réessayer ne sert à rien
        print("identifiant refusé par le serveur :", reponse.get("message"))
        sys.exit(1)
    # Autre erreur (409 agent déjà connecté, 503...) : on pourra réessayer
    raise ConnectionError(str(reponse.get("code")) + " " + str(reponse.get("message")))


def envoyer_mesures(sock, fichier, intervalle):
    # Relève les mesures, les envoie au serveur, lit la réponse, et recommence
    while True:
        mesures = relever_mesures()
        message = {
            "type": "MESURE",
            "cpu": mesures["cpu"],
            "ram": mesures["ram"],
            "disque": mesures["disque"],
        }
        sock.sendall(protocole.encoder(message))
        reponse = lire_reponse(fichier)
        if reponse.get("type") == "ERREUR":
            print("erreur du serveur :", reponse.get("code"), reponse.get("message"))
        else:
            print("mesure envoyée :", mesures)
        # cpu_percent a déjà pris 1 s, on attend le reste de l'intervalle
        time.sleep(max(intervalle - 1, 0))


def main():
    args = lire_arguments()
    # Boucle de reconnexion : si la connexion tombe, on attend puis on recommence
    while True:
        sock = None
        fichier = None
        try:
            sock, fichier = connecter(args)
            print("connecté au serveur en tant que", args.id)
            envoyer_mesures(sock, fichier, args.intervalle)
        except (OSError, ConnectionError) as erreur:
            print("connexion perdue (" + str(erreur) + "), nouvel essai dans", DELAI_RECONNEXION, "s")
        finally:
            # Dans tous les cas, on ferme proprement ce qui a été ouvert
            if fichier is not None:
                fichier.close()
            if sock is not None:
                sock.close()
        # Connexion fermée : on attend avant de réessayer
        time.sleep(DELAI_RECONNEXION)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        # Ctrl+C : on quitte sans message d'erreur
        print("Agent arrêté")