/* Langue (français / anglais / arabe), en-tête et pied de page communs, protection légère contre la copie */
(function () {
  const html = document.documentElement;
  const racine = html.dataset.racine || "";
  const LANGUES = ["fr", "en", "ar"];
  let langue = "en";
  try {
    const n = (navigator.language || "").slice(0, 2);
    const sauvee = localStorage.getItem("langue-conferences");
    langue = LANGUES.includes(sauvee) ? sauvee : (LANGUES.includes(n) ? n : "en");
  } catch (e) {}
  const demande = new URLSearchParams(location.search).get("lang");
  if (LANGUES.includes(demande)) langue = demande;
  if (!LANGUES.includes(langue)) langue = "en";

  // T(fr, en, ar) : texte dans la langue de la page
  window.T = (fr, en, ar) => html.lang === "ar" ? ar : html.lang === "fr" ? fr : en;
  // Nombres et dates isolés dans un texte arabe (U+2066 … U+2069)
  window.iso = t => "⁦" + t + "⁩";

  // sélecteur de langue commun clicvia-ds (§ 91, lot 2 du 17/12/2026 ; avant : liste déroulante FR / EN / ع de 31 px) : En | Fr | ع,
  // vrais liens ?lang= (lisibles sans script), la langue de la page est marquée (aria-current) ; un clic change la langue sur place ;
  // au téléphone, seules les deux autres langues restent visibles (44 px)
  function langues() {
    const lien = (l, court, long) => `<a ${html.lang === l ? 'aria-current="true" ' : 'class="langue" '}href="?lang=${l}" data-langue="${l}" hreflang="${l}" lang="${l}" title="${long}">${court}</a>`;
    return `<nav class="ds-langues" aria-label="${T("Langue", "Language", "اللغة")}">${lien("en", "En", "English")}${lien("fr", "Fr", "Français")}${lien("ar", "ع", "العربية")}</nav>`;
  }
  function cadre() {
    const e = document.getElementById("entete");
    if (e) e.innerHTML = `
      <div class="wrap">
        <a class="logo" href="${racine || "./"}">
          <img class="logo-mark" src="${racine}assets/logo.svg" alt="" width="34" height="34">
          <span class="logo-nom">${T("Radar des conférences", "Conference Radar", "رادار المؤتمرات")}
            <small>${T("Conférences scientifiques · dates limites", "Academic conferences · deadlines", "مؤتمرات علمية · آجال الإرسال")}</small></span>
        </a>
        <div class="entete-boutons">
          <button class="partager" type="button" aria-label="${T("Partager cette page", "Share this page", "شارك هذه الصفحة")}" title="${T("Partager", "Share", "شارك")}"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg></button>
          <a class="entete-pro" href="${racine}abonnement/" data-clic="abonnement-entete">${T("Alertes Pro", "Pro Alerts", "تنبيهات Pro")}</a>
          ${langues()}
        </div>
      </div>`;
    const p = document.getElementById("pied");
    const maj = document.body.dataset.majTexte || "";
    if (p) p.innerHTML = `
      <div class="wrap">
        <a class="ds-signature" href="${T("https://clicvia.com/", "https://clicvia.com/en/", "https://clicvia.com/ar/")}" rel="noopener">Clicvia</a>
        <div class="pied-logo"><img src="${racine}assets/logo.svg" alt="" width="24" height="24"> ${T("Radar des conférences", "Conference Radar", "رادار المؤتمرات")}</div>
        <nav>
          <a href="${racine || "./"}">${T("Toutes les conférences", "All conferences", "كل المؤتمرات")}</a>
          <a href="${racine}#domaines">${T("Par domaine", "By field", "حسب المجال")}</a>
          <a href="${racine}#specialites">${T("Par spécialité", "By specialty", "حسب التخصص")}</a>
          <a href="${racine}#lieux">${T("Par pays", "By country", "حسب البلد")}</a>
          <a href="${racine}flux/">${T("Alertes gratuites (RSS)", "Free alerts (RSS)", "تنبيهات مجانية (RSS)")}</a>
          <a href="${racine}rapports/">${T("Rapports du mois", "Monthly reports", "تقارير الشهر")}</a>
          <a href="${racine}abonnement/" data-clic="abonnement-pied">${T("Alertes Pro (abonnement)", "Pro Alerts (subscription)", "تنبيهات Pro (اشتراك)")}</a>
          <a href="${racine}publier/">${T("Signaler une conférence", "Submit a conference", "أضف مؤتمرًا")}</a>
          <a href="${racine}a-propos/">${T("Comment fonctionne le site ?", "How does the site work?", "كيف يعمل الموقع؟")}</a>
          <a href="${racine}#avis">${T("Votre avis", "Feedback", "رأيك")}</a>
        <a href="https://clicvia.com/" rel="noopener" target="_blank">${T("Tous nos services", "All our services", "كل خدماتنا")}</a>
        <a href="${T("https://clicvia.com/confidentialite/", "https://clicvia.com/en/confidentialite/", "https://clicvia.com/ar/confidentialite/")}" rel="noopener">${T("Confidentialité", "Privacy", "الخصوصية")}</a>
        <a href="${T("https://clicvia.com/conditions/", "https://clicvia.com/en/conditions/", "https://clicvia.com/ar/conditions/")}" rel="noopener">${T("Conditions d'utilisation", "Terms of use", "شروط الاستعمال")}</a>
        </nav>
        <p>${T("Sources : listes ouvertes de conférences (licence MIT : CCF Deadlines, AI Deadlines, HCI Deadlines, Neuro Deadlines, Bioinformatics Conferences, RoboDDL), base INSPIRE-HEP (CC0) et pages officielles des organisateurs (comptabilité, finance, finance islamique). Chaque conférence renvoie à son site officiel.",
               "Sources: open conference lists (MIT licence: CCF Deadlines, AI Deadlines, HCI Deadlines, Neuro Deadlines, Bioinformatics Conferences, RoboDDL), the INSPIRE-HEP database (CC0) and official organiser pages (accounting, finance, Islamic finance). Every conference links to its official website.",
               `المصادر: قوائم مؤتمرات مفتوحة (رخصة ${iso("MIT")}) وقاعدة ${iso("INSPIRE-HEP")} (${iso("CC0")}) والصفحات الرسمية للمنظمين (المحاسبة، المالية، التمويل الإسلامي). كل مؤتمر مرفق برابط موقعه الرسمي.`)} <a href="${racine}a-propos/">${T("Détails", "Details", "التفاصيل")}</a></p>
        ${maj ? `<p>${T("Dernière lecture des sources : ", "Sources last read: ", "آخر قراءة للمصادر: ")}${iso(maj)}</p>` : ""}
        <p>${T("Ce site n'est pas officiel : seul le site de chaque conférence fait foi. Les noms des conférences et organisateurs appartiennent à leurs propriétaires.",
               "This site is not official: only each conference's website is authoritative. Conference and organiser names belong to their owners.",
               "هذا الموقع ليس رسميًا: موقع كل مؤتمر هو المرجع الوحيد. أسماء المؤتمرات والمنظمين ملك لأصحابها.")}</p>
        <p>© 2026 ${T("Radar des conférences — tous droits réservés.", "Conference Radar — all rights reserved.", "رادار المؤتمرات — جميع الحقوق محفوظة.")}</p>
      </div>`;
    document.querySelectorAll(".ds-langues a[data-langue]").forEach(a =>
      a.addEventListener("click", ev => { ev.preventDefault(); appliquer(a.dataset.langue); }));
    // bouton Partager (demande d'Ahmed, tous les sites) : menu de partage du téléphone, sinon WhatsApp avec le lien ;
    // chaque clic compté anonymement dans GoatCounter (« partage/<page> »)
    document.querySelectorAll(".partager").forEach(b => b.addEventListener("click", async () => {
      const url = location.href.split("#")[0].replace(/([?&])lang=(fr|en|ar)&?/, "$1").replace(/[?&]$/, "");
      const titre = document.title.split(" | ")[0];
      const base = /^\/(conferences-alertes\/)?/;   // ancienne adresse ou conferences.clicvia.com
      try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: "partage/" + location.pathname.replace(base, ""), title: "Partage", event: true }); } catch (e) {}
      return window.partagerLien();
    }));
  }

  // Dates dans la langue de la page : « 5–7 oct. 2026 », « 5–7 Oct 2026 », « ⁦5–7⁩ أكتوبر ⁦2026⁩ »
  const MOIS = {
    fr: ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."],
    en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    ar: ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"],
  };
  window.fdate = (d1, d2) => {
    const l = html.lang in MOIS ? html.lang : "en", ar = l === "ar";
    const n = x => ar ? iso(x) : String(x);
    const p = d => [+d.slice(0, 4), +d.slice(5, 7), +d.slice(8, 10)];
    const [a1, m1, j1] = p(d1);
    if (!d2 || d2 === d1) return `${n(j1)} ${MOIS[l][m1 - 1]} ${n(a1)}`;
    const [a2, m2, j2] = p(d2);
    if (a1 === a2 && m1 === m2) return `${n(j1 + "–" + j2)} ${MOIS[l][m1 - 1]} ${n(a1)}`;
    if (a1 === a2) return `${n(j1)} ${MOIS[l][m1 - 1]} – ${n(j2)} ${MOIS[l][m2 - 1]} ${n(a2)}`;
    return `${n(j1)} ${MOIS[l][m1 - 1]} ${n(a1)} – ${n(j2)} ${MOIS[l][m2 - 1]} ${n(a2)}`;
  };
  // Petits textes des cartes (attribut data-t) traduits grâce à assets/textes.js, dates mises en forme
  function traduire() {
    const i = { fr: 0, en: 1, ar: 2 }[html.lang] ?? 1;
    const X = window.TEXTES || {};
    document.querySelectorAll("[data-t]").forEach(el => { const v = X[el.dataset.t]; if (v) el.textContent = v[i]; });
    document.querySelectorAll(".dt[data-d1]").forEach(el => { el.textContent = fdate(el.dataset.d1, el.dataset.d2); });
    document.querySelectorAll(".dl[data-d]").forEach(el => { el.textContent = fdate(el.dataset.d); });
  }

  function appliquer(l) {
    if (!LANGUES.includes(l)) l = "en";
    html.lang = l; html.dir = l === "ar" ? "rtl" : "ltr";
    try { localStorage.setItem("langue-conferences", l); } catch (e) {}
    cadre();
    traduire();
    document.dispatchEvent(new Event("langue"));
  }
  document.addEventListener("DOMContentLoaded", () => appliquer(langue));

  // ---- Protection légère contre la copie (sans gêner les visiteurs) -------------------------
  // 1) Pas d'affichage dans le cadre (iframe) d'un autre site.
  try {
    if (window.top !== window.self && window.top.location.hostname !== location.hostname) window.top.location = location.href;
  } catch (e) { try { window.top.location = location.href; } catch (e2) {} }
  // 2) Images et photos : ni clic droit ni glisser-déposer.
  const estImage = t => t && t.closest && t.closest("img, svg, .hero-photo");
  document.addEventListener("contextmenu", e => { if (estImage(e.target) && !e.target.closest("a, input, textarea")) e.preventDefault(); });
  document.addEventListener("dragstart", e => { if (estImage(e.target)) e.preventDefault(); });
  // 3) Texte copié depuis une carte : on ajoute la source et la mention « tous droits réservés ».
  document.addEventListener("copy", e => {
    const sel = window.getSelection ? String(window.getSelection()) : "";
    const n = window.getSelection && window.getSelection().anchorNode;
    const el = n && (n.nodeType === 1 ? n : n.parentElement);
    if (!sel || !el || !el.closest || !el.closest(".cf, .liste, main") || el.closest("input, textarea")) return;
    if (!e.clipboardData) return;
    e.clipboardData.setData("text/plain", sel + "\n\nSource : " + location.href.split("#")[0] + " — © Conference Radar / Radar des conférences, tous droits réservés.");
    e.preventDefault();
  });
})();

/* Installation sur le téléphone : service worker PRUDENT (sw.js : réseau d'abord pour les pages et les données).
   Seulement en https (jamais en file: pendant les tests locaux). */
if ("serviceWorker" in navigator && location.protocol === "https:") {
  window.addEventListener("load", () => {
    try { navigator.serviceWorker.register(BASE_SITE + "sw.js", { scope: BASE_SITE }).catch(() => {}); } catch (e) { /* rien : le site marche sans */ }
  });
}

/* Clics vers les Alertes Pro (28/11/2026, règle commune § 71) : tout lien data-clic="<nom>" (encadrés des pages spécialité, domaine,
   continent, pays, mois ; bouton doré de l'en-tête ; pied de page ; accueil ; fiches…) est compté dans GoatCounter comme un ÉVÉNEMENT
   « /conferences-alertes/clic/<nom> » (préfixe du site dans le compteur commun). Rien si GoatCounter est absent ou bloqué ; le lien s'ouvre toujours. */
(function () {
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-clic]");
    if (!a) return;
    var nom = (a.getAttribute("data-clic") || "").replace(/[^a-z-]/g, "");
    if (!nom) return;
    var titres = { "abonnement-specialite": "Clic vers les Alertes Pro (page d'une spécialité)", "abonnement-domaine": "Clic vers les Alertes Pro (page d'un domaine)",
      "abonnement-pays": "Clic vers les Alertes Pro (page d'un pays)", "abonnement-continent": "Clic vers les Alertes Pro (page d'un continent)",
      "abonnement-mois": "Clic vers les Alertes Pro (page d'un mois)", "abonnement-accueil": "Clic vers les Alertes Pro (accueil)",
      "abonnement-entete": "Clic vers les Alertes Pro (bouton de l'en-tête)", "abonnement-pied": "Clic vers les Alertes Pro (pied de page)",
      "abonnement-fiche": "Clic vers les Alertes Pro (fiche d'une conférence)", "abonnement-flux": "Clic vers les Alertes Pro (page des flux RSS)",
      "abonnement-apropos": "Clic vers les Alertes Pro (Comment fonctionne le site ?)" };
    try { if (window.goatcounter && typeof window.goatcounter.count === "function")
      window.goatcounter.count({ path: "/conferences-alertes/clic/" + nom, title: titres[nom] || "Clic " + nom, event: true }); } catch (x) {}
  });
})();

/* Clics vers nos autres sites (18/12/2026, règle commune § 90 : navigation, jamais une visite) : tout lien data-lien="<départ>-<arrivée>"
   (lien vers Islamic Finance Research Data des pages comptabilité / finance / finance islamique) est compté comme ÉVÉNEMENT
   « /conferences-alertes/lien-site/<nom> » (lu par le robot commun liens-entre-sites). Rien si GoatCounter est absent ; le lien s'ouvre toujours. */
(function () {
  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest && e.target.closest("a[data-lien]");
    if (!a) return;
    var nom = (a.getAttribute("data-lien") || "").replace(/[^a-z-]/g, "");
    if (!nom) return;
    try { if (window.goatcounter && typeof window.goatcounter.count === "function")
      window.goatcounter.count({ path: "/conferences-alertes/lien-site/" + nom, title: "Lien vers un autre site Clicvia (" + nom + ")", event: true }); } catch (x) {}
  });
})();

/* >>> vidéo de présentation : page video/ partagée par le bouton « Partager » (outil vidéos d'Ahmed) */
/* Adresse du site (11 octobre 2026) : conferences.clicvia.com (racine « / ») ; l'ancienne adresse ah6259.github.io/conferences-alertes/ redirige
   vers elle. BASE_SITE = dossier du site selon l'adresse ; GoatCounter garde le préfixe /conferences-alertes (compteur commun). */
var BASE_SITE = /\.github\.io$/.test(location.hostname) ? "/conferences-alertes/" : "/";
window.goatcounter = window.goatcounter || {};
window.goatcounter.path = function (p) { return BASE_SITE === "/" ? "/conferences-alertes" + p : p; };
window.VIDEO_SITE = {"base": BASE_SITE, "defaut": "en", "nom": {"en": "Conference Radar", "fr": "Radar des conférences", "ar": "رادار المؤتمرات"}};
/* Bouton « Partager » (demande d'Ahmed, octobre 2026) : partage un LIEN vers la page vidéo du site (qui montre la vidéo
   de présentation, avec un gros bouton « Ouvrir le site ») + l'adresse du site dans le texte. WhatsApp et Facebook
   affichent l'aperçu de la page vidéo (grande image, vidéo lisible sur Facebook). Menu de partage du téléphone, sinon WhatsApp.
   Espace professionnels des annuaires : page « video-pro/ ». Réglages : window.VIDEO_SITE (juste au-dessus). */
(function () {
  var S = window.VIDEO_SITE, ORIGINE = S.base === "/" ? "https://conferences.clicvia.com" : "https://ah6259.github.io";
  function langue() { return document.documentElement.lang || S.defaut; }
  function M(o) { return o[langue()] || o[S.defaut] || o.fr; }
  // page vidéo à partager (et page du site correspondante) selon la page où l'on est
  window.pageVideo = function () {
    var chemin = location.pathname, pro = false;
    for (var i = 0; i < (S.pro || []).length; i++) if (chemin.indexOf(S.base + S.pro[i]) === 0) pro = true;
    var l = langue(), q = l !== S.defaut ? "?lang=" + l : "";
    return { page: ORIGINE + S.base + (pro ? "video-pro/" : "video/") + q, site: ORIGINE + S.base + (pro ? S.site_pro : "") + q + (pro ? (S.ancre_pro || "") : ""),
             titre: M(pro ? S.titre_pro : S.nom) };
  };
  window.partagerLien = function (titre, site) {
    var v = window.pageVideo(), t = titre || v.titre;
    if (site) v.site = site;
    var texte = t + "\n" + M({ fr: "Le site : ", ar: "الموقع: ", en: "The website: " }) + v.site + "\n" + M({ fr: "Regardez la vidéo :", ar: "شاهد الفيديو:", en: "Watch the video:" });
    function whatsapp() { window.open("https://wa.me/?text=" + encodeURIComponent(texte + " " + v.page), "_blank", "noopener"); return "whatsapp"; }
    if (navigator.share) {
      return navigator.share({ title: t, text: texte, url: v.page }).then(function () { return "lien"; }, function (e) {
        return e && e.name === "AbortError" ? "annule" : whatsapp();
      });
    }
    return Promise.resolve(whatsapp());
  };
  // page vidéo : textes dans la langue de la page (data-vfr / data-var / data-ven), vidéo de la langue (data-src-fr…)
  function traduire() {
    var l = langue();
    var el = document.querySelectorAll("[data-vfr]");
    for (var i = 0; i < el.length; i++) { var t = el[i].getAttribute("data-v" + l) || el[i].getAttribute("data-v" + S.defaut); if (t && el[i].textContent !== t) el[i].textContent = t; }
    var v = document.querySelector(".video-lecteur");
    if (v) {
      var s = v.getAttribute("data-src-" + l) || v.getAttribute("data-src-defaut") || v.getAttribute("src");
      if (!v.getAttribute("data-src-defaut")) v.setAttribute("data-src-defaut", v.getAttribute("src"));
      if (v.getAttribute("src") !== s) v.setAttribute("src", s);
      if (!v.getAttribute("data-poster-defaut")) v.setAttribute("data-poster-defaut", v.getAttribute("poster"));
      var po = v.getAttribute("data-poster-" + l) || v.getAttribute("data-poster-defaut");
      if (v.getAttribute("poster") !== po) v.setAttribute("poster", po);
    }
    // lien discret « Vidéo de présentation » en bas de l'accueil et de À propos -> la page vidéo
    var p = location.pathname.replace(/index\.html$/, "");
    if ((p === S.base || p === S.base + "a-propos/") && document.body) {   // body absent (langue posée dans <head>) : fait au DOMContentLoaded
      var b = document.getElementById("lien-video");
      if (!b) {
        b = document.createElement("p"); b.id = "lien-video"; b.className = "lien-video"; b.appendChild(document.createElement("a"));
        var m = document.querySelector("main"); if (m) m.insertAdjacentElement("afterend", b); else document.body.appendChild(b);
      }
      b.firstChild.href = S.base + "video/" + (l !== S.defaut ? "?lang=" + l : "");
      b.firstChild.textContent = M({ fr: "Vidéo de présentation", ar: "الفيديو التقديمي", en: "Presentation video" });
    }
  }
  document.addEventListener("click", function (e) {
    var b = e.target && e.target.closest && e.target.closest("[data-partager-video]");
    if (!b) return;
    e.preventDefault();
    try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: "partage" + location.pathname.replace(S.base, "/"), title: "Partage", event: true }); } catch (x) {}
    window.partagerLien();
  });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", function () { setTimeout(traduire, 0); }); else setTimeout(traduire, 0);
  document.addEventListener("langue", function () { setTimeout(traduire, 0); });
  try { new MutationObserver(function () { setTimeout(traduire, 0); }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] }); } catch (x) {}
})();
/* <<< vidéo de présentation */
/* Bouton « Partager ce rapport » des rapports du mois (demande d'Ahmed du 18/10/2026) : UN SEUL bouton. Menu de partage du
   téléphone (Facebook, WhatsApp, LinkedIn…) ; sans ce menu (ordinateur) : « texte + lien » copié, sinon fenêtre avec le lien.
   Le texte dit de quel site vient l'article (attributs data-texte-fr/en/ar écrits par robot/rapports.py). Clic compté dans GoatCounter. */
(function () {
  function montrer(b) {
    var bloc = b.closest(".rp-partage"), m = bloc && bloc.querySelector(".rp-copie");
    if (!m) return;
    m.hidden = false;
    clearTimeout(m._minuteur);
    m._minuteur = setTimeout(function () { m.hidden = true; }, 4000);
  }
  function copier(b, tout) {
    function fenetre() { try { window.prompt(window.T ? window.T("Copiez ce lien :", "Copy this link:", "انسخ هذا الرابط:") : "", tout); } catch (x) {} }
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        return navigator.clipboard.writeText(tout).then(function () { montrer(b); return "copie"; }, function () { fenetre(); return "fenetre"; });
      }
    } catch (x) {}
    fenetre();
    return Promise.resolve("fenetre");
  }
  document.addEventListener("click", function (e) {
    var b = e.target && e.target.closest && e.target.closest("button[data-partage-rapport]");
    if (!b) return;
    e.preventDefault();
    var l = document.documentElement.lang;
    if (["fr", "en", "ar"].indexOf(l) < 0) l = "en";
    var url = b.getAttribute("data-url") || location.href.split("#")[0];
    var texte = b.getAttribute("data-texte-" + l) || b.getAttribute("data-texte-en") || "";
    var titre = b.getAttribute("data-titre-" + l) || document.title.split(" | ")[0];
    var tout = texte + " " + url;
    try { if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: "partage" + location.pathname, title: "Partage", event: true }); } catch (x) {}
    if (navigator.share) {
      return navigator.share({ title: titre, text: texte, url: url }).then(function () { return "menu"; }, function (err) {
        return err && err.name === "AbortError" ? "annule" : copier(b, tout);
      });
    }
    return copier(b, tout);
  });
})();
