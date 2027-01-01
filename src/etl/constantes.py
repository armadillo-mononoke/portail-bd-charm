from dataclasses import dataclass
from pathlib import Path
from typing import Literal

TypeWorker = Literal["SHP", "QML","TÉLÉCHARGEMENT"]


@dataclass
class ConfigurationFichierData:
    """Formalisme des données générées à la fin d'un téléchargement
    archive : selon si on est en test ou en production, est soit une archive ZIP,
     soit un dossier contenant le fichier à traiter
    fichier : l'adresse interne à l'archive ou au dossier du fichier ESRI Shapefile
     ou QGIS Style File Format.
    type_fichier : équivalent à l'extension en majuscule pour la compatibilité
    avec WorkerTraitement
    id_fichier : la clé primaire dans la table s_fgeol.fichier, utilisé par
    les traitements, car clé étrangère dans la table sfgeol.formations.
    code_dep : code insee du département cible, encodé à la manière
    d'ADMIN_EXPRESS sauf pour les départements 59, 62, 75, 77, 78, 91, 92, 93, 94 et 95
    qui ont été regroupé en dans deux archives regroupant Nord-Pas-de-Calais et Île-de-France."""

    archive : Path
    fichier : str
    type_fichier : str
    code_dep : str
    id_fichier: int



