# Démarrage de l'équipe (document interne, à supprimer avant le rendu)

## 1. Mini-réunion (15 minutes)

- Choisir qui prend les parties A, B et C.
- Nommer le responsable du groupe (il enverra le rendu depuis son mail personnel).
- Lire ensemble `CONTRAT.md` et le valider (ou le modifier ensemble).

## 2. Mettre le kit sur GitHub

1. Une personne crée un dépôt GitHub **privé** et y ajoute les deux autres comme collaborateurs.
2. Elle y dépose le contenu de ce dossier et fait le premier commit : `Ajout du kit de démarrage`.
3. Les deux autres clonent le dépôt (`git clone …`, ou « Clone repository » dans GitHub Desktop).
4. Chacun installe les bibliothèques : `pip install -r requirements.txt`.

## 3. Par quoi chacun commence

| Partie | À faire en premier | Ensuite |
|---|---|---|
| A | `fraude/transaction.py` (la classe `Transaction`) | Le chargeur, la version « avant » des détecteurs (`detecteurs/detecteur_unique.py`), puis le générateur ; en v2, détecteur de lieu |
| B | `fraude/detecteurs/base.py` (`Detecteur` et `Signal`) | `score.py`, `alerte.py`, puis `pipeline.py` (définitif au 10/11) ; en v2, détecteurs horaire et statistique |
| C | `docs/scenarios_fraude.md` (la liste des fraudes) | `evaluation.py`, `rapports/` (console, puis export CSV), puis `main.py` |

Tant que le générateur n'est pas prêt, tout le monde travaille avec `data/exemple.csv`.

## 4. Les jalons

| Date | Jalon |
|---|---|
| 10/11 | La v1 tourne de bout en bout avec ses tests ; le pipeline est définitif ; étiquette `v1` |
| 20/11 | La v2 est complète et les 3 avant/après sont faits ; étiquette `v2` |
| 26/11 | Documentation terminée et test sur un ordinateur neuf |
| 29/11 | Envoi au prof (date limite : 30/11) |

## 5. Les règles du quotidien

- Avant de travailler : `git pull`. Après chaque étape qui marche : commit avec un message clair, puis `git push`.
- Chacun écrit les tests de son code dans `tests/`, et `pytest` doit rester au vert.
- Les versions « avant » des avant/après sont **committées telles quelles** avant d'être améliorées.
- Toute modification de `CONTRAT.md` se décide à trois.
