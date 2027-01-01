"""Tests du mode test de WorkerLoging : aucune écriture de log en fichier."""

import logging
from pathlib import Path

import etl.modules as modules
from etl.logging import WorkerLoging

DOSSIER_LOGS = Path(modules.__file__).parents[2] / "logs"


def test_get_test_mode_lit_son_environnement(monkeypatch):
    monkeypatch.setenv("PIPELINE_TEST_MODE", "1")
    assert WorkerLoging.get_test_mode() is True

    monkeypatch.setenv("PIPELINE_TEST_MODE", "0")
    assert WorkerLoging.get_test_mode() is False

    monkeypatch.delenv("PIPELINE_TEST_MODE", raising=False)
    assert WorkerLoging.get_test_mode() is False


def test_worker_loging_n_ecrit_pas_en_fichier_pendant_les_tests():
    """Les appels de journalisation ne créent ni handler fichier, ni log."""
    fichiers_avant = (
        set(DOSSIER_LOGS.glob("pipeline_*.log")) if DOSSIER_LOGS.is_dir() else set()
    )

    WorkerLoging.debut("TEST", "adresse_de_test")
    WorkerLoging.fin("TEST", "adresse_de_test")

    fichiers_apres = (
        set(DOSSIER_LOGS.glob("pipeline_*.log")) if DOSSIER_LOGS.is_dir() else set()
    )
    assert fichiers_apres == fichiers_avant
    assert not any(
        isinstance(handler, logging.FileHandler)
        for handler in WorkerLoging._logger.handlers
    )
    assert WorkerLoging._listener is None
