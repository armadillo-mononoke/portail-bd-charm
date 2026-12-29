# Présentation
Le BRGM fournit des données dans un format daté et difficile à manier dans plusieurs outils
en même temps. Ce projet a pour but de fournir ces données encodées en UTF-8 
(encodage qui prend en charge les caractères grecs et latins) et des couches interopérables entre les
départements.

# Contenu
- Une base PostgreSQL : pour stocker et requêter les données au niveau national.
- Un flux d'extraction Python : qui télécharge et traite les données de manière à pouvoir se passer de la police BRGM_NOT.
- Un serveur FastAPI (en réflexion) : pour router les requêtes faites depuis le portail.
- Un client web (en réflexion) : pour requêter spatialement ou par entités administratives la base de données.
 

