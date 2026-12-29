INSERT INTO admin.departements (code_departement, geom)
VALUES (%s, ST_GeomFromWKB(%s, 2154))
ON CONFLICT (code_departement)
DO UPDATE SET geom = EXCLUDED.geom