"""
lit l'ods et recréé le json
"""
from pathlib import Path
import json
import pandas as pd

source = Path(r"../../data/table_conversion_iso_vers_utf_8.ods")
df = pd.read_excel(source, header=1, usecols=["Conversion", "Cible"]).dropna()
#le caractère dans le texte original, la séquence unicode qui correspond si on utilise BRGM_NOT
data = {k.strip('"'): v.strip('"') for k, v in zip(df["Conversion"], df["Cible"])}
(source.parent / "conversion_iso_859_1_utf_8.json").write_text(
    json.dumps(data, ensure_ascii=False, indent=4), encoding="utf-8")
