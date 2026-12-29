ALTER TABLE s_fgeol.styles
ADD FOREIGN KEY (insee_dep)
    REFERENCES admin.departements(code_departement);