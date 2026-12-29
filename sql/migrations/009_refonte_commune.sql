DROP TABLE IF EXISTS admin.communes;
CREATE TABLE admin.communes(
    insee_com VARCHAR(5) PRIMARY KEY,
    code_postal VARCHAR(5),
    nom TEXT,
    geom GEOMETRY(MULTIPOLYGON,2154)
);
CREATE INDEX gdx_communes ON admin.communes
USING GIST(geom);