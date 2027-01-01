import atexit
import os
from datetime import datetime
import logging
from logging.handlers import QueueListener, QueueHandler
from pathlib import Path
from queue import Queue
from threading import Lock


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
