# Intro
```
Hey,

Je viens de recevoir le rapport de QA pour la phase 1 du projet. Il y a plusieurs bogues, dont un qui fait planter l'application ! 
Malheureusement, je ne suis pas au bureau pour les prochains jours (un de mes enfants est tombé malade ce week-end). 
Je ne sais pas encore quand je pourrai être là dans la semaine. Pourriez-vous prendre en charge la mise en œuvre du projet ? 
Vous devrez régler les bogues de la phase 1 et mettre en œuvre les éléments de la phase 2 (j'ai ajouté le travail de la phase 2 et les bogues de la section “issues” du repo). 

Vous devrez cloner et forker le repo et le mettre en place sur votre machine locale (tout ce dont vous avez besoin se trouve dans le fichier README). 
Ensuite, passez en revue les bogues dans la section des problèmes, puis essayez de reproduire les problèmes sur votre machine locale pour résoudre les bogues et ajouter la gestion des erreurs. 
Pour gagner du temps de configuration, nous utilisons Flask et JSON pour éviter d'utiliser une base de données. 
La plupart des outils dont vous aurez besoin se trouvent dans le fichier requirements.txt dans le repo, 
mais vous devrez installer Flask et notre framework de test préféré, pytest, ainsi que notre outil de test de performance, Locust. 

Vous devrez également préparer un rapport de test et un rapport de performances, 
conformément au guide de développement à la fin des spécifications fonctionnelles ci-jointes. 
Veillez à suivre toutes les directives, car le QA nous reproche de ne pas respecter les normes. 
Vous devez tester de manière approfondie les résultats requis (à la fois les happy paths et les sad paths) pour toutes les fonctionnalités de l'application.  
Je vous encourage également à adopter une approche de TDD, car cela vous aidera à rationaliser votre travail. 

Une fois que vous aurez terminé, nous ferons un examen de ce que vous avez dans la branche QA du code. 
Nous examinerons les rapports et la manière dont vous avez résolu les problèmes, 
nous examinerons votre code et nous testerons la couverture de la nouvelle fonctionnalité. 

Merci !

```
1. Why


    This is a proof of concept (POC) project to show a light-weight version of our competition booking platform. The aim is the keep things as light as possible, and use feedback from the users to iterate.

2. Getting Started

    This project uses the following technologies:

    * Python v3.x+

    * [Flask](https://flask.palletsprojects.com/en/1.1.x/)

        Whereas Django does a lot of things for us out of the box, Flask allows us to add only what we need. 
     

    * [Virtual environment](https://virtualenv.pypa.io/en/stable/installation.html)

        This ensures you'll be able to install the correct packages without interfering with Python on your machine.

        Before you begin, please ensure you have this installed globally. 


3. Installation

    - After cloning, change into the directory and type <code>virtualenv .</code>. This will then set up a a virtual python environment within that directory.

    - Next, type <code>source bin/activate</code>. You should see that your command prompt has changed to the name of the folder. This means that you can install packages in here without affecting affecting files outside. To deactivate, type <code>deactivate</code>

    - Rather than hunting around for the packages you need, you can install in one step. Type <code>pip install -r requirements.txt</code>. This will install all the packages listed in the respective file. If you install a package, make sure others know by updating the requirements.txt file. An easy way to do this is <code>pip freeze > requirements.txt</code>

    - Flask requires that you set an environmental variable to the python file. However you do that, you'll want to set the file to be <code>server.py</code>. Check [here](https://flask.palletsprojects.com/en/1.1.x/quickstart/#a-minimal-application) for more details

    - You should now be ready to test the application. In the directory, type either <code>flask run</code> or <code>python -m flask run</code>. The app should respond with an address you should be able to go to using your browser.

4. Current Setup

    The app is powered by [JSON files](https://www.tutorialspoint.com/json/json_quick_guide.htm). This is to get around having a DB until we actually need one. The main ones are:
     
    * competitions.json - list of competitions
    * clubs.json - list of clubs with relevant information. You can look here to see what email addresses the app will accept for login.

5. Testing

    You are free to use whatever testing framework you like-the main thing is that you can show what tests you are using.

    We also like to show how well we're testing, so there's a module called 
    [coverage](https://coverage.readthedocs.io/en/coverage-5.1/) you should add to your project.
   
 6. Flake8 Report

    Le code respecte flake8 (0 violation). Rapport complet : [RAPPORT_FLAKE8.md](RAPPORT_FLAKE8.md).

---

> La section ci-dessous a ete **ajoutee** lors de la reprise du projet
> (corrections de bugs, phase 2, refonte de l'interface, tests, rapports).
> Elle ne modifie pas le contenu d'origine ci-dessus.

## Lancer le projet (ajouts)

### 1. Pre-requis

Depuis le dossier du projet, avec l'environnement virtuel **active** :

```
pip install -r requirements.txt
```

> Sous Windows / PowerShell, l'activation du venv se fait avec
> `venv\Scripts\Activate.ps1` (au lieu de `source bin/activate`).

### 2. Lancer le serveur

Le lancement est configure par le fichier `.flaskenv` (`FLASK_APP=server.py`),
charge automatiquement par `python-dotenv`. Il suffit donc de :

```
flask run
```

L'application repond sur http://127.0.0.1:5000.

### Recapitulatif : lancer chaque rapport

Toutes les commandes se lancent **depuis la racine du projet**, venv active.

| Rapport | Ce qu'il verifie | Commande | Resultat attendu | Document |
|---------|------------------|----------|------------------|----------|
| Tests | Le comportement (happy et sad paths) | `pytest` | `40 passed` | [RAPPORT_DE_TEST.md](RAPPORT_DE_TEST.md) |
| Couverture | La part du code executee par les tests | `coverage run --source=server,booking,conftest -m pytest` puis `coverage report -m` | `TOTAL ... 100%` | [RAPPORT_DE_TEST.md](RAPPORT_DE_TEST.md) |
| flake8 | Le style du code (PEP 8) | `flake8 server.py booking.py conftest.py locustfile.py test` | aucune ligne, code de sortie 0 | [RAPPORT_FLAKE8.md](RAPPORT_FLAKE8.md) |
| Performance | Les temps de reponse sous 6 utilisateurs | `flask run` puis `locust ...` (voir section 6) | `[OK] Seuils ... respectes` | [RAPPORT_DE_PERFORMANCE.md](RAPPORT_DE_PERFORMANCE.md) |
| **Plan de test (HTML)** | Tout ce qui precede, test par test (ID, attendu, observe, statut) | `python "rapport de test/generer_rapport.py"` | `48 test(s), 0 echec(s)` | [rapport de test/index.html](rapport%20de%20test/index.html) |

Le plan de test complet est une page HTML a ouvrir dans un navigateur :
`rapport de test/index.html`. Le script `generer_rapport.py` execute pytest,
coverage et flake8, lit la derniere campagne Locust (`perf/`), puis met a jour
la page (resultats observes et statuts issus de l'execution, jamais saisis a la
main). Le plan lui-meme (ID, etapes, resultats attendus) est dans
`rapport de test/plan.json`.

> **PowerShell (Windows PowerShell 5.1)** : l'operateur `&&` n'existe pas.
> Pour enchainer deux commandes, utiliser `;`
> (ex. `coverage run --source=server,booking,conftest -m pytest; coverage report -m`).
> Si une commande (`pytest`, `flake8`, `locust`...) est introuvable, la lancer via
> Python : `python -m pytest`, `python -m flake8`, `python -m locust`...
>
> **Code de sortie** : `0` = tout est bon, autre valeur = probleme. Pour le lire :
> `$LASTEXITCODE` (PowerShell) ou `echo $?` (bash).

### 3. Lancer les tests

Les tests (pytest) sont regroupes dans `test/` (`unit/` et `functional/`).
Depuis la racine du projet :

```
pytest            # tous les tests, resume court
pytest -v         # un test par ligne, avec son nom (PASSED / FAILED)
pytest test/unit  # seulement un dossier (ou un fichier precis)
```

Lecture : la derniere ligne doit indiquer `40 passed`. Un `F` ou `failed`
signale un test en echec, detaille juste au-dessus.

### 4. Couverture de tests

`coverage` relance les tests en notant chaque ligne de code executee :

```
coverage run --source=server,booking,conftest -m pytest   # 1. mesure
coverage report -m      # 2. resume dans la console
coverage html           # 3. (optionnel) rapport HTML detaille dans htmlcov/
```

- `--source=...` : les modules dont on mesure la couverture.
- `report -m` : la colonne `Missing` liste les lignes jamais executees (vide = 100 %).
- `html` : ouvrir `htmlcov/index.html` dans un navigateur ; les lignes non
  couvertes y sont surlignees en rouge.

### 5. Rapport flake8 (style / PEP 8)

La configuration est dans `setup.cfg` (`max-line-length = 99`).

```
flake8 server.py booking.py conftest.py locustfile.py test
```

Code de sortie 0 et aucune ligne affichee = aucune violation.
Synthese : [RAPPORT_FLAKE8.md](RAPPORT_FLAKE8.md).

### 6. Tests de performance (Locust)

Le scenario est dans `locustfile.py`. Demarrer d'abord le serveur
(`flask run`) dans un terminal, puis, dans un second terminal :

```
# Interface web (ouvrir http://localhost:8089, saisir 6 utilisateurs) :
locust -f locustfile.py --host http://127.0.0.1:5000

# Ou sans interface (6 utilisateurs, 60 secondes, resultats dans perf/) :
locust -f locustfile.py --host http://127.0.0.1:5000 --users 6 --spawn-rate 1 --run-time 60s --headless --csv perf/resultats --html perf/rapport_locust.html
```

Le scenario verifie le contenu de chaque page et controle automatiquement les
seuils des specifications (liste des competitions < 5 s, mise a jour des points
< 2 s) : la sortie se termine par `[OK] ...` (code de sortie 0) ou
`[SEUIL DEPASSE] ...` (code de sortie 1). Redemarrer `flask run` entre deux
campagnes (les reservations sont gardees en memoire).

Methode, resultats et limites : [RAPPORT_DE_PERFORMANCE.md](RAPPORT_DE_PERFORMANCE.md).

### Fichiers et documents ajoutes

- `.flaskenv` — configuration du lancement (`flask run`).
- `booking.py` — regles metier de reservation (fonctions pures).
- `conftest.py`, `test/unit/`, `test/functional/` — harnais et tests.
- `static/`, `templates/layout.html` — interface web (CSS, JS, gabarit partage).
- `locustfile.py` — scenario de test de performance.
- `perf/` — resultats bruts de la derniere campagne Locust (CSV + rapport HTML).
- `rapport de test/` — plan de test complet en HTML/CSS/JS (`index.html`), son
  contenu (`plan.json`) et son generateur (`generer_rapport.py`).
- `setup.cfg` — configuration flake8.
- `RAPPORT_DE_TEST.md`, `RAPPORT_DE_PERFORMANCE.md`, `RAPPORT_FLAKE8.md` — rapports.
- `test/corrections.md` — journal detaille des corrections.
    


