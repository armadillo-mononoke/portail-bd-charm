DROP SCHEMA IF EXISTS  admin CASCADE;
CREATE SCHEMA admin;

DROP TABLE IF EXISTS admin.regions CASCADE;
CREATE TABLE admin.regions(
    code_region VARCHAR(2) PRIMARY KEY,
    nom TEXT
);

DROP TABLE IF EXISTS admin.departements CASCADE;
CREATE TABLE admin.departements(
    code_departement VARCHAR(3) PRIMARY KEY,
    nom TEXT,
    code_region VARCHAR(2),
    geom GEOMETRY(MULTIPOLYGON,2154),
    FOREIGN KEY (code_region) REFERENCES admin.regions(code_region)
);
CREATE INDEX gdx_dep ON admin.departements
USING GIST(geom);

DROP TABLE IF EXISTS admin.epci CASCADE;
CREATE TABLE admin.epci(
    siren_epci TEXT PRIMARY KEY,
    nom TEXT,
    geom GEOMETRY(MULTIPOLYGON,2154)
);
CREATE INDEX gdx_epci ON admin.epci
USING GIST(geom);

DROP TABLE IF EXISTS admin.communes;
CREATE TABLE admin.communes(
    insee_com VARCHAR(5) PRIMARY KEY,
    --code_postal VARCHAR(5),
    nom TEXT,
    geom GEOMETRY(MULTIPOLYGON,2154)
);
CREATE INDEX gdx_communes ON admin.communes
USING GIST(geom);
