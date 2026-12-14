# Gestion de l'authentification des agents
# Responsable : Ndeye DIA

import hashlib
import hmac
import threading
import time

from commun.protocole import ErreurProtocole
from bdd import bdd
from commun import config

# Paramètres de hachage
ITERATIONS = 200000
TAILLE_SEL = 16

# Liste des agents actuellement connectés
agents_connectes = set()

# Date et heure du dernier message reçu de chaque agent
derniers_messages = {}

# Verrou pour protéger la liste des connexions simultanées
verrou = threading.Lock()

# Calculer le hash d'un secret avec un sel
def calculer_hash(secret, sel):
    empreinte = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        bytes.fromhex(sel),
        ITERATIONS
    )

    return empreinte.hex()

# Vérifier l'identité d'un agent avant d'autoriser sa connexion
def authentifier(identifiant, secret):
    # Récupérer les informations de l'agent dans la base de données
    agent = bdd.obtenir_agent(identifiant)

    # Vérifier si l'agent existe
    if agent is None:
        raise ErreurProtocole(401, "identifiant ou secret incorrect")

    # Récupérer l'id, le hash du secret et le sel
    agent_id, secret_hash, sel = agent

    # Calculer le hash du secret reçu
    hash_recu = calculer_hash(secret, sel)

    # Comparer le hash reçu avec celui enregistré
    if not hmac.compare_digest(hash_recu, secret_hash.strip()):
        raise ErreurProtocole(401, "identifiant ou secret incorrect")

    # Vérifier si l'agent est déjà connecté
    with verrou:
        if identifiant in agents_connectes:
            raise ErreurProtocole(409, "agent déjà connecté")

        # Ajouter l'agent à la liste des agents connectés
        agents_connectes.add(identifiant)
        # Enregistrer le premier contact de l'agent
        derniers_messages[identifiant] = time.time()

    # Retourner l'identifiant numérique de l'agent
    return agent_id

# Retirer un agent de la liste lorsqu'il se déconnecte
def deconnecter(identifiant):
    # Vérifier si l'agent est dans la liste des agents connectés
    with verrou:
        if identifiant in agents_connectes:
            # Retirer l'agent de la liste
            agents_connectes.remove(identifiant)
            # Supprimer la date du dernier message
            derniers_messages.pop(identifiant, None)

# Enregistrer l'heure du dernier message reçu d'un agent
def actualiser_dernier_message(identifiant):
    # Récupérer l'heure actuelle
    with verrou:
        derniers_messages[identifiant] = time.time()


# Vérifier si un agent est toujours actif
def agent_est_actif(identifiant):
    # Récupérer l'heure du dernier message reçu
    with verrou:
        dernier_message = derniers_messages.get(identifiant)

    # Vérifier si l'agent a envoyé un message récemment
    if dernier_message is None:
        return False

    # Comparer le délai écoulé avec le délai autorisé
    return time.time() - dernier_message < config.DELAI_HORS_LIGNE

# Récupérer la liste des agents qui ne sont plus actifs
def obtenir_agents_silencieux():
    with verrou:
        identifiants = list(agents_connectes)

    silencieux = []

    for identifiant in identifiants:
        if not agent_est_actif(identifiant):
            silencieux.append(identifiant)
    return silencieux

