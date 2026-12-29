ALTER TABLE s_fgeol.formations
ADD FOREIGN KEY (insee_dep) REFERENCES admin.departements(code_departement);