"""Test d'intégration du traitement du shapefile de l'archive du département 90."""

import json
from pathlib import Path

import psycopg
import pytest

import etl.modules as modules
from etl.modules import remplacement_test, traitements_shp
from etl.manager_db import ManagerDb

ARCHIVE_ZIP = Path(r"A:\portail_bd_charm\data\GEO050K_HARM_090.zip")
FICHIER_SHP = "GEO050K_HARM_090_S_FGEOL_2154.shp"
DESCRIPTION_CIBLE = (
    "Série de Giromagny - Ensemble supérieur - Ignimbrites rhyo-dacitiques "
    "de Lepuis-Gy ( Viséen supérieur)"
)
NOTATION_ATTENDUE = "h2Gρα"


def test_traitements_shp_insere_la_notation_convertie(monkeypatch):
    """Vérifie la notation en base après traitements_shp() sur le vrai SHP."""
    if not ARCHIVE_ZIP.is_file():
        pytest.skip(f"Archive SHP de test introuvable : {ARCHIVE_ZIP}")

    manager_db = ManagerDb("service=bd_charm_test",
                           "postgresql+psycopg:///?service=bd_charm_test")
    try:
        with manager_db.get_raw_conn() as conn:
            conn.execute("SELECT 1")
    except psycopg.OperationalError as erreur:
        pytest.skip(f"Base PostgreSQL indisponible : {erreur}")

    chemin_conversion = (
        Path(__file__).parents[1] / "data" / "conversion_iso_859_1_utf_8.json"
    )
    with chemin_conversion.open(encoding="utf-8") as fichier:
        table_conversion = {
            cle: valeur.encode().decode("unicode_escape")
            for cle, valeur in json.load(fichier).items()
        }

    # Conserve les identifiants retournés pour ne supprimer que les descriptions
    # ajoutées par ce test, sans toucher à d'éventuelles données préexistantes.
    identifiants_inseres = []
    insertion_descr_v3_originale = modules.insertion_descr

    def insertion_descr_v3_suivie(manager_db, descriptions):
        table_conversion = insertion_descr_v3_originale(manager_db, descriptions)
        identifiants_inseres.extend(table_conversion["id_description"].tolist())
        return table_conversion

    monkeypatch.setattr(modules, "insertion_descr", insertion_descr_v3_suivie)
    # Le test cible la conversion et l'insertion des descriptions. L'insertion
    # des polygones n'est pas nécessaire à cette vérification.
    monkeypatch.setattr(modules, "insertion_formations", lambda *_: None)

    try:
        traitements_shp(
            tuple_fichier=(str(ARCHIVE_ZIP),FICHIER_SHP),
            remplacement=lambda notation: remplacement_test(
                notation, table_conversion
            ),
            manager_db=manager_db,
            code_dep="090",
            code_fichier=999999,
        )

        assert identifiants_inseres, "Aucune description n'a été insérée"
        with manager_db.get_raw_conn() as conn:
            notations = conn.execute(
                """
                SELECT notation
                FROM s_fgeol.descriptions
                WHERE descr = %s
                  AND id_description = ANY(%s)
                """,
                (DESCRIPTION_CIBLE, identifiants_inseres),
            ).fetchall()

        assert [ligne[0] for ligne in notations] == [NOTATION_ATTENDUE]
    finally:
        if identifiants_inseres:
            with manager_db.get_raw_conn() as conn:
                conn.execute(
                    "DELETE FROM s_fgeol.descriptions WHERE id_description = ANY(%s)",
                    (identifiants_inseres,),
                )
                conn.commit()
