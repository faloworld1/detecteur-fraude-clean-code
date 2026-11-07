"""Partie A — ChargeurCSV : lit un fichier de paiements et met les étiquettes à part."""

import csv
import warnings
from datetime import datetime
from pathlib import Path

from fraude.transaction import Transaction

FORMAT_DATE = "%Y-%m-%d %H:%M"
COLONNES_ATTENDUES = {"id_transaction", "client", "montant", "date_heure", "ville", "pays", "est_fraude"}


class ChargeurCSV:
    """Lit un fichier CSV de paiements au format décrit dans CONTRAT.md (section 2)."""

    def charger(self, chemin: str) -> tuple[list[Transaction], dict[str, bool]]:
        """Renvoie les transactions et, à part, les étiquettes {id_transaction: est_fraude}.

        Les lignes mal formées sont ignorées avec un avertissement qui donne leur numéro.
        """
        fichier = Path(chemin)
        if not fichier.exists():
            raise FileNotFoundError(f"Fichier de paiements introuvable : {chemin}")

        transactions: list[Transaction] = []
        etiquettes: dict[str, bool] = {}
        with fichier.open(encoding="utf-8", newline="") as flux:
            lecteur = csv.DictReader(flux)
            self._verifier_colonnes(lecteur.fieldnames)
            for numero_ligne, ligne in enumerate(lecteur, start=2):
                try:
                    transaction, est_fraude = self._lire_ligne(ligne)
                except (ValueError, TypeError) as erreur:
                    warnings.warn(f"Ligne {numero_ligne} ignorée : {erreur}")
                    continue
                transactions.append(transaction)
                etiquettes[transaction.id_transaction] = est_fraude
        return transactions, etiquettes


    @staticmethod
    def _verifier_colonnes(colonnes: list[str] | None) -> None:
        """Refuse un fichier qui n'a pas toutes les colonnes du contrat."""
        manquantes = COLONNES_ATTENDUES - set(colonnes or [])
        if manquantes:
            raise ValueError(f"Colonnes manquantes dans le fichier : {sorted(manquantes)}")

    def _lire_ligne(self, ligne: dict[str, str]) -> tuple[Transaction, bool]:
        """Transforme une ligne du fichier en Transaction et en étiquette."""
        transaction = Transaction(
            id_transaction=ligne["id_transaction"],
            client=ligne["client"],
            montant=float(ligne["montant"]),
            date_heure=datetime.strptime(ligne["date_heure"], FORMAT_DATE),
            ville=ligne["ville"],
            pays=ligne["pays"],
        )
        return transaction, self._lire_etiquette(ligne["est_fraude"])

    @staticmethod
    def _lire_etiquette(valeur: str) -> bool:
        """Convertit « oui » / « non » en True / False."""
        if valeur == "oui":
            return True
        if valeur == "non":
            return False
        raise ValueError(f"est_fraude doit valoir 'oui' ou 'non', pas '{valeur}'")


