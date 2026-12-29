DROP SCHEMA IF EXISTS s_fgeol CASCADE;
CREATE SCHEMA s_fgeol;
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS ogr_fdw;

DROP TABLE IF EXISTS s_fgeol.descriptions CASCADE;
CREATE TABLE s_fgeol.descriptions(
    id_description SERIAL PRIMARY KEY,
    MI_PRINX double precision,
    CARTE INTEGER,
    CODE INTEGER,
    CODE_LEG INTEGER,
    NOTATION VARCHAR(10),
    DESCR TEXT,
    C_FOND SMALLINT,
    M_FOND SMALLINT,
    J_FOND SMALLINT,
    N_FOND SMALLINT,
    NOM_SYMB VARCHAR(8),
    C_SYMB SMALLINT,
    M_SYMB SMALLINT,
    J_SYMB SMALLINT,
    N_SYMB SMALLINT,
    ROT_SYMB SMALLINT
);

DROP TABLE IF EXISTS s_fgeol.styles CASCADE;
CREATE TABLE s_fgeol.styles(
    id_style SMALLSERIAL PRIMARY KEY, --pour faire la différence dans le cadre des surch.
    insee_dep VARCHAR(3) NOT NULL,
    style_qml TEXT --à voir si c'est pertinent de passer en XML.
); /*la table est trop petite pour nécessiter un index, mais sion choisit de stocker
l'xml directement peut-être qu'indexer les code_insee redeviendra pertinent*/

DROP TABLE IF EXISTS s_fgeol.formations;
CREATE TABLE s_fgeol.formations(
    id_geom SERIAL PRIMARY KEY,
    id_style SMALLINT,
    id_description INT,
    insee_dep VARCHAR(3),
    geom GEOMETRY(POLYGON,2154),
    FOREIGN KEY (id_style) REFERENCES s_fgeol.styles(id_style),
    FOREIGN KEY (id_description) REFERENCES s_fgeol.descriptions(id_description)
);

CREATE INDEX gdx_formations ON s_fgeol.formations
USING GIST(geom);
CREATE INDEX idx_insee_dep_formations ON s_fgeol.formations
USING BTREE(insee_dep);