"""Point d'entrée de la pipeline d'import des fichiers BD Charm."""

from pathlib import Path

from sql.migrations.migration import run_migrations
from etl.modules import (
    NOMBRE_WORKERS_QML,
    NOMBRE_WORKERS_SHP,
    ManagerTraitement,
    WorkerQML,
    WorkerSHP,
    _inserer_fichiers,
    traitement_shp_debug,
    traitements_qml_debug
)
from etl.manager_db import ManagerDb

DOSSIER_A_TRAITER: Path = Path(__file__).parents[2] / "data"

def main():
    orchestrateur_entree = ManagerTraitement(
        NOMBRE_WORKERS_SHP,
        NOMBRE_WORKERS_QML,
        debug_mode=True,
    )
    run_migrations()
    manager_db = ManagerDb()
    groupes_fichiers = orchestrateur_entree.parse_dossier(DOSSIER_A_TRAITER)

    for groupe in groupes_fichiers:
        fichiers = groupe["shp"] + groupe["qml"]
        if not fichiers:
            continue

        # Enregistre le nom de couche afin que l'identifiant corresponde à chaque
        # SHP/QML, même pour les lots contenant plusieurs couches.
        noms_base = {
            Path(str(tuple_fichier[1])).stem
            for tuple_fichier in fichiers
        }
        lignes_fichiers = _inserer_fichiers(
            {(nom,) for nom in noms_base}, manager_db
        )
        identifiants_fichiers = {
            nom: id_fichier for id_fichier, nom in lignes_fichiers
        }
        code_dep = Path(str(fichiers[0][1])).stem.split("_")[2]

        workers_shp = [
            WorkerSHP(
                tuple_fichier,
                orchestrateur_entree.data_conversion.copy(),
                traitement_shp_debug,
            )
            for tuple_fichier in groupe["shp"]
        ]
        workers_qml = [
            WorkerQML(
                tuple_fichier,
                orchestrateur_entree.data_conversion.copy(),
                traitements_qml_debug,
            )
            for tuple_fichier in groupe["qml"]
        ]

        orchestrateur_entree.lancer_workers_shp(
            workers_shp, manager_db, code_dep, identifiants_fichiers
        )
        orchestrateur_entree.lancer_workers_qml(
            workers_qml, manager_db, code_dep, identifiants_fichiers
        )


if __name__ == "__main__":
    main()
