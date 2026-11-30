// Textes COMMUNS du parcours d'achat des Pass (30/11/2026, Ahmed : « tous les sites ont la même chose ; on modifie à UN endroit »).
// ORIGINAL : projets-ahmed/outils communs/pass-commun/pass_commun_textes.mjs — dans un site, ce fichier est une COPIE
// (tools/pass_commun_textes.mjs, écrite par synchroniser.py) : NE JAMAIS LA MODIFIER DANS LE SITE. Même logique que pass_commun_textes.py.
// Les textes eux-mêmes sont dans assets/pass-commun.js (bloc JSON entre /*PARCOURS-DEBUT*/ et /*PARCOURS-FIN*/), jamais ailleurs.
//   lire(module) · marque(cle, langues, parcours) · remplir(html, parcours) · verifierPage / verifierJs / verifierSite(racine) -> problèmes
//   node tools/pass_commun_textes.mjs [racine]   (code 1 au moindre problème ; appelé par le test de chaque site)
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const DEBUT = "/*PARCOURS-DEBUT*/", FIN = "/*PARCOURS-FIN*/";
const MARQUE = () => /<([a-zA-Z][a-zA-Z0-9]*)(\s[^<>]*?\bdata-pc="([A-Za-z0-9]+)"[^<>]*)>([^<]*)<\/\1>/g;
const OUVRE = /<[a-zA-Z][^<>]*\bdata-pc="([A-Za-z0-9]+)"/g;
const ATTR_L = /\bdata-l="([a-z]{2})"/;
// bouton de preuve (il contient data-pc="boutonPreuve") avec un message écrit dans la page : interdit (le module l'écrit)
const WA_TEXTE = /<a\s[^>]*href="https:\/\/wa\.me\/21624321390\?text=[^"]*"[^>]*>(?:(?!<\/a>)[\s\S])*?data-pc="boutonPreuve"/;
const WA_MAIN = /je joins la capture du paiement|أرفق صورة الوصل|here is the payment screenshot/i;
const esc = t => String(t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const desc = t => String(t).replace(/&#39;|&#x27;|&apos;/g, "'").replace(/&quot;/g, '"').replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&nbsp;/g, " ").replace(/&amp;/g, "&");

export function lire(module) {
  const s = fs.existsSync(module) ? fs.readFileSync(module, "utf8") : String(module);
  if (!s.includes(DEBUT) || !s.includes(FIN)) throw new Error("ÉCHEC : bloc PARCOURS absent de " + String(module).slice(0, 80));
  return JSON.parse(s.split(DEBUT)[1].split(FIN)[0]);
}
export function languePage(html) { const m = /<html[^>]*\blang="([a-z]{2})"/.exec(html); return m ? m[1] : "fr"; }
export function marque(cle, langues, parcours, balise = "span") {
  const o = parcours[cle];
  return langues.map(l => `<${balise} data-l="${l}" data-pc="${cle}">${esc(o[l] != null ? o[l] : o.fr)}</${balise}>`).join("");
}
export function remplir(html, parcours) {
  const defaut = languePage(html);
  return html.replace(MARQUE(), (tout, b, attrs, cle, txt) => {
    const o = parcours[cle], lm = ATTR_L.exec(attrs), L = lm ? lm[1] : defaut;
    if (!o || o[L] == null) return tout;
    const av = /^\s*/.exec(txt)[0], ap = txt.trim() ? /\s*$/.exec(txt)[0] : "";
    return `<${b}${attrs}>${av}${esc(o[L])}${ap}</${b}>`;
  });
}
const variantes = t => [t, esc(t), t.replace(/'/g, "&#39;"), t.replace(/'/g, "&#x27;"), esc(t).replace(/"/g, "&quot;").replace(/'/g, "&#x27;")];
export function verifierPage(html, parcours, nom = "page") {
  const pb = [], defaut = languePage(html);
  if ((html.match(OUVRE) || []).length !== (html.match(MARQUE()) || []).length) pb.push(`${nom} : un élément data-pc contient du HTML (seulement du texte)`);
  for (const m of html.matchAll(MARQUE())) {
    const o = parcours[m[3]], lm = ATTR_L.exec(m[2]), L = lm ? lm[1] : defaut;
    if (!o) pb.push(`${nom} : clé inconnue data-pc="${m[3]}"`);
    else if (o[L] != null && desc(m[4]).trim() !== o[L]) pb.push(`${nom} : repli de data-pc="${m[3]}" (${L}) différent du module : « ${desc(m[4]).trim().slice(0, 60)} »`);
  }
  const reste = html.replace(MARQUE(), ""), serre = reste.replace(/>\s+|\s+</g, x => x.trim());
  for (const [cle, o] of Object.entries(parcours)) {
    if (cle.startsWith("wa")) continue;
    for (const t of Object.values(o)) {
      if (t.length < 8) continue;
      // texte court : seulement s'il forme tout un élément (« Nouvelle commande » cité dans une phrase est permis)
      const long = t.length >= 25, vs = long ? variantes(t) : variantes(t).map(v => ">" + v + "<");
      if (vs.some(v => (long ? reste : serre).includes(v))) pb.push(`${nom} : texte commun « ${t.slice(0, 50)} » écrit hors d'un élément data-pc="${cle}"`);
    }
  }
  if (WA_TEXTE.test(html)) pb.push(`${nom} : lien WhatsApp avec un message écrit dans la page (le module l'écrit : href="https://wa.me/21624321390")`);
  return pb;
}
const sansCommentaires = js => js.replace(/\/\*[\s\S]*?\*\//g, "").replace(/(^|[^:\\])\/\/[^\n]*/g, "$1");
export function verifierJs(source, parcours, nom = "script") {
  const pb = [], lits = sansCommentaires(source).match(/"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'|`(?:[^`\\]|\\.)*`/g) || [];
  for (const lit of lits) {
    if (WA_MAIN.test(lit)) pb.push(`${nom} : message WhatsApp écrit à la main (${lit.slice(0, 60)}…) : utiliser PassCommun.lienWaSansCommande / lienWa / messageWa`);
    for (const [cle, o] of Object.entries(parcours)) for (const t of Object.values(o))
      if (t.length >= 14 && !cle.startsWith("wa") && lit.includes(t)) pb.push(`${nom} : texte commun « ${t.slice(0, 50)} » écrit dans le script : utiliser PassCommun.texteCommun("${cle}", langue)`);
  }
  return pb;
}
const IGNORES = new Set([".git", "node_modules", "tools", "donnees", "donnees-internes", "robot", "__pycache__"]);
export function verifierSite(racine) {
  const module = path.join(racine, "assets", "pass-commun.js");
  if (!fs.existsSync(module)) return [`${racine} : assets/pass-commun.js absent`];
  const P = lire(module), pb = []; let n = 0;
  const marcher = d => {
    for (const e of fs.readdirSync(d, { withFileTypes: true })) {
      const ch = path.join(d, e.name), rel = path.relative(racine, ch);
      if (e.isDirectory()) { if (!IGNORES.has(e.name)) marcher(ch); continue; }
      if (e.name.endsWith(".html")) {
        const h = fs.readFileSync(ch, "utf8");
        if (h.includes("pass-commun.js")) { n++; pb.push(...verifierPage(h, P, rel)); }
      } else if (e.name.endsWith(".js") && rel.startsWith("assets") && e.name !== "pass-commun.js") pb.push(...verifierJs(fs.readFileSync(ch, "utf8"), P, rel));
    }
  };
  marcher(racine);
  if (!n) pb.push(`${racine} : aucune page ne charge pass-commun.js (pages pas construites ?)`);
  return pb;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const pb = verifierSite(process.argv[2] || ".");
  for (const x of pb) console.log("ÉCHEC : " + x);
  console.log("textes communs du parcours : " + (pb.length ? pb.length + " problème(s)" : "tout est bon"));
  process.exit(pb.length ? 1 : 0);
}
