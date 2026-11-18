# Liste des types de fraudes (Partie C)

À écrire par la Partie C **avant** que les détecteurs soient écrits, puis à committer.
La Partie A s'en sert pour programmer le générateur. Les parties A et B écrivent leurs détecteurs
à partir de principes généraux, **sans régler leurs seuils sur cette liste**.

Consignes :
- 4 ou 5 types de fraudes, pour un total de 20 fraudes.
- Au moins un type de fraude **discrète** (proche des habitudes du client).
- Au moins un type de fraude qu'**aucun détecteur** ne peut repérer, pour que les résultats ne soient pas parfaits.
- Prévoir aussi des **clients honnêtes aux achats inhabituels** (gros cadeau, voyage prévu), qui ne sont pas des fraudes.
- Données fictives uniquement ; pour les lieux, parler de « pays étranger jamais visité par le client ».

| Type | Description du comportement frauduleux | Nombre |
|---|---|---|
| A | Gros achat avec une carte volée : un seul achat très cher (entre 1 200 € et 3 000 €), en journée, dans la ville habituelle, chez un client qui dépense peu d'habitude. | 4 |
| B | Carte vidée en rafale : 4 achats moyens (entre 50 € et 150 €) en moins de 20 minutes, dans la ville habituelle. Deux rafales, chez deux clients différents. | 8 |
| C | Test de carte la nuit à l'étranger : un tout petit paiement (entre 1 € et 5 €) entre 2 h et 4 h du matin, dans un pays où le client n'a jamais payé. Camille n’en fait pas partie : sa carte doit rester sans fraude dans le fichier, pour le menu de démo. La fraude de Camille utilisée pour le pari silencieux est dans data/exemple.csv (T011). | 4 |
| D | Fraude discrète : un achat 4 à 6 fois plus cher que la dépense moyenne du client, mais sous 1 000 €, en journée, dans la ville habituelle, chez un client qui a un long historique. | 2 |
| E | Fraude indétectable : le fraudeur imite parfaitement les habitudes du client (montant, heure et ville habituels). Aucun détecteur ne doit pouvoir la repérer. | 2 |
| **Total** | | **20** |

Clients honnêtes aux achats inhabituels (non frauduleux, est_fraude = non), une dizaine au total, répartis entre plusieurs clients :
- Gros achat prévu : un ordinateur à 1 200 € pour la rentrée.
- Voyage : quelques paiements dans un pays étranger pendant des vacances (les pays utilisés pour le type C doivent aussi apparaître dans des voyages honnêtes : un pays étranger n'est jamais, à lui seul, synonyme de fraude).
- Soirée tardive : un Uber à 2 h du matin un samedi.
- Journée d'achats : 5 paiements en 30 minutes pendant le Black Friday.
- Dépense annuelle : un abonnement payé une fois par an, plus cher que les dépenses habituelles.
