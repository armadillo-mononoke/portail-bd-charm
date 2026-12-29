"""teste si la fonction de création de OrchestrateurEntree.chapitrage
couvre bien tous les fichiers, en comparant à
une copie de https://data.cquest.org/brgm/bd_charm_50/2019/
(sans la première ligne qui correspond au readme"""
import re
from etl.modules import remplissage_chapitrage_test
COMPARAISON = r"A:\portail_bd_charm\data\table_fichiers.txt"
with open(COMPARAISON) as f:
    brut = [l.strip("\n") for l in f.readlines() if l.strip("\n")]
    liste_de_liste = [re.compile(r"\s+").split(b) for b in brut]
    ensemble = set()
    for config in liste_de_liste:
        #d'abord, on obtient tous les codes contenu dans le txt sans l'extension .zip
        code = config[0].split(".")[0]
        #on retire la partie du radical qui gène :
        if code not in{ "GEO050K_HARM_059_062","GEO050K_HARM_075_077_078_091_092_093_094_095"}:
            code = code.removeprefix("GEO050K_HARM_0")
        else:
            code = code.removeprefix("GEO050K_HARM_")
        ensemble.add(code)
test = remplissage_chapitrage_test()

try:
    assert test.keys() == ensemble
except AssertionError as e:
    for cle in test.keys():
        if cle not in ensemble:
            print(f"{cle} pas dans ensemble")
    if ensemble - test.keys():
        print(f"le dictionnaire ne couvre pas ces clés : {ensemble-test.keys()}")
    raise e



