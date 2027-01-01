from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from etl.worker_logging import WorkerLoging
import psycopg
from sqlalchemy import create_engine


class ManagerDb:
    def __init__(self,dsn_psycopg = "service=bd_charm_ecriture",
                 url_sqlalchemy = "postgresql+psycopg:///?service=bd_charm_ecriture"):
        self.dossier = Path(__file__).parents[2] / "sql" / "requête"
        self.dsn_psycopg: str = dsn_psycopg
        self.url_sqlalchemy: str = url_sqlalchemy
        self.engine = None
        self.requetes = {
            fichier.stem: fichier.read_text(encoding="utf-8")
            for fichier in self.dossier.glob("*.sql")
        }

    def __getitem__(self, item):
        return self.requetes[item]

    def get_engine(self):
        if self.engine is None:
            self.engine = create_engine(self.url_sqlalchemy,
                                        pool_size=15,
                                        max_overflow=10
                                        )
        return self.engine

    def get_raw_conn(self):
        return psycopg.connect(self.dsn_psycopg)
