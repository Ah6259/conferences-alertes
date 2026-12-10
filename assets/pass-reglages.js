/* Réglage de Radar des conférences (Alertes Pro) pour le parcours commun du Pass (assets/pass-commun.js, copie du module de
   projets-ahmed : « outils communs/pass-commun/ » ; NE PAS modifier pass-commun.js ici, voir son LISEZMOI.md). Page abonnement/
   (une seule adresse, langue choisie par le visiteur : en / fr / ar). Ici seulement ce qui est PROPRE à ce site : nom en 3 langues,
   alertes GRATUITES pour commencer (formules 1 mois / 1 an prêtes si le site redevient payant), format du code (6 caractères sans
   O/0/I/1 : celui des codes déjà donnés), téléphone international, établissement, pays, spécialités, lien Telegram avec les choix, ligne
   « pour_activer » du bouton « activer-abonne » du dépôt privé « conferences-abonnes », liens WhatsApp « depuis l'étranger ».
   Fichier externe : aucun script en ligne (CSP). */
(function () {
  var PC = window.PassCommun;
  if (!PC) return;
  // 06/12/2026 (Ahmed : « la liste des spécialités est beaucoup trop longue sur téléphone ») : domaines repliés (§ 66), nombre
  // choisi par domaine et en tout, case « Tout le domaine » (sans nom : jamais envoyée), recherche « au son » (assets/son.js).
  // Les cases name="specialites" restent les mêmes : rien ne change pour le robot ni pour le parcours commun.
  function choixSpecs(form) {
    var doms = form.querySelectorAll("details.dom-specs");
    if (!doms.length) return;
    var champ = document.getElementById("abo-chercher"), rien = document.getElementById("abo-rien"), compte = document.getElementById("abo-compte");
    var son = window.sonRecherche;
    function cases(d) { return d.querySelectorAll('input[name="specialites"]'); }
    function maj() {
      var total = 0;
      for (var i = 0; i < doms.length; i++) {
        var c = cases(doms[i]), n = 0;
        for (var j = 0; j < c.length; j++) if (c[j].checked) n++;
        total += n;
        var b = doms[i].querySelector(".dom-n");
        if (b) { b.textContent = n ? n + " / " + c.length : String(c.length); b.classList.toggle("choisi", n > 0); }
        var t = doms[i].querySelector("input.tout-domaine");
        if (t) { t.checked = n === c.length; t.indeterminate = n > 0 && n < c.length; }
        if (n && !doms[i].open && !(champ && champ.value.trim())) doms[i].open = true;   // un domaine avec un choix reste visible
      }
      if (compte) { var nb = compte.querySelector(".n"); if (nb) nb.textContent = String(total); compte.classList.toggle("vide", !total); }
    }
    function chercher() {
      var q = champ ? champ.value.trim() : "", vus = 0;
      for (var i = 0; i < doms.length; i++) {
        var l = doms[i].querySelectorAll("label.puce"), k = 0;
        var domOk = !!q && cle(doms[i].getAttribute("data-cle")).length && ok(doms[i].getAttribute("data-cle"), q);
        for (var j = 0; j < l.length; j++) {
          var v = !q || domOk || ok(l[j].getAttribute("data-cle"), q);
          l[j].hidden = !v;
          if (v) k++;
        }
        var t = doms[i].querySelector("label.tout-dom");
        if (t) t.hidden = !!q && !domOk;
        doms[i].hidden = !k;
        if (q) doms[i].open = k > 0;
        vus += k;
      }
      if (rien) rien.hidden = vus > 0;
      if (!q) { for (var m = 0; m < doms.length; m++) doms[m].open = false; maj(); }
    }
    function cle(t) { return son ? son.cle(t || "") : " " + String(t || "").toLowerCase() + " "; }
    function ok(texte, q) {
      if (son) return son.trouve(son.cle(texte || ""), q);
      return String(texte || "").toLowerCase().indexOf(q.toLowerCase()) >= 0;
    }
    form.addEventListener("change", function (e) {
      var x = e.target;
      if (x && x.classList && x.classList.contains("tout-domaine")) {
        var d = x.closest("details"), c = d ? cases(d) : [];
        for (var j = 0; j < c.length; j++) c[j].checked = x.checked;
      }
      maj();
    });
    form.addEventListener("reset", function () { setTimeout(maj, 0); });
    if (champ) champ.addEventListener("input", chercher);
    maj();
  }
  // E-mail automatique (A.17) EN SERVICE depuis le 25/11/2026 ; false = phrases [data-email-auto] cachées et rien envoyé
  var EMAIL_AUTO = true;
  var EMAIL_OK = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
  /* CE.FORMULAIRES (10/12/2026, oui d'Ahmed) : étapes du formulaire d'alertes comptées dans GoatCounter (événements, comme les « envoi-… »
     des annuaires) : « formulaire-alertes-commence@conferences » au 1er champ touché (une fois par page) et « envoi-alertes-<formule>@conferences »
     quand l'inscription part (robot du champ piège : rien). Rien de personnel. Bilan hebdo du cercle : envois / clics vers les alertes. */
  var CE_SITE = "conferences";
  function ceCompter(path, title) {
    try { if (window.goatcounter && typeof window.goatcounter.count === "function") window.goatcounter.count({ path: path, title: title, event: true }); } catch (x) {}
  }
  function ceBrancher() {
    var f = document.getElementById("abo-form");
    if (!f || f.getAttribute("data-ce-etapes")) return;
    f.setAttribute("data-ce-etapes", "1");
    var vu = false;
    function debut() { if (vu) return; vu = true; ceCompter("formulaire-alertes-commence@" + CE_SITE, "Formulaire d'alertes commencé"); }
    f.addEventListener("input", debut);
    f.addEventListener("change", debut);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ceBrancher); else ceBrancher();
  function ceEnvoi(c) {
    var piege = c && c.form && c.form.querySelector('[name="_gotcha"]');
    if (piege && piege.value) return;
    var fo = String((c && c.formule) || "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "") || "sans-formule";
    ceCompter("envoi-alertes-" + fo + "@" + CE_SITE, "Formulaire d'alertes envoyé (" + fo + ")");
  }
  PC.brancher({
    site: "conferences",                            // clé du site dans email-clients/sites.json (e-mail automatique)
    type: "alertes-gratuit",                        // alertes sur Telegram, gratuites pour commencer (pas de code à taper sur le site)
    langues: ["en", "fr", "ar"],                    // 1re = langue d'une page sans langue connue
    nomSite: { fr: "Radar des conférences", en: "Conference Radar", ar: "رادار المؤتمرات" },
    emailAuto: EMAIL_AUTO,
    apresEnvoi: ceEnvoi,                            // CE.FORMULAIRES : « formulaire envoyé » compté (voir plus haut)
    ids: { form: "abo-form", statut: "abo-status", apres: "apres-abo", attente: "abo-attente", nouvelle: "abo-nouvelle" },
    code: { alphabet: "ABCDEFGHJKLMNPQRSTUVWXYZ23456789", longueur: 6 },
    formules: { "1 mois": { fr: "1 mois", en: "1 month", ar: "شهر" }, "1 an": { fr: "1 an", en: "1 year", ar: "سنة" } },
    telephone: "international",
    etapes: ["nom",
      function (c) { return c.val("etablissement") ? null : { fr: "Indiquez votre université ou institution.", en: "Enter your university or institution.", ar: "اكتب جامعتك أو مؤسستك.", champ: "etablissement" }; },
      function (c) { return c.val("pays") ? null : { fr: "Indiquez votre pays.", en: "Enter your country.", ar: "اكتب بلدك.", champ: "pays" }; },
      "telephone",
      // e-mail : même message vide ou invalide (« … : vous y recevez votre code et le lien Telegram. » quand l'e-mail automatique marche)
      function (c) {
        if (EMAIL_OK.test(c.email)) return null;
        return EMAIL_AUTO
          ? { fr: "Indiquez une adresse e-mail valide : vous y recevez votre code et le lien Telegram.", en: "Enter a valid e-mail address: you receive your code and the Telegram link there.", ar: "اكتب بريدًا إلكترونيًا صحيحًا: يصلك عليه رمزك ورابط تيليغرام.", champ: "email" }
          : { fr: "Indiquez une adresse e-mail valide.", en: "Enter a valid e-mail address.", ar: "اكتب بريدًا إلكترونيًا صحيحًا.", champ: "email" };
      },
      function (c) { return c.extra.specs.length ? null : { fr: "Cochez au moins une spécialité.", en: "Tick at least one specialty.", ar: "اختر تخصصًا واحدًا على الأقل." }; },
      "conditions"],
    // 28/11/2026 (règle commune § 71) : venu d'une page spécialité ou domaine (abonnement/?specialite=…  ou  ?domaine=…) -> ces
    // spécialités sont déjà cochées (domaine = toutes ses spécialités). Seules les cases qui existent sont cochées : valeur inconnue ignorée.
    brancher: function (p) {
      var form = p.form, q;
      try { q = new URLSearchParams(location.search); } catch (e) { return; }
      function liste(n) { return (q.get(n) || "").toLowerCase().split(",").filter(function (x) { return /^[a-z0-9-]{2,40}$/.test(x); }).slice(0, 12); }
      var specs = liste("specialite"), doms = liste("domaine"), fait = false;
      var cases = form.querySelectorAll('input[name="specialites"]');
      for (var i = 0; i < cases.length; i++)
        if (specs.indexOf(cases[i].value) >= 0 || doms.indexOf(cases[i].getAttribute("data-domaine") || "") >= 0) { cases[i].checked = true; fait = true; }
      choixSpecs(form);
      var info = document.getElementById("abo-repris");
      if (fait && info) {
        info.hidden = false;
        // l'arrivée sur #inscription a lieu avant la fin du chargement : on montre la phrase une fois la page prête
        var voir = function () { if (typeof info.scrollIntoView === "function") info.scrollIntoView({ block: "start" }); };
        if (document.readyState === "complete") setTimeout(voir, 50); else window.addEventListener("load", function () { setTimeout(voir, 50); });
      }
    },
    // champs du site : spécialités cochées
    lire:function (c) { c.extra.specs = PC.coches(c.form, "specialites"); },
    // lien Telegram qui contient les choix (vide si le robot n'est pas réglé) : le robot crée l'inscription
    telegram: function (c) {
      var f = c.form, robot = f.getAttribute("data-robot");
      if (!robot) return "";
      // 06/12/2026 : + « _fr », « _en » ou « _ar » = langue de la page, pour que le robot réponde dans la langue de l'abonné
      return "https://t.me/" + robot + "?start=e" + c.code + "_" + PC.encoder(c.extra.specs, (f.getAttribute("data-specs") || "").split(",")) +
        (/^(fr|en|ar)$/.test(c.langue || "") ? "_" + c.langue : "");
    },
    // Formspree : spécialités en UNE ligne (ex. « vision, langage ») + langue de la page ; « pour_activer » réservé ici pour garder
    // l'ordre des champs de toujours (pour_activer puis code ; le module le remplit ensuite)
    formspree: function (d, c) {
      d.delete("specialites");
      d.set("specialites", c.extra.specs.join(", "));
      d.set("langue", c.langue);
      d.set("pour_activer", "");
    },
    // ligne prête pour le bouton « activer-abonne » (dépôt privé)
    pourActiver: function (c) {
      return "nom: " + c.nom + " (" + c.val("etablissement") + ", " + c.val("pays") + ") ; telephone: " + c.tel + " ; specialites: " +
        c.extra.specs.join(",") + " ; langue: " + c.langue + " ; code: " + c.code;
    },
    // champs du site dans la demande d'e-mail automatique (noms attendus par verifier() du service, sites.json « champs »)
    email: function (c) { return { specialites: c.extra.specs, etablissement: c.val("etablissement"), pays: c.val("pays") }; },
    // message WhatsApp de la preuve (seulement si le site redevient payant) : code + formule, sans nom
    nomWa: function () { return ""; },
    selecteurWa: "#abo-preuve, #abo-preuve-apres, #abo-preuve-attente",
    // liens WhatsApp « depuis l'étranger » (si payant) : texte de la page (data-texte) + « code X »
    apresRemplir: function (x) {
      var l = document.querySelectorAll("#abo-etranger, #abo-etranger-apres, #abo-etranger-attente");
      for (var i = 0; i < l.length; i++)
        l[i].setAttribute("href", "https://wa.me/" + PC.whatsapp + "?text=" + encodeURIComponent((l[i].getAttribute("data-texte") || "") + "code " + x.code));
    }
  });
})();
