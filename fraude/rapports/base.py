"""Partie C — Classe mère Rapport. Voir CONTRAT.md, section 10."""
from abc import ABC, abstractmethod

from fraude.alerte import Alerte
from fraude.evaluation import Metriques


class Rapport(ABC):
    """Présente les alertes et le bilan, sans rien calculer."""

    @abstractmethod
    def ecrire(self, alertes: list[Alerte], metriques: Metriques) -> None:
        """Présente les alertes et les métriques sous la forme propre à chaque rapport."""
        