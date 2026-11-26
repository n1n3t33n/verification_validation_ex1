"""Generation du rapport de test HTML de GUDLFT.

Ce script :
  1. lit le plan de test redige (`plan.json`) ;
  2. EXECUTE reellement pytest sous coverage, puis flake8 ;
  3. lit les resultats de la derniere campagne Locust (`perf/resultats_stats.csv`) ;
  4. associe a chaque test du plan son resultat observe et son statut ;
  5. ecrit `donnees.js`, affiche par `index.html`.

Aucun resultat n'est saisi a la main : les statuts proviennent de l'execution.

Usage (depuis la racine du projet, venv active) :
    python "rapport de test/generer_rapport.py"
"""
import csv
import json
import logging
import platform
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime
from importlib import metadata
from pathlib import Path

DOSSIER_RAPPORT = Path(__file__).resolve().parent
RACINE_PROJET = DOSSIER_RAPPORT.parent
FICHIER_PLAN = DOSSIER_RAPPORT / "plan.json"
FICHIER_DONNEES = DOSSIER_RAPPORT / "donnees.js"
FICHIER_PERF = RACINE_PROJET / "perf" / "resultats_stats.csv"

MODULES_COUVERTS = "server,booking,conftest"
CIBLES_FLAKE8 = ["server.py", "booking.py", "conftest.py", "locustfile.py", "test"]
PAQUETS_AFFICHES = ["pytest", "coverage", "flake8", "locust", "Flask"]

REUSSI = "Réussi"
ECHOUE = "Échoué"
NON_EXECUTE = "Non exécuté"
NON_IMPLEMENTE = "Non implémenté"
LONGUEUR_MAX_MESSAGE = 400


def executer(commande: list) -> subprocess.CompletedProcess:
    """Lance une commande Python depuis la racine du projet."""
    return subprocess.run([sys.executable, "-m", *commande], cwd=RACINE_PROJET,
                          capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def lire_junit(fichier_xml: Path) -> dict:
    """Convertit le rapport JUnit de pytest en {nodeid: resultat}."""
    if not fichier_xml.exists():
        raise RuntimeError("pytest n'a produit aucun rapport : verifier l'installation.")
    resultats = {}
    for cas in ET.parse(fichier_xml).getroot().iter("testcase"):
        chemin = cas.get("classname", "").replace(".", "/") + ".py"
        nodeid = f"{chemin}::{cas.get('name')}"
        probleme = cas.find("failure")
        if probleme is None:
            probleme = cas.find("error")
        message = "" if probleme is None else (probleme.get("message") or "")
        resultats[nodeid] = {
            "succes": probleme is None and cas.find("skipped") is None,
            "duree_ms": round(float(cas.get("time", 0)) * 1000, 1),
            "message": message[:LONGUEUR_MAX_MESSAGE],
        }
    return resultats


def executer_tests_et_couverture(dossier_tmp: Path) -> tuple:
    """Execute pytest sous coverage ; renvoie (resultats pytest, couverture)."""
    fichier_xml = dossier_tmp / "junit.xml"
    fichier_cov = dossier_tmp / "couverture.json"
    logging.info("Execution de pytest sous coverage...")
    executer(["coverage", "run", f"--source={MODULES_COUVERTS}", "-m", "pytest",
              "-q", f"--junitxml={fichier_xml}"])
    executer(["coverage", "json", "-o", str(fichier_cov)])
    resultats = lire_junit(fichier_xml)
    couverture = None
    if fichier_cov.exists():
        brut = json.loads(fichier_cov.read_text(encoding="utf-8"))
        couverture = {
            "total": round(brut["totals"]["percent_covered"], 1),
            "fichiers": {nom: round(info["summary"]["percent_covered"], 1)
                         for nom, info in brut["files"].items()},
        }
    return resultats, couverture


def executer_flake8() -> dict:
    """Execute flake8 ; renvoie le code de sortie et les violations."""
    logging.info("Execution de flake8...")
    sortie = executer(["flake8", *CIBLES_FLAKE8])
    violations = [ligne for ligne in sortie.stdout.splitlines() if ligne.strip()]
    return {"code": sortie.returncode, "violations": violations}


def lire_performance() -> dict:
    """Lit les statistiques de la derniere campagne Locust (si presente)."""
    if not FICHIER_PERF.exists():
        return {}
    with FICHIER_PERF.open(encoding="utf-8") as fichier:
        lignes = {ligne["Name"]: ligne for ligne in csv.DictReader(fichier)
                  if ligne.get("Name")}
    date = datetime.fromtimestamp(FICHIER_PERF.stat().st_mtime)
    return {"date": date.strftime("%d/%m/%Y %H:%M"), "lignes": lignes}


def evaluer_pytest(test: dict, resultats: dict) -> dict:
    resultat = resultats.get(test["reference"])
    if resultat is None:
        return {"statut": NON_EXECUTE, "observe": "Test introuvable dans l'execution pytest."}
    if resultat["succes"]:
        return {"statut": REUSSI, "observe": test["observe_si_reussi"],
                "duree_ms": resultat["duree_ms"]}
    return {"statut": ECHOUE, "observe": f"Echec : {resultat['message']}",
            "duree_ms": resultat["duree_ms"]}


def evaluer_couverture(couverture: dict, objectif: int) -> dict:
    if couverture is None:
        return {"statut": NON_EXECUTE, "observe": "Rapport de couverture indisponible."}
    detail = ", ".join(f"{nom} {pct} %" for nom, pct in couverture["fichiers"].items())
    statut = REUSSI if couverture["total"] >= objectif else ECHOUE
    return {"statut": statut,
            "observe": f"Couverture totale {couverture['total']} % ({detail})."}


def evaluer_flake8(flake8: dict) -> dict:
    nombre = len(flake8["violations"])
    if flake8["code"] == 0 and nombre == 0:
        return {"statut": REUSSI, "observe": "0 violation, code de sortie 0."}
    exemples = " | ".join(flake8["violations"][:3])
    return {"statut": ECHOUE,
            "observe": f"{nombre} violation(s), code {flake8['code']}. {exemples}"}


def evaluer_performance(test: dict, perf: dict) -> dict:
    _, nom, seuil = test["reference"].split(":")
    ligne = perf.get("lignes", {}).get(nom)
    if ligne is None:
        return {"statut": NON_EXECUTE,
                "observe": "Aucune campagne Locust trouvee (perf/resultats_stats.csv)."}
    echecs = int(ligne["Failure Count"])
    maximum = float(ligne["Max Response Time"])
    ok = echecs == 0 and (seuil == "0" or maximum < float(seuil))
    observe = (f"{ligne['Request Count']} requetes, {echecs} echec, mediane "
               f"{ligne['Median Response Time']} ms, 95e pct {ligne['95%']} ms, "
               f"max {maximum:.0f} ms (campagne du {perf['date']}).")
    return {"statut": REUSSI if ok else ECHOUE, "observe": observe}


def evaluer(test: dict, contexte: dict) -> dict:
    """Choisit la bonne evaluation selon la reference du test."""
    reference = test["reference"]
    if reference == "non-implemente":
        return {"statut": NON_IMPLEMENTE, "observe": "Aucun test implemente."}
    if reference == "coverage":
        return evaluer_couverture(contexte["couverture"], contexte["objectif"])
    if reference == "flake8":
        return evaluer_flake8(contexte["flake8"])
    if reference.startswith("perf:"):
        return evaluer_performance(test, contexte["perf"])
    return evaluer_pytest(test, contexte["pytest"])


def decrire_environnement() -> dict:
    versions = {}
    for paquet in PAQUETS_AFFICHES:
        try:
            versions[paquet] = metadata.version(paquet)
        except metadata.PackageNotFoundError:
            versions[paquet] = "non installe"
    return {"python": platform.python_version(),
            "systeme": f"{platform.system()} {platform.release()}",
            "paquets": versions}


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    plan = json.loads(FICHIER_PLAN.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as dossier_tmp:
        resultats_pytest, couverture = executer_tests_et_couverture(Path(dossier_tmp))
    contexte = {
        "pytest": resultats_pytest, "couverture": couverture,
        "objectif": plan["objectif_couverture"],
        "flake8": executer_flake8(), "perf": lire_performance(),
    }
    tests = [{**test, **evaluer(test, contexte)} for test in plan["tests"]]
    rapport = {
        "projet": plan["projet"], "version_plan": plan["version_plan"],
        "genere_le": datetime.now().strftime("%d/%m/%Y %H:%M"),
        "environnement": decrire_environnement(), "tests": tests,
    }
    contenu = json.dumps(rapport, ensure_ascii=False, indent=1)
    FICHIER_DONNEES.write_text(f"window.RAPPORT = {contenu};\n", encoding="utf-8")
    echecs = sum(1 for test in tests if test["statut"] == ECHOUE)
    logging.info("Rapport ecrit : %s (%d test(s), %d echec(s))",
                 FICHIER_DONNEES, len(tests), echecs)
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
