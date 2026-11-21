# Détecteur de fraude — Projet Programmation épurée (M2 BIDABI)

## Le besoin

Repérer automatiquement les paiements suspects qu'une personne ne peut pas vérifier à la main, en limitant les fausses alertes.
Le programme ne prouve jamais une fraude : il signale ce qu'un humain doit vérifier, et il explique pourquoi.

## Fonctionnalités
- **Générer des données de test** : fabrique un fichier de 5 000 paiements fictifs, dont 20 fraudes, toujours identique grâce à une graine fixe (`--generer`).
- **Analyser un fichier de paiements** : chaque paiement passe devant plusieurs détecteurs, qui comparent le paiement aux habitudes du client.
- **Cinq détecteurs** :
  - **seuil** : montant au-dessus d'une limite ;
  - **fréquence** : trop de paiements en peu de temps ;
  - **horaire** : heure inhabituelle pour ce client ;
  - **lieu** : pays où le client n'a jamais payé ;
  - **statistique** : montant très éloigné des habitudes du client.
- **Trois versions** : la v1 utilise les détecteurs seuil et fréquence, la v2 les cinq détecteurs à règles, la v3 ajoute le modèle LOF (`--version v1`, `--version v2` ou `--version v3`).
- **Une alerte par paiement suspect**, avec un score de risque et l'explication de toutes ses raisons. Un paiement devient une alerte seulement si son score atteint le seuil d'alerte réglé dans `config.json`.
- **Un bilan de la détection** : fraudes trouvées, fraudes manquées, fausses alertes, précision et rappel.

## Prérequis et installation (A)
**Prérequis**

- **Python 3.11 ou plus récent** : c'est le minimum demandé par la version de scikit-learn indiquée dans requirements.txt. Le projet a été testé avec Python 3.14.
- Le programme utilise une bibliothèque externe : scikit-learn, pour le détecteur de machine learning (LOF) de la v3. Les tests ont aussi besoin de pytest. Les deux sont indiqués dans requirements.txt.
- Aucune connexion internet n'est nécessaire une fois l'installation faite.

**Installation**

1. Récupérer le dossier du projet (cloner le dépôt ou décompresser l'archive).
2. Ouvrir un terminal à la racine du projet (le dossier qui contient `main.py`).
3. Installer les bibliothèques nécessaires (scikit-learn et pytest) :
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



## Utilisation et démo (C)

Toutes les commandes se lancent depuis le dossier du projet, avec l'environnement virtuel activé
(`source .venv/bin/activate`).

| Commande | Ce qu'elle fait |
|---|---|
| `python main.py` | Ouvre l'accueil de l'interface : chaque action se choisit par son numéro (avec `rich`, voir plus bas). |
| `python main.py --generer` | Fabrique `data/transactions.csv` (5 000 paiements fictifs, 20 fraudes, graine fixe). |
| `python main.py --version v1` | Analyse `data/transactions.csv` avec les détecteurs de la v1 (seuil, fréquence). |
| `python main.py --version v2` | Même analyse avec les cinq détecteurs de la v2. |
| `python main.py --version v3` | Ajoute le détecteur de machine learning (LOF) : c'est la version utilisée par la démo. |
| `python main.py --fichier data/exemple.csv --version v2` | Analyse un autre fichier, ici le petit fichier de 27 paiements. |
| `python main.py --bilan` | Lance la v1, la v2 puis la v3 sur les mêmes paiements et compare les résultats côte à côte. |
| `python main.py --demo` | Ouvre le menu de démonstration. |
| `pytest` | Lance tous les tests automatisés. |

### Ce que le programme affiche

L'analyse affiche chaque alerte avec son score et ses raisons, puis le bilan : fraudes trouvées,
fraudes manquées, fausses alertes, précision et rappel. Les alertes sont aussi écrites dans
`resultats/alertes.csv` (fichier recréé à chaque lancement, non versionné).

Exemple avec `python main.py --bilan --fichier data/exemple.csv` :

Les résultats sont toujours les mêmes, car les données sont produites avec une graine fixe.

### Le menu de démonstration

`python main.py --demo` fait composer au public un paiement pour Camille, la cliente fictive :

1. trois questions numérotées : le montant (2 €, 45 €, 1 500 €), l'heure (14 h, 20 h, 3 h du matin)
   et le lieu (Paris, autre ville de France, pays étranger jamais visité) ;
2. on tape `1`, `2` ou `3` ; un autre choix est redemandé, sans arrêter le programme ; `Q` abandonne
   et revient à l'accueil ;
3. appuyer seulement sur Entrée choisit la combinaison de secours (2 € à 3 h du matin à l'étranger) ;
4. le paiement est daté du 01/12/2026, après tout l'historique de Camille, puis analysé par la v3 ;
5. le verdict s'affiche avec ses raisons.

Les choix du menu, la date et la combinaison de secours se règlent dans la section `"demo"` de
`config.json`, sans toucher au code.

### L'interface « FRAUDE » (bonus)

Si la bibliothèque `rich` est installée (`pip install -r requirements-bonus.txt`), le programme affiche
une interface en couleurs dans le terminal :

- **l'accueil** (`python main.py`) : le titre, l'état du fichier chargé et trois cartes : tester un paiement,
  analyser le fichier, comparer les versions ;
- **le verdict** de la démo : le résultat d'abord, puis la raison, les habitudes du client, le résultat
  de chaque détecteur (même sans alerte) et une jauge qui montre le score face au seuil d'alerte ;
- **la comparaison** des versions (`--bilan`) : fraudes trouvées, fausses alertes, précision et rappel,
  avec une phrase de conclusion calculée à partir des vrais résultats.

Chaque écran indique où l'on est (fil d'Ariane) et les touches possibles (barre « AIDE »). L'interface est
prévue pour un terminal d'au moins 100 caractères de large : ouvrez-le en plein écran.

Sans `rich`, le programme fonctionne exactement de la même façon, avec un affichage en texte simple.

### En cas d'erreur

Un fichier introuvable, une version inconnue ou une configuration incorrecte affichent un message
clair commençant par `Erreur :`, au lieu d'un plantage. `Ctrl + C` quitte proprement le programme.

### Déroulé de la démo en soutenance (4 min)

| Étape | Commande |
|---|---|
| 1. L'accroche : le profil de Camille | aucune |
| 2. Le pari silencieux : trois paiements de Camille (T001, T010, T011 de `data/exemple.csv`) | aucune |
| 3. Le détecteur explique ses alertes | `python main.py --fichier data/exemple.csv --version v2` |
| 4. À vous de jouer : le public compose un paiement | `python main.py`, puis `1` (ou `python main.py --demo`) |
| 5. Le bilan v1 / v2 / v3 | à l'accueil, `3` (ou `python main.py --bilan`) |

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

## Choix techniques (B)

- **Détecteurs interchangeables** : tous respectent le contrat `analyser(transaction, historique)` et renvoient un `Signal`. Le pipeline les exécute sans connaître leurs règles concrètes.
- **Historique sans fuite d'information** : chaque paiement est analysé avec les paiements antérieurs du même client uniquement. Les paiements simultanés ne s'influencent pas.
- **Une alerte expliquée** : les poids des signaux déclenchés sont additionnés, plafonnés à 1, puis comparés au seuil configuré. Le score est un indice, pas une probabilité ; l'alerte regroupe les raisons utiles à la vérification humaine.
- **Règles partagées** : `DetecteurHabitudes` centralise le minimum d'historique et le signal renvoyé quand il manque des observations.
- **Responsabilités séparées** : le pipeline orchestre, `ScoreRisque` calcule le score, `Alerte` rassemble les explications et l'évaluateur compare les alertes aux étiquettes.

Le diagramme UML et le détail des choix sont présentés dans la
[documentation de conception du moteur](docs/conception_moteur.md).

## Machine learning : le détecteur LOF (A)

La v3 ajoute un sixième détecteur qui n'applique aucune règle écrite à la main : il apprend seul à quoi ressemble un paiement ordinaire, puis signale les paiements beaucoup plus isolés que leurs voisins (Local Outlier Factor, scikit-learn).

- **Non supervisé** : il n'utilise jamais la colonne `est_fraude`, comme une banque qui ne sait pas à l'avance quels paiements sont frauduleux.
- **Quatre informations par paiement**, calculées à partir du passé du client : écart au montant habituel, heure habituelle ou non, nouveau pays, paiements des 20 dernières minutes.
- **Un détecteur comme les autres** : `DetecteurLOF` respecte le même contrat `analyser(transaction, historique)`. Le pipeline l'utilise sans modification.
- **Pas de données du futur** : il apprend sur septembre et juge les mois suivants.
- **Un rôle de confirmation** : son poids (0,3) est inférieur au seuil d'alerte (0,5). Seul, il ne déclenche jamais d'alerte : il renforce les autres détecteurs.

**Résultats sur 10 fichiers que le réglage n'avait jamais vus** (graines 1 à 10) :

| Version | Fraudes trouvées | Fausses alertes | Précision | Rappel |
|---|---|---|---|---|
| v2 | 82/200 | 19 | 81 % | 41 % |
| v2 + LOF | 104/200 | 43 | 71 % | 52 % |

Le LOF fait gagner 11 points de rappel, au prix de 10 points de précision : environ une fausse alerte de plus par fraude gagnée. Parmi 6 modèles comparés, c'est lui qui trouve le plus de fraudes (62 %, contre 39 % pour l'Isolation Forest).

L'application utilise la v3 : pour une banque, une fraude ratée coûte plus cher qu'une vérification inutile. La v1 et la v2 restent disponibles avec --version v1 et --version v2.

Pour refaire ces mesures :

| Commande | Ce qu'elle fait |
|---|---|
| `python -m experiences.comparer_modeles` | Compare 6 modèles, puis vérifie le réglage du LOF sur 10 fichiers générés (1 à 3 min). |
| `python -m experiences.regler_lof` | Mesure plusieurs réglages du LOF sur `data/transactions.csv`. |

Le détail des classes, des réglages et des limites est dans `docs/conception_donnees.md`.

## Répartition du travail
| Partie | Membre | Contenu |
|---|---|---|
| A — Données et détecteurs à règles | Awatif | Classe `Transaction`, chargeur CSV, générateur de données (paiements, fraudes, achats honnêtes inhabituels),détecteurs seuil, fréquence et lieu, détecteur de machine learning LOF et son extracteur de caractéristiques, scripts d'expérience (comparaison des modèles, réglage), sections « Installation », « Données » et « Machine learning » du README |
| B — Moteur | Ibrahima | Classe mère `Detecteur` et `Signal`, base `DetecteurHabitudes`, pipeline, score de risque, alerte, détecteurs horaire et statistique, documentation de conception |
| C — Résultats et démo | Nabiha | Liste des types de fraudes, `main.py`, évaluation, rapports, menu de démonstration, démo |

**Travail commun** : le contrat entre les parties (`CONTRAT.md`), la configuration, l'intégration des trois parties, et une relecture croisée du code (A relit C, B relit A, C relit B).
