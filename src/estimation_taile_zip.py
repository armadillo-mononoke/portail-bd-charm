import re
from statistics import mean, median

with open(r"A:\portail_bd_charm\data\table_fichiers.txt") as f:
    brut = [l.strip("\n") for l in f.readlines() if l.strip("\n")]
    liste_de_liste = [re.compile(r"\s+").split(b) for b in brut]
    ensemble = []
    for fichier in liste_de_liste:
        taille = int(fichier[-1])
        ensemble.append(taille)
    print(f"Poids median : {round(median(ensemble)/ 1_048_576,2)} Mio.")
    print(liste_de_liste)