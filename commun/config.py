# Lit le fichier .env et donne les réglages à tout le projet.
# Les autres fichiers font : from commun import config, puis config.SERVEUR_PORT
import os
from dotenv import load_dotenv

# Charge les variables du fichier .env dans l'environnement
load_dotenv()

# os.getenv(nom, valeur_par_défaut) : lit une variable, ou prend la valeur par défaut
DB_HOTE = os.getenv("DB_HOTE", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NOM = os.getenv("DB_NOM", "supervision")
DB_UTILISATEUR = os.getenv("DB_UTILISATEUR", "supervision")
DB_MOT_DE_PASSE = os.getenv("DB_MOT_DE_PASSE", "")
SERVEUR_HOTE = os.getenv("SERVEUR_HOTE", "0.0.0.0")
SERVEUR_PORT = int(os.getenv("SERVEUR_PORT", "9000"))
FLASK_PORT = int(os.getenv("FLASK_PORT", "8000"))
FLASK_CLE_SECRETE = os.getenv("FLASK_CLE_SECRETE", "")
DELAI_HORS_LIGNE = int(os.getenv("DELAI_HORS_LIGNE", "30"))