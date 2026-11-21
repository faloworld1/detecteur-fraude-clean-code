"""Partie C — Interface « FRAUDE » avec la bibliothèque rich (bonus : le programme marche sans elle)."""

from collections.abc import Callable
from dataclasses import dataclass

from rich import box
from rich.align import Align
from rich.columns import Columns
from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from fraude.alerte import Alerte
from fraude.evaluation import Metriques
from fraude.examen import Examen, resume_habitudes
from fraude.menu_demo import RetourAccueil

CORAIL, OR, CIEL, VERT, GRIS, GRIS_CLAIR, ROUGE = (
    "#ff6b6b", "#ffd166", "#8ecae6", "#52b788", "#6c757d", "#adb5bd", "#ff4d6d")
LARGEUR_JAUGE = 40
LARGEUR_BARRE = 12

# Nom de chaque détecteur pour un public non spécialiste ; un détecteur inconnu garde son nom.
DETECTEURS_LISIBLES = {
    "seuil": ("💶", "Montant"),
    "frequence": ("⏱️ ", "Rapidité"),
    "horaire": ("🌙", "Heure"),
    "lieu": ("🌍", "Pays"),
    "statistique": ("📈", "Habitudes"),
    "lof": ("🤖", "Modèle IA"),
}
NOMBRES = ["Aucun", "Un", "Deux", "Trois", "Quatre", "Cinq", "Six"]

TITRE = [
    "███████╗██████╗  █████╗ ██╗   ██╗██████╗ ███████╗",
    "██╔════╝██╔══██╗██╔══██╗██║   ██║██╔══██╗██╔════╝",
    "█████╗  ██████╔╝███████║██║   ██║██║  ██║█████╗  ",
    "██╔══╝  ██╔══██╗██╔══██║██║   ██║██║  ██║██╔══╝  ",
    "██║     ██║  ██║██║  ██║╚██████╔╝██████╔╝███████╗",
    "╚═╝     ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝ ╚═════╝ ╚══════╝",
]
DEGRADE_TITRE = ["#ff4d6d", "#ff6b6b", "#ff8e53", "#ffb347", "#ffd166", "#f9f871"]


def libelle_detecteur(nom: str, avec_icone: bool = True) -> str:
    """« 🌙 Heure » (ou « Heure ») pour le détecteur « horaire »."""
    icone, libelle = DETECTEURS_LISIBLES.get(nom, ("•", nom))
    return f"{icone} {libelle}" if avec_icone else libelle


def _minuscule_initiale(texte: str) -> str:
    """Met seulement la première lettre en minuscule : « Modèle IA » devient « modèle IA »."""
    return texte[:1].lower() + texte[1:]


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


def touche(nom: str) -> Text:
    """Une touche du clavier, toujours dessinée de la même façon."""
    return Text(f" {nom} ", style=f"bold black on {OR}")


def barre_aide(*touches: tuple[str, str]) -> Panel:
    """La barre du bas : les seules touches utiles à cet écran."""
    texte = Text("AIDE  ", style=f"bold italic {OR}")
    for numero, (nom, action) in enumerate(touches):
        if numero:
            texte.append("  │  ", style=GRIS)
        texte.append_text(touche(nom))
        texte.append(f" {action}", style=GRIS_CLAIR)
    return Panel(Align.center(texte), box=box.HORIZONTALS, border_style=GRIS)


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
            nom = libelle_detecteur(ligne.detecteur)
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


class EcranComparaison:
    """Compare les versions côte à côte : fraudes trouvées, fausses alertes, précision et rappel."""

    def __init__(self, console: Console) -> None:
        self._console = console

    def afficher(
        self,
        metriques_par_version: dict[str, Metriques],
        detecteurs_par_version: dict[str, list[str]],
        nombre_paiements: int,
    ) -> None:
        """Affiche le tableau des versions, puis la phrase à retenir."""
        total_fraudes = next(iter(metriques_par_version.values())).total_fraudes
        paiements = f"{nombre_paiements:,}".replace(",", " ")
        question = f"Les mêmes {paiements} paiements, {total_fraudes} fraudes cachées : qui en trouve le plus ?"
        self._console.print(fil_ariane("🏠 Accueil", "📊 Comparer les versions"))
        self._console.print(Align.center(Text(question, style=f"bold {OR}")))
        self._console.print()
        tableau = self._tableau(metriques_par_version, detecteurs_par_version)
        self._console.print(Panel(tableau, border_style=CORAIL, box=box.ROUNDED, padding=(1, 2)))
        self._console.print(Align.center(self._a_retenir(metriques_par_version)))

    @staticmethod
    def _tableau(
        metriques_par_version: dict[str, Metriques], detecteurs_par_version: dict[str, list[str]]
    ) -> Table:
        tableau = Table(box=box.SIMPLE_HEAD, header_style=f"bold {CIEL}", expand=True)
        colonnes = (("Version", "left"), ("Détecteurs", "left"), ("Fraudes trouvées", "left"),
                    ("Fausses alertes", "right"), ("Précision", "right"), ("Rappel", "right"))
        for colonne, alignement in colonnes:
            tableau.add_column(colonne, justify=alignement, no_wrap=colonne in ("Détecteurs", "Fraudes trouvées"))
        deja_vus: list[str] = []
        for version, metriques in metriques_par_version.items():
            nouveaux = [nom for nom in detecteurs_par_version[version] if nom not in deja_vus]
            noms = ", ".join(_minuscule_initiale(libelle_detecteur(nom, avec_icone=False)) for nom in nouveaux)
            tableau.add_row(
                Text(version, style="bold white"),
                Text(f"+ {noms}" if deja_vus else noms, style=GRIS_CLAIR),
                _barre(metriques.trouvees, metriques.total_fraudes),
                str(metriques.fausses_alertes),
                f"{metriques.precision:.0%}".replace("%", " %"),
                f"{metriques.rappel:.0%}".replace("%", " %"),
            )
            deja_vus += nouveaux
        return tableau

    @staticmethod
    def _a_retenir(metriques_par_version: dict[str, Metriques]) -> Text:
        versions = list(metriques_par_version)
        texte = Text(justify="center")
        if len(versions) > 1:
            premiere, derniere = metriques_par_version[versions[0]], metriques_par_version[versions[-1]]
            texte.append("À retenir : ", style=f"bold {OR}")
            if derniere.fausses_alertes == premiere.fausses_alertes:
                fausses = "sans fausse alerte de plus"
            else:
                fausses = f"avec {derniere.fausses_alertes} fausses alertes au lieu de {premiere.fausses_alertes}"
            texte.append(
                f"la {versions[-1]} trouve {derniere.trouvees} fraudes sur {derniere.total_fraudes}, "
                f"contre {premiere.trouvees} pour la {versions[0]}, {fausses}.\n",
                style="white",
            )
        texte.append("Pour passer d'une version à l'autre, le pipeline n'a pas changé d'une ligne.",
                     style=f"italic {GRIS_CLAIR}")
        return texte


def _barre(trouvees: int, total: int) -> Text:
    """Une petite barre verte proportionnelle aux fraudes trouvées, suivie de « 8 / 20 »."""
    remplies = round(trouvees / total * LARGEUR_BARRE) if total else 0
    barre = Text("█" * remplies, style=VERT)
    barre.append("░" * (LARGEUR_BARRE - remplies), style="#495057")
    barre.append(f"  {trouvees} / {total}", style="bold white")
    return barre


@dataclass(frozen=True)
class Action:
    """Une action de l'accueil : sa touche, sa carte et ce qu'elle lance."""

    touche: str
    icone: str
    titre: str
    aide: str
    lancer: Callable[[], None]


class Accueil:
    """L'écran d'accueil et sa boucle : on choisit une action par son numéro, Q pour quitter."""

    COULEURS_CARTES = (CORAIL, CIEL, OR)
    TOUCHE_QUITTER = "Q"

    def __init__(
        self, console: Console, actions: list[Action], statut: list[str], lire: Callable[[str], str] = input
    ) -> None:
        self._console = console
        self._actions = {action.touche: action for action in actions}
        self._statut = statut
        self._lire = lire
        self._message = ""

    def lancer(self) -> None:
        """Affiche l'accueil jusqu'à ce qu'on tape Q ; chaque action ramène ensuite à l'accueil."""
        while True:
            self._afficher()
            choix = self._demander("Votre choix : ").upper()
            if choix == self.TOUCHE_QUITTER:
                self._console.print("À bientôt !", style=f"bold {OR}")
                return
            action = self._actions.get(choix)
            if action is None:
                self._message = f"Choix invalide : tapez {self._touches_possibles()}."
                continue
            self._console.clear()
            try:
                action.lancer()
            except RetourAccueil:
                continue
            self._console.print(barre_aide(("Entrée", "revenir à l'accueil")))
            self._demander("")

    def _demander(self, question: str) -> str:
        """Lit une réponse ; si plus rien ne peut être lu, on fait comme si Q avait été tapé."""
        try:
            return self._lire(question).strip()
        except EOFError:
            return self.TOUCHE_QUITTER

    def _touches_possibles(self) -> str:
        return ", ".join(self._actions) + f" ou {self.TOUCHE_QUITTER}"

    def _afficher(self) -> None:
        self._console.clear()
        self._console.print(self._titre())
        self._console.print(self._barre_statut())
        self._console.print()
        self._console.print(Align.center(Text("Que voulez-vous faire ?", style=f"bold {OR}")))
        self._console.print()
        self._console.print(Align.center(Columns(self._cartes(), padding=(0, 2))))
        if self._message:
            self._console.print(Align.center(Text(self._message, style=f"bold {ROUGE}")))
            self._message = ""
        premiere, derniere = list(self._actions)[0], list(self._actions)[-1]
        self._console.print(barre_aide((premiere, "à"), (derniere, "choisir"), (self.TOUCHE_QUITTER, "quitter")))

    @staticmethod
    def _titre() -> Panel:
        texte = Text()
        for ligne, couleur in zip(TITRE, DEGRADE_TITRE):
            texte.append(ligne + "\n", style=f"bold {couleur}")
        texte.append("Un paiement vous paraît étrange ? Le détecteur vous dit pourquoi.", style=f"italic {CIEL}")
        return Panel(Align.center(texte), box=box.DOUBLE, border_style=CORAIL, padding=(1, 2))

    def _barre_statut(self) -> Panel:
        texte = Text()
        for morceau in self._statut:
            texte.append(morceau, style=GRIS_CLAIR)
            texte.append("  │  ", style=GRIS)
        texte.append("● prêt", style=f"bold {VERT}")
        return Panel(Align.center(texte), box=box.ROUNDED, border_style=GRIS)

    def _cartes(self) -> list[Panel]:
        cartes = []
        for numero, action in enumerate(self._actions.values()):
            couleur = self.COULEURS_CARTES[numero % len(self.COULEURS_CARTES)]
            corps = Text(justify="center")
            corps.append(f"{action.icone}\n", style="bold")
            corps.append(f"{action.titre}\n", style="bold white")
            corps.append(action.aide, style=f"italic {GRIS_CLAIR}")
            cartes.append(Panel(corps, title=touche(f"0{action.touche}"), title_align="left",
                                subtitle=Text("◈◈◈", style=couleur), subtitle_align="right",
                                border_style=couleur, box=box.ROUNDED, width=28, padding=(1, 1)))
        return cartes


NOMBRE_MAX_ALERTES = 15


class EcranAnalyse:
    """Montre les alertes d'un fichier, les plus graves d'abord, puis le bilan dans un cadre."""

    def __init__(self, console: Console, nombre_max: int = NOMBRE_MAX_ALERTES) -> None:
        self._console = console
        self._nombre_max = nombre_max

    def afficher(
        self, alertes: list[Alerte], metriques: Metriques, etiquettes: dict, version: str, chemin_export: str
    ) -> None:
        """Affiche le tableau des alertes, le bilan chiffré et l'endroit où tout est exporté."""
        self._console.print(fil_ariane("🏠 Accueil", "📂 Analyser le fichier"))
        titre = f"{len(alertes)} paiements suspects repérés par la {version}, du plus grave au moins grave"
        self._console.print(Align.center(Text(titre, style=f"bold {OR}")))
        self._console.print()
        triees = sorted(alertes, key=lambda alerte: alerte.score, reverse=True)
        tableau = self._tableau(triees[: self._nombre_max], etiquettes)
        self._console.print(Panel(tableau, border_style=CORAIL, box=box.ROUNDED))
        cachees = len(triees) - self._nombre_max
        if cachees > 0:
            self._console.print(Text(f"… et {cachees} autres alertes, dans le fichier exporté.", style=GRIS_CLAIR))
        self._console.print(Panel(self._bilan(metriques), title="Bilan de la détection", title_align="left",
                                  border_style=CIEL, box=box.ROUNDED, padding=(0, 2)))
        export = f"Toutes les alertes, avec leurs explications complètes, sont dans : {chemin_export}"
        self._console.print(Text(export, style=f"italic {GRIS_CLAIR}"))

    def _tableau(self, alertes: list[Alerte], etiquettes: dict) -> Table:
        tableau = Table(box=box.SIMPLE_HEAD, header_style=f"bold {CIEL}", expand=True)
        for colonne, alignement in (("Score", "right"), ("Paiement", "left"), ("Client", "left"),
                                    ("Montant", "right")):
            tableau.add_column(colonne, justify=alignement, no_wrap=True)
        tableau.add_column("Pourquoi", ratio=1, no_wrap=True,
                           overflow="ellipsis")
        tableau.add_column("Vraiment ?", no_wrap=True)
        for alerte in alertes:
            paiement = alerte.transaction
            tableau.add_row(
                self._score(alerte.score),
                paiement.id_transaction,
                paiement.client,
                f"{nombre_decimal(paiement.montant)} €",
                Text(alerte.explication, style=GRIS_CLAIR),
                self._verite(etiquettes.get(paiement.id_transaction)),
            )
        return tableau

    @staticmethod
    def _score(score: float) -> Text:
        """Rouge si très risqué, corail si risqué, jaune juste au-dessus du seuil."""
        couleur = ROUGE if score >= 0.9 else CORAIL if score >= 0.7 else OR
        return Text(nombre_decimal(score), style=f"bold {couleur}")

    @staticmethod
    def _verite(etiquette: object) -> Text:
        """Ce que disent les vraies réponses : une vraie fraude, ou un client honnête (fausse alerte)."""
        if etiquette in (True, "oui"):
            return Text("✔ fraude", style=f"bold {VERT}")
        return Text("✘ honnête", style=GRIS)

    @staticmethod
    def _bilan(metriques: Metriques) -> Table:
        grille = Table.grid(padding=(0, 3))
        grille.add_column(style=GRIS_CLAIR)
        grille.add_column(style="bold white")
        grille.add_row("Fraudes trouvées", _barre(metriques.trouvees, metriques.total_fraudes))
        grille.add_row("Fraudes manquées", str(metriques.manquees))
        grille.add_row("Fausses alertes", str(metriques.fausses_alertes))
        grille.add_row("Précision", f"{metriques.precision:.0%}".replace("%", " %"))
        grille.add_row("Rappel", f"{metriques.rappel:.0%}".replace("%", " %"))
        return grille
