"""Partie C — Evaluateur et Metriques. Voir CONTRAT.md, section 9."""

from fraude.alerte import Alerte


def evaluer_et_afficher(alertes: list[Alerte], etiquettes: dict[str, bool]) -> None:
    """Calcule le bilan de la détection et l'affiche dans la console."""
    total_fraudes = sum(1 for est_fraude in etiquettes.values() if est_fraude)
    total_alertes = len(alertes)
    trouvees = sum(
        1 for alerte in alertes if etiquettes.get(alerte.transaction.id_transaction, False)
    )
    manquees = total_fraudes - trouvees
    fausses_alertes = total_alertes - trouvees
    precision = trouvees / total_alertes
    rappel = trouvees / total_fraudes

    print("=== Bilan de la détection ===")
    print(f"Fraudes trouvées : {trouvees} sur {total_fraudes}")
    print(f"Fraudes manquées : {manquees}")
    print(f"Fausses alertes : {fausses_alertes}")
    print(f"Précision : {precision:.0%}")
    print(f"Rappel : {rappel:.0%}")
