"""Configuration partagée des tests pytest."""

import pytest


@pytest.fixture(autouse=True)
def desactiver_logs_fichier(monkeypatch):
    """Active le mode test de WorkerLoging pour chaque test.

    Les workers SHP et QML journalisent leur activité via WorkerLoging ; en
    activant PIPELINE_TEST_MODE, ces logs ne sont plus écrits dans
    logs/pipeline_*.log pendant les tests.
    """
    monkeypatch.setenv("PIPELINE_TEST_MODE", "1")


@pytest.fixture
def repertoire_temporaire(tmp_path):
    """Fournit un répertoire temporaire propre pour les tests manipulant des fichiers."""
    return tmp_path
