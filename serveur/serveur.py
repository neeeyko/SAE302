# Serveur de supervision, version 1 : accepte plusieurs connexions TCP
# (un thread par agent) et affiche les lignes reçues.
# Responsable : Aymen BARGHA
import socket
import threading

from commun import config
from commun.protocole import TAILLE_MAX


def gerer_agent(conn, adresse):
    # Tourne dans un thread à part : s'occupe d'un seul agent
    print("Connexion de", adresse)
    conn.settimeout(60)
    # makefile permet de lire la socket ligne par ligne, comme un fichier texte
    fichier = conn.makefile("r", encoding="utf-8", newline="\n")
    try:
        while True:
            ligne = fichier.readline(TAILLE_MAX + 1)
            if ligne == "":
                # Ligne vide = l'agent a fermé la connexion
                break
            print(adresse, "->", ligne.strip())
    except socket.timeout:
        print(adresse, ": rien reçu depuis 60 s")
    except OSError:
        print(adresse, ": connexion coupée")
    finally:
        fichier.close()
        conn.close()
        print("Déconnexion de", adresse)


def main():
    # AF_INET = IPv4, SOCK_STREAM = TCP
    serveur = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    # Permet de relancer le serveur tout de suite sans attendre que le port se libère
    serveur.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    serveur.bind((config.SERVEUR_HOTE, config.SERVEUR_PORT))
    serveur.listen()
    # Sous Windows, accept() bloque Ctrl+C : on se réveille toutes les secondes
    serveur.settimeout(1.0)
    print("Serveur en écoute sur le port", config.SERVEUR_PORT)

    try:
        while True:
            try:
                conn, adresse = serveur.accept()
            except socket.timeout:
                continue
            # Un thread par agent ; daemon=True : il s'arrête avec le programme
            fil = threading.Thread(target=gerer_agent, args=(conn, adresse), daemon=True)
            fil.start()
    except KeyboardInterrupt:
        print("Arrêt du serveur")
    finally:
        serveur.close()


if __name__ == "__main__":
    main()