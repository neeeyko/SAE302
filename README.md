# SAÉ 3.02 - Supervision d'un parc informatique

Projet de BUT R&T 2e année, IUT de Villetaneuse.
Des agents relèvent l'état des machines (CPU, RAM, disque) et l'envoient
à un serveur central qui stocke les mesures dans PostgreSQL et les affiche
dans une interface, avec des alertes.

## Équipe

| Membre | Pseudo GitHub | Rôle |
|---|---|---|
| BARGHA Aymen | neeeyko | Serveur et protocole |
| DIA Ndeye | Ndeye-DIA | Renfort serveur : authentification des agents, agents silencieux, erreurs |
| MEZRARE Bilel | BilelMZ9 | Agent (psutil) |
| BOUABSA Reda | reda123-hub | Base de données PostgreSQL |
| TALEB Rayane | rayanetlb93-max | Interface |

## Organisation

- Trello : https://trello.com/b/buro2ThZ/sae-302
- Dépôt : https://github.com/neeeyko/SAE302

## Architecture

```
agent (pc-01)   agent (pc-02)
      \             /
       TCP port 9000, JSON ligne par ligne
            |
      serveur (un thread par agent)
            |
        PostgreSQL
            |
      interface web (port 8000)
```

- L'agent ne parle qu'au serveur.
- Le serveur et l'interface ne se parlent pas directement : ils lisent et écrivent dans PostgreSQL.

| Dossier | Contenu |
|---|---|
| `commun/` | Configuration (`config.py`) et protocole (`protocole.py`), utilisés par tout le projet |
| `serveur/` | Serveur TCP, authentification des agents, détection des agents silencieux |
| `agent/` | Agent qui relève les métriques et les envoie au serveur |
| `bdd/` | Schéma SQL et fonctions d'accès à la base |
| `interface/` | Interface web Flask |

## Prérequis

- Python 3.10 ou plus récent
- PostgreSQL
- Git

## Installation

Depuis la racine du dépôt :

```bash
python -m venv venv
venv\Scripts\activate            # Windows (Linux/Mac : source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # Windows (Linux/Mac : cp .env.example .env)
```

Ouvrez ensuite `.env` et remplacez au minimum `DB_MOT_DE_PASSE` et `FLASK_CLE_SECRETE`.
Le fichier `.env` contient des mots de passe : il est exclu du dépôt par le `.gitignore`
et ne doit jamais être commité.

## Configuration

Tous les réglages sont dans `.env`, lu par `commun/config.py`.

| Variable | Rôle | Valeur par défaut |
|---|---|---|
| `DB_HOTE`, `DB_PORT` | Adresse et port de PostgreSQL | `localhost`, `5432` |
| `DB_NOM`, `DB_UTILISATEUR`, `DB_MOT_DE_PASSE` | Base et compte PostgreSQL | `supervision`, `supervision`, à définir |
| `SERVEUR_HOTE` | Adresse d'écoute du serveur (`0.0.0.0` = toutes les cartes réseau) | `0.0.0.0` |
| `SERVEUR_PORT` | Port TCP du serveur | `9000` |
| `FLASK_PORT` | Port de l'interface web | `8000` |
| `FLASK_CLE_SECRETE` | Clé qui protège les sessions de l'interface | à définir |
| `DELAI_HORS_LIGNE` | Secondes sans mesure avant qu'un agent soit considéré hors ligne | `30` |

## Base de données

*À compléter par Reda : installation de PostgreSQL, création de l'utilisateur et de la base, création des tables.*

## Lancement

Toujours depuis la racine du dépôt, venv activé, chaque programme dans son propre terminal.

**Serveur**

```bash
python -m serveur.serveur
```

Le serveur écoute sur le port 9000 et accepte plusieurs agents en même temps (un thread par agent).
Il tient un journal dans la console et dans le fichier `serveur.log` : connexions, authentifications,
erreurs et déconnexions. Ctrl+C pour l'arrêter.

Sous Windows, autorisez Python dans le pare-feu au premier lancement pour que les agents
d'autres machines puissent se connecter.

**Agent**

L'agent relève le CPU, la RAM et le disque toutes les 10 secondes et les envoie au serveur.

```bash
python -m agent.agent --id pc-01 --secret LE_SECRET
```

Arguments : `--id` et `--secret` (obligatoires), `--serveur` (défaut 127.0.0.1), `--port` (défaut 9000), `--intervalle` (défaut 10 s).
Si la connexion est perdue, l'agent réessaie toutes les 5 secondes. Ctrl+C pour l'arrêter.

**Interface web**

*À compléter par Rayane.*

## Protocole applicatif

L'agent et le serveur échangent des messages JSON sur une connexion TCP gardée ouverte.
Chaque message est un objet JSON sur une seule ligne, encodé en UTF-8 et terminé par `\n`.
Le retour à la ligne sert à séparer les messages, puisque TCP transmet un flux d'octets
sans notion de message. Une ligne fait au maximum 4096 caractères.

**De l'agent vers le serveur**

```json
{"type": "AUTH", "agent": "pc-01", "secret": "..."}
{"type": "MESURE", "cpu": 23.5, "ram": 61.2, "disque": 48.0}
```

- `agent` : 1 à 50 caractères (lettres sans accent, chiffres, `-`, `_`).
- `cpu`, `ram`, `disque` : pourcentages entre 0 et 100.

**Du serveur vers l'agent** : une réponse à chaque message.

```json
{"type": "OK"}
{"type": "ERREUR", "code": 401, "message": "authentification refusée"}
```

| Code | Cas | Connexion |
|---|---|---|
| 400 | JSON invalide, type inconnu, champ manquant, valeur hors 0-100, message trop long | gardée (fermée si message trop long) |
| 401 | Identifiant inconnu ou mauvais secret | fermée |
| 403 | Mesure envoyée avant l'authentification | gardée |
| 409 | Agent déjà connecté avec le même identifiant | fermée |
| 503 | Base de données indisponible (la mesure est perdue) | gardée |

**Déroulement d'une connexion**

```
agent   -> {"type": "AUTH", "agent": "pc-01", "secret": "..."}
serveur -> {"type": "OK"}
agent   -> {"type": "MESURE", "cpu": 12.0, "ram": 40.5, "disque": 55.1}
serveur -> {"type": "OK"}
... une mesure toutes les 10 secondes ...
```

Si le serveur ne reçoit rien pendant 60 secondes, il ferme la connexion.
L'horodatage des mesures est fait par la base de données à la réception.

Le format des messages est vérifié par `commun/protocole.py` (fonction `decoder`) :
tout message qui ne respecte pas le protocole reçoit une erreur 400 et ne fait pas planter le serveur.