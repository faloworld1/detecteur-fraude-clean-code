"""Partie A — GenerateurDonnees : fabrique un fichier de paiements fictifs et reproductible.

Les fraudes et les achats honnêtes inhabituels suivent docs/scenarios_fraude.md (écrit par la Partie C).
"""

import csv
import random
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from pathlib import Path

from fraude.chargeur import FORMAT_DATE
from fraude.transaction import Transaction

EN_TETE = ["id_transaction", "client", "montant", "date_heure", "ville", "pays", "est_fraude"]
PAYS_HABITUEL = "France"
VILLES = ("Paris", "Lyon", "Marseille", "Lille", "Toulouse", "Bordeaux", "Nantes", "Strasbourg")
PRENOMS = (
    "Lucas", "Nora", "Inès", "Hugo", "Léa", "Adam", "Sarah", "Yanis", "Chloé", "Mehdi",
    "Jade", "Rayan", "Emma", "Nathan", "Lina", "Théo", "Manon", "Sami", "Zoé", "Bilal",
    "Clara", "Enzo", "Maya", "Noah", "Aya", "Louis", "Salomé", "Karim", "Julie",
)
# Pays étrangers (pays, ville) : utilisés par la fraude C ET par des voyages honnêtes
PAYS_ETRANGERS = (("Canada", "Montréal"), ("Espagne", "Madrid"))
HEURES_DE_JOURNEE = range(10, 18)

# Habitudes de Camille, la cliente vedette de la démo
CAMILLE = "Camille"
VILLE_CAMILLE = "Paris"
PRIX_REPAS_CROUS = 3.30
PRIX_SPOTIFY = 5.99
PRIX_ABONNEMENT_TRANSPORT = 38.00
MONTANTS_UBER = (12.0, 20.0)
MONTANTS_VINTED = (10.0, 35.0)
VENDREDI, SAMEDI = 4, 5

# Fraudes (docs/scenarios_fraude.md)
NOMBRE_FRAUDES_A, MONTANTS_FRAUDE_A = 4, (1200.0, 3000.0)
NOMBRE_RAFALES_B, ACHATS_PAR_RAFALE_B, MONTANTS_FRAUDE_B, DUREE_RAFALE_MINUTES = 2, 4, (50.0, 150.0), 20
NOMBRE_FRAUDES_C, MONTANTS_FRAUDE_C, HEURES_FRAUDE_C = 4, (1.0, 5.0), (2, 3)
NOMBRE_FRAUDES_D, MULTIPLICATEURS_FRAUDE_D, MONTANT_MAXIMUM_D, JOURS_DE_RECUL_D = 2, (4.0, 6.0), 999.0, 30
NOMBRE_FRAUDES_E = 2

# Achats honnêtes inhabituels (docs/scenarios_fraude.md)
PRIX_ORDINATEUR = 1200.0
MONTANT_UBER_DE_NUIT = 25.0
DATE_BLACK_FRIDAY = date(2026, 11, 27)
ACHATS_BLACK_FRIDAY, DUREE_BLACK_FRIDAY_MINUTES = 5, 30
MONTANT_ABONNEMENT_ANNUEL = 120.0
PAIEMENTS_PAR_VOYAGE = 3
NOMBRE_CLIENTS_HONNETES_INHABITUELS = len(PAYS_ETRANGERS) + 4   # voyageurs + ordinateur, soirée, Black Friday, abonnement
NOMBRE_VICTIMES = NOMBRE_FRAUDES_A + NOMBRE_RAFALES_B + NOMBRE_FRAUDES_C + NOMBRE_FRAUDES_D + NOMBRE_FRAUDES_E
NOMBRE_MINIMUM_CLIENTS = 1 + NOMBRE_CLIENTS_HONNETES_INHABITUELS + NOMBRE_VICTIMES   # 1 = Camille


@dataclass(frozen=True)
class ProfilClient:
    """Habitudes d'un client fictif, utilisées pour fabriquer ses paiements normaux."""

    nom: str
    ville: str
    montant_moyen: float
    heures_habituelles: tuple[int, ...]


class GenerateurDonnees:
    """Fabrique des paiements fictifs à partir de la section "generateur" de config.json."""

    def __init__(self, config: dict):
        reglages = config["generateur"]
        if reglages["nombre_clients"] < NOMBRE_MINIMUM_CLIENTS:
            raise ValueError(f"Il faut au moins {NOMBRE_MINIMUM_CLIENTS} clients pour appliquer tous les scénarios.")
        self._hasard = random.Random(reglages["graine"])
        self._nombre_clients = reglages["nombre_clients"]
        self._nombre_paiements_normaux = reglages["nombre_transactions"] - reglages["nombre_fraudes"]
        self._date_debut = date.fromisoformat(reglages["date_debut"])
        self._date_fin = date.fromisoformat(reglages["date_fin"])

    def generer(self, chemin_sortie: str) -> None:
        """Écrit le fichier : paiements normaux (dont achats honnêtes inhabituels) et fraudes."""
        clients = self._creer_profils_autres_clients()
        self._hasard.shuffle(clients)
        clients_honnetes = clients[:NOMBRE_CLIENTS_HONNETES_INHABITUELS]
        victimes_possibles = clients[NOMBRE_CLIENTS_HONNETES_INHABITUELS:]

        normaux = self._generer_paiements_normaux(clients, clients_honnetes)
        fraudes = self._generer_fraudes(victimes_possibles, normaux)
        paiements = [(p, False) for p in normaux] + [(f, True) for f in fraudes]
        self._ecrire_csv(self._numeroter(paiements), chemin_sortie)

    # ---------- Paiements normaux ----------

    def _generer_paiements_normaux(self, clients: list[ProfilClient],
                                   clients_honnetes: list[ProfilClient]) -> list[Transaction]:
        paiements = self._paiements_de_camille() + self._achats_honnetes_inhabituels(clients_honnetes)
        while len(paiements) < self._nombre_paiements_normaux:
            paiements.append(self._paiement_ordinaire(self._hasard.choice(clients)))
        return paiements

    def _paiements_de_camille(self) -> list[Transaction]:
        """CROUS en semaine, Uber le vendredi soir, Vinted le samedi, Spotify et transport le 1er du mois."""
        paiements = []
        for jour in self._jours_de_la_periode():
            if jour.day == 1:
                paiements.append(self._creer_paiement(CAMILLE, PRIX_ABONNEMENT_TRANSPORT, jour, 8, 30, VILLE_CAMILLE))
                paiements.append(self._creer_paiement(CAMILLE, PRIX_SPOTIFY, jour, 9, 0, VILLE_CAMILLE))
            if jour.weekday() < SAMEDI:
                minute = self._hasard.randrange(30)
                paiements.append(self._creer_paiement(CAMILLE, PRIX_REPAS_CROUS, jour, 12, minute, VILLE_CAMILLE))
            if jour.weekday() == VENDREDI:
                montant = self._hasard.uniform(*MONTANTS_UBER)
                paiements.append(self._creer_paiement(CAMILLE, montant, jour, 20, self._hasard.randrange(60), VILLE_CAMILLE))
            if jour.weekday() == SAMEDI:
                montant = self._hasard.uniform(*MONTANTS_VINTED)
                heure = 15 + self._hasard.randrange(3)
                paiements.append(self._creer_paiement(CAMILLE, montant, jour, heure, self._hasard.randrange(60), VILLE_CAMILLE))
        return paiements

    def _creer_profils_autres_clients(self) -> list[ProfilClient]:
        profils = []
        for numero in range(self._nombre_clients - 1):
            heures = tuple(sorted(self._hasard.sample(range(8, 23), 3)))
            profils.append(ProfilClient(
                nom=self._prenom(numero),
                ville=self._hasard.choice(VILLES),
                montant_moyen=round(self._hasard.uniform(8, 60), 2),
                heures_habituelles=heures,
            ))
        return profils

    def _paiement_ordinaire(self, client: ProfilClient) -> Transaction:
        jour = self._jour_au_hasard()
        heure = self._hasard.choice(client.heures_habituelles)
        montant = max(1.0, self._hasard.gauss(client.montant_moyen, client.montant_moyen * 0.3))
        return self._creer_paiement(client.nom, montant, jour, heure, self._hasard.randrange(60), client.ville)

    # ---------- Achats honnêtes inhabituels (non frauduleux) ----------

    def _achats_honnetes_inhabituels(self, clients: list[ProfilClient]) -> list[Transaction]:
        voyageurs = clients[:len(PAYS_ETRANGERS)]
        acheteur_ordinateur, fetard, acheteur_black_friday, abonne = clients[len(PAYS_ETRANGERS):]
        achats = []
        for voyageur, (pays, ville) in zip(voyageurs, PAYS_ETRANGERS):
            achats += self._voyage(voyageur, pays, ville)
        achats.append(self._ordinateur_de_rentree(acheteur_ordinateur))
        achats.append(self._uber_de_nuit(fetard))
        achats += self._black_friday(acheteur_black_friday)
        achats.append(self._abonnement_annuel(abonne))
        return achats

    def _voyage(self, client: ProfilClient, pays: str, ville: str) -> list[Transaction]:
        """Quelques paiements à l'étranger, sur des jours consécutifs."""
        premier_jour = self._jour_au_hasard()
        return [self._creer_paiement(client.nom, client.montant_moyen, premier_jour + timedelta(days=decalage),
                                     self._hasard.choice(HEURES_DE_JOURNEE), self._hasard.randrange(60), ville, pays)
                for decalage in range(PAIEMENTS_PAR_VOYAGE)]

    def _ordinateur_de_rentree(self, client: ProfilClient) -> Transaction:
        jour = self._date_debut + timedelta(days=self._hasard.randrange(7))
        return self._creer_paiement(client.nom, PRIX_ORDINATEUR, jour, 14, self._hasard.randrange(60), client.ville)

    def _uber_de_nuit(self, client: ProfilClient) -> Transaction:
        samedi = self._hasard.choice([jour for jour in self._jours_de_la_periode() if jour.weekday() == SAMEDI])
        return self._creer_paiement(client.nom, MONTANT_UBER_DE_NUIT, samedi, 2, self._hasard.randrange(60), client.ville)

    def _black_friday(self, client: ProfilClient) -> list[Transaction]:
        minutes = self._minutes_rapprochees(ACHATS_BLACK_FRIDAY, DUREE_BLACK_FRIDAY_MINUTES)
        return [self._creer_paiement(client.nom, client.montant_moyen, DATE_BLACK_FRIDAY, 15, minute, client.ville)
                for minute in minutes]

    def _abonnement_annuel(self, client: ProfilClient) -> Transaction:
        return self._creer_paiement(client.nom, MONTANT_ABONNEMENT_ANNUEL, self._jour_au_hasard(),
                                    self._hasard.choice(HEURES_DE_JOURNEE), 0, client.ville)

    # ---------- Fraudes ----------

    def _generer_fraudes(self, victimes_possibles: list[ProfilClient],
                         normaux: list[Transaction]) -> list[Transaction]:
        """Les 20 fraudes des types A à E, chaque victime n'ayant qu'un seul type de fraude.

        Camille n'est victime d'aucune fraude : son historique doit rester fidèle à ses
        habitudes, sinon une fraude passée inaperçue deviendrait une « habitude »
        et fausserait le menu de démo.
        """
        restantes = list(victimes_possibles)
        victimes_a = self._retirer(restantes, sorted(restantes, key=lambda c: c.montant_moyen)[:NOMBRE_FRAUDES_A])
        victimes_d = self._retirer(restantes, self._clients_au_plus_long_historique(restantes, normaux)[:NOMBRE_FRAUDES_D])
        victimes_b = self._retirer(restantes, restantes[:NOMBRE_RAFALES_B])
        victimes_c = self._retirer(restantes, restantes[:NOMBRE_FRAUDES_C])
        victimes_e = self._retirer(restantes, restantes[:NOMBRE_FRAUDES_E])

        fraudes = [self._fraude_gros_achat(client) for client in victimes_a]
        for client in victimes_b:
            fraudes += self._fraude_rafale(client)
        for numero, client in enumerate(victimes_c):
            pays, ville = PAYS_ETRANGERS[numero % len(PAYS_ETRANGERS)]
            fraudes.append(self._fraude_test_de_nuit(client.nom, pays, ville))
        fraudes += [self._fraude_discrete(client) for client in victimes_d]
        fraudes += [self._paiement_ordinaire(client) for client in victimes_e]   # type E : imite les habitudes
        return fraudes

    def _fraude_gros_achat(self, client: ProfilClient) -> Transaction:
        """Type A : un achat très cher, en journée, dans la ville habituelle."""
        montant = self._hasard.uniform(*MONTANTS_FRAUDE_A)
        return self._creer_paiement(client.nom, montant, self._jour_au_hasard(),
                                    self._hasard.choice(HEURES_DE_JOURNEE), self._hasard.randrange(60), client.ville)

    def _fraude_rafale(self, client: ProfilClient) -> list[Transaction]:
        """Type B : plusieurs achats moyens en moins de 20 minutes."""
        jour, heure = self._jour_au_hasard(), self._hasard.choice(HEURES_DE_JOURNEE)
        minutes = self._minutes_rapprochees(ACHATS_PAR_RAFALE_B, DUREE_RAFALE_MINUTES)
        return [self._creer_paiement(client.nom, self._hasard.uniform(*MONTANTS_FRAUDE_B), jour, heure, minute, client.ville)
                for minute in minutes]

    def _fraude_test_de_nuit(self, nom: str, pays: str, ville: str) -> Transaction:
        """Type C : un tout petit paiement, la nuit, dans un pays où le client n'a jamais payé."""
        montant = self._hasard.uniform(*MONTANTS_FRAUDE_C)
        return self._creer_paiement(nom, montant, self._jour_au_hasard(), self._hasard.choice(HEURES_FRAUDE_C),
                                    self._hasard.randrange(60), ville, pays)

    def _fraude_discrete(self, client: ProfilClient) -> Transaction:
        """Type D : 4 à 6 fois la dépense moyenne, sous 1 000 €, en fin de période (long historique)."""
        montant = min(client.montant_moyen * self._hasard.uniform(*MULTIPLICATEURS_FRAUDE_D), MONTANT_MAXIMUM_D)
        jour = self._date_fin - timedelta(days=self._hasard.randrange(JOURS_DE_RECUL_D))
        return self._creer_paiement(client.nom, montant, jour, self._hasard.choice(HEURES_DE_JOURNEE),
                                    self._hasard.randrange(60), client.ville)

    # ---------- Outils ----------

    @staticmethod
    def _creer_paiement(client: str, montant: float, jour: date, heure: int, minute: int,
                        ville: str, pays: str = PAYS_HABITUEL) -> Transaction:
        """Paiement sans identifiant : les identifiants sont attribués une fois tout trié."""
        return Transaction("", client, round(montant, 2), datetime.combine(jour, time(heure, minute)), ville, pays)

    @staticmethod
    def _retirer(restants: list[ProfilClient], choisis: list[ProfilClient]) -> list[ProfilClient]:
        """Retire les clients choisis de la liste des restants, pour qu'ils n'aient qu'un seul rôle."""
        for client in choisis:
            restants.remove(client)
        return choisis

    @staticmethod
    def _clients_au_plus_long_historique(clients: list[ProfilClient],
                                         paiements: list[Transaction]) -> list[ProfilClient]:
        nombre_par_client = {client.nom: 0 for client in clients}
        for paiement in paiements:
            if paiement.client in nombre_par_client:
                nombre_par_client[paiement.client] += 1
        return sorted(clients, key=lambda client: nombre_par_client[client.nom], reverse=True)

    def _minutes_rapprochees(self, nombre: int, duree_minutes: int) -> list[int]:
        """`nombre` minutes différentes, toutes comprises dans une même plage de `duree_minutes`."""
        depart = self._hasard.randrange(60 - duree_minutes)
        return sorted(depart + ecart for ecart in self._hasard.sample(range(duree_minutes), nombre))

    def _jour_au_hasard(self) -> date:
        return self._date_debut + timedelta(days=self._hasard.randrange(self._nombre_de_jours()))

    @staticmethod
    def _prenom(numero: int) -> str:
        """Un prénom fictif par client ; on ajoute un numéro s'il y a plus de clients que de prénoms."""
        prenom = PRENOMS[numero % len(PRENOMS)]
        tour = numero // len(PRENOMS)
        return prenom if tour == 0 else f"{prenom}{tour + 1}"

    def _nombre_de_jours(self) -> int:
        return (self._date_fin - self._date_debut).days + 1

    def _jours_de_la_periode(self):
        for decalage in range(self._nombre_de_jours()):
            yield self._date_debut + timedelta(days=decalage)

    @staticmethod
    def _numeroter(paiements: list[tuple[Transaction, bool]]) -> list[tuple[Transaction, bool]]:
        """Trie les paiements par date, puis leur donne les identifiants T00001, T00002…"""
        tries = sorted(paiements, key=lambda couple: (couple[0].date_heure, couple[0].client, couple[0].montant))
        return [(replace(paiement, id_transaction=f"T{numero:05d}"), est_fraude)
                for numero, (paiement, est_fraude) in enumerate(tries, start=1)]

    @staticmethod
    def _ecrire_csv(paiements: list[tuple[Transaction, bool]], chemin_sortie: str) -> None:
        chemin = Path(chemin_sortie)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        with chemin.open("w", encoding="utf-8", newline="") as flux:
            ecrivain = csv.writer(flux, lineterminator="\n")
            ecrivain.writerow(EN_TETE)
            for paiement, est_fraude in paiements:
                ecrivain.writerow([
                    paiement.id_transaction, paiement.client, f"{paiement.montant:.2f}",
                    paiement.date_heure.strftime(FORMAT_DATE), paiement.ville, paiement.pays,
                    "oui" if est_fraude else "non",
                ])