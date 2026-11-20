"""Partie C — Menu de démo numéroté (27 combinaisons). Voir CONTRAT.md, section 11."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime, time

from fraude.alerte import Alerte
from fraude.pipeline import Pipeline
from fraude.transaction import Transaction

ID_PAIEMENT_DEMO = "DEMO"
CHOIX_POSSIBLES = ("1", "2", "3")
TOUCHE_RETOUR = "Q"


class RetourAccueil(Exception):
    """Levée quand le public tape Q pendant les questions : on abandonne et on revient à l'accueil."""


@dataclass(frozen=True)
class Lieu:
    """Un lieu proposé au public : son libellé, sa ville et son pays."""

    libelle: str
    ville: str
    pays: str


class MenuDemo:
    """Fait composer un paiement de Camille par le public, puis affiche le verdict du pipeline."""

    def __init__(
        self,
        reglages: dict,
        pipeline: Pipeline,
        historique: list[Transaction],
        lire: Callable[[str], str] = input,
        afficher: Callable[[str], None] = print,
    ) -> None:
        self._client = reglages["client"]
        self._jour = date.fromisoformat(reglages["date"])
        self.montants = list(reglages["montants"])
        self.heures = list(reglages["heures"])
        self.lieux = [Lieu(**lieu) for lieu in reglages["lieux"]]
        self._pipeline = pipeline
        self._historique = historique
        self._lire = lire
        self._afficher = afficher
        self._secours = self._lire_secours(reglages["combinaison_secours"])

    # ---------- Ce que le menu fait ----------

    def lancer(self) -> Alerte | None:
        """Fait composer le paiement par le public, puis affiche le verdict du pipeline."""
        paiement = self.composer_paiement()
        self._afficher("Analyse en cours…")
        alerte = self._pipeline.analyser_transaction(paiement, self._historique)
        self._afficher_verdict(alerte)
        return alerte

    def composer_paiement(self) -> Transaction:
        """Pose les trois questions et renvoie le paiement composé par le public."""
        self._afficher("À vous de jouer ! Composez un paiement pour Camille :")
        self._afficher("un montant, une heure et un lieu. Notre détecteur va-t-il le repérer ?")
        montant = self.montants[self._demander("Montant", [_libelle_montant(m) for m in self.montants], 0)]
        heure = self.heures[self._demander("Heure", self.heures, 1)]
        lieu = self.lieux[self._demander("Lieu", [lieu.libelle for lieu in self.lieux], 2)]
        self._afficher(f"\nPaiement créé : {_libelle_montant(montant)} — {heure} — {lieu.libelle}")
        return self._creer_paiement(montant, heure, lieu)

    def analyser(self, montant: float, heure: str, lieu: Lieu) -> Alerte | None:
        """Crée le paiement de démo et le fait analyser par le pipeline, avec l'historique antérieur."""
        paiement = self._creer_paiement(montant, heure, lieu)
        return self._pipeline.analyser_transaction(paiement, self._historique)

    # ---------- Les petites aides ----------

    def _demander(self, titre: str, libelles: list[str], numero_bloc: int) -> int:
        """Affiche un bloc de 3 choix et renvoie le numéro choisi (de 0 à 2), sans jamais planter."""
        self._afficher(f"\n{titre} ?")
        for numero, libelle in enumerate(libelles, start=1):
            self._afficher(f"  {numero}. {libelle}")
        while True:
            try:
                reponse = self._lire("Votre choix (1, 2 ou 3 ; Entrée = je choisis pour vous ; Q = accueil) : ").strip()
            except EOFError:
                reponse = ""
            if reponse.upper() == TOUCHE_RETOUR:
                raise RetourAccueil
            if reponse == "":
                return self._secours[numero_bloc]
            if reponse in CHOIX_POSSIBLES:
                return int(reponse) - 1
            self._afficher("Choix invalide : tapez 1, 2 ou 3, ou appuyez sur Entrée.")

    def _creer_paiement(self, montant: float, heure: str, lieu: Lieu) -> Transaction:
        """Le paiement de démo est daté du jour fixé dans config.json, après tout l'historique."""
        date_heure = datetime.combine(self._jour, time.fromisoformat(heure))
        return Transaction(
            ID_PAIEMENT_DEMO, self._client, float(montant), date_heure, lieu.ville, lieu.pays
        )

    def _afficher_verdict(self, alerte: Alerte | None) -> None:
        if alerte is None:
            self._afficher("Pas d'alerte : ce paiement ressemble aux habitudes de Camille.")
        else:
            self._afficher(f"ALERTE — score {alerte.score:.2f} : {alerte.explication}")

    def _lire_secours(self, secours: dict) -> tuple[int, int, int]:
        """Traduit la combinaison de secours de config.json en numéros de choix."""
        libelles_lieux = [lieu.libelle for lieu in self.lieux]
        try:
            return (
                self.montants.index(secours["montant"]),
                self.heures.index(secours["heure"]),
                libelles_lieux.index(secours["lieu"]),
            )
        except ValueError as erreur:
            message = "La combinaison de secours de config.json ne fait pas partie des choix."
            raise ValueError(message) from erreur


def _libelle_montant(montant: float) -> str:
    """Écrit 1500 sous la forme « 1 500 € »."""
    return f"{montant:,.0f} €".replace(",", " ")
