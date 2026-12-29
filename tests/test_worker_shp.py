"""Tests du worker SHP et de sa soumission au pool."""

from threading import Lock
from time import sleep

import etl.modules as modules
from etl.modules import OrchestrateurEntree, WorkerSHP


def test_worker_shp_applique_sa_table_de_conversion(monkeypatch):
    appels = []
    monkeypatch.setattr(
        modules,
        "traitements_shp",
        lambda *args: appels.append(args),
    )
    worker = WorkerSHP(("archive.zip", "fichier.shp"), {"À": "H"})

    resultat = worker.executer(manager_db="db", code_dep="090", code_fichier=42)

    assert resultat is None
    assert worker.remplacement("Àx") == "Hx"
    assert appels == [
        (
            ("archive.zip", "fichier.shp"),
            worker.remplacement,
            "db",
            "090",
            42,
        )
    ]


def test_orchestrateur_ne_depasse_pas_le_nombre_de_workers(monkeypatch):
    orchestrateur = OrchestrateurEntree.__new__(OrchestrateurEntree)
    orchestrateur.nombre_workers_shp = 2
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

    monkeypatch.setattr(modules, "traitements_shp", traitement)
    workers = [WorkerSHP(("archive.zip", f"{i}.shp"), {}) for i in range(6)]

    orchestrateur.lancer_workers_shp(workers, "db", "090", 42)

    assert maximum_actifs == 2
    assert actifs == 0
