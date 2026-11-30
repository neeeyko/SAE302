# Protocole applicatif : créer et lire les messages échangés entre agent et serveur.
# Un message = un objet JSON sur une seule ligne, encodé en UTF-8, terminé par \n
import json

# Taille maximale d'une ligne
TAILLE_MAX = 4096

# Les trois métriques envoyées par l'agent
METRIQUES = ("cpu", "ram", "disque")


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


def identifiant_valide(identifiant):
    # Un identifiant d'agent : 1 à 50 caractères, lettres sans accent, chiffres, - ou _
    if not isinstance(identifiant, str):
        return False
    if len(identifiant) < 1 or len(identifiant) > 50:
        return False
    for caractere in identifiant:
        if not (caractere.isascii() and (caractere.isalnum() or caractere in "-_")):
            return False
    return True


def verifier_auth(message):
    # Un AUTH doit contenir un identifiant valide et un secret non vide
    if not identifiant_valide(message.get("agent")):
        raise ErreurProtocole(400, "identifiant d'agent invalide")
    secret = message.get("secret")
    if not isinstance(secret, str) or secret == "":
        raise ErreurProtocole(400, "secret manquant")


def verifier_mesure(message):
    # Une MESURE doit contenir cpu, ram et disque, des nombres entre 0 et 100
    for nom in METRIQUES:
        valeur = message.get(nom)
        # En Python, True est aussi un entier : on refuse donc les booléens à part
        if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
            raise ErreurProtocole(400, nom + " doit être un nombre")
        if not 0 <= valeur <= 100:
            raise ErreurProtocole(400, nom + " doit être entre 0 et 100")


def decoder(ligne):
    # Transforme une ligne reçue en dictionnaire, après avoir vérifié qu'elle
    # respecte le protocole. Lève ErreurProtocole(400, ...) sinon.
    try:
        message = json.loads(ligne)
    except json.JSONDecodeError:
        raise ErreurProtocole(400, "JSON invalide") from None

    if not isinstance(message, dict):
        raise ErreurProtocole(400, "le message doit être un objet JSON")

    type_message = message.get("type")
    if type_message == "AUTH":
        verifier_auth(message)
    elif type_message == "MESURE":
        verifier_mesure(message)
    elif type_message == "OK":
        pass
    elif type_message == "ERREUR":
        if not isinstance(message.get("code"), int):
            raise ErreurProtocole(400, "code d'erreur manquant")
    else:
        raise ErreurProtocole(400, "type de message inconnu")

    return message