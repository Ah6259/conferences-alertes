/* COPIE du module commun « moteur d'alertes » (projets-ahmed, outils communs/moteur-alertes/assets/moteur-commun.js).
   NE PAS MODIFIER ICI : modifier le module puis lancer synchroniser.py (le test du site refuse une copie changée).
   Parties de page qui font la même chose sur Concours, Appels d'offres et Conférences (étape 2, 30/12/2026).
   Réglages du site (dans assets/page.js, AVANT ce fichier) :
     window.MOTEUR_ALERTES = { prefixe: "/<préfixe GoatCounter du site>", titres: { "<nom du clic>": "<titre lisible>" } }
   BASE_SITE (dossier du site) est donné par assets/page.js. Aucun script en ligne (CSP). */
(function () {
  var R = window.MOTEUR_ALERTES || {}, PREFIXE = R.prefixe || "", TITRES = R.titres || {};
  function compter(path, titre) {
    try { if (window.goatcounter && typeof window.goatcounter.count === "function")
      window.goatcounter.count({ path: path, title: titre, event: true }); } catch (x) { /* compteur absent ou bloqué : rien */ }
  }
  function T(fr, ar, en) {
    var l = document.documentElement.lang;
    return l === "ar" ? ar : (l === "en" && en ? en : fr);
  }

  /* 1. Installation sur le téléphone : service worker PRUDENT (sw.js : réseau d'abord pour les pages et les données).
        Seulement en https (jamais en file: pendant les tests locaux). */
  if ("serviceWorker" in navigator && location.protocol === "https:") {
    window.addEventListener("load", function () {
      try { var BASE_SITE = window.BASE_SITE || "/"; navigator.serviceWorker.register(BASE_SITE + "sw.js", { scope: BASE_SITE }).catch(function () {}); } catch (e) { /* le site marche sans */ }
    });
  }

  /* 2. Clics vers la partie payante (§ 71.2) : tout lien data-clic="<nom>" est compté comme ÉVÉNEMENT « <préfixe>/clic/<nom> ».
        Le lien s'ouvre toujours normalement. */
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-clic]");
    var nom = a ? (a.getAttribute("data-clic") || "").replace(/[^a-z-]/g, "") : "";
    if (nom) compter(PREFIXE + "/clic/" + nom, TITRES[nom] || "Clic " + nom);
  });

  /* 3. Liens vers nos autres sites (§ 90 : navigation, jamais une visite) : data-lien="<départ>-<arrivée>"
        -> événement « <préfixe>/lien-site/<nom> » (lu par le robot commun liens-entre-sites et le tableau de bord). */
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-lien]");
    var nom = a ? (a.getAttribute("data-lien") || "").replace(/[^a-z0-9-]/g, "") : "";
    if (nom) compter(PREFIXE + "/lien-site/" + nom, "Lien vers un autre site Clicvia (" + nom + ")");
  });

  function quandPret(f) { if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", f); else f(); }

  /* 4. « Me rappeler la date limite » (data-rappel-limite="AAAA-MM-JJ") : caché selon la date du VISITEUR si la date limite
        est à 3 jours ou moins (page vue plus tard que sa fabrication). */
  quandPret(function () {
    var d = new Date(), auj = d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0");
    document.querySelectorAll("[data-rappel-limite]").forEach(function (p) {
      var lim = p.getAttribute("data-rappel-limite");
      if (/^\d{4}-\d{2}-\d{2}$/.test(lim) && (Date.parse(lim) - Date.parse(auj)) / 864e5 <= 3) p.hidden = true;
    });
  });

  /* 5. Listes courtes (§ 108) : <div data-court="N" data-choix="1,2,5,10"> montre N éléments, puis une petite rangée
        « Afficher : 1 · 2 · 5 · 10 » (seulement les choix utiles, « Tout » si aucun choix ne montre tout). */
  function plier(z) {
    var items = Array.prototype.slice.call(z.children), liste = (z.dataset.choix || "").split(",").map(Number);
    var choix = liste.filter(function (n) { return n > 0 && n < items.length + 1; });
    if (items.length <= +z.dataset.court || z.dataset.plie) return;
    z.dataset.plie = "1";
    var n = +z.dataset.court, bar = document.createElement("p");
    bar.className = "par-choix";
    function montrer() {
      items.forEach(function (it, i) { it.hidden = i >= n; });
      bar.querySelectorAll("button").forEach(function (b) { b.setAttribute("aria-pressed", String(+b.dataset.par === n)); });
    }
    var tous = choix.concat(choix.indexOf(items.length) >= 0 ? [] : [items.length]).filter(function (v, i, t) { return t.indexOf(v) === i; });
    bar.innerHTML = "<span>" + T("Afficher :", "عرض:", "Show:") + "</span>" + tous.map(function (c) {
      return '<button type="button" data-par="' + c + '">' + (c === items.length && liste.indexOf(c) < 0 ? T("Tout", "الكل", "All") : c) + "</button>";
    }).join("");
    bar.querySelectorAll("button").forEach(function (b) { b.addEventListener("click", function () { n = +b.dataset.par; montrer(); }); });
    z.parentNode.insertBefore(bar, z.nextSibling);
    montrer();
  }
  quandPret(function () { document.querySelectorAll("[data-court]").forEach(plier); });
})();
