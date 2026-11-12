"""Partie C — RapportConsole, en texte simple. Voir CONTRAT.md, section 10."""
from fraude.alerte import Alerte
from fraude.evaluation import Metriques
from fraude.rapports.base import Rapport


class RapportConsole(Rapport):
    """Affiche les alertes et le bilan dans le terminal, en texte simple."""

    def ecrire(self, alertes: list[Alerte], metriques: Metriques) -> None:
        """Affiche d'abord chaque alerte, puis le bilan chiffré."""
        self._afficher_alertes(alertes)
        self._afficher_bilan(metriques)

    @staticmethod
    def _afficher_alertes(alertes: list[Alerte]) -> None:
        print(f"=== Alertes ({len(alertes)}) ===")
        for alerte in alertes:
            paiement = alerte.transaction
            print(
                f"{paiement.id_transaction} | {paiement.client} | {paiement.montant:.2f} € | "
                f"score {alerte.score:.2f} | {alerte.explication}"
            )

    @staticmethod
    def _afficher_bilan(metriques: Metriques) -> None:
        print("=== Bilan de la détection ===")
        print(f"Fraudes trouvées : {metriques.trouvees} sur {metriques.total_fraudes}")
        print(f"Fraudes manquées : {metriques.manquees}")
        print(f"Fausses alertes : {metriques.fausses_alertes}")
        print(f"Précision : {metriques.precision:.0%}")
        print(f"Rappel : {metriques.rappel:.0%}")
        