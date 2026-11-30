# Protocole applicatif : créer et lire les messages échangés entre agent et serveur.
# Un message = un objet JSON sur une seule ligne, encodé en UTF-8, terminé par \n
import json

# Taille maximale d'une ligne en octets
TAILLE_MAX = 4096


class ErreurProtocole(Exception):
    # Erreur levée quand un message ne respecte pas le protocole.
    # code : 400, 401, 403, 409 ou 503 ; message : texte renvoyé à l'agent
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


def encoder(message):
    # Transforme un dictionnaire Python en octets prêts à envoyer sur la socket.
    # ensure_ascii=False garde les accents lisibles ; le \n marque la fin du message
    texte = json.dumps(message, ensure_ascii=False) + "\n"
    return texte.encode("utf-8")


def message_ok():
    # Réponse du serveur quand tout s'est bien passé
    return {"type": "OK"}


def message_erreur(code, texte):
    # Réponse du serveur en cas de problème
    return {"type": "ERREUR", "code": code, "message": texte}