/* Rapport de test GUDLFT — affichage.
 *
 * Ce script ne calcule aucun resultat : il affiche les donnees produites par
 * generer_rapport.py (window.RAPPORT, dans donnees.js) et gere les filtres.
 */
(() => {
  "use strict";

  const STATUTS = ["Réussi", "Échoué", "Non exécuté", "Non implémenté"];
  const CLASSES_STATUT = {
    "Réussi": "statut-reussi",
    "Échoué": "statut-echoue",
    "Non exécuté": "statut-non-execute",
    "Non implémenté": "statut-non-implemente",
  };
  const DUREE_MESSAGE_COPIE_MS = 1500;

  const rapport = window.RAPPORT;
  const etat = { texte: "", categorie: "", statut: "", toutDeplie: false };

  // --- Utilitaires DOM (textContent : aucune injection HTML possible) ---
  /**
   * @param {string} balise
   * @param {{classe?: string, texte?: string, colspan?: number}} [options]
   * @param {Node[]} [enfants]
   * @returns {HTMLElement}
   */
  const el = (balise, options = {}, enfants = []) => {
    const noeud = document.createElement(balise);
    if (options.classe) noeud.className = options.classe;
    if (options.texte !== undefined) noeud.textContent = options.texte;
    if (options.colspan) noeud.colSpan = options.colspan;
    enfants.forEach((enfant) => noeud.appendChild(enfant));
    return noeud;
  };

  const badgeStatut = (statut) =>
    el("span", { classe: `statut ${CLASSES_STATUT[statut] || ""}`, texte: statut });

  const compter = (tests, statut) => tests.filter((t) => t.statut === statut).length;

  const valeursUniques = (cle) => [...new Set(rapport.tests.map((t) => t[cle]))];

  // --- En-tete et environnement ---
  const afficherEntete = () => {
    document.getElementById("nom-projet").textContent = rapport.projet;
    document.getElementById("meta-generation").textContent =
      `Généré le ${rapport.genere_le} · plan v${rapport.version_plan} · ` +
      `${rapport.tests.length} cas de test`;

    const env = rapport.environnement;
    const lignes = [["Python", env.python], ["Système", env.systeme],
      ...Object.entries(env.paquets)];
    const dl = document.getElementById("environnement");
    lignes.forEach(([nom, valeur]) => {
      dl.appendChild(el("dt", { texte: nom }));
      dl.appendChild(el("dd", { texte: valeur }));
    });
  };

  // --- Synthese ---
  const tuile = (valeur, libelle, classe = "") =>
    el("div", { classe: `tuile ${classe}` }, [
      el("div", { classe: "valeur", texte: String(valeur) }),
      el("div", { classe: "libelle", texte: libelle }),
    ]);

  const afficherTuiles = () => {
    const tests = rapport.tests;
    const reussis = compter(tests, "Réussi");
    const echoues = compter(tests, "Échoué");
    const executes = reussis + echoues;
    const taux = executes ? Math.round((reussis / executes) * 1000) / 10 : 0;
    const conteneur = document.getElementById("tuiles");
    [
      tuile(tests.length, "Cas de test au plan"),
      tuile(reussis, "Réussis", "reussi"),
      tuile(echoues, "Échoués", echoues ? "echoue" : ""),
      tuile(compter(tests, "Non exécuté"), "Non exécutés", "attente"),
      tuile(compter(tests, "Non implémenté"), "Non implémentés"),
      tuile(`${taux} %`, "Taux de réussite (tests exécutés)", taux === 100 ? "reussi" : "echoue"),
    ].forEach((t) => conteneur.appendChild(t));
  };

  const barre = (total, reussis, echoues) => {
    const parts = [["part-reussi", reussis], ["part-echoue", echoues],
      ["part-autre", total - reussis - echoues]];
    const conteneur = el("div", { classe: "barre" });
    conteneur.setAttribute("role", "img");
    conteneur.setAttribute("aria-label",
      `${reussis} réussi(s), ${echoues} échoué(s), ${total - reussis - echoues} autre(s)`);
    parts.filter(([, nombre]) => nombre > 0).forEach(([classe, nombre]) => {
      const span = el("span", { classe });
      span.style.width = `${(nombre / total) * 100}%`;
      conteneur.appendChild(span);
    });
    return conteneur;
  };

  const afficherCategories = () => {
    const corps = document.getElementById("corps-categories");
    valeursUniques("categorie").forEach((categorie) => {
      const tests = rapport.tests.filter((t) => t.categorie === categorie);
      const reussis = compter(tests, "Réussi");
      const echoues = compter(tests, "Échoué");
      corps.appendChild(el("tr", {}, [
        el("td", { texte: categorie }),
        el("td", { classe: "nombre", texte: String(tests.length) }),
        el("td", { classe: "nombre", texte: String(reussis) }),
        el("td", { classe: "nombre", texte: String(echoues) }),
        el("td", { classe: "nombre", texte: String(tests.length - reussis - echoues) }),
        el("td", {}, [barre(tests.length, reussis, echoues)]),
      ]));
    });
  };

  // --- Plan de test ---
  const correspond = (test) => {
    if (etat.categorie && test.categorie !== etat.categorie) return false;
    if (etat.statut && test.statut !== etat.statut) return false;
    if (!etat.texte) return true;
    const cible = [test.id, test.titre, test.fonctionnalite, test.exigence,
      test.attendu, test.observe].join(" ").toLowerCase();
    return cible.includes(etat.texte);
  };

  const ligneDetails = (test) => {
    const champs = [
      ["Type de cas", test.type_cas], ["Priorité", test.priorite],
      ["Préconditions / données", test.preconditions], ["Étapes", test.etapes],
      ["Référence", test.reference],
    ];
    const dl = el("dl");
    champs.forEach(([nom, valeur]) => {
      dl.appendChild(el("dt", { texte: nom }));
      dl.appendChild(el("dd", { texte: valeur }));
    });
    const ligne = el("tr", { classe: "ligne-details" }, [el("td", { colspan: 8 }, [dl])]);
    ligne.hidden = !etat.toutDeplie;
    return ligne;
  };

  const ligneTest = (test) => {
    const duree = test.duree_ms !== undefined ? `${test.duree_ms} ms` : "—";
    return el("tr", { classe: "ligne-test" }, [
      el("td", { classe: "id", texte: test.id }),
      el("td", {}, [el("div", { texte: test.categorie }),
        el("span", { classe: "pastille", texte: test.type_cas })]),
      el("td", {}, [el("div", { texte: test.fonctionnalite }),
        el("div", { classe: "sous-texte", texte: test.exigence })]),
      el("td", { texte: test.titre }),
      el("td", { classe: "attendu", texte: test.attendu }),
      el("td", { classe: "observe", texte: test.observe }),
      el("td", {}, [badgeStatut(test.statut)]),
      el("td", { classe: "nombre", texte: duree }),
    ]);
  };

  /** Rend une ligne depliable a la souris et au clavier (Entree / Espace). */
  const rendreDepliable = (ligne, details, id) => {
    ligne.tabIndex = 0;
    ligne.setAttribute("aria-expanded", String(!details.hidden));
    ligne.title = `Afficher le détail de ${id}`;
    const basculer = () => {
      details.hidden = !details.hidden;
      ligne.setAttribute("aria-expanded", String(!details.hidden));
    };
    ligne.addEventListener("click", basculer);
    ligne.addEventListener("keydown", (evenement) => {
      if (evenement.key === "Enter" || evenement.key === " ") {
        evenement.preventDefault();
        basculer();
      }
    });
  };

  const afficherPlan = () => {
    const corps = document.getElementById("corps-plan");
    corps.textContent = "";
    const visibles = rapport.tests.filter(correspond);
    visibles.forEach((test) => {
      const ligne = ligneTest(test);
      const details = ligneDetails(test);
      rendreDepliable(ligne, details, test.id);
      corps.appendChild(ligne);
      corps.appendChild(details);
    });
    document.getElementById("compteur").textContent =
      `${visibles.length} cas affiché(s) sur ${rapport.tests.length}`;
  };

  const remplirSelect = (id, valeurs) => {
    const select = document.getElementById(id);
    valeurs.forEach((valeur) => {
      const option = el("option", { texte: valeur });
      option.value = valeur;
      select.appendChild(option);
    });
  };

  const brancherFiltre = (id, evenement, cle, transformer = (v) => v) => {
    document.getElementById(id).addEventListener(evenement, (e) => {
      etat[cle] = transformer(e.target.value);
      afficherPlan();
    });
  };

  const brancherFiltres = () => {
    remplirSelect("filtre-categorie", valeursUniques("categorie"));
    remplirSelect("filtre-statut", STATUTS);
    brancherFiltre("filtre-texte", "input", "texte", (v) => v.trim().toLowerCase());
    brancherFiltre("filtre-categorie", "change", "categorie");
    brancherFiltre("filtre-statut", "change", "statut");

    const boutonDeplier = document.getElementById("bouton-tout-deplier");
    boutonDeplier.addEventListener("click", () => {
      etat.toutDeplie = !etat.toutDeplie;
      boutonDeplier.textContent = etat.toutDeplie ? "Tout replier" : "Tout déplier";
      afficherPlan();
    });
    document.getElementById("bouton-imprimer").addEventListener("click", () => {
      etat.toutDeplie = true;
      afficherPlan();
      window.print();
    });
  };

  // --- Boutons "Copier" sur les commandes ---
  const texteACopier = (pre) => pre.textContent.split("\n")
    .filter((ligne) => ligne.trim() && !ligne.trim().startsWith("#"))
    .join("\n");

  const brancherCopie = () => {
    document.querySelectorAll(".commande pre").forEach((pre) => {
      const bouton = el("button", { classe: "bouton-copier", texte: "Copier" });
      bouton.type = "button";
      bouton.addEventListener("click", async () => {
        try {
          await navigator.clipboard.writeText(texteACopier(pre));
          bouton.textContent = "Copié";
        } catch (erreur) {
          // Presse-papiers indisponible (ex. page ouverte en file:// selon le navigateur).
          bouton.textContent = "Copie impossible";
        }
        setTimeout(() => { bouton.textContent = "Copier"; }, DUREE_MESSAGE_COPIE_MS);
      });
      pre.parentNode.insertBefore(bouton, pre);
    });
  };

  // --- Demarrage ---
  brancherCopie();
  if (!rapport || !Array.isArray(rapport.tests)) {
    document.getElementById("alerte-donnees").hidden = false;
    document.getElementById("meta-generation").textContent = "Aucun résultat chargé.";
    return;
  }
  afficherEntete();
  afficherTuiles();
  afficherCategories();
  brancherFiltres();
  afficherPlan();
})();
