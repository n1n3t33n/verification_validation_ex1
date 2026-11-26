# Rapport de test — GUDLFT

## Objectif

Corriger les bogues de la phase 1, implementer la phase 2, et couvrir le code
par des tests. Objectif de couverture du guide : **>= 60 %**.

## Resultat global

- **40 tests**, **100 % reussis**.
- **Couverture : 100 %** (`server.py`, `booking.py` et `conftest.py`, 109
  instructions), mesuree avec `coverage`.

## Outils et methode

- **Framework** : pytest 9.1.1.
- **Couverture** : coverage 7.17.0.
- **Approche TDD** : pour chaque bogue, un (ou plusieurs) test ecrit d'abord et
  verifie **en echec (rouge)**, puis la correction appliquee jusqu'au **vert**,
  sans regression sur les tests precedents.
- **Isolation** : fixture `reset_donnees` (`conftest.py`) qui recharge les
  donnees en memoire, force des dates de competition a venir et vide le registre
  des cumuls avant chaque test.

## Plan de test detaille (HTML)

Le plan de test complet, test par test (ID, exigence, preconditions, etapes,
resultat attendu, resultat observe, statut, duree), est dans
`rapport de test/index.html`. Pour le mettre a jour apres une modification :

```
python "rapport de test/generer_rapport.py"
```

Ce script execute pytest, coverage et flake8, lit la derniere campagne Locust,
puis regenere les resultats affiches par la page.

## Generer ce rapport

Depuis la racine du projet, environnement virtuel active
(`venv\Scripts\Activate.ps1` sous PowerShell, `source venv/bin/activate` sous bash).

### Etape 1 — Executer les tests

```
pytest -v
```

- **Ce que ca fait** : pytest trouve tous les fichiers `test_*.py` du dossier
  `test/` et execute chaque fonction `test_...`. Le fichier `conftest.py`
  (racine) fournit le client de test Flask et remet les donnees a zero avant
  chaque test.
- **Resultat attendu** : une ligne `PASSED` par test, puis `40 passed`.
- **En cas d'echec** : la ligne `FAILED` donne le fichier et le nom du test ;
  le detail (valeur attendue / obtenue) est affiche au-dessus du resume.

### Etape 2 — Mesurer la couverture

```
coverage run --source=server,booking,conftest -m pytest
coverage report -m
```

- **Ce que ca fait** : `coverage run` relance les tests en enregistrant chaque
  ligne executee (fichier `.coverage`) ; `coverage report -m` en affiche le
  bilan.
- **Resultat attendu** :
  ```
  Name          Stmts   Miss  Cover   Missing
  -------------------------------------------
  booking.py       15      0   100%
  conftest.py      16      0   100%
  server.py        78      0   100%
  -------------------------------------------
  TOTAL           109      0   100%
  ```
- **Lecture** : `Stmts` = instructions, `Miss` = instructions jamais executees,
  `Missing` = numeros de ces lignes (vide = tout est couvert).
- **Rapport HTML (optionnel)** : `coverage html`, puis ouvrir
  `htmlcov/index.html` ; les lignes non couvertes y sont surlignees.

> **PowerShell 5.1** : `&&` n'existe pas ; pour tout lancer en une ligne :
> `coverage run --source=server,booking,conftest -m pytest; coverage report -m`.

*Analogie : les tests verifient que chaque piece d'une maison fonctionne ; la
couverture verifie qu'on est bien entre dans toutes les pieces pour le verifier.*

## Organisation

Les tests sont regroupes dans `test/` :

- `test/unit/` : tests **unitaires** — les regles de reservation de
  `booking.py` (fonctions pures, testees sans serveur) et les fonctions de
  chargement des donnees (`loadClubs` / `loadCompetitions`).
- `test/functional/` : tests **fonctionnels** — ils exercent les routes via le
  client de test Flask, comme le ferait un navigateur.
- `test/integration/` : reste vide.

La logique metier de reservation est isolee dans `booking.py` ; les vues de
`server.py` l'appellent puis appliquent le resultat.

## Inventaire des tests

| Fichier | Nb | Portee |
|---------|----|--------|
| `test_lancement.py` | 2 | Demarrage, page d'accueil |
| `test_connexion.py` | 6 | Connexion, session, resume (/summary) |
| `test_reservation.py` | 10 | Points, 12 max, places dispo, deduction, 0/negatif |
| `test_book.py` | 3 | Route book (noms invalides) |
| `test_saisie.py` | 3 | Entrees non numeriques / champs manquants |
| `test_cumul_places.py` | 2 | Cumul des 12 places par competition |
| `test_competition_passee.py` | 2 | Refus sur competition passee |
| `test_tableau_points.py` | 2 | Tableau public des points |
| `test_deconnexion.py` | 1 | Deconnexion |
| `test_booking.py` (unit) | 6 | Regles de reservation (`booking.py`) |
| `test_data.py` (unit) | 3 | Chargement des donnees (fonctions pures) |
| **Total** | **40** | |

## Correctifs couverts

Les 13 corrections (phase 1, phase 2 et robustesse) sont detaillees dans
`test/corrections.md`, chacune avec son symptome, sa cause, sa correction et ses
tests associes.

## Conclusion

L'ensemble des exigences fonctionnelles est couvert par des tests automatises
passant a 100 %, avec une couverture de code de 100 % — bien au-dela de
l'objectif de 60 %.
