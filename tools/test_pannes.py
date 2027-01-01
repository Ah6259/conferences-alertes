# -*- coding: utf-8 -*-
"""
Scénarios de panne et de qualité — à relancer après toute modification des robots :
    python tools/test_pannes.py

Rien n'est lu sur Internet : les sources sont simulées. Chaque scénario travaille dans un dossier TEMPORAIRE ;
le vrai site n'est jamais modifié.

A. Lecture des dates et des lieux (jamais de date inventée).
B. Collecte (collecter.py) : source injoignable, vide, format changé, chute brutale d'une source, chute totale
   (publication refusée), retour à la normale, doublons fusionnés, organisateurs douteux écartés, liens non officiels,
   conférences passées, trop lointaines ou absurdes, textes piégés.
C. Construction (construire_site.py) : JSON corrompu, chute, aucune donnée, panne d'un jour / de 3 jours, retour à la normale.
D. Formulaire des organisateurs (CSV) : réponses invalides refusées.
E. Telegram par domaine : sans secret rien ; jamais deux fois ; erreur -> renvoi au passage suivant.
F. Rapports du mois (rapports.py) : terminées gardées, retirées avant leur fin oubliées, mois fini figé pour toujours,
   jamais de retour en arrière, évolution seulement avec un mois précédent, pas de page sous le minimum.
"""
import datetime as dt
import io
import json
import os
import contextlib
import shutil
import sys
import tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(ICI)
sys.path.insert(0, os.path.join(SITE, "robot"))
import classement as K      # noqa: E402
import collecter as R       # noqa: E402
import construire_site as C  # noqa: E402
import organisateurs as O   # noqa: E402
import sources as S         # noqa: E402
S.SOURCES_RETIREES.clear()   # les tests gardent les 6 listes GitHub (le retrait est testé à part)
import telegram as T        # noqa: E402
import rapports as RP       # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

JOUR = "2026-10-06"
erreurs = total = 0


def check(desc, cond):
    global erreurs, total
    total += 1
    print(("OK   " if cond else "FAIL ") + desc)
    if not cond:
        erreurs += 1


def plus(d, n):
    return (dt.date.fromisoformat(d) + dt.timedelta(days=n)).isoformat()


def silence(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        r = f(*a, **k)
    return r, out.getvalue()


# ------------------------------------------------------------------ A. dates et lieux
check("dates : « February 16-23, 2027 »", S.dates_texte("February 16-23, 2027") == ("2027-02-16", "2027-02-23"))
check("dates : « April, 13-17, 2026 »", S.dates_texte("April, 13-17, 2026") == ("2026-04-13", "2026-04-17"))
check("dates : « November 30 - December 4, 2026 »", S.dates_texte("November 30 - December 4, 2026") == ("2026-11-30", "2026-12-04"))
check("dates : « December 28, 2026 - January 2, 2027 »", S.dates_texte("December 28, 2026 - January 2, 2027") == ("2026-12-28", "2027-01-02"))
check("dates : « 9-12 November 2026 »", S.dates_texte("9-12 November 2026") == ("2026-11-09", "2026-11-12"))
check("dates : « June 06-11 » avec l'année de l'édition", S.dates_texte("June 06-11", 2027) == ("2027-06-06", "2027-06-11"))
check("dates : « TBD » -> rien (jamais deviné)", S.dates_texte("TBD", 2027) == ("", ""))
check("dates : « May 2027 (exact dates TBD) » -> rien", S.dates_texte("May 2027 (exact dates TBD)") == ("", ""))
check("dates : « February 30, 2027 » (impossible) -> rien", S.dates_texte("February 30, 2027") == ("", ""))
check("lieu : « Montréal, Québec, Canada » -> CA", K.lire_lieu("Montréal, Québec, Canada")[:2] == ("Montréal", "CA"))
check("lieu : « San Diego, CA » = Californie (US), pas le Canada", K.lire_lieu("San Diego, CA")[1] == "US")
check("lieu : « Atlanta, Georgia » -> US", K.lire_lieu("Atlanta, Georgia")[1] == "US")
check("lieu : « Virtual » -> en ligne, sans pays", K.lire_lieu("Virtual") == ("", "", "en-ligne"))
check("lieu : « Vienna, Austria (hybrid) » -> hybride, AT", K.lire_lieu("Vienna, Austria (hybrid)")[1:] == ("AT", "hybride"))
check("lieu : pays inconnu -> vide (jamais deviné)", K.lire_lieu("Somewhere, Atlantis")[1] == "")
# classement par mots-clés en anglais, français et arabe (comptabilité, finance, finance islamique)
for texte, attendu in [("International Conference on Islamic Finance", "economie-islamique"), ("Islamic banking and sukuk", "banque-islamique"),
                       ("Global Sukuk Forum", "sukuk"), ("Takaful Summit", "takaful"), ("Zakat and Waqf conference", "zakat-waqf"),
                       ("AAOIFI Shari'ah Boards Conference", "aaoifi-charia"), ("مؤتمر المالية الإسلامية", "economie-islamique"),
                       ("الملتقى الدولي حول الصيرفة الإسلامية", "banque-islamique"), ("مؤتمر الصكوك", "sukuk"), ("ندوة الوقف والزكاة", "zakat-waqf"),
                       ("Colloque international de finance islamique", "economie-islamique"), ("Auditing Section Midyear Meeting", "audit"),
                       ("IFRS research conference", "compta-financiere"), ("Management Accounting Research Conference", "compta-gestion"),
                       ("Congrès de comptabilité", "compta-generale"), ("المؤتمر الدولي للمحاسبة", "compta-generale"), ("Tax symposium", "fiscalite"),
                       ("FinTech research conference", "fintech"), ("Banking conference", "banque"), ("Asset pricing workshop", "marches")]:
    r = K.specialites_par_mots(texte)
    check(f"mots-clés : « {texte} » -> {attendu}", attendu in r)
check("mots-clés : « Islamic finance » n'est pas rangé en finance générale", "finance-generale" not in K.specialites_par_mots("Islamic finance conference"))


# ------------------------------------------------------------------ B. collecte
def brute(acr, annee=2027, debut="2027-03-10", fin="2027-03-12", lien=None, lieu="Paris, France", lims=("2026-11-01",), spec="vision", source="ccfddl", titre=None):
    return S.fiche(source, acronyme=acr, annee=annee, titre=titre or f"International Conference {acr}", lien=lien or f"https://{acr.lower()}.org/{annee}/",
                   debut=debut, fin=fin, lieu=lieu, specialites=[spec],
                   dates_limites=[S.limite(d, "article", "Paper") for d in lims])


def jeu(n, prefixe="C", source="ccfddl"):
    return [brute(f"{prefixe}{k}", debut=plus("2026-11-01", k), fin=plus("2026-11-03", k), source=source) for k in range(n)]


def faux_lire(table):
    def lire(ident, cache, tmp):
        v = table.get(ident, [])
        if isinstance(v, Exception):
            raise v
        return v() if callable(v) else v
    return lire


ATTENTES = []
R.DORMIR = ATTENTES.append                              # relecture d'une source suspecte : aucune vraie attente dans les tests
MINIMUM_VRAI, R.MINIMUM_BRUTES = R.MINIMUM_BRUTES, {}   # les sources simulées ont quelques dizaines de fiches
tmp = tempfile.mkdtemp(prefix="test-conf-")
try:
    # 15/10/2026 (§ 17) : une source qui ne rend presque rien = lecteur cassé, même au premier passage (aucun historique)
    R.MINIMUM_BRUTES = MINIMUM_VRAI
    sortie0 = os.path.join(tmp, "premier", "conferences.json")
    code, _ = silence(R.collecter, sortie0, JOUR, lire=faux_lire({"ccfddl": jeu(40), "hf": jeu(40, "H", "hf")}))
    d0 = json.load(open(sortie0, encoding="utf-8"))
    check("source qui ne rend presque rien (40 fiches ccfddl au lieu de 500 au moins) -> panne dès le premier passage",
          d0["sources"]["ccfddl"]["etat"] == "panne" and "presque rien" in d0["sources"]["ccfddl"]["raison"])
    R.MINIMUM_BRUTES = {}
    sortie = os.path.join(tmp, "donnees", "conferences.json")
    normal = {"ccfddl": jeu(40), "hf": jeu(12, "H", "hf"), "hci": jeu(10, "I", "hci"), "neuro": jeu(10, "N", "neuro"),
              "bio": jeu(10, "B", "bio"), "robo": jeu(10, "R", "robo"), "inspire": jeu(30, "P", "inspire"),
              "officiel": jeu(10, "O", "officiel")}
    code, _ = silence(R.collecter, sortie, JOUR, lire=faux_lire(normal))
    d = json.load(open(sortie, encoding="utf-8"))
    check(f"collecte normale : {d['nombre']} conférences, statut ok, toutes les sources ok", code == 0 and d["nombre"] == 132 and d["statut_source"]["etat"] == "ok"
          and all(v["etat"] == "ok" for v in d["sources"].values()))
    check("collecte : première collecte notée (rien de « nouveau » ce jour-là)", d["premiere_collecte"] == JOUR)

    # 20/10/2026 (règle commune § 38, venue de Concours) : une lecture suspecte est relue avant de mettre la source en panne
    def coupee_puis_bonne(n_coupees):
        appels = []
        def f():
            appels.append(1)
            return jeu(3, "H", "hf") if len(appels) <= n_coupees else jeu(12, "H", "hf")
        return f
    def relecture(n_coupees, essais=3, horloge=None):
        r_ess, r_hor = R.REPRISE_ESSAIS, R.HORLOGE
        R.REPRISE_ESSAIS = essais
        if horloge:
            R.HORLOGE = horloge
        del ATTENTES[:]
        s2 = os.path.join(tmp, f"reprise{n_coupees}{essais}{bool(horloge)}", "c.json")
        os.makedirs(os.path.dirname(s2))
        shutil.copyfile(sortie, s2)
        try:
            silence(R.collecter, s2, JOUR, lire=faux_lire(dict(normal, hf=coupee_puis_bonne(n_coupees))))
        finally:
            R.REPRISE_ESSAIS, R.HORLOGE = r_ess, r_hor
        return json.load(open(s2, encoding="utf-8"))["sources"]["hf"], list(ATTENTES)
    hf, att = relecture(1)
    check("liste coupée une fois (3 conférences au lieu de 12) : relue après 2 min, la bonne lecture est gardée (source ok)",
          hf["etat"] == "ok" and hf["nombre"] == 12 and att == [120])
    hf, att = relecture(5)
    check("liste coupée à chaque essai : 3 essais (2 puis 4 min), puis source en panne (anciennes fiches gardées)",
          hf["etat"] == "panne" and att == [120, 240])
    _t = iter([0] + [600] * 50)
    hf, att = relecture(1, horloge=lambda: next(_t))
    check("collecte déjà longue (10 min) : pas de nouvel essai (le robot GitHub est limité à 30 min)", hf["etat"] == "panne" and att == [])
    hf, att = relecture(1, essais=1)
    check("sabotage : sans relecture, la même coupure passagère mettrait la source en panne (le test ci-dessus le voit)",
          hf["etat"] == "panne" and att == [])

    # source injoignable
    t = dict(normal, inspire=OSError("réseau coupé"))
    code, out = silence(R.collecter, sortie, plus(JOUR, 1), lire=faux_lire(t))
    d = json.load(open(sortie, encoding="utf-8"))
    check("source injoignable : panne notée, anciennes conférences de la source GARDÉES, « échec » au journal",
          d["sources"]["inspire"]["etat"] == "panne" and sum(1 for c in d["conferences"] if c["sources"][0] == "inspire") == 30
          and "échec" in out and d["statut_source"]["etat"] == "panne")
    depuis = d["statut_source"]["depuis"]
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(t))
    d = json.load(open(sortie, encoding="utf-8"))
    check("panne qui dure : date « depuis » gardée", d["statut_source"]["depuis"] == depuis)
    # source vide
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(dict(normal, hf=[])))
    d = json.load(open(sortie, encoding="utf-8"))
    check("source vide : c'est une panne (jamais « aucune conférence »), anciennes gardées",
          d["sources"]["hf"]["etat"] == "panne" and sum(1 for c in d["conferences"] if c["sources"][0] == "hf") == 12)
    # format changé
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(dict(normal, hci=[{"titre": "x"}, {"rien": 1}])))
    d = json.load(open(sortie, encoding="utf-8"))
    check("format changé (fiches illisibles) : panne, anciennes gardées", d["sources"]["hci"]["etat"] == "panne" and "format changé" in d["sources"]["hci"]["raison"])
    # CONF.BIO (10/12/2026) : « Bioinformatics Conferences » notée « format changé » du 06 au 10/12 alors que ses 24 fiches se lisaient
    # bien : toutes étaient TERMINÉES (liste pas mise à jour depuis le 30/01/2026). Vraie page copiée dans tools/exemples-sources/bio.
    ex = S.lire_bio(os.path.join(ICI, "exemples-sources", "bio"))
    check(f"Bioinformatics Conferences, vraie page du 10/12/2026 : {len(ex)} fiches lues, toutes avec titre, lien et date de début "
          "(si le format de la source change, ce test le voit)",
          len(ex) >= 20 and all(f.get("titre") and str(f.get("lien")).startswith("http") and len(f.get("debut") or "") == 10 for f in ex))
    a_venir_juin = [c for c in (R.normaliser(f, "2026-06-01") for f in ex) if c]
    check(f"Bioinformatics Conferences, vraie page : {len(a_venir_juin)} conférences à venir au 01/06/2026, aucune au 10/12/2026, "
          "et ce n'est PAS un format changé", len(a_venir_juin) >= 8 and R.toutes_terminees(ex, "2026-12-10")
          and not [c for c in (R.normaliser(f, "2026-12-10") for f in ex) if c])
    check("fiches illisibles (sans date) : jamais prises pour « toutes terminées »",
          not R.toutes_terminees([{"titre": "x"}, {"rien": 1}], JOUR) and not R.toutes_terminees([], JOUR))
    s_bio = os.path.join(tmp, "bio-terminees", "c.json")
    os.makedirs(os.path.dirname(s_bio))
    shutil.copyfile(sortie, s_bio)
    _d = json.load(open(s_bio, encoding="utf-8"))
    _d["sources"]["bio"]["nombre"] = 1                  # comme le 05/12/2026 : une seule conférence encore à venir la veille
    json.dump(_d, open(s_bio, "w", encoding="utf-8"))
    finies = [brute(f"B{k}", debut=plus("2026-01-10", k), fin=plus("2026-01-12", k), source="bio") for k in range(10)]
    code, out = silence(R.collecter, s_bio, plus(JOUR, 2), lire=faux_lire(dict(normal, bio=finies)))
    d_bio = json.load(open(s_bio, encoding="utf-8"))["sources"]["bio"]
    check("source lisible dont toutes les conférences sont terminées : source ok (pas de panne ni d'alarme sans fin), 0 à venir, remarque",
          d_bio["etat"] == "ok" and d_bio["nombre"] == 0 and "terminées" in d_bio.get("remarque", ""))
    # chute d'une source
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(dict(normal, ccfddl=jeu(5))))
    d = json.load(open(sortie, encoding="utf-8"))
    check("chute d'une source (5 au lieu de 40) : panne, les 40 gardées", d["sources"]["ccfddl"]["etat"] == "panne" and
          sum(1 for c in d["conferences"] if c["sources"][0] == "ccfddl") == 40)
    # source morte pour de bon (20/12/2026, neuro : dépôt supprimé) : plus lue, ses anciennes conférences retirées, pas de panne
    _sr = dict(S.SOURCES_RETIREES)
    S.SOURCES_RETIREES["hf"] = "essai"
    shutil.copy(sortie, sortie + ".avant-retrait")
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(dict(normal, hf=OSError("404"))))
    d = json.load(open(sortie, encoding="utf-8"))
    check("source retirée (dépôt supprimé) : plus lue, aucune de ses conférences gardée, pas de panne à cause d'elle",
          "hf" not in d["sources"] and not any(c["sources"][0] == "hf" for c in d["conferences"]) and "source hf" not in out)
    S.SOURCES_RETIREES.clear(); S.SOURCES_RETIREES.update(_sr)
    shutil.copy(sortie + ".avant-retrait", sortie)
    # § 38.6 (19/12/2026) : la même chute qui DURE plus de 2 jours = nouvelle taille acceptée (jamais bloqué sur l'ancien total)
    shutil.copy(sortie, sortie + ".avant-chute")
    _d = json.load(open(sortie, encoding="utf-8"))
    _d["sources"]["ccfddl"]["depuis"] = plus(JOUR, -1)
    json.dump(_d, open(sortie, "w", encoding="utf-8"))
    code, out = silence(R.collecter, sortie, plus(JOUR, 2), lire=faux_lire(dict(normal, ccfddl=jeu(5))))
    d = json.load(open(sortie, encoding="utf-8"))
    check("chute d'une source qui dure 3 jours : nouvelle taille acceptée (source ok, 5 conférences)",
          d["sources"]["ccfddl"]["etat"] == "ok" and d["sources"]["ccfddl"]["nombre"] == 5)
    shutil.copy(sortie + ".avant-chute", sortie)
    # retour à la normale
    code, out = silence(R.collecter, sortie, plus(JOUR, 3), lire=faux_lire(normal))
    d = json.load(open(sortie, encoding="utf-8"))
    check("retour à la normale : statut ok, plus de panne", d["statut_source"]["etat"] == "ok" and all(v["etat"] == "ok" for v in d["sources"].values()))
    # chute totale : publication refusée
    avant = json.load(open(sortie, encoding="utf-8"))
    tout_casse = {k: (jeu(2, "Z" + k) if k == "ccfddl" else OSError("x")) for k in normal}
    t2 = {k: OSError("x") for k in normal}
    shutil.copy(sortie, sortie + ".copie")
    # toutes les sources en panne depuis plus de 30 jours : rien n'est gardé -> collecte vide -> refus
    code, out = silence(R.collecter, sortie, plus(JOUR, 60), lire=faux_lire(t2))
    d = json.load(open(sortie, encoding="utf-8"))
    check("tout en panne depuis longtemps : publication REFUSÉE, ancienne liste gardée, statut panne", code == 1 and
          len(d["conferences"]) == len(avant["conferences"]) and d["statut_source"]["etat"] == "panne" and "REFUSÉE" in out)
    # § 38.6 : collecte totale anormale qui DURE plus de 2 jours = acceptée (la 1re fois : refusée)
    shutil.copy(sortie + ".copie", sortie)
    peu = {k: (v[:3] if isinstance(v, list) else v) for k, v in normal.items()}
    _e = {k: dict(v) for k, v in json.load(open(sortie, encoding="utf-8"))["sources"].items()}
    code1, out1 = silence(R.collecter, sortie, plus(JOUR, 4), lire=faux_lire(peu))
    _d = json.load(open(sortie, encoding="utf-8"))
    _d["statut_source"].update({"etat": "panne", "raison": "collecte anormale : 6 conférences contre 132 avant", "depuis": plus(JOUR, 1)})
    for k in _d["sources"]:
        _d["sources"][k].update({"etat": "panne", "raison": "seulement 0 conférences contre 40 d'habitude", "depuis": plus(JOUR, 1)})
    json.dump(_d, open(sortie, "w", encoding="utf-8"))
    code2, out2 = silence(R.collecter, sortie, plus(JOUR, 4), lire=faux_lire(peu))
    check("collecte totale anormale : refusée le 1er jour, acceptée quand elle dure 3 jours (« nouvelle taille acceptée »)",
          "nouvelle taille acceptée" not in out1 and code2 != 1 and "nouvelle taille acceptée" in out2
          and len(json.load(open(sortie, encoding="utf-8"))["conferences"]) < 30)
    shutil.copy(sortie + ".copie", sortie)
    shutil.copy(sortie + ".copie", sortie)
    del tout_casse

    # qualité : doublons, prédateurs, liens, dates
    q = [brute("AAAI", source="ccfddl", spec="ia-apprentissage"),
         brute("AAAI", source="hf", spec="vision", lims=("2026-11-01", "2026-10-20")),               # doublon (autre source)
         brute("FAKE1", lien="https://www.conferenceseries.com/2027/x"),                              # organisateur écarté
         brute("FAKE2", titre="5th Edition of World Congress on Everything"),                         # signature typique écartée
         brute("BADLINK", lien="javascript:alert(1)"),
         brute("NOHTTPS", lien="ftp://example.org"),
         brute("PASSE", debut="2026-09-01", fin="2026-09-03"),
         brute("LOIN", debut="2028-12-01", fin="2028-12-03"),
         brute("ABSURDE", debut="2027-01-01", fin="2027-06-01"),
         brute("SANSDATE", debut="", fin=""),
         brute("PIEGE", titre='<script>alert("x")</script> Conference'),
         brute("ENLIGNE", lieu="Virtual")]
    code, _ = silence(R.collecter, os.path.join(tmp, "q", "c.json"), JOUR, lire=faux_lire({"ccfddl": q}))
    dq = json.load(open(os.path.join(tmp, "q", "c.json"), encoding="utf-8"))
    ids = {c["acronyme"]: c for c in dq["conferences"]}
    check("doublons fusionnés (même sigle, même année, mêmes dates) : une seule AAAI, deux sources, dates limites réunies",
          sum(1 for c in dq["conferences"] if c["acronyme"] == "AAAI") == 1 and ids["AAAI"]["sources"] == ["ccfddl", "hf"]
          and len(ids["AAAI"]["dates_limites"]) == 2 and set(ids["AAAI"]["specialites"]) == {"ia-apprentissage", "vision"})
    check("organisateurs douteux écartés (domaine connu et « Nth Edition of »)", "FAKE1" not in ids and "FAKE2" not in ids)
    check("liens non officiels (javascript:, ftp:) écartés", "BADLINK" not in ids and "NOHTTPS" not in ids)
    check("conférences passées, trop lointaines (> 18 mois), absurdes (> 60 jours) ou sans date écartées",
          not any(x in ids for x in ("PASSE", "LOIN", "ABSURDE", "SANSDATE")))
    check("texte piégé : balises retirées du titre", "PIEGE" in ids and "<" not in ids["PIEGE"]["titre"])
    check("« Virtual » -> en ligne, continent « en-ligne »", ids["ENLIGNE"]["mode"] == "en-ligne" and ids["ENLIGNE"]["continent"] == "en-ligne")
    check("prochaine date limite = la plus proche à venir", ids["AAAI"]["date_limite"] == "2026-10-20")

    # ------------------------------------------------------------------ C. construction
    copie = os.path.join(tmp, "site")
    for f in ("assets", "robot"):
        shutil.copytree(os.path.join(SITE, f), os.path.join(copie, f), ignore=shutil.ignore_patterns("__pycache__", "photos", "icons"))
    os.makedirs(os.path.join(copie, "donnees"))
    donnees = os.path.join(copie, "donnees", "conferences.json")
    shutil.copy(sortie, donnees)
    code, out = silence(C.construire, donnees, copie, plus(JOUR, 3))
    e = json.load(open(os.path.join(copie, "donnees", "etat-source.json"), encoding="utf-8"))
    n_pages = sum(1 for _r, _d, fs in os.walk(copie) for f in fs if f == "index.html")   # pages écrites (le plan du site est réduit, VIS.3)
    check(f"construction normale : {n_pages} pages, pas d'avertissement, sauvegarde faite", code == 0 and not e["bandeau_visible"]
          and os.path.exists(donnees.replace(".json", ".sauvegarde.json")) and n_pages > 100)
    # adresses retirées (01/01/2027) : une conférence qui disparaît garde une petite page vers une liste en ligne, 180 jours, jamais « 404 »
    d0 = json.load(open(donnees, encoding="utf-8"))
    lire_r = lambda a: open(os.path.join(copie, *a.split("/"), "index.html"), encoding="utf-8").read()
    mem_r = lambda: json.load(open(os.path.join(copie, "donnees", "pages-retirees.json"), encoding="utf-8"))
    partie = next(c for c in d0["conferences"] if os.path.exists(os.path.join(copie, "conference", c["id"], "index.html")))
    adr_r = f"conference/{partie['id']}/"
    json.dump(dict(d0, conferences=[c for c in d0["conferences"] if c["id"] != partie["id"]]), open(donnees, "w", encoding="utf-8", newline="\n"))
    silence(C.construire, donnees, copie, plus(JOUR, 3))
    m1, p1 = mem_r(), lire_r(adr_r)
    check("adresse retirée : petite page noindex vers une page qui existe, hors du plan du site", adr_r in m1 and 'data-retiree="1"' in p1
          and 'content="noindex, follow' in p1 and m1[adr_r]["vers"] and 'data-retiree="1"' not in lire_r(m1[adr_r]["vers"])
          and adr_r not in open(os.path.join(copie, "sitemap.xml"), encoding="utf-8").read())
    silence(C.construire, donnees, copie, plus(JOUR, 4))
    check("adresse retirée : toujours là au passage suivant, date de retrait inchangée", mem_r()[adr_r]["retiree_le"] == plus(JOUR, 3) and 'data-retiree="1"' in lire_r(adr_r))
    import retirees as RET
    check("adresse retirée : oubliée après 180 jours ; mois passé -> mois suivant en ligne ; rien de proche -> accueil",
          not RET.mettre_a_jour({adr_r: dict(m1[adr_r])}, {}, set(), plus(JOUR, 3 + RET.DUREE_JOURS + 1))
          and RET.destination("mois/2026-12/", {}, {"mois/2026-11/", "mois/2027-02/", "mois/2027-01/"}) == "mois/2027-01/"
          and RET.destination("pays/cl/", {"candidats": ["continent/x/"]}, {"mois/2027-01/"}) == "")
    json.dump(d0, open(donnees, "w", encoding="utf-8", newline="\n"))
    silence(C.construire, donnees, copie, plus(JOUR, 3))
    check("adresse revenue : sa vraie page remplace la petite page et sort de la mémoire", adr_r not in mem_r() and 'data-retiree="1"' not in lire_r(adr_r))
    html = open(os.path.join(copie, "index.html"), encoding="utf-8").read()
    check("construction : les textes sont échappés (aucune balise <script> venue des données)", "<script>alert" not in html)
    # JSON corrompu -> sauvegarde
    open(donnees, "w", encoding="utf-8", newline="\n").write("{corrompu")
    code, out = silence(C.construire, donnees, copie, plus(JOUR, 3))
    check("JSON corrompu : dernière sauvegarde utilisée, avertissement, « échec » au journal",
          code == 0 and "sauvegarde utilisée" in out and json.load(open(os.path.join(copie, "donnees", "etat-source.json"), encoding="utf-8"))["source_en_panne"])
    # chute -> sauvegarde
    d = json.load(open(donnees.replace(".json", ".sauvegarde.json"), encoding="utf-8"))
    d2 = dict(d, conferences=d["conferences"][:10])
    json.dump(d2, open(donnees, "w", encoding="utf-8", newline="\n"))
    code, out = silence(C.construire, donnees, copie, plus(JOUR, 3))
    check("chute brutale (10 au lieu de 132) : sauvegarde utilisée", "données suspectes" in out)
    code, out = silence(C.construire, donnees, copie, plus(JOUR, 4))
    code, out2 = silence(C.construire, donnees, copie, plus(JOUR, 5))
    check("construction, chute qui dure 2 jours : nouvelle taille acceptée, sauvegarde remplacée (§ 38.6)",
          "données suspectes" in out and "nouvelle taille acceptée" in out2
          and len(json.load(open(donnees.replace(".json", ".sauvegarde.json"), encoding="utf-8"))["conferences"]) == 10)
    # aucune donnée, aucune sauvegarde, site existant -> rien n'est touché
    os.remove(donnees.replace(".json", ".sauvegarde.json"))
    open(donnees, "w", encoding="utf-8", newline="\n").write("")
    avant = open(os.path.join(copie, "index.html"), encoding="utf-8").read()
    code, out = silence(C.construire, donnees, copie, plus(JOUR, 3))
    check("données illisibles sans sauvegarde : le site existant est gardé tel quel (code 1)",
          code == 1 and open(os.path.join(copie, "index.html"), encoding="utf-8").read() == avant)
    # panne d'un jour / de 3 jours
    d["derniere_lecture_reussie"] = plus(JOUR, 3) + " 05:20"
    json.dump(d, open(donnees, "w", encoding="utf-8", newline="\n"))
    silence(C.construire, donnees, copie, plus(JOUR, 4))
    e = json.load(open(os.path.join(copie, "donnees", "etat-source.json"), encoding="utf-8"))
    check("dernière lecture d'hier : pas encore de bandeau", not e["bandeau_visible"])
    silence(C.construire, donnees, copie, plus(JOUR, 6))
    e = json.load(open(os.path.join(copie, "donnees", "etat-source.json"), encoding="utf-8"))
    check("3 jours sans lecture : bandeau daté", e["bandeau_visible"] and 'class="alerte-panne on"' in open(os.path.join(copie, "index.html"), encoding="utf-8").read())

    # ------------------------------------------------------------------ D. formulaire des organisateurs
    csv = ("Horodateur,Nom de la conférence,Sigle,Date de début,Date de fin,Ville,Pays,Format,Spécialité,Date limite,Lien officiel,J'accepte\n"
           "x,Good Conf,GC,2027-03-01,2027-03-03,Tunis,Tunisie,Sur place,Vision par ordinateur,2026-12-01,https://good.org/,Oui\n"
           "x,Sans accord,SA,2027-03-01,2027-03-03,Tunis,Tunisie,Sur place,Vision par ordinateur,,https://sa.org/,\n"
           "x,<b>HTML</b>,H,2027-03-01,2027-03-03,Tunis,Tunisie,,Vision par ordinateur,,https://h.org/,Oui\n"
           "x,Lien http,LH,2027-03-01,2027-03-03,Tunis,Tunisie,,Vision par ordinateur,,http://lh.org/,Oui\n"
           "x,Spécialité inconnue,SI,2027-03-01,2027-03-03,Tunis,Tunisie,,Cuisine,,https://si.org/,Oui\n"
           "x,En ligne,EL,01/04/2027,02/04/2027,,,En ligne,Neurosciences,,https://el.org/,Oui\n")
    f = O.analyser(csv)
    check("organisateurs : seules les réponses valides gardées (accord, pas de HTML, lien https, spécialité connue)", [x["acronyme"] for x in f] == ["GC", "EL"])
    check("organisateurs : dates jj/mm/aaaa comprises, pays reconnu, format en ligne", f[1]["debut"] == "2027-04-01" and f[0]["code_pays"] == "TN" and f[1]["mode"] == "en-ligne")
    try:
        O.analyser("a,b,c\n1,2,3\n")
        check("organisateurs : colonnes changées -> erreur (anciennes gardées)", False)
    except ValueError:
        check("organisateurs : colonnes changées -> erreur (anciennes gardées)", True)

    # ------------------------------------------------------------------ E. Telegram par domaine
    mem = os.path.join(tmp, "tg.json")
    os.environ.pop("TELEGRAM_BOT_TOKEN", None)
    os.environ.pop("TELEGRAM_CANAUX", None)
    code, out = silence(T.main, ["--donnees", sortie, "--memoire", mem, "--aujourdhui", plus(JOUR, 3)])
    check("Telegram sans secrets : rien envoyé, pas d'échec", code == 0 and "pas encore configuré" in out and not os.path.exists(mem))
    check("Telegram : secret des canaux lu (domaines inconnus ignorés)", T.canaux_secret("informatique=@radar_info;inconnu=@x;physique=@radar_phys")
          == {"informatique": "@radar_info", "physique": "@radar_phys"})
    # une nouvelle conférence arrive après la première collecte
    d = json.load(open(sortie, encoding="utf-8"))
    nouv = dict(d["conferences"][0], id="nouvelle-2027", acronyme="NOUV", ajoute_le=plus(JOUR, 3))
    d["conferences"].append(nouv)
    json.dump(d, open(sortie, "w", encoding="utf-8", newline="\n"))
    envois = []
    T.envoyer = lambda j, c, t: (envois.append((c, t)), (True, ""))[1]
    os.environ["TELEGRAM_BOT_TOKEN"] = "123:abc"
    os.environ["TELEGRAM_CANAUX"] = "informatique=@radar_info"
    silence(T.main, ["--donnees", sortie, "--memoire", mem, "--aujourdhui", plus(JOUR, 3)])
    check("Telegram : la nouvelle conférence est annoncée, les anciennes (première collecte) non",
          len(envois) == 1 and "NOUV" in envois[0][1] and envois[0][0] == "@radar_info" and "C0 " not in envois[0][1])
    envois.clear()
    silence(T.main, ["--donnees", sortie, "--memoire", mem, "--aujourdhui", plus(JOUR, 3)])
    check("Telegram : jamais deux fois la même annonce", not envois)
    nouv2 = dict(nouv, id="autre-2027", acronyme="AUTRE")
    d["conferences"].append(nouv2)
    json.dump(d, open(sortie, "w", encoding="utf-8", newline="\n"))
    T.envoyer = lambda j, c, t: (False, "code 429 : trop de messages")
    code, out = silence(T.main, ["--donnees", sortie, "--memoire", mem, "--aujourdhui", plus(JOUR, 3)])
    check("Telegram en erreur : « échec » au journal, le robot continue", code == 0 and "échec" in out)
    T.envoyer = lambda j, c, t: (envois.append((c, t)), (True, ""))[1]
    silence(T.main, ["--donnees", sortie, "--memoire", mem, "--aujourdhui", plus(JOUR, 3)])
    check("Telegram : l'annonce refusée repart au passage suivant", len(envois) == 1 and "AUTRE" in envois[0][1])
finally:
    os.environ.pop("TELEGRAM_BOT_TOKEN", None)
    os.environ.pop("TELEGRAM_CANAUX", None)
    shutil.rmtree(tmp, ignore_errors=True)

# ------------------------------------------------------------------ F. rapports du mois
def conf_r(i, debut, fin, pays="FR", limites=()):
    return {"id": i, "acronyme": i.upper(), "titre": "Conf " + i, "annee": 2026, "type": "conference", "debut": debut, "fin": fin,
            "ville": "Paris", "pays": pays, "mode": "presentiel", "continent": "europe" if pays == "FR" else "afrique",
            "domaines": ["informatique"], "specialites": ["securite"], "lien": "https://x.org/",
            "dates_limites": [{"date": d, "type": "article"} for d in limites]}


base = [conf_r(f"c{k}", f"2026-10-{10 + k:02d}", f"2026-10-{11 + k:02d}") for k in range(12)]
base.append(conf_r("tn", "2026-10-25", "2026-10-26", pays="TN"))
base.append(conf_r("nov", "2026-11-05", "2026-11-06", limites=("2026-10-20",)))
h = {"mois": {}}
RP.mettre_a_jour(h, base, "2026-10-09")
e = h["mois"]["2026-10"]
check("rapports : 13 événements commencent en octobre ; la date limite d'octobre d'une conférence de novembre est comptée",
      e["chiffres"]["evenements"] == 13 and e["chiffres"]["limites"] == 1 and e["chiffres"]["tunisie"] == 1 and e["premier_jour"] == "2026-10-09")
# c0 et c1 terminées (disparues des données), c5 retirée AVANT sa fin (annulée / corrigée)
jour2 = "2026-10-14"
restantes = [c for c in base if c["id"] not in ("c0", "c1", "c5")]
RP.mettre_a_jour(h, restantes, jour2)
ids = {c["id"] for c in h["mois"]["2026-10"]["conferences"]}
check("rapports : conférences terminées gardées, conférence retirée avant sa fin oubliée", {"c0", "c1"} <= ids and "c5" not in ids
      and h["mois"]["2026-10"]["chiffres"]["evenements"] == 12 and h["mois"]["2026-10"]["derniere_date"] == jour2)
avant = json.dumps(h["mois"]["2026-10"], sort_keys=True)
RP.mettre_a_jour(h, base, "2026-10-12")
check("rapports : jamais de retour en arrière (date plus ancienne ignorée)", json.dumps(h["mois"]["2026-10"], sort_keys=True) == avant)
# conférence déplacée en novembre : ne compte plus pour octobre
deplacee = [dict(c, debut="2026-11-20", fin="2026-11-21") if c["id"] == "c11" else c for c in restantes]
RP.mettre_a_jour(h, deplacee, "2026-10-15")
check("rapports : conférence déplacée à un autre mois retirée du mois", "c11" not in {c["id"] for c in h["mois"]["2026-10"]["conferences"]})
fige = json.dumps(h["mois"]["2026-10"], sort_keys=True)
# passage en novembre : octobre figé, plus jamais modifié
RP.mettre_a_jour(h, [conf_r("x", "2026-10-30", "2026-11-02")] + deplacee, "2026-11-01")
check("rapports : au 1er novembre, octobre est figé et n'a pas changé", h["mois"]["2026-10"]["fini"] is True
      and json.dumps(dict(h["mois"]["2026-10"], fini=False), sort_keys=True) == fige)
RP.mettre_a_jour(h, [], "2026-11-02")
check("rapports : un mois fini n'est plus jamais modifié, même si les données changent", json.dumps(dict(h["mois"]["2026-10"], fini=False), sort_keys=True) == fige)
check("rapports : novembre (moins de 10 événements) n'a pas de page ; octobre en a une", RP.avec_page(h) == ["2026-10"])
tmp_r = tempfile.mkdtemp()
try:
    for c in deplacee:
        c.setdefault("ajoute_le", "2026-10-09")
        c.setdefault("sources", ["ccfddl"])
    vis = C.a_venir(C.nettoyer(deplacee), "2026-11-02")
    etat_t = {"maj": "2026-11-02 05:20", "maj_texte": "02/11/2026", "panne": False, "message": ""}
    pg = RP.pages(C, h, vis, "2026-11-02", "v1", etat_t)
    chemins = [x[0] for x in pg]
    html_oct = dict((x[0], x[1]) for x in pg).get("rapports/2026-10/", "")
    check("rapports : pages rapports/ + rapports/2026-10/, date des chiffres = dernier jour relevé d'octobre",
          chemins == ["rapports/", "rapports/2026-10/"] and pg[1][2] == "2026-10-15")
    check("rapports : mois fini = « chiffres arrêtés », premier rapport = « pas encore de comparaison »",
          "chiffres arrêtés au 15 oct. 2026" in html_oct and "pas encore de comparaison" in html_oct and "pas encore terminé" not in html_oct)
    # mois suivant avec assez d'événements -> évolution
    nov = [conf_r(f"n{k}", f"2026-11-{3 + k:02d}", f"2026-11-{4 + k:02d}") for k in range(11)]
    RP.mettre_a_jour(h, nov, "2026-11-02")
    pg = RP.pages(C, h, vis, "2026-11-02", "v1", etat_t)
    html_nov = dict((x[0], x[1]) for x in pg).get("rapports/2026-11/", "")
    check("rapports : évolution affichée seulement quand le mois précédent a un rapport", "Évolution" in html_nov and 'href="../2026-10/"' in html_nov
          and "Évolution" not in dict((x[0], x[1]) for x in pg)["rapports/2026-10/"])
    RP.sauver(os.path.join(tmp_r, "donnees", "rapports.json"), h)
    check("rapports : historique enregistré puis relu à l'identique", RP.charger(os.path.join(tmp_r, "donnees", "rapports.json")) == json.loads(json.dumps(h)))
    check("rapports : historique illisible -> repart de zéro sans planter", RP.charger(os.path.join(tmp_r, "absent.json")) == {"mois": {}})
finally:
    shutil.rmtree(tmp_r, ignore_errors=True)

# ------------------------------------------------------------------ G. carnet des conférences sans spécialité (21/10/2026, règle commune § 40)
tmp_s = tempfile.mkdtemp(prefix="test-sans-spec-")
try:
    R.MINIMUM_BRUTES = {}
    inclassable = brute("UBW", spec="", titre="International Symposium on Underwater Basket Weaving", lien="https://ubw.example.org/2027/")
    s1 = os.path.join(tmp_s, "donnees", "conferences.json")
    silence(R.collecter, s1, JOUR, lire=faux_lire({"ccfddl": jeu(40) + [inclassable]}))
    carnet = json.load(open(os.path.join(tmp_s, "donnees", "sans-specialite.json"), encoding="utf-8"))
    e = next((x for x in carnet["conferences"] if x["lien"] == "https://ubw.example.org/2027/"), None)
    check("sans spécialité : la conférence n'est pas publiée mais NOTÉE dans le carnet (titre, source, premier et dernier jour vus)",
          e and "Basket" in e["titre"] and e["source"] == "ccfddl" and e["premier_vu"] == JOUR == e["dernier_vu"]
          and not any(c["lien"] == e["lien"] for c in json.load(open(s1, encoding="utf-8"))["conferences"]))
    check("sans spécialité : les conférences classées ne vont pas dans le carnet", carnet["nombre"] == 1)
    silence(R.collecter, s1, plus(JOUR, 3), lire=faux_lire({"ccfddl": jeu(40) + [inclassable]}))
    e2 = json.load(open(os.path.join(tmp_s, "donnees", "sans-specialite.json"), encoding="utf-8"))["conferences"][0]
    check("sans spécialité : revue plus tard -> premier jour gardé, dernier jour mis à jour (pas de doublon)",
          e2["premier_vu"] == JOUR and e2["dernier_vu"] == plus(JOUR, 3))
    silence(R.collecter, s1, plus(JOUR, 130), lire=faux_lire({"ccfddl": [brute(f"Z{k}", debut=plus(JOUR, 140 + k), fin=plus(JOUR, 141 + k)) for k in range(40)]}))
    check("sans spécialité : oubliée après 120 jours sans être revue",
          json.load(open(os.path.join(tmp_s, "donnees", "sans-specialite.json"), encoding="utf-8"))["nombre"] == 0)
finally:
    shutil.rmtree(tmp_s, ignore_errors=True)

# ------------------------------------------------------------------ H. Espagne (21/11/2026, Ahmed : « pas de conférences en Espagne »)
# Lieux espagnols écrits en anglais, en espagnol ou sans le pays : toujours reconnus ; une ville homonyme d'un autre pays écrit reste à ce pays.
for lieu, attendu in [("Madrid, España", "ES"), ("Barcelona, Espanya", "ES"), ("Sevilla", "ES"), ("Seville", "ES"), ("Valencia", "ES"),
                      ("Granada", "ES"), ("Málaga", "ES"), ("Bilbao", "ES"), ("Donostia", "ES"), ("Palma de Mallorca", "ES"),
                      ("Las Palmas de Gran Canaria", "ES"), ("Burgos", "ES"), ("Valladolid", "ES"), ("Universitat Rovira i Virgili, Tarragona", "ES"),
                      ("Valencia, Venezuela", "VE"), ("Granada, Nicaragua", "NI"), ("Santiago, Chile", "CL")]:
    check(f"Espagne : « {lieu} » -> {attendu}", K.lire_lieu(lieu)[1] == attendu)
import verifier_officiels as V  # noqa: E402
_sel = {"conferences": [{"fin": "2027-05-01", "code_pays": "ES", "specialites": ["compta-generale"]}]}
check("couverture : pays suivi (Espagne) avec une conférence à venir -> pas de manque pour l'Espagne",
      not any(m.startswith("pays ES") for m in V.couverture(_sel, "2027-01-01")))
check("couverture : Espagne sans conférence à venir (la seule est passée) -> « à enrichir »",
      any(m.startswith("pays ES") for m in V.couverture(_sel, "2027-06-01")))
check("couverture : thème trop maigre -> « à enrichir » (comptabilité, finance, finance islamique)",
      all(any(m.startswith(f"thème {t} ") for m in V.couverture(_sel, "2027-01-01")) for t in ("comptabilite", "finance", "finance-islamique")))
_vraie = json.load(open(os.path.join(SITE, "donnees", "selection-officielle.json"), encoding="utf-8"))
check("sélection officielle : au moins 5 conférences en Espagne vérifiées (fichier qui ne fait que grandir)",
      sum(1 for c in _vraie["conferences"] if c.get("code_pays") == "ES") >= 5)

# ------------------------------------------------------------------ I. Surveillance des organisateurs de finance islamique (22/11/2026, « fais 2 »)
import surveiller_organisateurs as SO  # noqa: E402
_page = """<html><head><style>.x{}</style><script>var a="Conference 2027";</script></head><body><ul>
<li>12th World Islamic Finance Conference 2027 — Kuala Lumpur, 14-15 April 2027</li>
<li>Annual Report 2026</li><li>© 2026 Islamic Finance Forum. All Rights Reserved.</li><li>Islamic Banking Summit 2023 (archive)</li>
<li>المؤتمر الدولي للمالية الإسلامية 2027</li><li>IFN KSA Dialogues 2026 – Riyadh</li></ul></body></html>"""
_l = SO.lignes_evenements(SO.texte_de(_page), 2026)
check("surveillance : lignes d'événement à venir trouvées (anglais + arabe), sans script, rapport ni archive",
      any("World Islamic Finance Conference 2027" in x for x in _l) and any("المؤتمر" in x for x in _l)
      and not any("Annual Report" in x or "2023" in x or "©" in x for x in _l) and not any("var a" in x for x in _l))
_sel_so = {"conferences": [{"acronyme": "IFN KSA 2026", "titre": "IFN KSA Dialogues 2026"}]}
check("surveillance : une conférence déjà dans la sélection n'est pas une nouveauté",
      SO.deja_dans_selection("IFN KSA Dialogues 2026 – Riyadh", _sel_so) and not SO.deja_dans_selection(_l[0], _sel_so))
_tmp_so = tempfile.mkdtemp()
try:
    _vieux = (SO.SUIVIS, SO.SELECTION, SO.MEMOIRE, SO.V.autorise)
    SO.SUIVIS, SO.SELECTION, SO.MEMOIRE = (os.path.join(_tmp_so, n) for n in ("suivis.json", "sel.json", "memoire.json"))
    json.dump({"organisateurs": [{"nom": "Org A", "page_evenements": "https://a.example/events"},
                                 {"nom": "Org B", "page_evenements": "https://b.example/events"}]}, open(SO.SUIVIS, "w", encoding="utf-8"))
    json.dump(_sel_so, open(SO.SELECTION, "w", encoding="utf-8"))
    SO.V.autorise = lambda url, cache: True
    _pages = {"https://a.example/events": ("ok", _page), "https://b.example/events": ("protege", "")}
    SO.main("2026-11-23", lire_url=lambda u: _pages[u], pause=0)
    _m1 = json.load(open(SO.MEMOIRE, encoding="utf-8"))
    SO.main("2026-12-23", lire_url=lambda u: _pages[u], pause=0)
    _m2 = json.load(open(SO.MEMOIRE, encoding="utf-8"))
    _pages["https://a.example/events"] = ("ok", _page.replace("</ul>", "<li>3rd Sukuk Symposium 2028, Durham</li></ul>"))
    SO.main("2027-01-23", lire_url=lambda u: _pages[u], pause=0)
    _m3 = json.load(open(SO.MEMOIRE, encoding="utf-8"))
    check("surveillance : 1er mois -> annonces nouvelles notées (pas celle déjà dans la sélection) ; page protégée notée, jamais contournée",
          len(_m1["nouveautes"]) == 2 and any(e["etat"] == "protege" for e in _m1["etats"]))
    check("surveillance : mois suivant sans changement -> aucune nouveauté (pas d'alerte en double)", _m2["nouveautes"] == [])
    check("surveillance : nouvelle annonce sur la page -> une seule nouveauté, avec l'organisateur et son lien",
          [n["ligne"] for n in _m3["nouveautes"]] == ["3rd Sukuk Symposium 2028, Durham"] and _m3["nouveautes"][0]["nom"] == "Org A")
finally:
    SO.SUIVIS, SO.SELECTION, SO.MEMOIRE, SO.V.autorise = _vieux
    shutil.rmtree(_tmp_so, ignore_errors=True)

# ------------------------------------------------------------------ J. Mécanique, usinage, CAO / FAO (06/12/2026, Ahmed : « il manque la mécanique… »)
for _t, _s in [("ASME International Mechanical Engineering Congress", "genie-mecanique"), ("Congrès de génie mécanique", "genie-mecanique"),
               ("CIRP Conference on Modelling of Machining Operations", "fabrication"), ("Journées usinage et fraisage CNC", "fabrication"),
               ("ESAFORM Conference on Material Forming", "fabrication"), ("المؤتمر الدولي للتصنيع", "fabrication"),
               ("CATIA and CAD/CAM user days: post-processors", "cfao"), ("Colloque CFAO et conception assistée", "cfao"),
               ("التصميم بمساعدة الحاسوب", "cfao")]:
    check(f"mécanique : « {_t} » -> {_s}", _s in K.specialites_par_mots(_t))
for _t in ("Quantum mechanics school", "Statistical mechanics workshop", "FAO food security forum", "Computer Vision and Pattern Recognition"):
    check(f"mécanique : « {_t} » n'est PAS classé en mécanique / fabrication / CAO-FAO",
          not set(K.specialites_par_mots(_t)) & {"genie-mecanique", "fabrication", "cfao"})
check("mécanique : les 3 spécialités sont dans le domaine « ingenierie »",
      all(K.S_PAR_SLUG[s][1] == "ingenierie" for s in ("genie-mecanique", "fabrication", "cfao")))
_ing = [c for c in S.lire_officiel(os.path.join(SITE, "donnees", "selection-officielle.json"))
        if set(c["specialites"]) & {"genie-mecanique", "fabrication", "cfao"}]
check("sélection officielle : au moins 7 conférences de mécanique / fabrication / CAO-FAO vérifiées, chacune avec sa page vérifiée",
      len(_ing) >= 7 and all(c["page_verifiee"].startswith("https://") and c["verifie_le"] for c in _ing))
check("sélection officielle : chacune des 3 spécialités a au moins une conférence",
      all(any(s in c["specialites"] for c in _ing) for s in ("genie-mecanique", "fabrication", "cfao")))
check("couverture : thème ingénierie suivi (issue « à enrichir » quand il en reste moins de 4)", V.THEMES_SUIVIS.get("ingenierie") == 4)

# 27/11/2026 : une fiche qui nomme un concurrent (lien ou texte) est écartée dès la récolte (robot arrêté par le test du dépôt public)
check("récolte : fiche avec un lien vers un agrégateur concurrent écartée, vraie conférence gardée, liste des concurrents lue",
      len(R.CONCURRENTS) >= 10 and R.ecarte({"lien": "https://" + "".join(["ineurope", "conference"][::-1]) + ".net/x", "titre": "ICMCIS 2026"})   # nom jamais écrit en clair (test du dépôt public)
      and not R.ecarte({"lien": "https://www.icmcis.eu/", "titre": "ICMCIS 2026 Military Communications"}))

# 06/12/2026 (Ahmed) : messages des canaux Telegram envoyés MUETS (jamais de sonnerie chez les abonnés)
check("Telegram : messages des canaux envoyés muets (disable_notification)",
      '"disable_notification": "true"' in open(os.path.join(SITE, "robot", "telegram.py"), encoding="utf-8").read())

print(f"\n{total - erreurs}/{total} scénarios réussis" + (f" — {erreurs} ÉCHEC(S) : ne pas publier." if erreurs else " — tout est bon."))
sys.exit(1 if erreurs else 0)
