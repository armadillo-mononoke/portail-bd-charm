DROP TABLE IF EXISTS s_fgeol.fichiers;
CREATE TABLE s_fgeol.fichiers(
    id_fichier SMALLSERIAL PRIMARY KEY,
    nom TEXT
);
ALTER TABLE s_fgeol.styles
ADD COLUMN id_fichier SMALLINT;
ALTER TABLE s_fgeol.styles
ADD FOREIGN KEY (id_fichier)
    REFERENCES s_fgeol.fichiers(id_fichier);

ALTER TABLE s_fgeol.formations
ADD COLUMN id_fichier SMALLINT;
ALTER TABLE s_fgeol.formations
ADD FOREIGN KEY (id_fichier)
    REFERENCES s_fgeol.fichiers(id_fichier);