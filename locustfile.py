"""Test de performance Locust pour l'application GUDLFT.

Simule des secretaires de club qui se connectent, consultent les points et
reservent des places. A lancer avec 6 utilisateurs (valeur par defaut des
specifications) contre un serveur demarre via `flask run`.

Chaque reponse est verifiee sur son CONTENU (pas seulement le code HTTP 200),
et les reservations sont classees en deux mesures distinctes :
  - `/purchasePlaces [acceptee]` : la reservation passe, les points sont mis a jour ;
  - `/purchasePlaces [refusee]`  : une regle metier refuse (plus de points,
    plafond de 12 places, competition complete...).

A l'arret, les seuils des specifications sont controles automatiquement :
le code de sortie de Locust vaut 1 si un seuil est depasse ou si une requete
echoue.

Exemple (sans interface, resultats exportes dans perf/) :
    locust -f locustfile.py --host http://127.0.0.1:5000 --users 6 \
        --spawn-rate 1 --run-time 60s --headless \
        --csv perf/resultats --html perf/rapport_locust.html
"""
import logging
import random

from locust import HttpUser, between, events, task

# --- Seuils des specifications fonctionnelles (en millisecondes) ---------
SEUIL_LISTE_COMPETITIONS_MS = 5000
SEUIL_MISE_A_JOUR_POINTS_MS = 2000

# --- Jeu de donnees (clubs et competitions a venir de la base d'origine) --
CLUBS = [
    ("Simply Lift", "john@simplylift.co"),
    ("Iron Temple", "admin@irontemple.com"),
    ("She Lifts", "kate@shelifts.co.uk"),
    ("Thunder Lifters", "contact@thunderlifters.com"),
    ("Steel Peak", "secretary@steelpeak.org"),
    ("Coastal Crew", "hello@coastalcrew.co"),
]
COMPETITIONS_A_VENIR = ["Spring Festival", "Fall Classic"]

# --- Marqueurs de contenu attendus dans les pages ------------------------
MARQUEUR_ACCUEIL = "GUDLFT Registration Portal"
MARQUEUR_TABLEAU = "Tableau des points des clubs"
MARQUEUR_RESUME = "Points available:"
MARQUEUR_RESERVATION_OK = "Great-booking complete!"
# Extraits des messages de refus de booking.py (sans apostrophe, echappee en HTML).
MARQUEURS_REFUS = (
    "reservation impossible",
    "superieur a zero",
    "assez de points",
    "plus de 12 places",
    "places disponibles",
)

# Noms des mesures utilises pour le controle des seuils.
NOM_CONNEXION = "/showSummary"
NOM_RESERVATION_ACCEPTEE = "/purchasePlaces [acceptee]"
NOM_RESERVATION_REFUSEE = "/purchasePlaces [refusee]"


class SecretaireUser(HttpUser):
    """Secretaire de club : chaque utilisateur virtuel represente un club."""

    # Pause de 1 a 2 secondes entre deux actions (simule un humain).
    wait_time = between(1, 2)

    def on_start(self) -> None:
        self.club_nom, self.club_email = random.choice(CLUBS)

    def _requete_verifiee(self, methode: str, url: str, attendu: str,
                          **kwargs) -> None:
        """Envoie la requete et la marque en echec si `attendu` est absent."""
        with self.client.request(methode, url, catch_response=True,
                                 **kwargs) as reponse:
            if attendu in reponse.text:
                reponse.success()
            else:
                reponse.failure(f"Contenu attendu absent : {attendu!r}")

    @task
    def page_accueil(self) -> None:
        self._requete_verifiee("GET", "/", MARQUEUR_ACCUEIL)

    @task
    def tableau_des_points(self) -> None:
        # Tableau public des points (phase 2).
        self._requete_verifiee("GET", "/pointsBoard", MARQUEUR_TABLEAU)

    @task
    def connexion_et_liste_competitions(self) -> None:
        # Connexion : affiche la liste des competitions (seuil : < 5 s).
        self._requete_verifiee("POST", "/showSummary", MARQUEUR_RESUME,
                               data={"email": self.club_email})

    @task
    def reservation(self) -> None:
        # Reservation d'une place : met a jour les points (seuil : < 2 s).
        donnees = {
            "competition": random.choice(COMPETITIONS_A_VENIR),
            "club": self.club_nom,
            "places": "1",
        }
        with self.client.post("/purchasePlaces", data=donnees,
                              catch_response=True) as reponse:
            texte = reponse.text
            if MARQUEUR_RESERVATION_OK in texte:
                reponse.request_meta["name"] = NOM_RESERVATION_ACCEPTEE
                reponse.success()
            elif any(marqueur in texte for marqueur in MARQUEURS_REFUS):
                # Refus metier attendu : comportement correct de l'application.
                reponse.request_meta["name"] = NOM_RESERVATION_REFUSEE
                reponse.success()
            else:
                reponse.failure("Ni confirmation ni refus metier dans la page")


def seuils_depasses(stats) -> list:
    """Renvoie la liste des seuils depasses (sur le temps maximal observe)."""
    controles = [
        (NOM_CONNEXION, SEUIL_LISTE_COMPETITIONS_MS),
        (NOM_RESERVATION_ACCEPTEE, SEUIL_MISE_A_JOUR_POINTS_MS),
        (NOM_RESERVATION_REFUSEE, SEUIL_MISE_A_JOUR_POINTS_MS),
    ]
    depassements = []
    for nom, seuil in controles:
        entree = stats.entries.get((nom, "POST"))
        if entree is not None and entree.max_response_time > seuil:
            depassements.append(
                f"{nom} : {entree.max_response_time:.0f} ms > {seuil} ms")
    return depassements


@events.quitting.add_listener
def controler_seuils(environment, **_kwargs) -> None:
    """Fixe le code de sortie a 1 si un seuil est depasse ou une requete echoue."""
    depassements = seuils_depasses(environment.stats)
    for message in depassements:
        logging.error("[SEUIL DEPASSE] %s", message)
    if depassements or environment.stats.total.fail_ratio > 0:
        environment.process_exit_code = 1
    else:
        logging.info("[OK] Seuils des specifications respectes, 0 echec.")
