INSERT INTO s_fgeol.fichiers (nom) VALUES (%s)
RETURNING nom,id_fichier;