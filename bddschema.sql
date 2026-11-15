BEGIN;

CREATE TABLE IF NOT EXISTS agents (
    id           INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    identifiant  VARCHAR(50) UNIQUE NOT NULL,
    secret_hash  CHAR(64) NOT NULL,
    sel          CHAR(32) NOT NULL,
    cree_le      TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP
);

CREATE TABLE IF NOT EXISTS mesures (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    agent_id    INTEGER NOT NULL REFERENCES agents(id) ON DELETE CASCADE,
    horodatage  TIMESTAMP NOT NULL DEFAULT LOCALTIMESTAMP,
    cpu         REAL NOT NULL CHECK (cpu BETWEEN 0 AND 100),
    ram         REAL NOT NULL CHECK (ram BETWEEN 0 AND 100),
    disque      REAL NOT NULL CHECK (disque BETWEEN 0 AND 100)
);

CREATE INDEX IF NOT EXISTS idx_mesures_agent_date
    ON mesures (agent_id, horodatage DESC);

CREATE INDEX IF NOT EXISTS idx_mesures_horodatage_brin
    ON mesures USING brin (horodatage);

CREATE TABLE IF NOT EXISTS administrateurs (
    id       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    login    VARCHAR(50) UNIQUE NOT NULL,
    mdp_hash CHAR(64) NOT NULL,
    sel      CHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS seuils (
    metrique VARCHAR(10) PRIMARY KEY CHECK (metrique IN ('cpu','ram','disque')),
    valeur   REAL NOT NULL CHECK (valeur BETWEEN 0 AND 100)
);

INSERT INTO seuils (metrique, valeur) VALUES
    ('cpu', 90), ('ram', 90), ('disque', 90)
ON CONFLICT (metrique) DO NOTHING;

COMMIT;