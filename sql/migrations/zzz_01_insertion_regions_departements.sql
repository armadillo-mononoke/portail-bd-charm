/*Fragile, nécessitera une refonte au moment de la Dockerisation*/
COPY admin.regions (nom,code_region)
    FROM 'A:\portail_bd_charm\sql\peuplement_region.csv'
DELIMITER ';'
ENCODING 'UTF-8'
CSV HEADER;


COPY admin.departements (nom,code_departement,code_region)
    FROM 'A:\portail_bd_charm\sql\peuplement_departements.csv'
DELIMITER ';'
ENCODING 'UTF-8'
CSV HEADER;