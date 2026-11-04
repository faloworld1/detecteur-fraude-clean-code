# Contrat entre les parties

Ce fichier dit **comment les trois parties s'emboîtent**. Tant que chacun respecte ce contrat, chacun peut coder sa partie sans attendre les autres.
Toute modification de ce contrat se décide à trois, puis se commite avec un message clair.

---

## 1. Organisation des fichiers

```
projet_fraude/
├── README.md                  ← présentation pour le prof (A et C)
├── CONTRAT.md                 ← ce fichier
├── DEMARRAGE_EQUIPE.md        ← guide interne de démarrage (à supprimer avant le rendu)
├── pytest.ini                 ← réglages de pytest (lancer `pytest` depuis la racine)
├── config.json                ← tous les réglages
├── requirements.txt           ← bibliothèques obligatoires
├── requirements-bonus.txt     ← bibliothèques des bonus
├── main.py                    ← point de lancement (C)
├── data/
│   ├── exemple.csv            ← petit fichier écrit à la main, pour développer
│   └── transactions.csv       ← vrai fichier, produit par le générateur (A)
├── docs/
│   └── scenarios_fraude.md    ← liste des types de fraudes (C, à écrire en premier)
├── fraude/
│   ├── transaction.py         ← A
│   ├── generateur.py          ← A
│   ├── chargeur.py            ← A
│   ├── pipeline.py            ← B
│   ├── score.py               ← B
│   ├── alerte.py              ← B
│   ├── evaluation.py          ← C
│   ├── menu_demo.py           ← C
│   ├── detecteurs/
│   │   ├── base.py            ← B (classe mère Detecteur + Signal)
│   │   ├── seuil.py           ← A
│   │   ├── frequence.py       ← A
│   │   ├── horaire.py         ← B
│   │   ├── lieu.py            ← A
│   │   └── statistique.py     ← B
│   └── rapports/
│       ├── base.py            ← C (classe mère Rapport)
│       ├── console.py         ← C
│       └── export_csv.py      ← C (RapportCSV)
└── tests/
    ├── test_donnees.py        ← A
    ├── test_detecteurs.py     ← A (seuil, fréquence, lieu)
    ├── test_pipeline.py       ← B (pipeline, score, horaire, statistique)
    ├── test_evaluation.py     ← C
    └── test_menu.py           ← C
```

---

## 2. Le fichier de paiements (CSV)

Séparateur : virgule. Première ligne : les noms de colonnes. Encodage : UTF-8.

| Colonne | Type | Format | Exemple |
|---|---|---|---|
| `id_transaction` | texte | unique dans le fichier | `T00042` |
| `client` | texte | prénom fictif | `Camille` |
| `montant` | nombre | en euros, point décimal | `14.50` |
| `date_heure` | date et heure | `AAAA-MM-JJ HH:MM` | `2026-09-04 20:10` |
| `ville` | texte | | `Paris` |
| `pays` | texte | | `France` |
| `est_fraude` | texte | `oui` ou `non` | `non` |

Règles :
- Le fichier n'est **pas forcément trié** par date : c'est le pipeline qui reconstruit l'ordre chronologique.
- La colonne `est_fraude` est **la réponse secrète** : seule l'évaluation (Partie C) la lit. Les détecteurs et le pipeline ne la voient jamais.
- La colonne `ville` sert à l'affichage (et au menu de démo) ; les détecteurs v1/v2 utilisent le **pays**.

---

## 3. `Transaction` (Partie A, fichier `fraude/transaction.py`)

Une dataclass **gelée** (immuable) :

```python
@dataclass(frozen=True)
class Transaction:
    id_transaction: str
    client: str
    montant: float
    date_heure: datetime
    ville: str
    pays: str
```

Elle **ne contient pas** l'étiquette « fraude ».

---

## 4. Le chargeur (Partie A, fichier `fraude/chargeur.py`)

```python
class ChargeurCSV:
    def charger(self, chemin: str) -> tuple[list[Transaction], dict[str, bool]]:
        ...
```

- Renvoie **deux choses séparées** : la liste des transactions, et le dictionnaire des étiquettes `{id_transaction: True si fraude, False sinon}`.
- Fichier absent : lève `FileNotFoundError` avec un message clair (indiquant le chemin).
- Ligne mal formée : la ligne est ignorée, avec un avertissement qui indique son numéro ; le reste du fichier est chargé.

---

## 5. Le générateur (Partie A, fichier `fraude/generateur.py`)

```python
class GenerateurDonnees:
    def __init__(self, config: dict): ...
    def generer(self, chemin_sortie: str) -> None: ...
```

- Lit ses réglages dans la section `"generateur"` de `config.json` (graine, nombre de clients, de paiements, de fraudes, période).
- Produit un fichier au format de la section 2.
- **Même graine = exactement le même fichier.**
- Applique les types de fraudes décrits dans `docs/scenarios_fraude.md` (écrit par la Partie C).
- Contient la cliente vedette **Camille** : CROUS le midi, Uber le vendredi soir, Vinted le week-end, Spotify, abonnement de transport mensuel.

---

## 6. Le contrat des détecteurs (Partie B définit, Parties A et B implémentent)

Fichier `fraude/detecteurs/base.py` :

```python
@dataclass(frozen=True)
class Signal:
    declenche: bool     # True si le détecteur « lève la main »
    poids: float        # entre 0 et 1, lu dans config.json ; 0.0 si non déclenché
    raison: str         # une phrase courte, ex. "pays jamais visité par le client" ; "" si non déclenché


class Detecteur(ABC):
    @abstractmethod
    def analyser(self, transaction: Transaction, historique: list[Transaction]) -> Signal:
        """Indique si la transaction est suspecte pour ce détecteur."""
```

Règles :
- `historique` = les paiements **du même client**, **strictement antérieurs** à la transaction, **triés du plus ancien au plus récent**. Jamais de paiement futur.
- Un détecteur **ne modifie jamais** `transaction` ni `historique`.
- Un détecteur fondé sur les habitudes (horaire, lieu, statistique) qui n'a pas assez d'historique renvoie `Signal(False, 0.0, "historique insuffisant")`.
- Les paramètres d'un détecteur (seuil, poids…) sont reçus dans son constructeur ; leurs valeurs viennent de la section `"detecteurs"` de `config.json`.

Les détecteurs prévus :

| Classe | Fichier | Partie | Version | Règle |
|---|---|---|---|---|
| `DetecteurSeuil` | `seuil.py` | A | v1 | montant **strictement supérieur** au seuil |
| `DetecteurFrequence` | `frequence.py` | A | v1 | en comptant ce paiement, plus de `nombre_max` paiements du client dans les `fenetre_minutes` précédentes |
| `DetecteurHoraire` | `horaire.py` | B | v2 | heure inhabituelle pour ce client (règle exacte choisie par B et documentée) |
| `DetecteurLieu` | `lieu.py` | A | v2 | pays absent de l'historique du client |
| `DetecteurStatistique` | `statistique.py` | B | v2 | montant à plus de `ecarts_types_max` écarts-types de la moyenne du client |

Les deux avant/après qui touchent les détecteurs :
- **Partie A (ouvert/fermé)** — *Avant* : une seule classe `Detecteur` dans `detecteurs/detecteur_unique.py`, qui choisit son comportement avec des `if/elif` selon son type, mais qui respecte déjà la méthode `analyser(transaction, historique) -> Signal`. *Après* : une classe par détecteur, qui hérite de la classe mère ; `detecteur_unique.py` est supprimé.
- **Partie B (DRY)** — *Avant* : la vérification « au moins 5 paiements d'historique » est copiée dans horaire (B), lieu (A) et statistique (B), avec le 5 écrit en dur. *Après* : une seule méthode `historique_suffisant` dans une classe commune `DetecteurHabitudes` (fichier `detecteurs/habitudes.py`), avec le minimum lu dans `config.json` (`"historique_minimum"`). À faire en accord avec la Partie A, qui écrit le détecteur de lieu.

---

## 7. Le score et l'alerte (Partie B)

`fraude/score.py` :

```python
class ScoreRisque:
    def __init__(self, seuil_alerte: float): ...

    def calculer(self, signaux: list[Signal]) -> float:
        """Somme des poids des signaux déclenchés, plafonnée à 1."""

    def est_alerte(self, score: float) -> bool:
        """Vrai si le score atteint le seuil d'alerte (score >= seuil_alerte)."""
```

- Le score est un **indice de risque**, pas une probabilité de fraude.
- **Règle de déclenchement** : un paiement devient une alerte quand son score est **supérieur ou égal** à `"seuil_alerte"` (0,5 au départ, dans `config.json`). Exemple avec les poids de départ : un pays jamais visité seul (0,4) ne suffit pas ; un pays jamais visité à 3 h du matin (0,4 + 0,3 = 0,7) déclenche une alerte.
- Le seuil d'alerte et les poids se choisissent ensemble, à partir du bon sens, **jamais pour attraper exactement les fraudes de la liste**.

`fraude/alerte.py` :

```python
@dataclass(frozen=True)
class Alerte:
    transaction: Transaction
    signaux: tuple[Signal, ...]   # seulement les signaux déclenchés
    score: float
    explication: str              # les raisons jointes par " + "
```

**Une seule alerte par transaction**, qui regroupe toutes ses raisons. Pas d'alerte si le score n'atteint pas le seuil d'alerte.

---

## 8. Le pipeline (Partie B, fichier `fraude/pipeline.py`)

```python
class Pipeline:
    def __init__(self, detecteurs: list[Detecteur], score: ScoreRisque): ...

    def analyser_tout(self, transactions: list[Transaction]) -> list[Alerte]:
        """Construit l'historique de chaque transaction et renvoie toutes les alertes."""

    def analyser_transaction(self, transaction: Transaction,
                             historique: list[Transaction]) -> Alerte | None:
        """Analyse une seule transaction (utilisé aussi par le menu de démo).
        Renvoie une Alerte si ScoreRisque.est_alerte(score), sinon None."""
```

- Le pipeline **ne connaît aucun détecteur concret** : il appelle `analyser` sur chacun.
- Le pipeline **ne connaît pas la valeur du seuil d'alerte** : il demande à `ScoreRisque` (`est_alerte`).
- **Après le tag `v1`, `pipeline.py` ne doit plus être modifié** : `git diff v1 v2 -- fraude/pipeline.py` doit être vide.

---

## 9. L'évaluation (Partie C, fichier `fraude/evaluation.py`)

```python
@dataclass(frozen=True)
class Metriques:
    trouvees: int          # fraudes qui ont une alerte
    total_fraudes: int
    total_alertes: int
    # propriétés calculées : manquees, fausses_alertes, precision, rappel
    # precision et rappel valent 0.0 quand le dénominateur vaut 0


class Evaluateur:
    def evaluer(self, alertes: list[Alerte], etiquettes: dict[str, bool]) -> Metriques: ...
```

C'est la **seule** classe qui lit les étiquettes.

---

## 10. Les rapports (Partie C, dossier `fraude/rapports/`)

```python
class Rapport(ABC):
    @abstractmethod
    def ecrire(self, alertes: list[Alerte], metriques: Metriques) -> None: ...
```

- `RapportConsole` : texte simple, sans bibliothèque externe (version de base obligatoire).
- `RapportCSV` (fichier `export_csv.py`) : écrit les alertes dans le fichier indiqué par `"fichiers" > "alertes"` de `config.json` (colonnes : id_transaction, client, montant, date_heure, ville, pays, score, explication). Utile pour le bonus Scala.
- Bonus : `RapportRich` (couleurs), `RapportHTML`.

---

## 11. Le lancement (Partie C, fichier `main.py`)

```
python main.py --fichier data/transactions.csv --version v1
python main.py --fichier data/transactions.csv --version v2
python main.py --demo
python main.py --generer          # produit data/transactions.csv avec le générateur
```

`main.py` lit `config.json`, construit les détecteurs listés dans `"detecteurs_par_version"`, puis lance le pipeline, l'évaluation et le rapport.
Le menu de démo utilise la section `"demo"` de `config.json` et appelle `Pipeline.analyser_transaction` avec l'historique de Camille.

**Date du paiement de démo** : le public choisit le montant, l'heure et le lieu, mais pas le jour. Le paiement est daté du jour fixé dans `"demo" > "date"` (le 01/12/2026, un mardi), à l'heure choisie. Cette date doit toujours être **postérieure à la fin de la période du générateur** (`"generateur" > "date_fin"`, le 30/11/2026) : ainsi, tout l'historique de Camille est antérieur, et le test des 27 combinaisons donne toujours le même résultat.

---

## 12. Conventions communes

- **Langue** : tout le code en français (noms, docstrings, messages), sans accents dans les noms Python.
- **Noms** : `snake_case` pour variables et fonctions, `CamelCase` pour les classes, `MAJUSCULES` pour les constantes.
- **Docstrings** sur toutes les classes et méthodes publiques.
- **Tests** : fichiers `tests/test_*.py`, fonctions `test_*`, lancés avec `pytest` depuis la racine du projet.
- **Commits** : un verbe et ce qui a été fait (`Ajout du détecteur de lieu`). Avant/après : `Avant : …` puis `Après : …`. Jamais une correction de bug dans le même commit qu'une amélioration.
- **Étiquettes Git** : `v1` le 10/11, quand la v1 tourne avec ses tests (le pipeline est alors définitif) ; `v2` le 20/11, quand la v2 et les 3 avant/après sont terminés.
- **Aucune valeur métier en dur** : seuils, poids, minimums et choix du menu viennent de `config.json`.

---

## 13. Qui fournit quoi à qui

| Ce qui est fourni | Par | À | Quand |
|---|---|---|---|
| `docs/scenarios_fraude.md` | C | A | avant d'écrire le générateur |
| `Detecteur` et `Signal` (`detecteurs/base.py`) | B | A | en tout premier |
| `Transaction` | A | B et C | en tout premier |
| `ChargeurCSV` | A | C (`main.py`) | dès que possible ; en attendant, utiliser `data/exemple.csv` |
| `Pipeline`, `Alerte`, `ScoreRisque` | B | C | dès que possible ; le pipeline est définitif au 10/11 |
| `data/transactions.csv` (généré) | A | B et C | remplace `data/exemple.csv` quand il est prêt |

---

## Diagramme de classes (brouillon d'UML)

GitHub affiche ce schéma automatiquement.

```mermaid
classDiagram
    class Transaction {
        +str id_transaction
        +str client
        +float montant
        +datetime date_heure
        +str ville
        +str pays
    }
    class Signal {
        +bool declenche
        +float poids
        +str raison
    }
    class Detecteur {
        <<abstract>>
        +analyser(transaction, historique) Signal
    }
    class Pipeline {
        +analyser_tout(transactions) list~Alerte~
        +analyser_transaction(transaction, historique) Alerte
    }
    class Alerte {
        +Transaction transaction
        +float score
        +str explication
    }
    class Rapport {
        <<abstract>>
        +ecrire(alertes, metriques)
    }
    Detecteur <|-- DetecteurSeuil
    Detecteur <|-- DetecteurFrequence
    Detecteur <|-- DetecteurHoraire
    Detecteur <|-- DetecteurLieu
    Detecteur <|-- DetecteurStatistique
    Pipeline o-- Detecteur : contient
    Pipeline --> ScoreRisque : utilise
    Pipeline ..> Alerte : produit
    Alerte --> Transaction
    Alerte --> Signal
    Detecteur ..> Signal : renvoie
    Rapport <|-- RapportConsole
    Rapport <|-- RapportCSV
    Evaluateur ..> Metriques : produit
    ChargeurCSV ..> Transaction : produit
```

---

## Les jalons

| Date | Jalon |
|---|---|
| 10/11 | La v1 tourne de bout en bout avec ses tests ; le pipeline est définitif ; étiquette `v1` |
| 20/11 | La v2 est complète et les 3 avant/après sont faits ; étiquette `v2` |
| 26/11 | Documentation terminée et test sur un ordinateur neuf |
| 29/11 | Envoi au prof (date limite : 30/11) |
