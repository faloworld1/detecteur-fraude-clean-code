# Conception des données et des détecteurs à règles (Partie A)

## Diagramme UML

```mermaid
classDiagram
    class Transaction {
        <<dataclass gelée>>
        +str id_transaction
        +str client
        +float montant
        +datetime date_heure
        +str ville
        +str pays
    }

    class ProfilClient {
        <<dataclass gelée>>
        +str nom
        +str ville
        +float montant_moyen
        +tuple heures_habituelles
    }

    class ChargeurCSV {
        +charger(chemin) tuple
    }

    class GenerateurDonnees {
        +generer(chemin_sortie)
    }

    ChargeurCSV ..> Transaction : crée
    GenerateurDonnees ..> Transaction : crée
    GenerateurDonnees *-- ProfilClient : utilise
    GenerateurDonnees ..> ChargeurCSV : réutilise le format de date
```

Les détecteurs `DetecteurSeuil`, `DetecteurFrequence` et `DetecteurLieu` figurent dans le diagramme de la Partie B.

## Responsabilités

- `Transaction` représente un paiement : identifiant, client, montant, date et heure, ville et pays. C'est une dataclass gelée : un paiement ne peut plus être modifié après sa création.
- `ChargeurCSV` lit un fichier de paiements et renvoie deux résultats séparés : la liste des `Transaction` et le dictionnaire des étiquettes (`id_transaction` → fraude ou non).
- `GenerateurDonnees` fabrique le fichier `data/transactions.csv` : les paiements normaux, des achats honnêtes inhabituels et les 20 fraudes décrites dans `docs/scenarios_fraude.md`.
- `ProfilClient` décrit les habitudes d'un client fictif (ville, montant moyen, heures habituelles), à partir desquelles le générateur invente ses paiements.
- `DetecteurSeuil` signale un montant strictement supérieur au seuil configuré.
- `DetecteurFrequence` signale un client qui fait plus de paiements que le maximum autorisé dans une courte fenêtre de temps.
- `DetecteurLieu` signale un paiement fait dans un pays où le client n'a jamais payé.

## Relations avec les autres parties

- `DetecteurSeuil` et `DetecteurFrequence` héritent de la classe abstraite `Detecteur` (Partie B) ; `DetecteurLieu` hérite de `DetecteurHabitudes` (Partie B). Tous renvoient un `Signal`.
- Les paiements renvoyés par le chargeur vont au `Pipeline` (Partie B) ; les étiquettes vont uniquement à l'`Evaluateur` (Partie C).
- `main.py` (Partie C) construit mes détecteurs à partir de `config.json`, grâce au dictionnaire `FABRIQUES_DETECTEURS`.

## Décisions de conception

- **Des paiements immuables** : `Transaction` est gelée, pour qu'aucun détecteur ne puisse fausser les données en les modifiant.
- **La réponse secrète mise à part** : l'étiquette « fraude » ne fait pas partie de `Transaction`. Le chargeur la sépare dès la lecture, pour que les détecteurs ne puissent jamais la connaître.
- **Une erreur claire plutôt qu'un plantage** : un fichier absent ou sans les bonnes colonnes provoque une erreur explicite ; une ligne mal formée est ignorée avec un avertissement qui donne son numéro, et le reste du fichier est chargé.
- **Des données reproductibles** : le générateur utilise une graine fixe, réglée avec tous ses paramètres dans la section `"generateur"` de `config.json`. Chaque génération produit exactement le même fichier.
- **Un seul rôle par client** : chaque client fictif est soit l'auteur d'un achat honnête inhabituel, soit la victime d'un seul type de fraude. Une victime de fraude à l'étranger n'a ainsi jamais payé dans ce pays.
- **Des fraudes définies avant les détecteurs** : les scénarios ont été écrits par la Partie C, avant les détecteurs, pour ne pas régler les détecteurs sur les fraudes à trouver. Les achats honnêtes inhabituels provoquent volontairement de vraies fausses alertes.
- **Des identifiants attribués à la fin** : les paiements sont triés par date, puis numérotés `T00001`, `T00002`…, ce qui rend le fichier lisible et stable.
- **Une classe par détecteur** : ajouter un détecteur revient à créer une classe, sans modifier ceux qui existent ni le pipeline (principe ouvert/fermé). C'est l'objet de l'avant/après de la Partie A : la première version était une seule classe qui choisissait sa règle avec des `if/elif`.
- **Des règles explicites et testées** : le seuil est strictement supérieur (1 000 € pile ne déclenche pas) ; la fréquence compte le paiement analysé en plus des paiements récents.
- **Pas de répétition** : `DetecteurLieu` réutilise la vérification commune de l'historique de `DetecteurHabitudes`, et vérifie son poids dès sa création avec `valider_poids`.

## Limites connues

- Les règles des détecteurs ont été fixées sans connaître les fraudes. Le détecteur de fréquence ne repère donc pas les rafales de la liste (4 achats en moins de 20 minutes), car sa règle demande plus de 4 paiements en 10 minutes. Nous n'avons pas modifié ce réglage après coup.
- Les fraudes de type E imitent parfaitement les habitudes du client : aucun détecteur ne peut les repérer, ce qui est voulu.

## Vérifications automatisées

`tests/test_donnees.py` vérifie l'immuabilité de `Transaction`, la lecture et la conversion du fichier d'exemple, les erreurs (fichier absent, colonnes manquantes, ligne mal formée), la reproductibilité du générateur, le nombre de fraudes, l'unicité des identifiants, les dates, les habitudes de Camille et les règles des scénarios (une fraude à l'étranger a lieu dans un pays jamais visité ; un pays étranger ou un gros montant ne sont pas toujours des fraudes).

`tests/test_detecteurs.py` vérifie les cas limites des détecteurs de seuil, de fréquence et de lieu, l'historique insuffisant et le refus d'un poids invalide.


## v3 : le détecteur de machine learning (Partie A)

La v3 ajoute un détecteur qui apprend seul ce qu'est un paiement ordinaire, au lieu de suivre une règle écrite à la main. Il s'appuie sur deux classes, chacune avec un seul rôle.

```mermaid
classDiagram
    class Detecteur {
        <<abstract>>
        +analyser(transaction, historique) Signal
    }
    class DetecteurHabitudes {
        <<abstract>>
        +historique_suffisant(historique) bool
        +signal_si_historique_insuffisant(historique)
    }
    class DetecteurLOF {
        -_extracteur : ExtracteurCaracteristiques
        -_seuil : float
        -_poids : float
        +entrainer(transactions)
        +analyser(transaction, historique) Signal
        +score_isolement(transaction, historique) float
    }
    class ExtracteurCaracteristiques {
        +extraire(transaction, historique) list~float~
        +extraire_tout(transactions, historique_minimum) list
    }
    Detecteur <|-- DetecteurHabitudes
    DetecteurHabitudes <|-- DetecteurLOF
    DetecteurLOF o-- ExtracteurCaracteristiques : utilise
```

### ExtracteurCaracteristiques (`fraude/caracteristiques.py`)

**Rôle :** transformer un paiement en 4 nombres, en le comparant au passé de son client. Le modèle ne comprend pas « Montréal » ou « 3 h du matin », seulement des nombres.

| Caractéristique | Calcul | Exemple : Camille, 2 € à 3 h au Canada |
|---|---|---|
| `ecart_montant` | logarithme du montant divisé par la moyenne du client | -1,68 (bien moins que d'habitude) |
| `part_heure` | part de ses paiements passés faits à ± 1 h de cette heure | 0 |
| `nouveau_pays` | 1 si le client n'a jamais payé dans ce pays, sinon 0 | 1 |
| `paiements_recents` | paiements du client dans les 20 minutes précédentes | 0 |

**Choix :**
- **Logarithme** pour le montant : « deux fois plus » (+0,69) et « deux fois moins » (-0,69) pèsent autant.
- **Écart d'heures sur le cadran d'une horloge** : 23 h et 0 h sont à 1 heure d'écart, pas 23.
- **`extraire_tout`** calcule les 4 nombres de tous les paiements qui ont assez d'historique. Il est utilisé par le détecteur ET par les scripts d'expérience : le calcul n'est écrit qu'une fois (DRY).
- Historique vide, montant nul ou réglages absurdes → `ValueError` avec un message clair.

### DetecteurLOF (`fraude/detecteurs/lof.py`)

**Rôle :** signaler un paiement beaucoup plus isolé que ses voisins, avec le Local Outlier Factor de scikit-learn.

- **Hérite de `DetecteurHabitudes`**, comme `DetecteurLieu` : moins de 5 paiements passés → il ne juge pas.
- **Polymorphisme / ouvert-fermé :** il a la même méthode `analyser` que les autres détecteurs. Le Pipeline l'utilise sans aucune modification.
- **Agrégation :** il reçoit un `ExtracteurCaracteristiques` à sa création, au lieu de le fabriquer lui-même. On pourrait lui en donner un autre sans changer son code.
- **Deux temps :** `entrainer(transactions)` apprend sur les paiements de septembre, puis `analyser` juge les suivants. Un détecteur non entraîné lève une `RuntimeError` claire. C'est le seul détecteur qui doit apprendre avant de servir.
- **Non supervisé :** il ne lit jamais la colonne `est_fraude`, réservée à l'évaluation.
- **Mise à l'échelle (`StandardScaler`) :** les 4 nombres sont ramenés à la même échelle, pour qu'aucun n'écrase les autres dans le calcul des distances.
- **`score_isolement`** est public : environ 1 = aussi entouré que ses voisins, beaucoup plus = isolé. L'interface peut l'afficher.

**Pourquoi deux classes ?** L'extracteur fabrique les nombres, le détecteur décide (SRP). On peut changer le calcul des nombres sans toucher au modèle, ou changer de modèle sans toucher aux nombres. Chaque classe a ses propres tests (`tests/test_caracteristiques.py`, `tests/test_lof.py`).

### Réglages (`config.json`, section `detecteurs` → `lof`)

| Réglage | Valeur | Sens |
|---|---|---|
| `seuil` | 4.0 | score à partir duquel un paiement est signalé |
| `poids` | 0.3 | poids dans le score de risque : seul, le LOF ne déclenche jamais d'alerte (0,3 < 0,5), il confirme les règles |
| `nombre_voisins` | 20 | voisins comparés par le LOF |
| `ecart_heures` | 1 | tolérance pour « même heure » |
| `fenetre_minutes` | 20 | fenêtre des paiements récents |
| `fin_apprentissage` | 2026-10-01 | le modèle apprend sur septembre seulement |

### Comment les choix ont été faits

1. **Choix du modèle** (`py -m experiences.comparer_modeles`, partie 1) : 6 modèles comparés sur 10 fichiers (graines 1 à 10), entraînement sur septembre, évaluation sur octobre-novembre, 15 paiements signalés par fichier.

| Modèle | Type | Fraudes trouvées (sur 138) |
|---|---|---|
| Local Outlier Factor | non supervisé | 85 (62 %), de 7 à 10 par fichier |
| Régression logistique | supervisé | 74 (54 %) |
| One-Class SVM | non supervisé | 66 (48 %) |
| Elliptic Envelope | non supervisé | 64 (46 %) |
| Isolation Forest | non supervisé | 54 (39 %) |
| Random Forest | supervisé | 53 (38 %), de 0 à 9 par fichier |

Les modèles supervisés ne font pas mieux : septembre ne contient qu'une dizaine de fraudes, trop peu pour apprendre.

2. **Choix du seuil** (`py -m experiences.regler_lof`, fichier de la graine 42) : seuils de 2,5 à 12 essayés. Le seuil 4 donne 10/20 fraudes au lieu de 8/20, avec une seule fausse alerte de plus.

3. **Vérification sur 10 autres fichiers** (`py -m experiences.comparer_modeles`, partie 2), que le réglage n'a jamais vus :

| Version | Fraudes trouvées | Fausses alertes | Précision | Rappel |
|---|---|---|---|---|
| v2 | 82/200 | 19 | 81 % | 41 % |
| v2 + LOF | 104/200 | 43 | 71 % | 52 % |

Le gain de rappel est confirmé (+11 points). En revanche, la précision baisse de 10 points : environ une fausse alerte de plus par fraude gagnée. Sur le seul fichier 42, cette baisse n'apparaissait pas. C'est pour cela qu'un réglage doit toujours être vérifié sur des données nouvelles.

### Limites

- Le LOF dit « inhabituel », pas « fraude » : un achat honnête mais rare peut être signalé, et il ne donne pas de raison précise.
- Les fraudes ont été inventées par l'équipe, avec les mêmes idées que nos règles : le gain du modèle sur de vraies données reste à mesurer.
- Les paiements de septembre sont analysés par un modèle qui les a vus pendant l'apprentissage. C'est pourquoi la vérification sérieuse se fait sur octobre-novembre et sur d'autres fichiers.
