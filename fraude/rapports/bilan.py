"""Partie C — RapportBilan : compare les métriques de plusieurs versions côte à côte."""

from fraude.evaluation import Metriques

LARGEUR_LIBELLE = 20
LARGEUR_COLONNE = 10


class RapportBilan:
    """Affiche les métriques de chaque version dans un tableau, une colonne par version."""

    def ecrire(self, metriques_par_version: dict[str, Metriques]) -> None:
        """Affiche le tableau comparatif, sans rien calculer."""
        versions = list(metriques_par_version)
        lignes = [
            ("Fraudes trouvées", lambda m: f"{m.trouvees} / {m.total_fraudes}"),
            ("Fraudes manquées", lambda m: str(m.manquees)),
            ("Fausses alertes", lambda m: str(m.fausses_alertes)),
            ("Précision", lambda m: f"{m.precision:.0%}"),
            ("Rappel", lambda m: f"{m.rappel:.0%}"),
        ]
        print(f"=== Bilan {' / '.join(versions)} ===")
        print(self._ligne("", versions))
        for libelle, valeur in lignes:
            print(self._ligne(libelle, [valeur(metriques_par_version[v]) for v in versions]))

    @staticmethod
    def _ligne(libelle: str, valeurs: list[str]) -> str:
        """Aligne le libellé à gauche et chaque valeur dans sa colonne."""
        return f"{libelle:<{LARGEUR_LIBELLE}}" + "".join(f"{valeur:>{LARGEUR_COLONNE}}" for valeur in valeurs)
