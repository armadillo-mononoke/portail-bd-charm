# Tests unitaires

Les tests du projet sont écrits avec `pytest` et regroupés dans ce dossier.

## Lancer les tests

Depuis la racine du dépôt :

```powershell
uv run pytest
```

Sans `uv`, après avoir installé les dépendances du projet :

```powershell
python -m pytest
```

## Organisation

- `test_*.py` : fichiers de tests détectés automatiquement par pytest.
- `conftest.py` : fixtures partagées entre les tests.

Les chemins d'import Python sont configurés dans `pyproject.toml` pour permettre l'import des modules situés dans `src/`.
