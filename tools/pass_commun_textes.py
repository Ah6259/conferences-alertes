# -*- coding: utf-8 -*-
"""Textes COMMUNS du parcours d'achat des Pass (30/11/2026, Ahmed : « tous les sites ont la même chose ; on modifie à UN endroit »).
ORIGINAL : projets-ahmed/outils communs/pass-commun/pass_commun_textes.py — dans un site, ce fichier est une COPIE (tools/pass_commun_textes.py,
écrite par synchroniser.py) : NE JAMAIS LA MODIFIER DANS LE SITE. Même logique que pass_commun_textes.mjs (tests des sites, Documents).

Les textes eux-mêmes sont dans assets/pass-commun.js (bloc JSON entre /*PARCOURS-DEBUT*/ et /*PARCOURS-FIN*/), jamais ailleurs.
  lire(module)            -> dict des textes ({clé: {fr, ar, en}})
  marque(cle, langues, parcours, balise="span")  -> '<span data-l="fr" data-pc="clé">…</span><span data-l="ar" data-pc="clé">…</span>'
  remplir(html, parcours) -> la page avec chaque élément data-pc rempli par le texte commun dans SA langue (data-l, sinon <html lang>)
  verifier_page(html, parcours) / verifier_js(source, parcours) / verifier_site(racine) -> liste des problèmes (vide = tout est bon)
"""
import html as H
import json
import os
import re

DEBUT, FIN = "/*PARCOURS-DEBUT*/", "/*PARCOURS-FIN*/"
# élément marqué : <balise … data-pc="clé" …>TEXTE</balise> (texte seul, jamais de HTML dedans)
MARQUE = re.compile(r'<([a-zA-Z][a-zA-Z0-9]*)(\s[^<>]*?\bdata-pc="([A-Za-z0-9]+)"[^<>]*)>([^<]*)</\1>')
OUVRE = re.compile(r'<[a-zA-Z][^<>]*\bdata-pc="([A-Za-z0-9]+)"')
ATTR_L = re.compile(r'\bdata-l="([a-z]{2})"')
# bouton de preuve (il contient data-pc="boutonPreuve") avec un message écrit dans la page : interdit (le module l'écrit)
WA_TEXTE = re.compile(r'<a\s[^>]*href="https://wa\.me/21624321390\?text=[^"]*"[^>]*>(?:(?!</a>)[\s\S])*?data-pc="boutonPreuve"')
# message WhatsApp écrit à la main (il doit venir du module : waPaye / waSansPrix)
WA_MAIN = re.compile(r"je joins la capture du paiement|أرفق صورة الوصل|here is the payment screenshot", re.I)


def lire(module):
    s = open(module, encoding="utf-8").read() if os.path.exists(str(module)) else str(module)
    if DEBUT not in s or FIN not in s:
        raise SystemExit("ÉCHEC : bloc PARCOURS absent de " + str(module)[:80])
    return json.loads(s.split(DEBUT, 1)[1].split(FIN, 1)[0])


def langue_page(html):
    m = re.search(r'<html[^>]*\blang="([a-z]{2})"', html)
    return m.group(1) if m else "fr"


def marque(cle, langues, parcours, balise="span"):
    o = parcours[cle]
    return "".join(f'<{balise} data-l="{l}" data-pc="{cle}">{H.escape(o.get(l, o["fr"]), quote=False)}</{balise}>' for l in langues)


def remplir(html, parcours):
    defaut = langue_page(html)

    def rem(m):
        o = parcours.get(m.group(3))
        lm = ATTR_L.search(m.group(2))
        L = lm.group(1) if lm else defaut
        if not o or L not in o:
            return m.group(0)
        av = re.match(r"\s*", m.group(4)).group(0)
        ap = re.search(r"\s*$", m.group(4)).group(0) if m.group(4).strip() else ""
        return f"<{m.group(1)}{m.group(2)}>{av}{H.escape(o[L], quote=False)}{ap}</{m.group(1)}>"
    return MARQUE.sub(rem, html)


def _variantes(t):
    return {t, H.escape(t, quote=False), t.replace("'", "&#39;"), t.replace("'", "&#x27;"), H.escape(t)}


def verifier_page(html, parcours, nom="page"):
    pb = []
    defaut = langue_page(html)
    if len(OUVRE.findall(html)) != len(MARQUE.findall(html)):
        pb.append(f"{nom} : un élément data-pc contient du HTML (seulement du texte)")
    for m in MARQUE.finditer(html):
        o = parcours.get(m.group(3))
        lm = ATTR_L.search(m.group(2))
        L = lm.group(1) if lm else defaut
        if not o:
            pb.append(f'{nom} : clé inconnue data-pc="{m.group(3)}"')
        elif L in o and H.unescape(m.group(4)).strip() != o[L]:
            pb.append(f'{nom} : repli de data-pc="{m.group(3)}" ({L}) différent du module : « {H.unescape(m.group(4)).strip()[:60]} »')
    reste = MARQUE.sub("", html)
    serre = re.sub(r">\s+|\s+<", lambda x: x.group(0).strip(), reste)
    for cle, o in parcours.items():
        if cle.startswith("wa"):
            continue
        for L, t in o.items():
            if len(t) < 8:
                continue
            # texte court : seulement s'il forme tout un élément (« Nouvelle commande » cité dans une phrase est permis)
            vs = _variantes(t) if len(t) >= 25 else {">" + v + "<" for v in _variantes(t)}
            if any(v in (reste if len(t) >= 25 else serre) for v in vs):
                pb.append(f"{nom} : texte commun « {t[:50]} » écrit hors d'un élément data-pc=\"{cle}\"")
    if WA_TEXTE.search(html):
        pb.append(f"{nom} : lien WhatsApp avec un message écrit dans la page (le module l'écrit : href=\"https://wa.me/21624321390\")")
    return pb


def _sans_commentaires(js):
    js = re.sub(r"/\*[\s\S]*?\*/", "", js)
    return re.sub(r"(^|[^:\\])//[^\n]*", r"\1", js)


def verifier_js(source, parcours, nom="script"):
    pb = []
    code = _sans_commentaires(source)
    lits = re.findall(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\]|\\.)*`', code)
    for lit in lits:
        if WA_MAIN.search(lit):
            pb.append(f"{nom} : message WhatsApp écrit à la main ({lit[:60]}…) : utiliser PassCommun.lienWaSansCommande / lienWa / messageWa")
        for cle, o in parcours.items():
            for L, t in o.items():
                if len(t) >= 14 and not cle.startswith("wa") and t in lit:
                    pb.append(f"{nom} : texte commun « {t[:50]} » écrit dans le script : utiliser PassCommun.texteCommun(\"{cle}\", langue)")
    return pb


IGNORES = {".git", "node_modules", "tools", "donnees", "donnees-internes", "robot", "__pycache__"}


def verifier_site(racine):
    """Toutes les pages qui chargent pass-commun.js + tous les scripts du site (sauf la copie du module)."""
    module = os.path.join(racine, "assets", "pass-commun.js")
    if not os.path.exists(module):
        return [f"{racine} : assets/pass-commun.js absent"]
    P = lire(module)
    pb, n = [], 0
    for d, sous, fichiers in os.walk(racine):
        sous[:] = [x for x in sous if x not in IGNORES]
        for f in fichiers:
            chemin = os.path.join(d, f)
            rel = os.path.relpath(chemin, racine)
            if f.endswith(".html"):
                h = open(chemin, encoding="utf-8", errors="replace").read()
                if "pass-commun.js" in h:
                    n += 1
                    pb += verifier_page(h, P, rel)
            elif f.endswith(".js") and rel.startswith("assets") and f != "pass-commun.js":
                pb += verifier_js(open(chemin, encoding="utf-8", errors="replace").read(), P, rel)
    if n == 0:
        pb.append(f"{racine} : aucune page ne charge pass-commun.js (pages pas construites ?)")
    return pb


if __name__ == "__main__":
    import sys
    r = sys.argv[1] if len(sys.argv) > 1 else "."
    p = verifier_site(r)
    for x in p:
        print("ÉCHEC : " + x)
    print("textes communs du parcours : " + ("tout est bon" if not p else f"{len(p)} problème(s)"))
    sys.exit(1 if p else 0)
