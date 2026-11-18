"""Partie C — Interface « FRAUDE » avec la bibliothèque rich (bonus : le programme marche sans elle)."""

from rich import box
from rich.align import Align
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from fraude.examen import Examen, resume_habitudes

CORAIL, OR, CIEL, VERT, GRIS, GRIS_CLAIR, ROUGE = (
    "#ff6b6b", "#ffd166", "#8ecae6", "#52b788", "#6c757d", "#adb5bd", "#ff4d6d")
LARGEUR_JAUGE = 40

# Nom de chaque détecteur pour un public non spécialiste ; un détecteur inconnu garde son nom.
LIBELLES_DETECTEURS = {
    "seuil": "💶 Montant",
    "frequence": "⏱️  Rapidité",
    "horaire": "🌙 Heure",
    "lieu": "🌍 Pays",
    "statistique": "📈 Habitudes",
    "lof": "🤖 Modèle IA",
}
NOMBRES = ["Aucun", "Un", "Deux", "Trois", "Quatre", "Cinq", "Six"]


def nombre_decimal(valeur: float, decimales: int = 2) -> str:
    """Écrit un nombre à la française : 0,70 au lieu de 0.70."""
    return f"{valeur:.{decimales}f}".replace(".", ",")


def fil_ariane(*etapes: str) -> Panel:
    """« 🏠 Accueil › 🎯 Tester un paiement › Verdict », la dernière étape en couleur."""
    texte = Text()
    for numero, etape in enumerate(etapes):
        if numero:
            texte.append("  ›  ", style=GRIS)
        texte.append(etape, style=f"bold {CIEL}" if numero == len(etapes) - 1 else GRIS_CLAIR)
    return Panel(texte, box=box.ROUNDED, border_style=GRIS)


class EcranVerdict:
    """Affiche le verdict d'abord, puis la raison, le paiement, chaque contrôle et la jauge."""

    def __init__(self, console: Console, seuil_alerte: float) -> None:
        self._console = console
        self._seuil = seuil_alerte

    def afficher(self, examen: Examen) -> None:
        """Affiche l'écran complet du verdict pour cet examen."""
        contenu = Group(
            self._bandeau(examen), Text(""), self._pourquoi(examen), Text(""),
            self._carte_paiement(examen), self._tableau(examen), self._jauge(examen.score),
        )
        self._console.print(fil_ariane("🏠 Accueil", "🎯 Tester un paiement", "Verdict"))
        self._console.print(Panel(contenu, border_style=CORAIL, box=box.ROUNDED, padding=(1, 2)))

    @staticmethod
    def _bandeau(examen: Examen) -> Panel:
        if examen.est_alerte:
            message, fond, bord = "🚨  PAIEMENT SUSPECT  —  à vérifier par la banque", "#c9184a", ROUGE
        else:
            message, fond, bord = "✅  PAIEMENT NORMAL  —  rien à signaler", "#2d6a4f", VERT
        return Panel(
            Align.center(Text(message, style="bold white")), style=f"on {fond}", box=box.HEAVY, border_style=bord
        )

    @staticmethod
    def _pourquoi(examen: Examen) -> Text:
        nombre = len(examen.lignes_declenchees)
        client = examen.paiement.client
        if examen.est_alerte:
            pluriel = nombre > 1
            controles = f"{NOMBRES[nombre]} contrôle{'s' if pluriel else ''} trouve{'nt' if pluriel else ''}"
            phrase = f"{controles} ce paiement inhabituel pour {client}."
        elif nombre:
            phrase = "Un détail est inhabituel, mais le score reste sous le seuil d'alerte."
        else:
            phrase = f"Aucun contrôle ne trouve ce paiement inhabituel pour {client}."
        texte = Text(justify="center")
        texte.append("Pourquoi ? ", style=f"bold {OR}")
        texte.append(phrase + "\n", style="white")
        texte.append("Le programme signale et explique : il ne prouve pas qu'il s'agit d'une fraude.",
                     style=f"italic {GRIS_CLAIR}")
        return texte

    @staticmethod
    def _carte_paiement(examen: Examen) -> Table:
        paiement = examen.paiement
        carte = Table.grid(padding=(0, 1))
        carte.add_row("💳", Text(
            f"{nombre_decimal(paiement.montant)} €  ·  {paiement.date_heure:%d/%m/%Y à %H:%M}  ·  "
            f"{paiement.ville}, {paiement.pays}", style=f"bold {OR}"))
        carte.add_row("👤", Text(f"{paiement.client}  ·  d'habitude : {resume_habitudes(examen.historique)}",
                                 style=GRIS_CLAIR))
        return carte

    @staticmethod
    def _tableau(examen: Examen) -> Table:
        tableau = Table(box=box.SIMPLE, header_style=f"bold {CIEL}", expand=True, padding=(0, 1))
        colonnes = (("Contrôle", "left"), ("Résultat", "left"), ("Points", "right"), ("Explication", "left"))
        for colonne, alignement in colonnes:
            tableau.add_column(colonne, justify=alignement)
        for ligne in examen.lignes:
            signal = ligne.signal
            nom = LIBELLES_DETECTEURS.get(ligne.detecteur, ligne.detecteur)
            if signal.declenche:
                resultat = Text("⚠ inhabituel", style=f"bold {ROUGE}")
                points = Text(f"+{nombre_decimal(signal.poids, 1)}", style=f"bold {ROUGE}")
                explication = Text(signal.raison, style="white")
            else:
                resultat = Text("✔ normal", style=VERT)
                points = Text("—", style=GRIS)
                explication = Text(signal.raison or "rien d'inhabituel", style=GRIS_CLAIR)
            tableau.add_row(nom, resultat, points, explication)
        return tableau

    def _jauge(self, score: float) -> Group:
        jauge = Text("Score  ", style="bold")
        position_seuil = int(self._seuil * LARGEUR_JAUGE)
        for case in range(LARGEUR_JAUGE):
            if case < round(score * LARGEUR_JAUGE):
                jauge.append("█", style=VERT if case < position_seuil else ROUGE)
            else:
                jauge.append("░", style="#495057")
        couleur_score = ROUGE if score >= self._seuil else VERT
        jauge.append(f"  {nombre_decimal(score)} / 1", style=f"bold {couleur_score}")
        marge = " " * (7 + position_seuil)
        repere = Text(f"{marge}▲ seuil d'alerte {nombre_decimal(self._seuil)}", style=GRIS_CLAIR)
        return Group(jauge, repere)
