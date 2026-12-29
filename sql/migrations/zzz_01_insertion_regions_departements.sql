COPY admin.regions (nom,code_region)
    FROM 'A:\portail_bd_charm\data\region.csv'
DELIMITER ';'
ENCODING 'UTF-8'
CSV HEADER;


COPY admin.departements (nom,code_departement,code_region)
    FROM 'A:\portail_bd_charm\data\departements.csv'
DELIMITER ';'
ENCODING 'UTF-8'
CSV HEADER;