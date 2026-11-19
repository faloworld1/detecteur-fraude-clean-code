# Conception du moteur (Partie B)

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

    class Signal {
        <<dataclass gelée>>
        +bool declenche
        +float poids
        +str raison
    }

    class Detecteur {
        <<abstrait>>
        +analyser(transaction, historique) Signal
    }

    class DetecteurHabitudes {
        +int historique_minimum
        +historique_suffisant(historique) bool
        +signal_si_historique_insuffisant(historique) Optional~Signal~
    }

    class DetecteurSeuil {
        +analyser(transaction, historique) Signal
    }

    class DetecteurFrequence {
        +analyser(transaction, historique) Signal
    }

    class DetecteurHoraire {
        +analyser(transaction, historique) Signal
    }

    class DetecteurLieu {
        +analyser(transaction, historique) Signal
    }

    class DetecteurStatistique {
        +analyser(transaction, historique) Signal
    }

    class ExtracteurCaracteristiques {
        +extraire(transaction, historique) list~float~
    }

    class DetecteurLOF {
        +entrainer(transactions) void
        +score_isolement(transaction, historique) float
        +analyser(transaction, historique) Signal
    }

    class ScoreRisque {
        +float seuil_alerte
        +calculer(signaux) float
        +est_alerte(score) bool
    }

    class Pipeline {
        -tuple detecteurs
        -ScoreRisque score
        +analyser_tout(transactions) list~Alerte~
        +analyser_transaction(transaction, historique) Optional~Alerte~
    }

    class Alerte {
        <<dataclass gelée>>
        +Transaction transaction
        +tuple~Signal~ signaux
        +float score
        +str explication
    }

    Detecteur <|-- DetecteurHabitudes
    Detecteur <|-- DetecteurSeuil
    Detecteur <|-- DetecteurFrequence
    DetecteurHabitudes <|-- DetecteurHoraire
    DetecteurHabitudes <|-- DetecteurLieu
    DetecteurHabitudes <|-- DetecteurStatistique
    DetecteurHabitudes <|-- DetecteurLOF
    DetecteurLOF --> ExtracteurCaracteristiques : extrait les caractéristiques
    Pipeline "1" o-- "0..*" Detecteur : exécute
    Pipeline --> ScoreRisque : délègue le score
    Pipeline ..> Alerte : produit
    Detecteur ..> Signal : renvoie
    DetecteurHabitudes ..> Signal : renvoie si historique insuffisant
    Alerte --> Transaction : concerne
    Alerte --> Signal : regroupe
```

`DetecteurSeuil` et `DetecteurFrequence` sont les détecteurs de la v1.
`DetecteurHoraire`, `DetecteurLieu` et `DetecteurStatistique` complètent la v2.
Le pipeline ne dépend que de l'interface abstraite `Detecteur`, ce qui permet
d'ajouter un détecteur sans modifier son orchestration.

## Responsabilités

- `Detecteur` définit l'interface d'analyse ; `Signal` est le résultat immuable
  d'un détecteur.
- `DetecteurHabitudes` partage le contrôle du nombre minimal d'observations
  et le signal de refus correspondant entre les détecteurs qui dépendent du
  comportement passé.
- `ScoreRisque` additionne uniquement les poids actifs, limite le score à 1 et
  applique le seuil inclusif `score >= seuil_alerte`.
- `Alerte` rassemble le paiement, les signaux déclenchés, le score et les
  raisons associées.
- `Pipeline` orchestre les détecteurs sans connaître leurs règles concrètes.

## Décisions de conception

- Le pipeline copie la liste des détecteurs reçue à la construction : une
  modification ultérieure de la liste d'origine ne change pas sa configuration.
- Chaque détecteur reçoit une copie de l'historique. Ainsi, une mutation
  accidentelle par un détecteur ne modifie ni l'état conservé par le pipeline
  ni les données reçues par les détecteurs suivants.
- `analyser_tout` trie les paiements par date et heure. Les paiements du même
  client au même instant sont analysés ensemble avant d'être ajoutés à
  l'historique ; aucun ne peut donc être considéré comme antérieur à un autre.
- `analyser_transaction` filtre l'historique fourni aux paiements du même
  client strictement antérieurs, puis le trie. Le menu de démonstration obtient
  ainsi la même garantie que l'analyse complète.
- Une alerte exige au moins un signal déclenché, même si le seuil de
  configuration vaut zéro. Une absence totale de signaux ne constitue pas un
  paiement suspect.
- L'horaire est réparti en quatre périodes de six heures (00–05, 06–11, 12–17
  et 18–23). Une période absente de l'historique minimum du client est signalée.
  Ce regroupement évite de traiter chaque minute comme une habitude différente.
- Le détecteur statistique utilise l'écart-type de population (`pstdev`) des
  montants historiques, car ces montants représentent l'ensemble des
  observations passées disponibles pour ce client. Le dépassement est strict :
  la distance à la moyenne doit être supérieure au nombre configuré d'écarts-
  types. Si tous les montants passés sont identiques, tout montant différent
  est signalé, puisque l'écart-type est nul.
- Le détecteur statistique refuse explicitement les montants non numériques ou
  non finis (`NaN`, `+inf`, `-inf`). Sans ce contrôle, les comparaisons avec
  `NaN` peuvent silencieusement rendre le paiement « non suspect » au lieu de
  signaler une donnée invalide.
- `historique_minimum` est obligatoire dans les constructeurs des détecteurs
  fondés sur les habitudes. Il n'existe donc plus de valeur par défaut `5`
  susceptible de contourner la configuration ; le code qui assemble les
  détecteurs doit lui transmettre la valeur de `config.json`.
- Le refus lié à un historique trop court est également construit par
  `DetecteurHabitudes.signal_si_historique_insuffisant`. Les détecteurs
  réutilisent ainsi le même test et exactement le même signal explicatif.
- Les données de fraude ne font pas partie des transactions et ne sont donc pas
  accessibles aux détecteurs ou au pipeline.
- `DetecteurLOF` implémente le même contrat `Detecteur` que les détecteurs v1
  et v2. Il utilise `ExtracteurCaracteristiques`, puis un
  `LocalOutlierFactor` entraîné sur les paiements antérieurs à la date de
  séparation configurée. Ajouter LOF ne nécessite aucune modification du
  pipeline : il est fourni comme détecteur supplémentaire par l'assemblage C.
- La liste `"v3"` de `detecteurs_par_version` doit être ajoutée en même temps
  que la fabrique C du LOF dans `main.py`. Si elles sont ajoutées séparément,
  le bilan peut demander un détecteur que le programme ne sait pas encore
  construire.

## Vérifications automatisées

`tests/test_pipeline.py` vérifie le contrat des signaux, le calcul du score,
l'agrégation des raisons, l'historique chronologique, le traitement des
paiements simultanés, l'isolation contre les mutations accidentelles et les
détecteurs d'horaire et statistique.
