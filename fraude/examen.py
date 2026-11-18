"""Partie C — Examen détaillé d'un paiement : le résultat de chaque détecteur, pour l'interface."""

from collections import Counter
from dataclasses import dataclass

from fraude.detecteurs.base import Detecteur, Signal
from fraude.score import ScoreRisque
from fraude.transaction import Transaction


@dataclass(frozen=True)
class LigneExamen:
    """Le résultat d'un détecteur, avec le nom qu'il porte dans config.json."""

    detecteur: str
    signal: Signal


@dataclass(frozen=True)
class Examen:
    """Tout ce que l'écran de verdict affiche : le paiement, chaque contrôle et le score."""

    paiement: Transaction
    historique: tuple[Transaction, ...]
    lignes: tuple[LigneExamen, ...]
    score: float
    est_alerte: bool

    @property
    def lignes_declenchees(self) -> tuple[LigneExamen, ...]:
        """Les contrôles qui trouvent le paiement inhabituel."""
        return tuple(ligne for ligne in self.lignes if ligne.signal.declenche)


class Examinateur:
    """Interroge chaque détecteur, puis demande le score au ScoreRisque de la Partie B.

    Contrairement au pipeline, qui ne renvoie que « une alerte ou rien », l'examen garde le
    résultat de tous les détecteurs, même sans alerte. Les règles restent celles des détecteurs.
    """

    def __init__(self, detecteurs_nommes: dict[str, Detecteur], score: ScoreRisque) -> None:
        self._detecteurs = dict(detecteurs_nommes)
        self._score = score

    def examiner(self, paiement: Transaction, historique: list[Transaction]) -> Examen:
        """Examine le paiement avec l'historique antérieur du même client, comme le pipeline."""
        passe = sorted(
            (p for p in historique if p.client == paiement.client and p.date_heure < paiement.date_heure),
            key=lambda p: p.date_heure,
        )
        lignes = tuple(
            LigneExamen(nom, detecteur.analyser(paiement, list(passe)))
            for nom, detecteur in self._detecteurs.items()
        )
        signaux = [ligne.signal for ligne in lignes]
        score = self._score.calculer(signaux)
        est_alerte = any(s.declenche for s in signaux) and self._score.est_alerte(score)
        return Examen(paiement, tuple(passe), lignes, score, est_alerte)


def resume_habitudes(historique: tuple[Transaction, ...] | list[Transaction]) -> str:
    """Résume les habitudes d'un client : sa ville principale, ses heures et ses montants."""
    if not historique:
        return "pas encore d'historique"
    ville, _ = Counter(p.ville for p in historique).most_common(1)[0]
    heures = [p.date_heure.hour for p in historique]
    montants = [p.montant for p in historique]
    return (
        f"{ville}, entre {min(heures)} h et {max(heures)} h, "
        f"{min(montants):.0f} € à {max(montants):.0f} €"
    )
