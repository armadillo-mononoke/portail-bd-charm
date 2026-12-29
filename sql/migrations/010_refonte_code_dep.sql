ALTER TABLE admin.departements
ALTER COLUMN code_departement TYPE TEXT;

ALTER TABLE s_fgeol.formations
ALTER COLUMN insee_dep TYPE TEXT;

ALTER TABLE s_fgeol.styles
ALTER COLUMN insee_dep TYPE TEXT;