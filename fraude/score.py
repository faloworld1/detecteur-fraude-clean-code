"""Calcul du score indicatif et décision de déclenchement d'une alerte."""

from math import fsum, isfinite

from fraude.detecteurs.base import Signal


class ScoreRisque:
    """Agrège les signaux sans interpréter le score comme une probabilité."""

    def __init__(self, seuil_alerte: float) -> None:
        if (
            not isinstance(seuil_alerte, (int, float))
            or isinstance(seuil_alerte, bool)
            or not isfinite(seuil_alerte)
        ):
            raise ValueError("Le seuil d'alerte doit être un nombre fini.")
        if not 0 <= seuil_alerte <= 1:
            raise ValueError("Le seuil d'alerte doit être compris entre 0 et 1.")

        self.seuil_alerte = float(seuil_alerte)

    def calculer(self, signaux: list[Signal]) -> float:
        """Additionne les poids actifs et plafonne la somme à 1."""
        total = fsum(signal.poids for signal in signaux if signal.declenche)
        return min(total, 1.0)

    def est_alerte(self, score: float) -> bool:
        """Applique un seuil inclusif pour ne pas écarter un score égal au seuil."""
        if (
            not isinstance(score, (int, float))
            or isinstance(score, bool)
            or not isfinite(score)
        ):
            raise ValueError("Le score doit être un nombre fini.")
        if not 0 <= score <= 1:
            raise ValueError("Le score doit être compris entre 0 et 1.")
        return score >= self.seuil_alerte
