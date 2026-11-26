# Rapport de performance — GUDLFT

## 1. Objectif

Verifier que l'application tient les exigences de performance des
specifications fonctionnelles :

| Exigence | Seuil | Route mesuree |
|----------|-------|---------------|
| Recuperer la liste des competitions | **< 5 s** | `POST /showSummary` |
| Mettre a jour le total de points (reservation) | **< 2 s** | `POST /purchasePlaces` |
| Nombre d'utilisateurs simultanes par defaut | **6** | — |

> **En clair** : on fait « jouer » 6 secretaires de club virtuels en meme temps
> sur le site pendant une minute, et on chronometre chaque page.
> C'est comme tester un guichet en y envoyant 6 clients a la fois pour verifier
> qu'aucun n'attend trop longtemps.

## 2. Outil et scenario

- **Outil** : Locust 2.47.0 (outil de test de charge Python, inclus dans
  `requirements.txt`).
- **Scenario** : `locustfile.py`, classe `SecretaireUser`.
  - Au demarrage, chaque utilisateur virtuel choisit au hasard **un club**
    parmi les 6 clubs d'origine (il « est » le secretaire de ce club).
  - Il enchaine ensuite au hasard, avec une pause de 1 a 2 s (rythme humain),
    quatre actions de meme poids :

| Action | Requete | Verification du contenu |
|--------|---------|-------------------------|
| Page d'accueil | `GET /` | contient « GUDLFT Registration Portal » |
| Tableau public des points | `GET /pointsBoard` | contient « Tableau des points des clubs » |
| Connexion + liste des competitions | `POST /showSummary` | contient « Points available: » |
| Reservation d'1 place (competition a venir au hasard) | `POST /purchasePlaces` | confirmation **ou** refus metier (voir ci-dessous) |

### Ce que le scenario verifie (et pas seulement le chrono)

1. **Le contenu des pages, pas seulement le code HTTP.** L'application renvoie
   un code 200 meme quand elle affiche un message d'erreur. Le scenario lit donc
   la page et la marque **en echec** si le texte attendu est absent.
   *Analogie : verifier que le colis livre contient bien le bon objet, pas
   seulement qu'un colis est arrive.*
2. **Les reservations sont classees en deux mesures distinctes** :
   - `/purchasePlaces [acceptee]` : la page contient « Great-booking complete! »,
     les points du club **ont ete mis a jour** — c'est la mesure qui repond a
     l'exigence « < 2 s » ;
   - `/purchasePlaces [refusee]` : la page contient un message de refus de
     `booking.py` (plus assez de points, plafond de 12 places, competition
     complete...). C'est un **comportement correct** de l'application, mesure a
     part pour ne pas fausser la mesure precedente.
   - Toute autre page (ni confirmation, ni refus connu) compte comme un **echec**.
3. **Les seuils sont controles automatiquement a la fin du test**
   (fonction `controler_seuils`). Si le temps **maximal** de `/showSummary`
   depasse 5 000 ms, si celui d'une reservation depasse 2 000 ms, ou si une
   seule requete echoue, Locust se termine avec le **code de sortie 1** et
   affiche `[SEUIL DEPASSE] ...`. Sinon il affiche
   `[OK] Seuils des specifications respectes, 0 echec.` et sort avec le code 0.
   On retient le temps **maximal** (le pire cas), plus strict que la mediane.

## 3. Reproduire le test

Pre-requis : environnement virtuel active, `pip install -r requirements.txt`.

1. **Terminal 1** — demarrer le serveur (il repart de l'etat des fichiers JSON) :
   ```
   flask run
   ```
2. **Terminal 2** — lancer le test, au choix :
   - **Sans interface (recommande, reproductible)** :
     ```
     locust -f locustfile.py --host http://127.0.0.1:5000 --users 6 --spawn-rate 1 --run-time 60s --headless --csv perf/resultats --html perf/rapport_locust.html
     ```
   - **Avec interface web** : `locust -f locustfile.py --host http://127.0.0.1:5000`,
     ouvrir http://localhost:8089, saisir **6** utilisateurs et un taux de **1**.
3. Lire le verdict en fin de sortie (`[OK] ...` ou `[SEUIL DEPASSE] ...`) et le
   code de sortie (`$LASTEXITCODE` sous PowerShell, `$?` sous bash).

**Redemarrer le serveur entre deux campagnes** : les reservations sont gardees
en memoire, donc les places et points consommes par un test restent consommes
jusqu'au redemarrage (les fichiers JSON, eux, ne sont jamais modifies).

### Fichiers produits (dossier `perf/`)

| Fichier | Contenu |
|---------|---------|
| `rapport_locust.html` | Rapport graphique Locust (courbes temps de reponse / debit) |
| `resultats_stats.csv` | Statistiques par route (mediane, percentiles, max...) |
| `resultats_stats_history.csv` | Evolution des statistiques seconde par seconde |
| `resultats_failures.csv` | Liste des echecs (vide si aucun) |
| `resultats_exceptions.csv` | Exceptions cote client (vide si aucune) |

### Comment lire les colonnes

- **Mediane (50 %)** : la moitie des requetes ont ete plus rapides que cette valeur.
- **95e percentile** : 95 % des requetes ont ete plus rapides — represente
  « presque le pire cas » en ignorant quelques pics isoles.
- **Max** : la requete la plus lente observee (le pire cas).
- **req/s** : debit, nombre de requetes traitees par seconde.

## 4. Resultats (campagne du 19/11/2026)

**Conditions** : 6 utilisateurs, montee de 1 utilisateur/s, 60 s, serveur de
developpement Flask (`flask run`) et Locust sur la **meme machine** (Windows 11),
donnees d'origine.

**Verdict automatique** : `[OK] Seuils des specifications respectes, 0 echec.`
— code de sortie **0**.

221 requetes, **0 echec** (0,00 %), debit moyen 3,8 req/s :

| Route | Role metier | Nb | Mediane | 95e pct | Max | Seuil | Verdict |
|-------|-------------|----|---------|---------|-----|-------|---------|
| `POST /showSummary` | Connexion + liste des competitions | 63 | 9 ms | 17 ms | 21 ms | < 5 000 ms | **OK** |
| `POST /purchasePlaces [acceptee]` | Reservation + mise a jour des points | 32 | 10 ms | 15 ms | 24 ms | < 2 000 ms | **OK** |
| `POST /purchasePlaces [refusee]` | Refus metier de la reservation | 23 | 9 ms | 14 ms | 211 ms | < 2 000 ms | **OK** |
| `GET /` | Accueil | 52 | 8 ms | 14 ms | 247 ms | — | OK |
| `GET /pointsBoard` | Tableau public des points | 51 | 8 ms | 20 ms | 48 ms | — | OK |
| **Agrege** | | **221** | **9 ms** | **16 ms** | **247 ms** | | **0 echec** |

## 5. Analyse

- **Liste des competitions** : 9 ms en mediane, 21 ms au pire, pour un seuil de
  5 000 ms — marge d'environ **x240 sur le pire cas**.
- **Mise a jour des points** (reservations reellement acceptees) : 10 ms en
  mediane, 24 ms au pire, pour un seuil de 2 000 ms — marge d'environ **x80 sur
  le pire cas**.
- **Pics isoles (~210–250 ms)** sur `GET /` et sur un refus : ils n'apparaissent
  qu'au-dela du 98e percentile (1 ou 2 requetes) et restent tres loin des
  seuils. Leur cause n'a pas ete isolee (hypothese : premier rendu des gabarits
  Jinja ou activite de la machine pendant la montee en charge).
- **Pourquoi des reservations sont refusees** : la capacite est limitee par les
  donnees (25 places au Spring Festival + 13 au Fall Classic, plafond de 12
  places par club et par competition, points limites de chaque club). Au fil du
  test, les clubs epuisent leurs points ou leur plafond : l'application refuse
  alors correctement, ce que le scenario verifie.
- **Aucun echec** : chaque page contenait le texte attendu.

## 6. Limites connues

- **Serveur de developpement** : `flask run` n'est pas un serveur de production ;
  les chiffres valident les specifications pour 6 utilisateurs, pas un passage
  a grande echelle.
- **Meme machine** : le client Locust et le serveur partagent le processeur ;
  pas de latence reseau reelle.
- **Une seule campagne de 60 s** : les valeurs exactes varient d'une execution a
  l'autre (quelques ms) ; l'ordre de grandeur, lui, est stable.
- **Ecart de 3 requetes entre la console et `resultats_stats.csv`** (218 contre
  221) : le CSV est ecrit periodiquement et sa derniere ecriture precede l'arret.
  A l'arret, Locust 2.47 sous Windows affiche aussi une trace
  `ValueError: I/O operation on closed file` venant de son propre ecrivain CSV
  (`locust/stats.py`) : elle survient apres le calcul des resultats et ne change
  ni le verdict ni le code de sortie. Les chiffres de ce rapport sont ceux de la
  console (resume final).

## 7. Historique

- **Version initiale** : un seul couple club/competition (Simply Lift /
  Fall Classic) et aucune verification du contenu. Apres 12 reservations, toutes
  les suivantes etaient refusees par la regle des 12 places mais comptees comme
  des succes (HTTP 200) : la mesure « mise a jour des points » melangeait
  reservations reussies et refus.
- **Version actuelle** : clubs et competitions varies, verification du contenu
  de chaque page, mesures acceptee/refusee separees, controle automatique des
  seuils, export CSV/HTML dans `perf/`.

## 8. Conclusion

Pour 6 utilisateurs simultanes, l'application respecte **tres largement** les
seuils des specifications (liste des competitions < 5 s, mise a jour des points
< 2 s), sans aucun echec. Aucune optimisation n'est necessaire a ce stade.
