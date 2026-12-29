"""Tests de la conversion des caractères de notation ISO-8859-1."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from etl.modules import modification_descr, remplacement_test


@pytest.fixture(scope="module")
def table_conversion():
    """Charge et décode la table comme le fait OrchestrateurEntree."""
    chemin = Path(__file__).parents[1] / "data" / "conversion_iso_859_1_utf_8.json"
    with chemin.open(encoding="utf-8") as fichier:
        return {
            cle: valeur.encode().decode("unicode_escape")
            for cle, valeur in json.load(fichier).items()
        }


def test_remplacement_convertit_une_notation(table_conversion):
    assert remplacement_test( "À", table_conversion) == "H"


def test_remplacement_convertit_les_caracteres_et_preserve_les_autres(table_conversion):
    assert remplacement_test( "Àx", table_conversion) == "Hx"


def test_remplacement_preserve_une_notation_sans_caractere_a_convertir(table_conversion):
    notation = "formation ordinaire"

    assert remplacement_test( notation, table_conversion) == notation


def test_remplacement_preserve_une_notation_vide(table_conversion):
    assert remplacement_test( "", table_conversion) == ""


def test_remplacement_preserve_nan(table_conversion):
    resultat = remplacement_test(np.nan, table_conversion)

    assert np.isnan(resultat)


def test_modification_descr_convertit_vectoriellement_les_notations(table_conversion):
    df = pd.DataFrame({"NOTATION": ["Àx", "formation ordinaire", np.nan, ""]})

    resultat = modification_descr(
        df.copy(),
        lambda notation: remplacement_test(notation, table_conversion),
    )

    assert resultat["NOTATION"].tolist()[:2] == ["Hx", "formation ordinaire"]
    assert np.isnan(resultat.loc[2, "NOTATION"])
    assert resultat.loc[3, "NOTATION"] == ""
