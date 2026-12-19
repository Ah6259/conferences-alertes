# -*- coding: utf-8 -*-
"""
Vérification MENSUELLE de la sélection officielle (donnees/selection-officielle.json : comptabilité, finance, finance islamique).

Pour chaque conférence encore à venir : le lien officiel répond-il encore ? (lecture lente, une page toutes les 3 secondes,
User-Agent honnête, robots.txt respecté : une page interdite aux robots n'est PAS lue, elle est notée « à vérifier à la main »).
Jamais de contournement d'une protection (Cloudflare, connexion…) : une page protégée est notée « à vérifier à la main ».

Résultat : donnees/verification-officielle.json (lu par le robot GitHub, qui ouvre une issue « Sélection officielle : liens à
revérifier » quand des liens ne répondent plus, puis la referme quand tout va bien).
Le site n'est JAMAIS modifié par ce robot : une conférence n'est retirée qu'après sa date de fin (ou à la main).

    python robot/verifier_officiels.py
"""
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.dirname(ICI)
sys.path.insert(0, ICI)
import sources as S   # noqa: E402
# § 94 (19/12/2026) : adresse avec accents / arabe / espaces encodée avant la lecture (urllib refuse le non-ASCII).
# Bloc commun : outils communs/envoi-robot/porte94.py ; vérifié par controle_robots.py --local.
import urllib.request as _ur94  # noqa: E402
if not getattr(_ur94.Request, "_ascii94", False):
    from urllib.parse import quote as _q94

    def _req94(self, url, *a, _init=_ur94.Request.__init__, **k):
        _init(self, url if not isinstance(url, str) or url.isascii() else _q94(url, safe=":/?&=%#+,;~()!*@$[]'"), *a, **k)
    _ur94.Request.__init__ = _req94
    _ur94.Request._ascii94 = True

SELECTION = os.path.join(RACINE, "donnees", "selection-officielle.json")
SORTIE = os.path.join(RACINE, "donnees", "verification-officielle.json")

# Couverture (21/11/2026, Ahmed : « le site n'a pas de conférences en Espagne ») : la sélection est faite À LA MAIN et se vide
# toute seule quand les conférences passent. Chaque mois, on note ce qui manque : un thème avec trop peu de conférences à venir,
# ou un pays suivi sans aucune conférence à venir. L'issue « Sélection officielle : à enrichir » dit à Claude de chercher
# de nouvelles éditions sur les pages officielles (GUIDE § 4). Ajouter un pays ici = il sera surveillé lui aussi.
THEMES_SUIVIS = {"comptabilite": 8, "finance": 6, "finance-islamique": 8, "ingenierie": 4}   # finance islamique 6 -> 8 le 22/11/2026 (Ahmed : « monde entier ») ; ingénierie (mécanique, usinage, CAO / FAO) le 06/12/2026
#   # minimum de conférences à venir par thème
PAYS_SUIVIS = {"ES": "Espagne (demande d'Ahmed du 21/11/2026)"}             # au moins 1 conférence à venir (tous thèmes de la sélection)


def couverture(sel, jour):
    """Liste des manques de la sélection officielle (vide = rien à enrichir)."""
    avenir = [c for c in sel.get("conferences") or [] if str(c.get("fin") or "") >= jour]
    manques = []
    for theme, mini in THEMES_SUIVIS.items():
        n = sum(1 for c in avenir if any((S.K.S_PAR_SLUG.get(sp) or ("", ""))[1] == theme for sp in c.get("specialites") or []))
        if n < mini:
            manques.append(f"thème {theme} : {n} conférence(s) à venir (minimum {mini})")
    for code, nom in PAYS_SUIVIS.items():
        if not any(c.get("code_pays") == code for c in avenir):
            manques.append(f"pays {code} — {nom} : aucune conférence à venir")
    return manques


def autorise(url, cache):
    p = urllib.parse.urlparse(url)
    base = f"{p.scheme}://{p.netloc}"
    if base not in cache:
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(base + "/robots.txt")
        try:
            rp.read()
        except Exception:     # robots.txt illisible : on reste prudent mais on peut lire la page publique
            rp = None
        cache[base] = rp
    rp = cache[base]
    return True if rp is None else rp.can_fetch(S.UA, url)


def tester(url):
    """Renvoie (etat, detail) : ok / injoignable / protege."""
    req = urllib.request.Request(url, headers={"User-Agent": S.UA, "Accept": "text/html,application/pdf,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            debut = r.read(4000).decode("utf-8", errors="replace")
            if "challenge-platform" in debut or "Just a moment" in debut:
                return "protege", "page protégée (vérification humaine) : à vérifier à la main"
            return "ok", f"code {r.status}"
    except urllib.error.HTTPError as e:
        if e.code in (401, 403, 429):
            return "protege", f"code {e.code} : à vérifier à la main"
        return "injoignable", f"code {e.code}"
    except Exception as e:
        if "CERTIFICATE_VERIFY_FAILED" in str(e):      # certificat du site incomplet : la page marche dans un navigateur
            return "protege", "certificat du site incomplet : à vérifier à la main"
        if "timed out" in str(e).lower():               # serveur lent ou qui ignore les robots : pas une page disparue
            return "protege", "ne répond pas aux robots (délai dépassé) : à vérifier à la main"
        return "injoignable", str(e)[:120]


def main(jour=None, tester_url=tester, pause=3):
    jour = jour or dt.date.today().isoformat()
    with open(SELECTION, encoding="utf-8") as f:
        sel = json.load(f)
    try:
        with open(SORTIE, encoding="utf-8") as f:
            avant = {r["lien"]: r for r in json.load(f).get("resultats") or []}
    except (OSError, ValueError, KeyError, TypeError):
        avant = {}
    cache, res = {}, []
    for c in sel.get("conferences") or []:
        if str(c.get("fin") or "") < jour:
            continue
        url = str(c.get("lien") or "")
        if not autorise(url, cache):
            etat, detail = "protege", "robots.txt interdit la lecture automatique : à vérifier à la main"
        else:
            etat, detail = tester_url(url)
            time.sleep(pause)
            if etat == "injoignable":               # deuxième essai un peu plus tard (serveur lent, coupure passagère)
                time.sleep(pause * 10)
                etat, detail = tester_url(url)
            if etat == "injoignable" and (avant.get(url) or {}).get("etat") not in ("injoignable", "casse"):
                etat, detail = "injoignable", detail + " (1re fois : on attend le mois prochain avant d'alerter)"
            elif etat == "injoignable":
                etat = "casse"
        res.append({"acronyme": c.get("acronyme"), "lien": url, "etat": etat, "detail": detail})
        print(f"  {etat:12} {c.get('acronyme')} — {detail}")
    casses = [r for r in res if r["etat"] == "casse"]       # injoignable 2 mois de suite = alerte
    manques = couverture(sel, jour)
    for m in manques:
        print(f"  À ENRICHIR   {m}")
    d = {"verifie_le": jour, "nombre": len(res), "injoignables": len(casses),
         "a_verifier_a_la_main": sum(1 for r in res if r["etat"] == "protege"), "a_enrichir": manques, "resultats": res}
    tmp = SORTIE + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, SORTIE)
    print(f"  {len(res)} liens vérifiés, {len(casses)} injoignable(s)" + (" — « échec » : voir l'issue GitHub" if casses else ""))
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
