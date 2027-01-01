"""Éviter les répétitions d'un jour à l'autre : hadiths qui se ressemblent, accroches, questions, fins, légendes."""
import difflib
import json
import re
from pathlib import Path

import textes

# Un sujet et un mot-clé par thème, dans le même ordre que textes.THEMES.
SUJETS = [
    ("les disputes", "#dispute"), ("les promesses", "#sincerite"), ("les insultes", "#patience"),
    ("la réconciliation", "#pardon"), ("la parole et la médisance", "#medisance"), ("la colère", "#colere"),
    ("le bon comportement", "#boncomportement"), ("l'orgueil", "#humilite"), ("les compliments", "#humilite"),
    ("l'injustice", "#justice"), ("les parents", "#parents"), ("la fraternité", "#fraternite"),
    ("l'aumône", "#aumone"), ("le pardon", "#pardon"), ("la patience", "#patience"),
    ("l'intention", "#intention"), ("le jeûne", "#ramadan"), ("la prière", "#priere"),
    ("les invocations", "#doua"), ("la famille", "#famille"), ("la gratitude", "#alhamdulillah"), ("le Coran", "#coran"),
]
assert len(SUJETS) == len(textes.THEMES)

# Accroches en plus de celles de textes.py, même ordre.
ACCROCHES = [
    ["Gagner une dispute, ça t'apporte quoi ?", "Et si tu laissais l'autre avoir raison ?"],
    ["Ta parole vaut combien ?", "Une promesse oubliée, ça te parle ?"],
    ["Répondre à une insulte, ou se taire ?", "Un mot blessant, et tout bascule."],
    ["Il y a quelqu'un que tu évites ?", "Qui fait le premier pas, toi ou l'autre ?"],
    ["Tu répéterais ça devant la personne ?", "Un mot sorti ne revient plus."],
    ["Qui est vraiment fort, d'après toi ?", "Ta colère décide à ta place ?"],
    ["Ce que les gens retiennent de toi.", "La douceur, c'est une faiblesse ?"],
    ["Tu te crois meilleur que lui ?", "Ce défaut, on le voit chez les autres."],
    ["Un compliment peut faire du mal ?", "Trop de compliments, c'est un piège ?"],
    ["L'injustice ne reste pas sans réponse.", "Tu as vu une injustice ? Écoute."],
    ["Quand as-tu appelé tes parents ?", "Ils ne seront pas toujours là."],
    ["Tu connais le nom de ton voisin ?", "Un simple salut peut tout changer."],
    ["Donner quand on n'a presque rien.", "Ce que tu donnes n'est pas perdu."],
    ["Il n'est pas trop tard pour revenir.", "Une erreur ne dit pas qui tu es."],
    ["Pourquoi moi ? Tu t'es déjà posé la question ?", "Quand tout s'écroule, écoute ça."],
    ["Et si personne ne te voyait ?", "Le même geste, mais pas la même valeur."],
    ["Jeûner, ce n'est pas que la faim.", "Ta bouche jeûne, et ton cœur ?"],
    ["Cinq minutes qui changent ta journée.", "Tu pries vite ? Écoute ça."],
    ["Léger à dire, lourd dans la balance.", "Que dis-tu quand tout va mal ?"],
    ["Prendre des nouvelles, c'est si dur ?", "Ta famille passe avant ou après ?"],
    ["Ce repas, tu l'as remarqué ?", "On oublie souvent ce qu'on a."],
    ["Peu de mots, et une vraie protection.", "Le Coran chez toi, il sert à quoi ?"],
]
QUESTIONS = [
    "Quel mot t'a le plus touché ?", "À qui tu vas l'envoyer ?", "Qu'est-ce que tu changes dès aujourd'hui ?",
    "Tu l'appliques déjà, ou pas encore ?", "Facile à dire, mais à faire ?", "Tu le découvres aujourd'hui ?",
]
FINS = [
    "Abonne-toi, on continue demain.", "Garde cette vidéo pour les jours difficiles, et abonne-toi.",
    "Partage-la à un proche, et abonne-toi.", "Abonne-toi si ce rappel t'a fait du bien.",
    "On se retrouve demain pour un autre hadith. Abonne-toi.", "Abonne-toi, et écris-moi le thème que tu veux.",
]


def theme(titre):
    """Numéro du thème du hadith, ou None."""
    for i, (motif, *_) in enumerate(textes.THEMES):
        if re.search(motif, textes._theme(titre), re.I):
            return i
    return None


def _cles(t):
    return {m[:5] for m in re.findall(r"\w+", t.lower()) if len(m) > 3}


def ressemble(a, b, seuil=0.7):
    """Vrai si deux textes racontent la même chose, même sous deux numéros différents."""
    x, y = _cles(a), _cles(b)
    petit = min(len(x), len(y))
    if petit >= 3 and len(x & y) / petit >= seuil:
        return True
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() >= 0.8


def charger(path):
    p = Path(path)
    vide = {"textes": {}, "accroches": [], "questions": [], "fins": [], "legendes": 0}
    return {**vide, **json.loads(p.read_text(encoding="utf-8"))} if p.exists() else vide


def enregistrer(path, m):
    m = {**m, **{k: m[k][-150:] for k in ("accroches", "questions", "fins")}}
    Path(path).write_text(json.dumps(m, ensure_ascii=False, indent=0), encoding="utf-8")


def moins_recent(choix, passes):
    """La phrase jamais dite, sinon celle dite il y a le plus longtemps."""
    dernier = {p: i for i, p in enumerate(passes)}
    return min(choix, key=lambda p: dernier.get(p, -1))


def accroche(h, m):
    t = theme(h["title"])
    return moins_recent(list(textes.THEMES[t][1]) + ACCROCHES[t] if t is not None else textes.GENERAL, m["accroches"])


def question(h, m):
    t = theme(h["title"])
    q = textes.THEMES[t][2] if t is not None else textes.QUESTIONS
    return moins_recent(([q] if isinstance(q, str) else list(q)) + QUESTIONS, m["questions"])


def fin(m):
    return moins_recent(textes.ABONNE + FINS, m["fins"])


def titre_youtube(h, sans_ecoute=re.compile(r"\s*Écoute(?: ça| bien ça| ce hadith| ça d'abord)?\.$")):
    t = theme(h["title"])
    sujet = f"Hadith sur {SUJETS[t][0]}" if t is not None else "Hadith authentique en français"
    return f"{sans_ecoute.sub('', h['accroche']).rstrip('. ')} | {sujet} #shorts"[:100]


def legende(h, titre, reference, fin_, k):
    """Quatre présentations qui tournent, avec des mots-clés liés au sujet."""
    t = theme(h["title"])
    sujet, tag = SUJETS[t] if t is not None else (None, "#rappel")
    sur = f" sur {sujet}" if sujet else " à méditer"
    # certains titres résument le hadith au lieu de le citer : pas de guillemets dans ce cas
    cite = f"« {titre} »" if titre[:25].lower() in h["text"].lower() else titre
    source = f"{reference} (HadeethEnc.com)"
    corps = [
        f"{h['accroche']}\n\n{cite}\n\n📖 {source}\n\n💬 {h['question']}\n{fin_}",
        f"Un hadith{sur}. 🤍\n\n{cite}\n{source}\n\n{h['question']} Réponds en commentaire.",
        f"{cite}\n\n{h['accroche']}\n\nHadith authentique{sur}. {source}\n\n{fin_}",
        f"{h['question']}\n\nVoici un hadith{sur} :\n{cite}\n\n📖 {source}\n{fin_}",
    ][k % 4]
    return corps + "\n\n" + " ".join(["#hadith", "#islam", tag, ["#rappelislam", "#sunnah", "#prophetemuhammad"][k % 3]])
