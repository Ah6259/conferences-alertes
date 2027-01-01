# -*- coding: utf-8 -*-
"""Adresses RETIRÉES (01/01/2027, Ahmed : des visiteurs tombaient sur « Page introuvable » à /conference/spr-2027/ ou /mois/2026-12/).

Les dossiers générés sont refaits à chaque passage : une conférence terminée (ou retirée par sa source), un mois passé, un pays sans
conférence n'avaient plus de page. Maintenant l'adresse garde DUREE_JOURS jours une petite page « noindex, follow », hors du plan du site
et des listes, qui dit pourquoi et mène à la liste la plus proche ENCORE EN LIGNE (spécialité, domaine, mois suivant, continent, accueil).

Mémoire enregistrée avec le site : donnees/pages-retirees.json {adresse: {nom, fin, lien, candidats, retiree_le, vers}}.
  - candidats = listes proches, de la plus précise à la plus large, lues sur l'ancienne page ;
  - vers = la 1re qui est en ligne, recalculée à CHAQUE construction (une destination peut disparaître à son tour).
Une adresse qui revient (source réparée, nouvelle conférence) retrouve sa vraie page et sort de la mémoire.

Remplir depuis l'historique git (une fois, copie complète du dépôt) : python robot/retirees.py --amorcer-git
"""
import datetime as dt
import html as H
import json
import os
import re
import subprocess
import sys

DUREE_JOURS = 180
SORTES = ("conference", "mois", "specialite", "pays", "continent", "domaine")
FICHIER = os.path.join("donnees", "pages-retirees.json")
MARQUE = 'data-retiree="1"'      # marque d'une page de cette sorte : jamais reprise comme une vraie page


def charger(racine):
    try:
        with open(os.path.join(racine, FICHIER), encoding="utf-8") as f:
            m = json.load(f)
        return {c: x for c, x in m.items() if c.split("/")[0] in SORTES and isinstance(x, dict) and re.match(r"\d{4}-\d{2}-\d{2}$", str(x.get("retiree_le")))}
    except (OSError, ValueError):
        return {}


def sauver(racine, memoire):
    p = os.path.join(racine, FICHIER)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(dict(sorted(memoire.items())), ensure_ascii=False, indent=1) + "\n")
    os.replace(p + ".tmp", p)


def lire_page(chemin, page):
    """Ce qu'il faut garder d'une page avant qu'elle disparaisse : nom, date de fin, site officiel, listes proches."""
    sorte = chemin.split("/")[0]
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
    noms = {}
    for l in ("fr", "en", "ar"):
        m = re.search(rf'<span data-l="{l}"[^>]*>(.*?)</span>', h1.group(1) if h1 else "", re.S)
        noms[l] = re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", m.group(1)))).strip() if m else ""
    fiche = re.search(r'<dl class="fiche-dl">.*?</dl>', page, re.S)
    liens = re.findall(r'href="(?:\.\./)+((?:specialite|domaine|continent)/[\w-]+/)"', (fiche or re.search(r'<p class="fil">.*?</p>', page, re.S) or [""])[0])
    candidats = sorted(dict.fromkeys(liens), key=lambda c: ("specialite", "domaine", "continent").index(c.split("/")[0]))
    fin = re.search(r'data-fin="(\d{4}-\d{2}-\d{2})"', page) if sorte == "conference" else None
    lien = re.search(r'<a class="gros-lien" href="(https?://[^"]+)"', page) if sorte == "conference" else None
    return {"nom": noms, "fin": fin.group(1) if fin else "", "lien": H.unescape(lien.group(1)) if lien else "",
            "candidats": [c for c in candidats if c != chemin]}


def sur_le_disque(racine):
    """{adresse: page} des vraies pages présentes avant que les dossiers générés soient refaits."""
    vues = {}
    for s in SORTES:
        base = os.path.join(racine, s)
        for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
            p = os.path.join(base, n, "index.html")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    page = f.read()
                if MARQUE not in page:
                    vues[f"{s}/{n}/"] = page
    return vues


def destination(chemin, x, en_ligne, confs=()):
    """Même conférence sous une autre adresse (même site officiel, mêmes jours à 30 près), sinon liste la plus proche ; "" = l'accueil."""
    sorte, cle = chemin.split("/")[:2]
    if sorte == "conference" and x.get("lien") and x.get("fin"):
        meme = [c["id"] for c in confs if c["lien"] == x["lien"]
                and abs((dt.date.fromisoformat(c["fin"]) - dt.date.fromisoformat(x["fin"])).days) <= 30 and f"conference/{c['id']}/" in en_ligne]
        if len(meme) == 1:
            return f"conference/{meme[0]}/"
    if sorte == "mois":
        suivants = sorted(c for c in en_ligne if c.startswith("mois/") and c.split("/")[1] > cle)
        return suivants[0] if suivants else ""
    return next((c for c in x.get("candidats") or [] if c in en_ligne), "")


def mettre_a_jour(memoire, avant, en_ligne, jour, confs=()):
    """avant = pages du disque avant ce passage ; en_ligne = adresses construites aujourd'hui."""
    for c, page in avant.items():
        if c not in en_ligne and c not in memoire:
            memoire[c] = {**lire_page(c, page), "retiree_le": jour}
    limite = (dt.date.fromisoformat(jour) - dt.timedelta(days=DUREE_JOURS)).isoformat()
    for c in list(memoire):
        if c in en_ligne or memoire[c]["retiree_le"] < limite:
            del memoire[c]
        else:
            memoire[c]["vers"] = destination(c, memoire[c], en_ligne, confs)
    return memoire


def pages(C, memoire, jour, v, etat):
    """[(adresse, page)] ; C = module construire_site (gabarit commun, noms)."""
    L, E = C.L, C.E
    res = []
    for chemin, x in memoire.items():
        vers, noms = x["vers"], x["nom"]
        nom = {l: noms.get(l) or noms.get("en") or chemin.split("/")[1] for l in ("fr", "en", "ar")}
        sorte = chemin.split("/")[0]
        s, cle = (vers.split("/") + [""])[:2]
        passee = (x["fin"] < jour) if x.get("fin") else None
        if s == "conference":
            phrase = ("Cette conférence a changé d'adresse sur notre site.", "This conference has a new address on our site.", "تغيّر عنوان هذا المؤتمر في موقعنا.")
        elif sorte == "conference" and passee:
            f = C.d3(x["fin"])
            phrase = (f"Cette conférence est terminée depuis le {f[0]}.", f"This conference ended on {f[1]}.", f"انتهى هذا المؤتمر في {f[2]}.")
        elif sorte == "conference":
            phrase = ("Cette conférence n'est plus dans nos sources : elle a été retirée ou renommée.",
                      "This conference is no longer in our sources: it was removed or renamed.", "لم يعد هذا المؤتمر في مصادرنا: سُحب أو تغيّر اسمه.")
        elif sorte == "mois":
            phrase = ("Ce mois est passé : ses conférences sont terminées.", "This month is over: its conferences have ended.", "انتهى هذا الشهر وانتهت مؤتمراته.")
        else:
            phrase = ("Aucune conférence à venir ici pour le moment.", "No upcoming conference here at the moment.", "لا يوجد مؤتمر قادم هنا حاليًا.")
        if s == "conference":
            bouton = ("Ouvrir la page de la conférence", "Open the conference page", "افتح صفحة المؤتمر")
        elif s == "mois":
            n3 = C.mois3(cle)
            bouton = (f"Voir les conférences de {n3[0].lower()}", f"See the conferences in {n3[1]}", f"شاهد مؤتمرات {n3[2]}")
        elif s:
            n3 = {"specialite": C.nom_spec, "domaine": C.nom_dom, "continent": C.nom_cont}[s](cle)
            bouton = (f"Conférences à venir : {n3[0]}", f"Upcoming conferences: {n3[1]}", f"المؤتمرات القادمة: {n3[2]}")
        else:
            bouton = ("Voir toutes les conférences à venir", "See all upcoming conferences", "شاهد كل المؤتمرات القادمة")
        bouton, phrase = [E(b) for b in bouton], [p if "<" in p else E(p) for p in phrase]
        officiel = ""
        if x.get("lien") and passee is False and s != "conference":
            officiel = (f'  <p><a href="{E(x["lien"])}" target="_blank" rel="noopener">'
                        f'{L("Vérifier sur le site officiel de la conférence", "Check on the official conference website", "تثبّت في الموقع الرسمي للمؤتمر")}</a></p>\n')
        tout = (f'  <p><a href="../../">{L("Toutes les conférences à venir", "All upcoming conferences", "كل المؤتمرات القادمة")}</a></p>\n' if vers else "")
        hero = f"""{C.fil("../../", L("Page retirée", "Page removed", "صفحة مسحوبة"))}
    <h1>{L(E(nom["fr"]), E(nom["en"]), f'<bdi>{E(nom["ar"])}</bdi>')}</h1>"""
        contenu = f"""<section class="carte" id="retiree" {MARQUE} data-vers="{vers}">
  <p>{L(*phrase)}</p>
  <a class="gros-lien" href="../../{vers}">{L(*bouton)}</a>
{officiel}{tout}</section>"""
        titre = C.titre_seo(f"{nom['en']}: page removed ({chemin.strip('/')})", 60)
        res.append((chemin, C.page(chemin, "../../", titre, "This page was removed from Conference Radar. See the closest list of upcoming academic conferences.",
                                   hero, contenu, v, etat, indexer=False)))
    return res


def amorcer_git(racine, jour):
    """Adresses disparues d'après l'historique git (il faut la copie complète du dépôt) ; « vers » est calculé par la construction."""
    def git(*a):
        return subprocess.run(["git", "-C", racine, *a], capture_output=True, text=True, encoding="utf-8", check=True).stdout
    memoire, limite = charger(racine), (dt.date.fromisoformat(jour) - dt.timedelta(days=DUREE_JOURS)).isoformat()
    commit, n = None, 0
    for l in git("log", "--no-renames", "--diff-filter=D", "--name-only", "--format=@%H %cs", "--", *SORTES).splitlines():
        if l.startswith("@"):
            commit = l[1:].split()
        elif l.endswith("/index.html"):
            c = l[:-len("index.html")]
            if c in memoire or commit[1] < limite or os.path.exists(os.path.join(racine, l)):
                continue
            page = git("show", f"{commit[0]}^:{l}")
            if MARQUE not in page:
                memoire[c] = {**lire_page(c, page), "retiree_le": commit[1], "vers": ""}
                n += 1
    sauver(racine, memoire)
    print(f"  {n} adresse(s) retirée(s) retrouvée(s) dans l'historique git")


if __name__ == "__main__":
    if sys.argv[1:] == ["--amorcer-git"]:
        amorcer_git(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), dt.date.today().isoformat())
    else:
        print(__doc__)
