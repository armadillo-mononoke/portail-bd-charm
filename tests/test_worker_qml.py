"""Tests du worker QML et de sa soumission au pool."""

from threading import Lock
from time import sleep

import etl.modules as modules
from etl.modules import OrchestrateurEntree, WorkerQML


def test_worker_qml_transmet_sa_fonction_remplacement(monkeypatch):
    appels = []
    monkeypatch.setattr(
        modules,
        "traitements_qml",
        lambda *args: appels.append(args),
    )
    worker = WorkerQML(("archive.zip", "fichier.qml"), {"À": "H"})

    resultat = worker.executer(manager_db="db", code_dep="090", code_fichier=42)

    assert resultat is None
    assert worker.remplacement("Àx") == "Hx"
    assert appels == [
        (
            ("archive.zip", "fichier.qml"),
            worker.remplacement,
            "090",
            42,
            "db",
        )
    ]


def test_orchestrateur_ne_depasse_pas_le_nombre_de_workers_qml(monkeypatch):
    orchestrateur = OrchestrateurEntree.__new__(OrchestrateurEntree)
    orchestrateur.nombre_workers_qml = 2
    verrou = Lock()
    actifs = 0
    maximum_actifs = 0

    def traitement(*_):
        nonlocal actifs, maximum_actifs
        with verrou:
            actifs += 1
            maximum_actifs = max(maximum_actifs, actifs)
        sleep(0.02)
        with verrou:
            actifs -= 1

    monkeypatch.setattr(modules, "traitements_qml", traitement)
    workers = [WorkerQML(("archive.zip", f"{i}.qml"), {}) for i in range(6)]

    orchestrateur.lancer_workers_qml(workers, "db", "090", 42)

    assert maximum_actifs == 2
    assert actifs == 0
