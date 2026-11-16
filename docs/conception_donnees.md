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
