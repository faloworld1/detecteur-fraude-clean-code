# Détecteur de fraude — Projet Programmation épurée (M2 BIDABI)

> Squelette à compléter. Les sections marquées (A) ou (C) sont rédigées par la partie indiquée, puis relues par tout le groupe.

## Le besoin

Repérer automatiquement les paiements suspects qu'une personne ne peut pas vérifier à la main, en limitant les fausses alertes.
Le programme ne prouve jamais une fraude : il signale ce qu'un humain doit vérifier, et il explique pourquoi.

## Fonctionnalités

- …

## Prérequis et installation (A)

- …

## Utilisation (C)

```
python main.py --generer
python main.py --fichier data/transactions.csv --version v1
python main.py --fichier data/transactions.csv --version v2
python main.py --demo
pytest
```

## Les données (A)

Les données sont **synthétiques** : elles sont produites par le générateur avec une graine fixe.
Les résultats mesurent le comportement du programme sur ces données, pas sa performance sur de vraies transactions.

## Choix techniques

- Architecture : voir `CONTRAT.md` et la documentation de conception.
- …

## Répartition du travail

| Partie | Membre | Contenu |
|---|---|---|
| A — Données et détecteurs à règles | … | … |
| B — Moteur | … | … |
| C — Résultats et démo | … | … |
