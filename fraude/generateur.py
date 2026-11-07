"""Partie A — GenerateurDonnees : fabrique un fichier de paiements fictifs et reproductible."""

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

# Habitudes de Camille, la cliente vedette de la démo
CAMILLE = "Camille"
VILLE_CAMILLE = "Paris"
PRIX_REPAS_CROUS = 3.30
PRIX_SPOTIFY = 5.99
PRIX_ABONNEMENT_TRANSPORT = 38.00
MONTANTS_UBER = (12.0, 20.0)
MONTANTS_VINTED = (10.0, 35.0)
VENDREDI, SAMEDI = 4, 5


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
        self._hasard = random.Random(reglages["graine"])
        self._nombre_clients = reglages["nombre_clients"]
        self._nombre_paiements_normaux = reglages["nombre_transactions"] - reglages["nombre_fraudes"]
        self._date_debut = date.fromisoformat(reglages["date_debut"])
        self._date_fin = date.fromisoformat(reglages["date_fin"])

    def generer(self, chemin_sortie: str) -> None:
        """Écrit le fichier de paiements. Pour l'instant : uniquement les paiements normaux."""
        paiements = [(paiement, False) for paiement in self._generer_paiements_normaux()]
        self._ecrire_csv(self._numeroter(paiements), chemin_sortie)


    # ---------- Paiements normaux ----------

    def _generer_paiements_normaux(self) -> list[Transaction]:
        paiements = self._paiements_de_camille()
        autres_clients = self._creer_profils_autres_clients()
        while len(paiements) < self._nombre_paiements_normaux:
            client = self._hasard.choice(autres_clients)
            paiements.append(self._paiement_ordinaire(client))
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
        jour = self._date_debut + timedelta(days=self._hasard.randrange(self._nombre_de_jours()))
        heure = self._hasard.choice(client.heures_habituelles)
        montant = max(1.0, self._hasard.gauss(client.montant_moyen, client.montant_moyen * 0.3))
        return self._creer_paiement(client.nom, montant, jour, heure, self._hasard.randrange(60), client.ville)


    # ---------- Outils ----------

    @staticmethod
    def _creer_paiement(client: str, montant: float, jour: date, heure: int, minute: int, ville: str) -> Transaction:
        """Paiement sans identifiant : les identifiants sont attribués une fois tout trié."""
        return Transaction("", client, round(montant, 2), datetime.combine(jour, time(heure, minute)), ville, PAYS_HABITUEL)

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


