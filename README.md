# Détecteur de fraude — Projet Programmation épurée (M2 BIDABI)

> Squelette à compléter. Les sections marquées (A) ou (C) sont rédigées par la partie indiquée, puis relues par tout le groupe.

## Le besoin

Repérer automatiquement les paiements suspects qu'une personne ne peut pas vérifier à la main, en limitant les fausses alertes.
Le programme ne prouve jamais une fraude : il signale ce qu'un humain doit vérifier, et il explique pourquoi.

## Fonctionnalités

- …

## Prérequis et installation (A)
**Prérequis**

- **Python 3.10 ou plus récent** (le code utilise des annotations de type comme `list[str] | None`, apparues en Python 3.10). Le projet a été testé avec Python 3.14.
- Le programme n'utilise **aucune bibliothèque externe**. Seuls les tests ont besoin de **pytest**, indiqué dans `requirements.txt`.
- Aucune connexion internet n'est nécessaire une fois l'installation faite.

**Installation**

1. Récupérer le dossier du projet (cloner le dépôt ou décompresser l'archive).
2. Ouvrir un terminal à la racine du projet (le dossier qui contient `main.py`).
3. Installer pytest :
   ```
   python -m pip install -r requirements.txt
   ```
4. Vérifier que tout fonctionne en lançant les tests :
   ```
   python -m pytest
   ```
   Tous les tests doivent passer.

Sous Windows, si la commande `python` n'est pas reconnue, remplacer `python` par `py` dans toutes les commandes.

Le fichier `requirements-bonus.txt` contient des bibliothèques facultatives, utilisées uniquement par les fonctionnalités bonus.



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
**Le fichier de paiements** : `data/transactions.csv` contient **5 000 paiements fictifs** de 30 clients, du 01/09/2026 au 30/11/2026, dont **20 fraudes**. Chaque ligne indique l'identifiant, le client, le montant, la date et l'heure, la ville, le pays, et une colonne `est_fraude` (`oui` ou `non`).

**Un fichier reproductible** : il est fabriqué par le générateur (`fraude/generateur.py`) avec une **graine fixe**, réglée dans la section `"generateur"` de `config.json`. Chaque génération produit donc exactement le même fichier. Pour le recréer :
```
python main.py --generer
```

**Des habitudes réalistes** : chaque client a ses habitudes (ville, heures de paiement, montant moyen). La cliente vedette, **Camille**, étudiante, paie le CROUS le midi en semaine, un Uber le vendredi soir, Vinted le samedi, Spotify et son abonnement de transport chaque mois.

**Des fraudes définies avant les détecteurs** : les 5 types de fraudes (gros achat, rafale d'achats, test de carte la nuit à l'étranger, fraude discrète, fraude indétectable) sont décrits dans `docs/scenarios_fraude.md`. Cette liste a été écrite par une autre personne que celles qui ont écrit les détecteurs, et **avant** eux, pour que les détecteurs ne soient pas réglés sur les fraudes à trouver.

**Des achats honnêtes inhabituels** : le fichier contient aussi des paiements surprenants mais légitimes (un voyage à l'étranger, un ordinateur à 1 200 €, un Uber à 2 h du matin, des achats en rafale le jour du Black Friday, un abonnement annuel). Ils provoquent de vraies fausses alertes, ce qui rend les résultats crédibles.

**La réponse secrète** : la colonne `est_fraude` est mise à part par le chargeur. Seule l'évaluation la lit ; les détecteurs et le pipeline ne la voient jamais.

**Le fichier d'exemple** : `data/exemple.csv` contient 27 paiements écrits à la main. Il sert aux tests et au développement.

## Choix techniques

- Architecture : voir `CONTRAT.md` et la documentation de conception.
- …

## Répartition du travail

| Partie | Membre | Contenu |
|---|---|---|
| A — Données et détecteurs à règles | … | … |
| B — Moteur | … | … |
| C — Résultats et démo | … | … |
