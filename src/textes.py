"""Accroches, leçons et fins des vidéos. Le texte du hadith n'est jamais modifié."""
import re

THEMES = [
    (r"pri[èe]re|prier|mosqu[ée]e|prostern", ["Et ta prière, tu en es où ?", "Avant ta prochaine prière, écoute ça."]),
    (r"col[èe]re", ["La colère monte ? Écoute ça.", "Avant de t'énerver, écoute ce hadith."]),
    (r"parents?\b|m[èe]re\b", ["Pense à tes parents, et écoute ça.", "Tes parents comptent pour toi ? Écoute."]),
    (r"sinc[èée]r|intention", ["Pourquoi tu fais ce que tu fais ?", "Tout commence par ton intention."]),
    (r"patien|[ée]preuve|malad", ["Tu traverses un moment difficile ? Écoute.", "Si c'est dur en ce moment, ce hadith est pour toi."]),
    (r"aum[ôo]ne|donne[rz]?\b|d[ée]pense", ["Tu crois que tu as peu à donner ? Écoute.", "Avant de compter ton argent, écoute ça."]),
    (r"pardon|repent|p[ée]ch[ée]", ["Tu penses avoir trop d'erreurs ? Écoute.", "Si tu veux repartir à zéro, écoute ça."]),
    (r"voisin|fr[èe]re|musulman", ["Comment tu traites les autres ? Écoute ça.", "Pense à quelqu'un, et écoute ce hadith."]),
    (r"je[ûu]ne|ramadan", ["Le jeûne, ce n'est pas que la faim.", "Tu jeûnes ? Écoute bien ça."]),
    (r"invocation|invoque|[ée]vocation", ["Quelques mots peuvent changer ta journée.", "Tu fais des invocations ? Écoute ça."]),
]
# Règles juridiques ou sujets inadaptés à une vidéo de rappel d'une minute
TECHNIQUE = re.compile(
    r"t[ée]t[ée]e|allait|menstru|coït|rapports? (?:intim|sexu|conjug)|sperme|divorc|r[ée]pudi|esclave|concubin|"
    r"fornic|adult[èe]re|lapid|fouet|amput|\btuer?\b|\btu[ée]s?\b|combat|guerre|butin|djihad|jihad|h[ée]rit|\bdot\b|"
    r"r[ée]citation|obligatoire|usure|troqu|chameau|impuret|urin|excr[ée]ment|vendre|vendeur", re.I)


def adapte(titre, texte):
    return not TECHNIQUE.search(titre + " " + texte)


def a_un_theme(titre, texte):
    return any(re.search(m, titre + " " + texte, re.I) for m, _ in THEMES)


GENERAL = [
    "Trente secondes, et tu repars avec un hadith.",
    "Tu connaissais ce hadith ?",
    "Garde ce hadith en tête aujourd'hui.",
    "Écoute jusqu'au bout, c'est court.",
    "Si tu devais retenir une chose aujourd'hui…",
]
FINS = [
    "Et toi, tu l'appliques comment ?",
    "Envoie-le à quelqu'un qui en a besoin.",
    "Enregistre-le pour t'en souvenir.",
    "Commence dès aujourd'hui.",
    "Dis-moi en commentaire ce que tu en retiens.",
    "Abonne-toi pour le prochain hadith.",
]


def accroche(h, n, deja=()):
    """Accroche liée au thème du hadith, jamais deux fois la même le même jour."""
    choix = [p for motif, ps in THEMES if re.search(motif, h["title"] + " " + h["text"], re.I) for p in ps]
    for liste in (choix[:2], GENERAL):
        k = len(liste)
        for j in range(k):
            p = liste[(n + j) % k]
            if p not in deja:
                return p
    return GENERAL[n % len(GENERAL)]


def fin(n):
    return FINS[n % len(FINS)]


# Remarques de grammaire ou de méthode : justes, mais sans intérêt pour un rappel
SAVANT = re.compile(r"[\"«»:;()]|expression|emploi|parole|grammat|langue|permis d|preuve|narrat|compagnon", re.I)
PRATIQUE = re.compile(r"incit|encourag|m[ée]rite|importance|exhort|recommand|bienfait|vertu|aimer|mise en garde", re.I)


def lecon(hints, explication, maxi=170):
    """Un enseignement court de HadeethEnc ; sinon le début de l'explication."""
    ok = [re.sub(r"\s+", " ", x).strip() for x in hints or [] if isinstance(x, str)]
    ok = [x for x in ok if 30 <= len(x) <= maxi and not SAVANT.search(x)]
    ok = [x for x in ok if PRATIQUE.search(x)] or ok
    if not ok:
        return explication
    x = min(ok, key=lambda s: abs(len(s) - 100))
    return "À retenir : " + x[0].lower() + x[1:] + ("" if x[-1] in ".!?" else ".") \
        if not re.match(r"Allah|All[âa]h|Le Proph|L'Islam|[A-Z]\w+ (?:ibn|bin)", x) \
        else "À retenir. " + x + ("" if x[-1] in ".!?" else ".")
