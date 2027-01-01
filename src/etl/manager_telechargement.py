from concurrent.futures import ThreadPoolExecutor
from etl.worker_logging import WorkerLoging
from typing import Callable, Any
from etl.modules import processus_telechargement,processus_test

class ManagerTelechargement:
    def __init__(self,nombre_worker):
        self.liste_ids = []
        self.nombre_worker = nombre_worker
        self.generation_liste_ids()
        self.pool = ThreadPoolExecutor(
            max_workers=self.nombre_worker
        )

    def generation_liste_ids(self):
        interdictions = {20, 59, 62, 75, 77, 78}
        for i in range(1,91):
            if i not in interdictions:
                self.liste_ids.append(format(i,"0>2")) #'01','02','03',...
            elif i == 20:
                self.liste_ids.extend(['2A','2B'])
            elif i == 59:
                self.liste_ids.append("059_062")
            elif i == 75:
                self.liste_ids.append("075_077_078_091_092_093_094_095")
            else:
                continue

    def get_prochains_departements(self)->list[str]:
        """Méthode pour extraire le prochain ensemble
        de département à traiter, basé sur self.nombre_worker
        met à jour self.liste_ids"""
        tranche = min(len(self.liste_ids),self.nombre_worker)
        retour = self.liste_ids[:tranche]
        self.liste_ids = self.liste_ids[tranche:]
        return retour

    @staticmethod
    def get_worker_production():
        return  WorkerTelechargement(processus_telechargement)

    @staticmethod
    def get_worker_test():
        return  WorkerTelechargement(processus_test)

    def soumettre_worker(self, worker, *args, **kwargs):
        return self.pool.submit(worker.executer, *args, **kwargs)

    @classmethod
    def pour_test(cls):
        instance = cls(1)
        worker = cls.get_worker_test()
        return instance, worker

    @classmethod
    def pour_prod(cls,nombre_worker):
        instance = cls(nombre_worker)
        worker = cls.get_worker_production()
        return instance, worker



class WorkerTelechargement:
    """Classe qui exécute la logique de création de ConfigurationFichierData
    pour le test et la production, d'où le fait de devoir passer une fonction"""

    def __init__(self, fonction: Callable[..., Any]):
        self.fonction = fonction
        self.type_worker = "TÉLÉCHARGEMENT"  # attribut utile seulement pour les logs

    def executer(self, /, **kwargs):
        if not kwargs["dossier"]:
            raise AttributeError(f"La méthode exécuter de {self.__class__.__name__} nécessite un paramètre dossier")
        else:
            dossier = kwargs["dossier"]
        if not kwargs["manager_db"]:
            raise AttributeError(f"La méthode exécuter de {self.__class__.__name__} nécessite un paramètre manager_db")
        if self.fonction == processus_telechargement and not kwargs.get("code_dep"):
            raise AttributeError(f"La méthode exécuter de {self.__class__.__name__} nécessite un paramètre code_dep"
                                 " quand elle est appelée avec processus_telechargement.")
        WorkerLoging.debut(self.type_worker,dossier)
        try:
            return self.fonction(
                **kwargs
            )
        finally:
            WorkerLoging.fin(self.type_worker, dossier)


if __name__ == "__main__":
    foo = ManagerTelechargement(5)
    while foo.liste_ids:
        print(foo.get_prochains_departements())
        print(foo.liste_ids)