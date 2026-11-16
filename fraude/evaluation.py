"""Partie C — Evaluateur et Metriques. Voir CONTRAT.md, section 9."""

from dataclasses import dataclass

from fraude.alerte import Alerte


def _proportion(partie: int, total: int) -> float:
    """Divise partie par total, ou renvoie 0.0 quand le total vaut zéro."""
    if total == 0:
        return 0.0
    return partie / total


@dataclass(frozen=True)
class Metriques:
    """Bilan chiffré de la détection, obtenu en comparant les alertes aux étiquettes."""

    trouvees: int
    total_fraudes: int
    total_alertes: int

    @property
    def manquees(self) -> int:
        """Fraudes que le programme n'a pas signalées."""
        return self.total_fraudes - self.trouvees

    @property
    def fausses_alertes(self) -> int:
        """Alertes qui visent un paiement honnête."""
        return self.total_alertes - self.trouvees

    @property
    def precision(self) -> float:
        """Part des alertes qui sont de vraies fraudes (0.0 s'il n'y a aucune alerte)."""
        return _proportion(self.trouvees, self.total_alertes)

    @property
    def rappel(self) -> float:
        """Part des vraies fraudes qui ont été signalées (0.0 s'il n'y a aucune fraude)."""
        return _proportion(self.trouvees, self.total_fraudes)


class Evaluateur:
    """Compare les alertes aux étiquettes : c'est la seule classe qui lit les étiquettes."""

    def evaluer(self, alertes: list[Alerte], etiquettes: dict[str, bool]) -> Metriques:
        """Compte les fraudes, les alertes et les bonnes alertes."""
        self._verifier_etiquettes(alertes, etiquettes)
        total_fraudes = sum(1 for est_fraude in etiquettes.values() if est_fraude)
        trouvees = sum(1 for alerte in alertes if etiquettes[alerte.transaction.id_transaction])
        return Metriques(
            trouvees=trouvees,
            total_fraudes=total_fraudes,
            total_alertes=len(alertes),
        )

    @staticmethod
    def _verifier_etiquettes(alertes: list[Alerte], etiquettes: dict[str, bool]) -> None:
        """Refuse une alerte sans étiquette : c'est le signe d'un problème ailleurs."""
        sans_etiquette = [
            alerte.transaction.id_transaction
            for alerte in alertes
            if alerte.transaction.id_transaction not in etiquettes
        ]
        if sans_etiquette:
            raise ValueError(f"Alertes sans étiquette : {', '.join(sans_etiquette)}")
