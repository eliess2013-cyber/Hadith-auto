"""Accroches, leçons et fins des vidéos. Le texte du hadith n'est jamais modifié."""
import re

# (motif cherché dans le titre, accroches, question de fin).
# Modèle : la vidéo du 25/12/2026 sur les insultes, la plus vue sur TikTok parmi les 10 dernières
# (708 vues) : une situation que tout le monde vit, et une phrase qui parle directement à « toi ».
RELATIONS = [
    (r"querell|disput|pol[ée]mi", ["Tu veux toujours avoir raison ? Écoute.", "Avant ta prochaine dispute, écoute ça."],
     "Tu arrives à lâcher l'affaire, toi ?"),
    (r"hypocri.*\b(?:ment|promet)\b|\b(?:ment|promet)\b.*hypocri", ["Tu tiens toujours tes promesses ? Écoute.", "On t'a déjà menti ? Écoute ça."],
     "Laquelle est la plus dure à éviter ?"),
    (r"insult|injuri|outrag|grossi[èe]r", ["On t'a insulté ? Écoute avant de répondre.", "Quelqu'un te cherche ? Écoute ça d'abord."],
     "Et toi, tu réponds, ou tu laisses passer ?"),
    (r"rancun|r[ée]concili|jalou|envieu|se d[ée]tourn|ha[ïi]ss|haine|[ée]viter son fr", ["Tu es fâché avec quelqu'un ? Écoute ça.", "Tu ne parles plus à quelqu'un ? Écoute."],
     "À qui tu vas écrire aujourd'hui ?"),
    (r"m[ée]di[st]|calomni|mensong|\bment(?:ir|eur)|colport|se taire|se taise", ["Avant de parler de quelqu'un, écoute ça.", "Fais attention à tes mots. Écoute."],
     "Et toi, tu arrives à garder le silence ?"),
    (r"col[èe]re", ["La colère monte ? Écoute ça.", "Avant de t'énerver, écoute ce hadith."],
     "Qu'est-ce qui t'aide à te calmer ?"),
    (r"douceur|\bdoux|sour(?:ire|iant)|bont[ée]|mis[ée]ricord|bienveill|pudeur|comportement|caract[èe]re", ["Tu veux être quelqu'un de meilleur ? Écoute.", "Un petit geste peut tout changer. Écoute.",
     "Ton comportement parle pour toi. Écoute.", "Et si tu changeais une seule chose aujourd'hui ?",
     "Comment les gens se sentent avec toi ? Écoute."],
     ["Quel petit geste tu vas faire aujourd'hui ?", "Qui est la personne la plus gentille que tu connais ?",
      "Et toi, qu'est-ce que tu veux améliorer ?", "À qui tu vas faire plaisir aujourd'hui ?"]),
    (r"orgueil|m[ée]pris|moqu|rabaiss|arrogan", ["On t'a déjà regardé de haut ? Écoute ça.", "Avant de juger quelqu'un, écoute."],
     "Tu as déjà été jugé trop vite ?"),
    (r"[ée]loge|compliment|flatt|vanter", ["On te fait des compliments ? Écoute ça.", "Tu aimes qu'on te complimente ? Écoute."],
     "Un compliment t'a déjà gêné ?"),
    (r"injust|opprim|trahi|promess|tromp", ["On t'a fait du tort ? Écoute ça.", "On t'a déjà déçu ? Écoute."],
     "Et toi, tu tiens toujours tes promesses ?"),
    (r"parents?\b|m[èe]re\b", ["Pense à tes parents, et écoute ça.", "Tes parents comptent pour toi ? Écoute."],
     "Une pensée pour tes parents en commentaire ?"),
    (r"voisin|\bfr[èe]res?\b|\bamis?\b|compagnie|entraid|\bsalu(?:er|e|t)\b", ["Comment tu traites les autres ? Écoute ça.", "Pense à quelqu'un, et écoute ce hadith."],
     "À qui ce hadith te fait penser ?"),
]
THEMES = RELATIONS + [
    (r"aum[ôo]ne|d[ée]pense", ["Tu crois que tu as peu à donner ? Écoute.", "Avant de compter ton argent, écoute ça."],
     "Qu'est-ce que tu peux donner aujourd'hui ?"),
    (r"pardon|repent|p[ée]ch[ée]", ["Si tu veux repartir à zéro, écoute ça.", "Tu penses avoir fait trop d'erreurs ? Écoute."],
     "Et toi, qu'est-ce que tu veux changer ?"),
    (r"patien|[ée]preuve|malad", ["Tu traverses un moment difficile ? Écoute.", "Si c'est dur en ce moment, écoute ça."],
     "Qu'est-ce qui t'aide à tenir ?"),
    (r"sinc[èée]r|intention", ["Pourquoi tu fais ce que tu fais ?", "Tout commence par ton intention."],
     "Et toi, pour qui tu le fais ?"),
    (r"je[û]n|ramadan", ["Tu te prépares pour le Ramadan ? Écoute.", "Tu jeûnes ? Écoute bien ça."],
     "Et toi, tu te prépares comment ?"),
    (r"pri[èe]res?\b|\bprier", ["Et ta prière, tu en es où ?", "Avant ta prochaine prière, écoute ça."],
     "Quelle prière est la plus dure pour toi ?"),
    (r"invocation|invoque|[ée]vocation|gloire et puret", ["Quelques mots peuvent changer ta journée.", "Tu fais des invocations ? Écoute ça."],
     "Quelle invocation tu dis le plus souvent ?"),
    (r"liens? de parent|famille|enfants?\b", ["Ta famille, tu lui donnes du temps ?", "Il y a un proche que tu n'appelles plus ?"],
     "Qui tu vas appeler aujourd'hui ?"),
    (r"loue(?:r|nt)?\b|louange|remerci|reconnaiss|bouch[ée]e|\bmange", ["Tu as dit merci aujourd'hui ?", "Même un verre d'eau compte. Écoute."],
     "Pour quoi tu remercies Allah aujourd'hui ?"),
    (r"coran|sourate|versets?\b", ["Ton dernier verset, c'était quand ?", "Quelques versets, et ta nuit change."],
     "Quelle sourate tu préfères ?"),
]
# Règles juridiques ou sujets inadaptés à une vidéo de rappel d'une minute
TECHNIQUE = re.compile(
    r"t[ée]t[ée]e|allait|menstru|coït|rapports? (?:intim|sexu|conjug)|sperme|divorc|r[ée]pudi|esclave|concubin|"
    r"fornic|adult[èe]re|lapid|fouet|amput|\btuer?\b|\btu[ée]s?\b|combat|guerre|butin|djihad|jihad|h[ée]rit|\bdot\b|"
    r"juif|chr[ée]tien|m[ée]cr[ée]an|polyth[ée]|idol[âa]tr|innovat|r[ée]citation|obligatoire|usure|troqu|chameau|impuret|urin|excr[ée]ment|vendre|vendeur|"
    r"p[ée]nis|\bsexe|sexuel|s[ée]minal|s[ée]cr[ée]t(?:ait|ion)|voyant\b|devin|\btombe|ablution|ans[âa]r|repr[ée]sentation|affilier", re.I)


def adapte(titre, texte):
    if re.match(r"D'après \(", texte):  # nom du rapporteur manquant dans la source
        return False
    return not TECHNIQUE.search(titre + " " + texte) and not re.search(r"meurtr|p[ée]ch[ée]s majeurs|\bEnfer\b|auront le Feu", titre + texte)


def a_un_theme(titre, texte):
    return any(re.search(m, _theme(titre), re.I) for m, *_ in THEMES)


def _theme(titre):
    """Titre sans les formules entre parenthèses : « la paix et le salut » ne parle pas de saluer."""
    return re.sub(r"\([^)]*\)|(?:Tout|Très)-Mis[ée]ricordieux", " ", titre)


def relation(titre):
    """Vrai si le hadith parle de nos rapports avec les autres : le thème qui marche le mieux."""
    return any(re.search(m, _theme(titre), re.I) for m, *_ in RELATIONS)


GENERAL = [
    "Tu connaissais ce hadith ?",
    "Garde ce hadith en tête aujourd'hui.",
    "Écoute jusqu'au bout.",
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
QUESTIONS = [
    "Et toi, qu'est-ce que tu en retiens ?",
    "Tu connaissais ce hadith ?",
    "Dis-moi en commentaire ce que tu en penses.",
]
ABONNE = [
    "Abonne-toi, un nouveau hadith t'attend chaque jour.",
    "Abonne-toi, et envoie-le à quelqu'un qui en a besoin.",
    "Abonne-toi pour ne pas rater le prochain hadith.",
    "Enregistre cette vidéo, et abonne-toi pour la suite.",
]


def accroche(h, n, deja=()):
    """Accroche liée au thème du hadith, jamais deux fois la même le même jour."""
    choix = next((ps for motif, ps, _ in THEMES if re.search(motif, _theme(h["title"]), re.I)), [])
    for liste in (choix, GENERAL):
        k = len(liste)
        for j in range(k):
            p = liste[(n // 3 + n % 3 + j) % k]  # change d'un jour à l'autre, pas seulement dans la journée
            if p not in deja:
                return p
    return GENERAL[n % len(GENERAL)]


def question(h, n):
    for motif, _, q in THEMES:
        if re.search(motif, _theme(h["title"]), re.I):
            return q if isinstance(q, str) else q[(n // 3 + n % 3) % len(q)]
    return QUESTIONS[n % len(QUESTIONS)]


def abonne(n):
    return ABONNE[n % len(ABONNE)]


# Remarques de grammaire ou de méthode : justes, mais sans intérêt pour un rappel
SAVANT = re.compile(r"[\"«»:;()]|expression|emploi|parole|grammat|langue|permis d|preuve|narrat|compagnon", re.I)
PRATIQUE = re.compile(r"incit|encourag|m[ée]rite|importance|exhort|recommand|bienfait|vertu|aimer|mise en garde", re.I)


VIDES = {m[:5] for m in "prophète messager allah agrée salut contre comme avait parmi garde informe relate cette celui lorsque".split()}


def _mots(t):
    # 5 premières lettres : « délaissé » et « délaisser » comptent comme le même mot
    return {m[:5] for m in re.findall(r"\w+", t.lower()) if len(m) > 4} - VIDES


def repete(lecon, texte, seuil=0.4):
    """Vrai si la leçon ne fait que redire le hadith."""
    a = _mots(lecon)
    return bool(a) and len(a & _mots(texte)) / len(a) >= seuil


# Passages d'explication hors sujet pour un rappel grand public : on s'arrête avant
HORS_SUJET = re.compile(TECHNIQUE.pattern + r"|d[ée]sob[ée]issan|divergen|savants|imam |gouvern|r[èe]gle juridique", re.I)
# Durée : TikTok ne rémunère que les vidéos de plus d'une minute. La voix dit environ 16 caractères par seconde.
MINI_CARACTERES = 1000
MAXI_CARACTERES = 1300
MAXI_EXPLICATION = 700
MINI_EXPLICATION = 180


# Notes de traduction ou d'érudition dans l'explication : incompréhensibles à l'oral
ERUDIT = re.compile(r"\btome\b|\bpage\b|num[ée]ro|version|\blivre\b|cha[îi]ne|rapporteur|transmetteur|\bterme|\bmots?\b|expression|"
                    r"[Ss]a parole|[Ss]es paroles|parole du Proph|signifie|sens voulu|c'est[- ][àa][- ]dire|grammat|arabe|litt[ée]ral|"
                    r"\bAn-Nawaw|\bIbn (?:Hajar|Taymi|Al-Qayyim)|«[^»]{70,}|/|\d{3,}", re.I)


def _propre(t):
    t = re.sub(r"[\[\]]", "", t or "")
    return re.sub(r"\s+", " ", t).strip()


def _equilibre(t):
    """Vrai si tous les guillemets et parenthèses ouverts sont refermés."""
    return t.count("«") == t.count("»") and t.count("(") == t.count(")") and t.count('"') % 2 == 0


def explication(brute, maxi=MAXI_EXPLICATION):
    """Premières phrases de l'explication de HadeethEnc, entières, dans l'ordre et sans rien reformuler.

    Vide si la coupure laisserait une liste ou une citation inachevée.
    """
    out, bon, complete = "", "", True
    for ph in re.split(r"(?<=[.!?])\s+", _propre(brute)):
        if HORS_SUJET.search(ph) or ERUDIT.search(ph) or len(out) + len(ph) + 1 > maxi:
            complete = False
            break
        out = (out + " " + ph).strip()
        if _equilibre(out) and out[-1] != ":":
            bon = out
    if (not complete or bon != out) and re.search(r"premi[èe]r|suivante?s?\b|\b(?:deux|trois|quatre|cinq|sept) (?:chose|bribe|droit|trait|cat[ée]gorie|parole)", bon):
        return ""
    return bon


def lecons(hints, texte, maxi=3):
    """Jusqu'à trois enseignements de HadeethEnc, les plus pratiques d'abord."""
    ok = [_propre(x) for x in hints or [] if isinstance(x, str)]
    ok = [x for x in ok if 30 <= len(x) <= 210 and not SAVANT.search(x) and not HORS_SUJET.search(x)
          and not repete(x, texte, 0.6)]
    ok.sort(key=lambda x: not PRATIQUE.search(x))  # tri stable : l'ordre de la source est gardé
    return [x if x[-1] in ".!?" else x + "." for x in ok[:maxi]]


def _minuscule(x):
    return x if re.match(r"Allah|All[âa]h|Le Proph|L'Islam|Muhammad|[A-Z]\S+ (?:ibn|bin)", x) else x[0].lower() + x[1:]


def plan(h, intro, fin_):
    """Découpe la vidéo en parties [(partie, texte)] : accroche, hadith, explication, à retenir, relecture, fin.

    La relecture du hadith n'est ajoutée que s'il manque de la matière pour dépasser la minute.
    """
    parties = [("accroche", intro), ("hadith", h["text"]), ("source", "")]
    if h["explication"]:
        parties.append(("explication", "Ce que ça veut dire. " + h["explication"]))
    ls = list(h["lecons"])
    total = sum(len(t) for _, t in parties) + len(fin_) + 40
    while len(ls) > 1 and total + sum(map(len, ls)) > MAXI_CARACTERES:
        ls.pop()
    if len(ls) == 1:
        parties.append(("retenir", "À retenir : " + _minuscule(ls[0])))
    elif ls:
        rang = ["D'abord, ", "Ensuite, ", "Et enfin, "]
        parties.append(("retenir", "À retenir. " + " ".join(rang[i] + _minuscule(x) for i, x in enumerate(ls))))
    total = sum(len(t) for _, t in parties) + len(fin_) + 40
    if total < MINI_CARACTERES + 80:
        parties.append(("relecture", "Réécoute-le une dernière fois. « " + h["title"].strip(" «»\"") + " »"))
    parties.append(("fin", fin_))
    return parties


def longueur(parties):
    return sum(len(t) for _, t in parties) + 40
