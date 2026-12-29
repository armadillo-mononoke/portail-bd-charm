import os
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import StrEnum, auto
import atexit
from datetime import datetime
import json
import logging
from functools import wraps
from logging.handlers import QueueHandler, QueueListener
from pathlib import Path
from queue import Queue
from threading import Lock
from typing import Iterable, Literal, Any, Callable, Sequence
import geopandas as gpd
import numpy as np
import pandas as pd
import psycopg
from psycopg import sql, Connection
from psycopg.rows import dict_row
from lxml import etree
import uuid
import wget
from sqlalchemy import create_engine, Engine, StaticPool
import zipfile

NOMBRE_WORKERS_SHP = 4
NOMBRE_WORKERS_QML = 2
SENTINEL = "DOSSIER_NU"


def adresse_fichier(tuple_fichier):
    """Construit l'adresse lisible d'un fichier, dans une archive ou non."""
    if tuple_fichier[0] != SENTINEL:
        return f"{tuple_fichier[0]}!{tuple_fichier[1]}"
    return str(tuple_fichier[1])

TypeWorker = Literal["SHP", "QML"]
@dataclass
class ConfigurationFichierData:
    """Formalisme des données généré à la fin d'un téléchargement
    archive : selon si on est en test ou en production et soit une archive ZIP,
     soit un dossier simple
    fichier : l'adresse interne à l'archive du dossier
    type_fichier : équivalent à l'extension en majuscule pour la compatibilité
    avec WorkerTraitement
    id_fichier : l'id dans la table fichier.
    code_dep : comme son nom l'indique le code du département en chaîne de
    caractère INSEE ou si département regroupé en un fichier une liste de numéro
    séparé par des underscores. (exemple 059_062)"""
    archive : Path
    fichier : str
    type_fichier : str
    code_dep : str
    id_fichier: int | None = None

class WorkerLoging:
    """Journalise les événements des workers dans la console et pipeline.log.

    En mode test (PIPELINE_TEST_MODE=1), aucun log n'est émis : les messages
    sont avalés par un NullHandler et aucun fichier n'est créé.
    """

    _logger = logging.getLogger("pipeline")
    _initialization_lock = Lock()
    _initialized = False
    _listener = None

    @classmethod
    def _get_logger(cls):
        if not cls._initialized:
            with cls._initialization_lock:
                if not cls._initialized:
                    if cls.get_test_mode():
                        # Pendant les tests, aucun log n'est écrit en fichier :
                        # les messages sont avalés par un NullHandler et aucun
                        # QueueListener n'est démarré.
                        cls._logger.addHandler(logging.NullHandler())
                        cls._logger.setLevel(logging.INFO)
                        cls._logger.propagate = False
                        cls._initialized = True
                    else:
                        formatter = logging.Formatter(
                            "%(asctime)s - %(message)s",
                            datefmt="%H:%M:%S",
                        )
                        root_logs = Path(__file__).parents[2] / "logs"
                        root_logs.mkdir(exist_ok=True)
                        horodatage = datetime.now().strftime("%d_%m_%Y_%H_%M_%S")
                        file_handler = logging.FileHandler(
                            root_logs / f"pipeline_{horodatage}.log",
                            encoding="utf-8",
                        )
                        handlers = [file_handler]
                        if not cls.get_debug_mode():
                            handlers.append(logging.StreamHandler())
                        for handler in handlers:
                            handler.setFormatter(formatter)
                        cls._listener = QueueListener(
                            Queue(), *handlers, respect_handler_level=True
                        )
                        cls._listener.start()
                        cls._logger.addHandler(QueueHandler(cls._listener.queue))
                        cls._logger.setLevel(logging.INFO)
                        cls._logger.propagate = False
                        atexit.register(cls._listener.stop)
                        cls._initialized = True
        return cls._logger

    @classmethod
    def debut(cls, type_worker, adresse):
        cls._get_logger().info(
            "Début du worker %s pour %s", type_worker, adresse
        )

    @classmethod
    def fin(cls, type_worker, adresse):
        cls._get_logger().info(
            "Fin du worker %s pour %s", type_worker, adresse
        )

    @classmethod
    def longueur_geodataframe(cls, adresse, longueur):
        cls._get_logger().info(
            "Worker SHP pour %s : %s entités dans le GeoDataFrame",
            adresse,
            longueur,
        )

    @classmethod
    def entites_inserees(cls, adresse, nombre):
        cls._get_logger().info(
            "Worker SHP pour %s : %s entités insérées dans formations",
            adresse,
            nombre,
        )

    @classmethod
    def get_debug_mode(cls):
        return os.getenv("PIPELINE_DEBUG_MODE", "0").strip() == "1"

    @classmethod
    def get_test_mode(cls):
        """Indique si les workers tournent dans les tests.

        Dans ce mode, aucun log n'est émis, ni en fichier ni en console.
        """
        return os.getenv("PIPELINE_TEST_MODE", "0").strip() == "1"

class StatutProcess(StrEnum):
    ATTENTE = auto()
    EN_TELECHARGEMENT = auto()
    TELECHARGE = auto()
    POURSUITE = auto()
    SHP_TERMINE = auto()
    QML_TERMINE = auto()
    TERMINEE = auto()

class OrchestrateurEntree:
    def __init__(self, nombre_workers_shp,
                 nombre_workers_qml,
                 debug_mode : bool | None = None):
        if nombre_workers_shp < 1 or nombre_workers_qml < 1:
            raise ValueError("Les nombres de workers SHP et QML doivent être supérieurs ou égaux à 1")
        self.nombre_workers_shp = nombre_workers_shp
        self.nombre_workers_qml = nombre_workers_qml
        self.debug_mode = debug_mode
        self.definir_debug_mode()
        self.chapitrage = {}
        self.remplissage_chapitrage()
        chemin_conversion = Path(__file__).parents[2] / "data" / "conversion_iso_859_1_utf_8.json"
        with chemin_conversion.open(encoding="utf-8") as f:
            self.data_conversion = {k: v.encode().decode("unicode_escape") for k, v in json.load(f).items()}

        self._process_en_cours = 0
        self._verrou_process = Lock()

    def definir_debug_mode(self):
        """Définition globale de la variable
        PIPELINE_DEBUG_MODE pour permettre
        au logger de savoir s'il affiche ou pas
        en console les logs.
        """
        if not self.debug_mode:
            os.environ["PIPELINE_DEBUG_MODE"] = "0"
        else:
            os.environ["PIPELINE_DEBUG_MODE"] = "1"

    def generer_url(self, code_dep):
        radical = "https://infoterre.brgm.fr/telechargements/BDCharm50/GEO050K_HARM_???.zip"
        return radical.replace("???", code_dep)

    def remplissage_chapitrage(self):
        """Création du mapping des codes départementaux"""
        for i in range(1, 91):
            if i not in {20, 59, 62, 75, 77, 78}:
                self.chapitrage[format(i, "0>2")] = StatutProcess.ATTENTE
            elif i == 20:
                self.chapitrage.update({"02A": StatutProcess.ATTENTE, "02B": StatutProcess.ATTENTE})
            elif i == 59:
                self.chapitrage["059_062"] = StatutProcess.ATTENTE
            elif i == 75:
                self.chapitrage["075_077_078_091_092_093_094_095"] = StatutProcess.ATTENTE
            else:
                continue

    @staticmethod
    def _code_fichier_worker(worker, code_fichier):
        if isinstance(code_fichier, dict):
            nom = Path(str(worker.tuple_fichier[1])).stem
            return code_fichier[nom]
        return code_fichier

    def push_worker_shp(
            self,
            pool,
            worker: "WorkerSHP",
            workers_en_cours,
            manager_db,
            code_dep,
            code_fichier,
    ):
        """Soumet un worker SHP, en respectant la limite de workers actifs."""
        while len(workers_en_cours) >= self.nombre_workers_shp:
            termines, _ = wait(workers_en_cours, return_when=FIRST_COMPLETED)
            for termine in termines:
                termine.result()
                workers_en_cours.remove(termine)

        workers_en_cours.add(
            pool.submit(
                worker.executer,
                manager_db,
                code_dep,
                self._code_fichier_worker(worker, code_fichier),
            )
        )
        return workers_en_cours

    def lancer_workers_shp(
            self, workers: Iterable["WorkerSHP"], manager_db, code_dep, code_fichier
    ):
        """Exécute les workers SHP selon la limite propre à ce type."""
        with ThreadPoolExecutor(max_workers=self.nombre_workers_shp) as pool:
            workers_en_cours = set()
            for worker in workers:
                code_fichier_worker = (
                    code_fichier.get(Path(str(worker.tuple_fichier[1])).stem)
                    if isinstance(code_fichier, dict)
                    else code_fichier
                )
                self.push_worker_shp(
                    pool,
                    worker,
                    workers_en_cours,
                    manager_db,
                    code_dep,
                    code_fichier_worker,
                )

            while workers_en_cours:
                termines, _ = wait(workers_en_cours, return_when=FIRST_COMPLETED)
                for termine in termines:
                    termine.result()
                    workers_en_cours.remove(termine)

    def push_worker_qml(
            self,
            pool,
            worker: "WorkerQML",
            workers_en_cours,
            manager_db,
            code_dep,
            code_fichier,
    ):
        """Soumet un worker QML, en respectant la limite de workers actifs."""
        while len(workers_en_cours) >= self.nombre_workers_qml:
            termines, _ = wait(workers_en_cours, return_when=FIRST_COMPLETED)
            for termine in termines:
                termine.result()
                workers_en_cours.remove(termine)

        workers_en_cours.add(
            pool.submit(
                worker.executer,
                manager_db,
                code_dep,
                self._code_fichier_worker(worker, code_fichier),
            )
        )
        return workers_en_cours

    def lancer_workers_qml(
            self, workers: Iterable["WorkerQML"], manager_db, code_dep, code_fichier
    ):
        """Exécute les workers QML selon la limite propre à ce type."""
        with ThreadPoolExecutor(max_workers=self.nombre_workers_qml) as pool:
            workers_en_cours = set()
            for worker in workers:
                code_fichier_worker = (
                    code_fichier.get(Path(str(worker.tuple_fichier[1])).stem)
                    if isinstance(code_fichier, dict)
                    else code_fichier
                )
                self.push_worker_qml(
                    pool,
                    worker,
                    workers_en_cours,
                    manager_db,
                    code_dep,
                    code_fichier_worker,
                )

            while workers_en_cours:
                termines, _ = wait(workers_en_cours, return_when=FIRST_COMPLETED)
                for termine in termines:
                    termine.result()
                    workers_en_cours.remove(termine)

    def parse_dossier(self, dossier):
        """Pour les test l'Orchestrateur doit parser le dossier
        et retourné la donnée sous une forme employable par geopandas
        que le dossier soit zipé ou non."""
        retour = []
        dossier = Path(dossier)
        for enfant in dossier.iterdir():
            if enfant.is_file() and enfant.suffix != ".zip":
                continue
            elif enfant.is_file() and enfant.suffix == ".zip":
                # zipfile.Path est une API assez différente de pathlib.Path
                # il faut donc une logique assez différente.
                enfant = zipfile.Path(enfant)
                filtrage = [(Path(str(e.parent)), e.name) for e in enfant.glob("GEO050K_HARM_*_S_*.*")
                            if e.suffix in {".qml", ".shp"}]
                temp = {"shp": [], "qml": []}
                for tuple_fichier in filtrage:
                    if tuple_fichier[1].endswith(".shp"):
                        temp["shp"].append(tuple_fichier)
                    else:
                        temp["qml"].append(tuple_fichier)
                retour.append(temp)
            elif enfant.is_dir():
                filtrage = [(SENTINEL, e) for e in enfant.glob("GEO050K_HARM_*_S_*.*")
                            if e.suffix in {".qml", ".shp"}]
                temp = {"shp": [], "qml": []}
                for tuple_fichier in filtrage:
                    if tuple_fichier[1].suffix == ".shp":
                        temp["shp"].append(tuple_fichier)
                    else:
                        temp["qml"].append(tuple_fichier)
                retour.append(temp)
        return retour


class WorkerTraitement(ABC):
    """Base des workers qui convertissent les notations d'un traitement."""

    def __init__(self, table_conversion):
        self.table_conversion = table_conversion

    def remplacement(self, notation):
        if pd.isna(notation):
            return notation
        if any(n in self.table_conversion.keys() for n in notation):
            return "".join(self.table_conversion.get(caractere, caractere) for caractere in notation)
        return notation

    @abstractmethod
    def executer(self, *args, **kwargs):
        """Lance le traitement concret du worker."""
        raise NotImplementedError



class WorkerTraitementAgnostique:

    def __init__(self, tuple_fichier, type_worker : TypeWorker,
                 table_conversion : dict,fonction: Callable[..., Any]):
        self.tuple_fichier = tuple_fichier
        self.type_worker = type_worker
        self.table_conversion = table_conversion
        self.fonction = fonction

    def remplacement(self, notation):
        if pd.isna(notation):
            return notation
        if any(n in self.table_conversion.keys() for n in notation):
            return "".join(self.table_conversion.get(caractere, caractere) for caractere in notation)
        return notation

    def executer(self, *args, **kwargs):
        adresse = adresse_fichier(self.tuple_fichier)
        WorkerLoging.debut(self.type_worker, adresse)
        try:
            return self.fonction(
                self.tuple_fichier,
                self.remplacement,
                *args,
                **kwargs
            )
        finally:
            WorkerLoging.fin(self.type_worker, adresse)

class WorkerSHP(WorkerTraitement):
    """Worker dédié à l'import d'un shapefile."""

    def __init__(self, tuple_fichier, table_conversion,fonction = None):
        super().__init__(table_conversion)
        self.tuple_fichier = tuple_fichier
        if fonction is None:
            self.fonction = traitements_shp
        else:
            self.fonction = fonction

    def executer(self, manager_db, code_dep, code_fichier):
        adresse = adresse_fichier(self.tuple_fichier)
        WorkerLoging.debut("SHP", adresse)
        try:
            return self.fonction(
                self.tuple_fichier,
                self.remplacement,
                manager_db,
                code_dep,
                code_fichier,
            )
        finally:
            WorkerLoging.fin("SHP", adresse)


class WorkerQML(WorkerTraitement):
    """Worker dédié à la transformation et à l'insertion d'un fichier QML."""

    def __init__(self, tuple_fichier, table_conversion,fonction = None):
        super().__init__(table_conversion)
        self.tuple_fichier = tuple_fichier
        if fonction is None:
            self.fonction = traitements_qml
        else:
            self.fonction = fonction


    def executer(self, manager_db, code_dep, code_fichier):
        adresse = adresse_fichier(self.tuple_fichier)
        WorkerLoging.debut("QML", adresse)
        try:
            return self.fonction(
                self.tuple_fichier,
                self.remplacement,
                code_dep,
                code_fichier,
                manager_db,
            )
        finally:
            WorkerLoging.fin("QML", adresse)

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
            self.engine = create_engine(self.url_sqlalchemy)
        return self.engine

    def get_raw_conn(self):
        return psycopg.connect(self.dsn_psycopg)

##### Partie téléchargement et insertion fichier#####

def generer_url(code_dep : str | int):
    """génère l'adresse à télécharger, ici le code du département à 3 chiffre
    complété par des 0 (i.e l'Ain sera  001)"""
    radical = "https://infoterre.brgm.fr/telechargements/BDCharm50/GEO050K_HARM_???.zip"
    return radical.replace("???", f"{code_dep:0>3}")

def telecharger_fichier(url, chemin: Path):
    """Télécharge la cible d'une url dans le dossier chemin."""
    chemin.mkdir(parents=True, exist_ok=True)
    return wget.download(url, out=chemin.as_posix())

def lecteur_zip(chemin)->list[Path]:
    """Parse l'archive zip à la recherche de"""
    archive = zipfile.ZipFile(chemin)
    #au final, je trouve plus simple de générer des objets Path depuis
    # un zipfile.ZipeFile qu'avec un zipfile.Path.
    shp_qml = [Path(a) for a in archive.namelist() if a.endswith((".shp",".qml"))]
    return [fichier for fichier in shp_qml if fichier.full_match("GEO050K_HARM_*_S_*.*")]

def inserer_fichiers(liste_fichier : Sequence[str], manager_db: ManagerDb):
    """Insère une séquence de nom de fichier dans la table s_fgeol.fichiers."""
    with manager_db.get_raw_conn() as conn:
        conn.autocommit = True
        curr = conn.cursor()
        curr.executemany(manager_db["insert_into_fichiers"], liste_fichier, returning=True)
        return [curr.fetchall()[0] for _ in curr.results()]

def processus_insertion(liste_fichier : list[Path], manager_db: ManagerDb):
    """Prépare les données avant d'insérer dans la table s_fgeol.fichiers le nom sans extension
    des fichiers trouvé par la reconnaissance de motif.
    la fonction retourne un dictionnaire nom : clé primaire nécessaire
    à la création d'une ConfigurationFichierData."""
    set_stem = {(fichier.stem,) for fichier in liste_fichier}
    retour = inserer_fichiers(set_stem,manager_db)
    return dict(retour)

def creation_configuration_fichier_data(nom_archive,code_dep,
                                        liste_fichier,
                                        dict_retour_sql)->list[ConfigurationFichierData]:
    """À partir d'une liste de fichier créer les ConfigurationFichierData
    possible avant de retourner le résultat du worker à l'Orchestrateur."""
    retour = []
    for fichier in liste_fichier:
        literal_fichier = "SHP" if fichier.suffix == ".shp" else "QML"
        retour.append(ConfigurationFichierData(archive = Path(nom_archive),
                                               fichier = fichier.as_posix(),
                                               code_dep = code_dep,
                                               type_fichier = literal_fichier,
                                               id_fichier = dict_retour_sql[fichier.stem]))
    return retour

def processus_telechargement(code_dep,chemin_repo,manager_db):
    url = generer_url(code_dep)
    adresse_archive = telecharger_fichier(url,chemin_repo)
    liste_fichier = lecteur_zip(adresse_archive)
    mapping_nom_id = processus_insertion(liste_fichier,manager_db)
    return creation_configuration_fichier_data(adresse_archive,code_dep,
                                                       liste_fichier,mapping_nom_id)

##### Partie transformation .shp #####
def timer(func):
    import time
    @wraps(func)
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args,**kwargs)
        print(f"{func.__name__} : {round(time.time() - start, 6)}\n")
        return result
    return wrapper

def remplissage_chapitrage_test():
    chapitrage = {}
    for i in range(1,91):
        if i not in {20,59,62,75,77,78}:
            chapitrage[format(i, "0>2")] = StatutProcess.ATTENTE
        elif i == 20:
            chapitrage.update({"2A": StatutProcess.ATTENTE, "2B": StatutProcess.ATTENTE})
        elif i == 59:
            chapitrage["059_062"] = StatutProcess.ATTENTE
        elif i == 75:
            chapitrage["075_077_078_091_092_093_094_095"] = StatutProcess.ATTENTE
        else:
            continue
    return chapitrage

def lecteur_shp(fichier: Path | str, code_dep: str, id_fichier: int):
    gdf = gpd.read_file(fichier, encoding="ISO-8859-1")
    gdf["id_fichier"] = id_fichier
    if len(code_dep) == 3 and code_dep.startswith("0"):
        code_dep = code_dep.removeprefix("0")
    gdf["insee_dep"] = code_dep
    gdf = gdf.rename_geometry("geom")
    return gdf

def creation_id_descr_temporaire(gdf):
    """Création d'un identifiant unique "custom"
    car aucun identifiant n'est unique pour une description donnée.
    Y compris le champ CODE_LEG pourtant utilisé pour la légende
    cartographique."""
    gdf["id_descr_temporaire"] = gdf.groupby(["CARTE", "CODE", "CODE_LEG",
                                              "NOTATION", "DESCR"],
                                             sort=False, dropna=False).ngroup()
    return gdf

def split_shp(gdf: gpd.GeoDataFrame):
    formations = gdf[["MI_PRINX", "insee_dep", "id_fichier", "id_descr_temporaire", "geom"]]
    formations["MI_PRINX"] = np.int32(formations["MI_PRINX"])
    conversion = (gdf.drop(["MI_PRINX", "geom", "insee_dep", "id_fichier"], axis=1)
                  .drop_duplicates(subset=["id_descr_temporaire"]))
    return formations, conversion

def remplacement_test(notation, table_conversion):
    """Fonction qui n'a pour but que de tester la mécanique de remplacement.
    Ce n'est pas un code à mettre en production"""
    if pd.isna(notation):
        return notation
    if any(n in table_conversion.keys() for n in notation):  #on vérifie qu'il y a bien au moins 1 caractère à changer
        retour = ""
        for n in notation:
            retour += table_conversion.get(n, n)
        return retour
    else:
        return notation

def modification_descr(df, remplacement):
    df["NOTATION"] = df["NOTATION"].apply(remplacement)
    return df

def get_sequence_id_descr(manager_db: ManagerDb,df):
    """À partir d'un DataFrame, demande une séquence de n éléments
     correspondant au n prochaine valeurs générée pour le champ id_description."""

    raw_conn = manager_db.get_raw_conn()
    curseur = raw_conn.execute(manager_db["select_sequence_id_description"],(len(df),))
    return [row[0] for row in curseur.fetchall()]

def insertion_descr(manager_db: ManagerDb, df : pd.DataFrame)->pd.DataFrame:
    """Insère les données de descriptions des formations en deux temps,
    d'abord, demande la prochaine séquence de n éléments dans la séquence définissant le
    champ SERIAL d'id_description, réalise une table de conversion entre
    l'identifiant temporaire et la clé primaire définitive,
    puis exécute l'insertion dans la table définitive.
    de cette manière, on est sûr d'avoir le bon nombre de stocker la donnée
    sans doublon de géométrie, ni pertes de données.
    """
    id_descr = get_sequence_id_descr(manager_db,df)
    mapping = dict(zip(df["id_descr_temporaire"].tolist(), id_descr))
    df["id_description"] = df["id_descr_temporaire"].map(dict(mapping))
    engine = manager_db.get_engine()
    (df.drop("id_descr_temporaire",axis=1)
     .rename(columns={col : col.lower() for col in df.columns})
     .to_sql("descriptions",engine,if_exists="append",
                                          index=False,schema="s_fgeol"))
    return df[["id_descr_temporaire","id_description"]]

def remplir_id_descr(gdf : gpd.GeoDataFrame, table_conversion : pd.DataFrame):
    gdf = gdf.merge(table_conversion,on="id_descr_temporaire")
    return gdf[["MI_PRINX", 'id_fichier', "insee_dep", "id_description", "geom"]]

def insertion_formations(gdf: gpd.GeoDataFrame, manager_db: ManagerDb):
    gdf.to_postgis("formations", manager_db.get_engine(), schema="s_fgeol", if_exists="append")
    return len(gdf)



def traitements_shp(tuple_fichier, remplacement, manager_db, code_dep, code_fichier):
    adresse = adresse_fichier(tuple_fichier)
    donnees_brut = lecteur_shp(adresse, code_dep, code_fichier)
    WorkerLoging.longueur_geodataframe(adresse, len(donnees_brut))
    donnees_identifiees = creation_id_descr_temporaire(donnees_brut)
    formations, conversion = split_shp(donnees_identifiees)
    notations_utf_8 = modification_descr(conversion, remplacement)
    table_conversion = insertion_descr(manager_db, notations_utf_8)
    formations_completees = remplir_id_descr(formations, table_conversion)
    nombre_insere = insertion_formations(formations_completees, manager_db)
    WorkerLoging.entites_inserees(adresse, nombre_insere)

def traitement_shp_debug(tuple_fichier, remplacement, manager_db, code_dep, code_fichier):
    adresse = adresse_fichier(tuple_fichier)
    donnees_brut = timer(lecteur_shp)(adresse, code_dep, code_fichier)
    WorkerLoging.longueur_geodataframe(adresse, len(donnees_brut))
    donnees_identifiees = timer(creation_id_descr_temporaire)(donnees_brut)
    formations, conversion = timer(split_shp)(donnees_identifiees)
    notations_utf_8 = timer(modification_descr)(conversion, remplacement)
    table_conversion = timer(insertion_descr)(manager_db, notations_utf_8)
    formations_completees = timer(remplir_id_descr)(formations, table_conversion)
    nombre_insere = timer(insertion_formations)(formations_completees, manager_db)
    WorkerLoging.entites_inserees(adresse, nombre_insere)

##### Partie transformation .qml #####
def lecture_qml_from_qml(fichier_qml):
    return etree.parse(fichier_qml)


def lecture_qml_from_zip(archive_zip, fichier_qml):
    with zipfile.ZipFile(archive_zip) as archive:
        with archive.open(fichier_qml) as f:
            return etree.parse(f)


def modification_qml(brut, remplacement):
    for element in brut.iter():
        if element.tag == 'rule':
            attributs = element.attrib
            etiquette = attributs.get("label", None)
            if etiquette is not None:
                notation, description = etiquette.split(",", maxsplit=1)
                nouvelle = remplacement(notation)
                attributs["label"] = ",".join((nouvelle, description))
    return etree.tostring(brut, encoding="utf-8", xml_declaration=False)


def inserer_qml(qml_bytes: bytes, manager_db: ManagerDb, code_dep, id_fichier):
    if len(code_dep) == 3 and code_dep.startswith("0"):
        code_dep = code_dep.removeprefix("0")
    data = (code_dep, qml_bytes, id_fichier)
    with manager_db.get_raw_conn() as raw_conn:
        raw_conn.execute(sql.SQL(manager_db["insert_into_styles"]), data)
        raw_conn.commit()


def traitements_qml(tuple_fichier, remplacement, manager_db,
    code_dep, code_fichier):
    if tuple_fichier[0] != SENTINEL:
        fichier_zip, fichier_qml = tuple_fichier
        etree_brut = lecture_qml_from_zip(fichier_zip, fichier_qml)
    else:
        _, fichier_qml = tuple_fichier
        etree_brut = lecture_qml_from_qml(fichier_qml)

    byte_qml = modification_qml(etree_brut, remplacement)
    inserer_qml(byte_qml, manager_db, code_dep, code_fichier)

def traitements_qml_debug(tuple_fichier, remplacement, manager_db,
    code_dep, code_fichier):
    if tuple_fichier[0] != SENTINEL:
        fichier_zip, fichier_qml = tuple_fichier
        etree_brut = timer(lecture_qml_from_zip)(fichier_zip, fichier_qml)
    else:
        _, fichier_qml = tuple_fichier
        etree_brut = timer(lecture_qml_from_qml)(fichier_qml)

    byte_qml = timer(modification_qml)(etree_brut, remplacement)
    timer(inserer_qml)(byte_qml, manager_db, code_dep, code_fichier)


