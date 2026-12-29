"""Tests de la séparation des formations et de leur table de conversion."""

from pathlib import Path
import geopandas as gpd
import pandas as pd
import pytest

from etl.modules import lecteur_shp, split_shp, creation_id_descr_temporaire

FICHIER_SHP = Path(
    r"A:\portail_bd_charm\data\GEO050K_HARM_010\GEO050K_HARM_010_S_FGEOL_2154.shp"
)
COLONNES_FORMATION = ['MI_PRINX', 'insee_dep', 'id_fichier', 'id_descr_temporaire', 'geom']
COLONNES_CONVERSION = [
    "id_descr_temporaire",
    "CARTE",
    "CODE",
    "CODE_LEG",
    "NOTATION",
    "DESCR",
    "C_FOND",
    "M_FOND",
    "J_FOND",
    "N_FOND",
    "NOM_SYMB",
    "C_SYMB",
    "M_SYMB",
    "J_SYMB",
    "N_SYMB",
    "ROT_SYMB",
]


@pytest.fixture(scope="module")
def resultats_split():
    """Lit le shapefile avec le lecteur du projet puis sépare ses tables."""
    if not FICHIER_SHP.is_file():
        pytest.fail(f"Shapefile de test introuvable : {FICHIER_SHP}")

    donnees = lecteur_shp(FICHIER_SHP,"56",5)
    donnees = creation_id_descr_temporaire(donnees)
    return split_shp(donnees)


def test_colonnes_et_nombre_de_lignes_conversion(resultats_split):
    _, conversion = resultats_split
    assert not isinstance(conversion,gpd.GeoDataFrame) and isinstance(conversion,pd.DataFrame)
    assert len(conversion) == 65
