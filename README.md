# Détecteur de fraude

Projet de programmation épurée / Clean Code : concevoir une application en
ligne de commande qui repère des paiements pouvant nécessiter une vérification
humaine.

> **État du projet :** le dépôt vient d'être initialisé ; l'application, ses
> données et ses dépendances restent à construire. Les commandes et
> fonctionnalités décrites ci-dessous correspondent au périmètre prévu et
> seront validées au fur et à mesure de leur implémentation.

## Besoin et objectif

Repérer automatiquement les paiements suspects qu'une personne ne peut pas
vérifier à la main, tout en limitant les fausses alertes. Le programme ne
prouve jamais qu'une fraude a eu lieu : il signale les opérations qu'un humain
doit examiner et explique les raisons de chaque signalement.

## Fonctionnalités prévues

- Générer environ 5 000 paiements fictifs reproductibles, dont 20 sont étiquetés
  comme frauduleux.
- Analyser chaque paiement avec plusieurs détecteurs, en ne fournissant à
  chacun que l'historique antérieur du même client.
- Regrouper les raisons des détecteurs dans une seule alerte par paiement.
- Calculer un score indicatif en additionnant les poids des signaux déclenchés,
  avec un maximum de 1. Ce score n'est pas une probabilité de fraude.
- Comparer les alertes aux étiquettes uniquement pendant l'évaluation, puis
  afficher les fraudes trouvées et manquées, les fausses alertes, la précision
  et le rappel.
- Comparer les versions v1 et v2 sans modifier le pipeline.

La v1 prévoit les détecteurs de seuil de montant et de fréquence. La v2 ajoutera
les détecteurs d'horaire, de lieu et d'écart statistique, ainsi qu'un menu de
démonstration et un bilan comparatif v1/v2.

## Données

Les données sont **synthétiques** : les clients, les paiements et les scénarios
de fraude sont fictifs. Une graine fixe doit permettre de reproduire le même
jeu de données. Le fichier CSV de transactions est prévu dans
`data/transactions.csv`.

Le format d'entrée prévu est :

```text
id_transaction,client,montant,date_heure,pays,est_fraude
```

La colonne `est_fraude` sert exclusivement à l'évaluation. Elle ne doit pas
être transmise aux détecteurs ni au pipeline d'analyse.

## Prérequis et installation

Le projet est écrit en Python. La version minimale de Python et les dépendances
seront précisées lorsque le fichier `requirements.txt` sera ajouté.

Une fois ce fichier disponible, installez les dépendances avec :

```bash
python -m pip install -r requirements.txt
```

Les fonctionnalités principales et les tests devront fonctionner sans
bibliothèques optionnelles ni connexion Internet.

## Utilisation prévue

Depuis la racine du projet, les commandes prévues sont :

```bash
python main.py --version v1
python main.py --version v2
python main.py --version v2 --demo
```

La première commande lance l'analyse v1 et affiche un rapport dans la console.
La deuxième lance l'analyse v2. L'option `--demo` ouvre le menu de
démonstration. Ces commandes seront utilisables lorsque `main.py` et les
composants correspondants auront été implémentés.

## Choix de conception

- **Détecteurs indépendants :** chaque détecteur respecte le contrat commun
  `analyser(transaction, historique)` et renvoie un signal avec son état, son
  poids et une explication.
- **Pipeline ouvert à l'extension :** le pipeline orchestre une liste de
  détecteurs sans dépendre de leurs implémentations concrètes.
- **Historique chronologique :** seuls les paiements antérieurs du client sont
  disponibles lors de l'analyse d'une transaction.
- **Objets immuables :** les transactions et les signaux ne sont pas modifiés
  pendant l'analyse.
- **Responsabilités séparées :** l'évaluation calcule les métriques et le
  rapport les présente.
- **Configuration centralisée :** seuils, poids et textes du menu sont prévus
  dans `config.json`.

## Tests

Les tests automatisés seront écrits avec `pytest`. Une fois les dépendances et
les tests en place, ils seront lancés avec :

```bash
python -m pytest
```

Ils couvriront notamment la reproductibilité des données, les limites des
détecteurs, la construction de l'historique, le score plafonné à 1 et les
métriques d'évaluation.

## Organisation du projet

L'organisation des dossiers sera définie au fil de l'implémentation. Les
éléments prévus comprennent notamment `data/`, `tests/`, `main.py`,
`config.json` et `requirements.txt`.
