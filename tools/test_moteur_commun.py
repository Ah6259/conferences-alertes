# COPIE du module commun « outils communs/moteur-alertes/ » (projets-ahmed) : NE PAS MODIFIER ICI (synchroniser.py).
"""Test qui BLOQUE (30/12/2026, Ahmed : « fais le dossier commun du moteur d'alertes ») : chaque fichier commun du moteur
d'alertes (liste dans tools/moteur-alertes.empreinte) est EXACTEMENT la copie du module. Un fichier modifié ici = rouge :
on améliore le module dans projets-ahmed puis on lance son synchroniser.py. Si le module est à côté (../projets-ahmed ou
PROJETS_AHMED), la copie doit aussi être identique au module d'aujourd'hui."""
import hashlib, json, os, sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMP = os.path.join(RACINE, "tools", "moteur-alertes.empreinte")


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main():
    if not os.path.exists(EMP):
        print("ÉCHEC moteur commun : tools/moteur-alertes.empreinte absent (lancer synchroniser.py du module)"); return 1
    e = json.load(open(EMP, encoding="utf-8"))
    fautes = []
    for f, h in e["fichiers"].items():
        p = os.path.join(RACINE, f)
        if not os.path.exists(p):
            fautes.append(f"{f} absent")
        elif sha(p) != h:
            fautes.append(f"{f} modifié ici (à faire dans le module commun)")
    mod = os.environ.get("PROJETS_AHMED") or os.path.join(os.path.dirname(RACINE), "projets-ahmed")
    mod = os.path.join(mod, "outils communs", "moteur-alertes")
    if os.path.isdir(mod):
        for f in e["fichiers"]:
            m = os.path.join(mod, f)
            if os.path.exists(m) and os.path.exists(os.path.join(RACINE, f)) and sha(m) != sha(os.path.join(RACINE, f)):
                fautes.append(f"{f} différent du module d'aujourd'hui (relancer synchroniser.py)")
    if fautes:
        print("ÉCHEC moteur commun : " + " ; ".join(fautes)); return 1
    print(f"ok moteur commun : {len(e['fichiers'])} fichiers identiques au module (version {e['version']})"); return 0


if __name__ == "__main__":
    sys.exit(main())
