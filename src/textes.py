"""Accroches, leçons et fins des vidéos. Le texte du hadith n'est jamais modifié."""
import re

THEMES = [
    (r"pri[èe]res?\b|\bprier", ["Et ta prière, tu en es où ?", "Avant ta prochaine prière, écoute ça."]),
    (r"col[èe]re", ["La colère monte ? Écoute ça.", "Avant de t'énerver, écoute ce hadith."]),
    (r"parents?\b|m[èe]re\b", ["Pense à tes parents, et écoute ça.", "Tes parents comptent pour toi ? Écoute."]),
    (r"sinc[èée]r|intention", ["Pourquoi tu fais ce que tu fais ?", "Tout commence par ton intention."]),
    (r"patien|[ée]preuve|malad", ["Tu traverses un moment difficile ? Écoute.", "Si c'est dur en ce moment, ce hadith est pour toi."]),
    (r"aum[ôo]ne|d[ée]pense", ["Tu crois que tu as peu à donner ? Écoute.", "Avant de compter ton argent, écoute ça."]),
    (r"pardon|repent|p[ée]ch[ée]", ["Tu penses avoir trop d'erreurs ? Écoute.", "Si tu veux repartir à zéro, écoute ça."]),
    (r"voisin|\bfr[èe]res?\b", ["Comment tu traites les autres ? Écoute ça.", "Pense à quelqu'un, et écoute ce hadith."]),
    (r"je[û]n|ramadan", ["Le jeûne, ce n'est pas que la faim.", "Tu jeûnes ? Écoute bien ça."]),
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
    return any(re.search(m, titre, re.I) for m, _ in THEMES)


GENERAL = [
    "Trente secondes, et tu repars avec un hadith.",
    "Tu connaissais ce hadith ?",
    "Garde ce hadith en tête aujourd'hui.",
    "Écoute jusqu'au bout, c'est court.",
    "Si tu devais retenir une chose aujourd'hui…",
    "Pose ton téléphone deux secondes, et écoute.",
    "Un hadith pour ta journée.",
    "Prends une minute pour ton cœur.",
    "Voici un hadith à méditer.",
    "Tu l'as peut-être déjà entendu, réécoute-le.",
    "Peu de mots, mais beaucoup de sens.",
    "Commence par écouter, tu réfléchiras après.",
    "Un rappel, pour toi et pour moi.",
]
FINS = [
    "Et toi, qu'est-ce que tu en retiens ?",
    "Envoie-le à quelqu'un qui en a besoin.",
    "Enregistre-le pour t'en souvenir.",
    "Réfléchis-y aujourd'hui.",
    "Dis-moi en commentaire ce que tu en penses.",
    "Abonne-toi pour le prochain hadith.",
    "Partage-le avec tes proches.",
    "Réécoute-le une deuxième fois.",
    "À demain pour un autre hadith.",
    "Parles-en autour de toi.",
    "Garde-le dans un coin de ta tête.",
]


def accroche(h, n, deja=()):
    """Accroche liée au thème du hadith, jamais deux fois la même le même jour."""
    choix = [p for motif, ps in THEMES if re.search(motif, h["title"], re.I) for p in ps]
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


VIDES = {m[:5] for m in "prophète messager allah agrée salut contre comme avait parmi garde informe relate cette celui lorsque".split()}


def _mots(t):
    # 5 premières lettres : « délaissé » et « délaisser » comptent comme le même mot
    return {m[:5] for m in re.findall(r"\w+", t.lower()) if len(m) > 4} - VIDES


def repete(lecon, texte):
    """Vrai si la leçon ne fait que redire le hadith."""
    a = _mots(lecon)
    return bool(a) and len(a & _mots(texte)) / len(a) >= 0.4


def lecon(hints, explication, maxi=170, texte=""):
    """Un enseignement court de HadeethEnc ; sinon le début de l'explication."""
    ok = [re.sub(r"\s+", " ", x).strip() for x in hints or [] if isinstance(x, str)]
    ok = [x for x in ok if 30 <= len(x) <= maxi and not SAVANT.search(x) and not repete(x, texte)]
    ok = [x for x in ok if PRATIQUE.search(x)] or ok
    if not ok:
        return "" if repete(explication, texte) else explication
    x = min(ok, key=lambda s: abs(len(s) - 100))
    return "À retenir : " + x[0].lower() + x[1:] + ("" if x[-1] in ".!?" else ".") \
        if not re.match(r"Allah|All[âa]h|Le Proph|L'Islam|[A-Z]\w+ (?:ibn|bin)", x) \
        else "À retenir. " + x + ("" if x[-1] in ".!?" else ".")
