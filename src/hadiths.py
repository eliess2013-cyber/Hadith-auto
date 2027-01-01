"""Choix des hadiths du jour depuis HadeethEnc (hadiths authentiques, traduits et expliqués)."""
import json
import random
import re
import time
import unicodedata
from pathlib import Path

import requests

import textes
import variete

API = "https://hadeethenc.com/api/v1"
LANG = "fr"
MAX_HADITH_CHARS = 420
IDEAL_HADITH_CHARS = 330     # on préfère les hadiths courts, les longs servent de réserve
MIN_HADITH_CHARS = 40
# Rubriques de HadeethEnc sur nos rapports avec les autres (caractères louables et blâmables, parole,
# salut, parents, liens de parenté, disputes, visites, malades, voisinage) : 2 vidéos sur 3.
RELATIONS = [282, 283, 287, 286, 273, 274, 288, 289, 295, 297, 112, 150, 341]
# Rubriques du cœur (repentir, œuvres du cœur, épreuves, rappel, aumône, mérites de la prière et du jeûne)
COEUR = [321, 322, 314, 315, 280, 277, 278, 307, 300, 317, 318, 319, 511, 457, 513, 338]

session = requests.Session()
session.headers["User-Agent"] = "hadith-auto/1.0 (+github.com/eliess2013-cyber/hadith-auto)"


def _get(path, **params):
    for attempt in range(4):
        try:
            r = session.get(f"{API}/{path}", params=params, timeout=30)
            r.raise_for_status()
            return r.json()
        except Exception:
            if attempt == 3:
                raise
            time.sleep(3 * (attempt + 1))


def _ascii(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def sources_of(attribution):
    """Renvoie ['bukhari', 'muslim'] selon l'attribution (vide si autre recueil)."""
    a = _ascii(attribution or "")
    found = []
    if "bukhar" in a or "boukhar" in a:
        found.append("bukhari")
    if "muslim" in a or "mouslim" in a:
        found.append("muslim")
    return found


def _is_authentic(grade):
    g = _ascii(grade or "")
    return any(k in g for k in ("authentique", "sahih", "unanime", "agreed"))


def _clean(text):
    text = re.sub(r"\s+", " ", text or "").strip()
    return text


def _categories():
    roots = _get("categories/roots/", language=LANG)
    cats = [int(c["id"]) for c in roots]
    try:
        allc = _get("categories/list/", language=LANG)
        cats = sorted({int(c["id"]) for c in allc} | set(cats))
    except Exception:
        pass
    return cats


def _list_ids(category_id):
    ids = []
    page = 1
    while page <= 20:
        data = _get("hadeeths/list/", language=LANG, category_id=category_id, page=page, per_page=100)
        items = data.get("data", []) if isinstance(data, dict) else data
        ids += [int(h["id"]) for h in items]
        meta = data.get("meta", {}) if isinstance(data, dict) else {}
        last = int(meta.get("last_page", page) or page)
        if page >= last:
            break
        page += 1
    return ids


def _lire(hid):
    """Un hadith prêt à l'emploi, ou None s'il ne convient pas."""
    try:
        h = _get("hadeeths/one/", language=LANG, id=hid)
    except Exception:
        return None
    text, title = _clean(h.get("hadeeth")), _clean(h.get("title"))
    srcs = sources_of(h.get("attribution"))
    if not srcs or not _is_authentic(h.get("grade")) or not title:
        return None
    if not (MIN_HADITH_CHARS <= len(text) <= MAX_HADITH_CHARS) or not textes.adapte(title, text):
        return None
    item = {
        "id": hid, "title": title, "text": text,
        "attribution": _clean(h.get("attribution")), "grade": _clean(h.get("grade")), "sources": srcs,
        "explication": textes.explication(h.get("explanation")),
        "lecons": textes.lecons(h.get("hints"), text),
        "url": f"https://hadeethenc.com/fr/browse/hadith/{hid}",
    }
    # assez de matière pour dépasser la minute, sinon on passe
    if len(item["explication"]) < textes.MINI_EXPLICATION or textes.longueur(textes.plan(item, "x" * 40, "x" * 80)) < textes.MINI_CARACTERES:
        return None
    return item


def _parcourir(cats, rng, seen, essais=12):
    """Un hadith par rubrique et par passage, pour varier les thèmes."""
    restants = {}
    while cats:
        for cat in list(cats):
            if cat not in restants:
                try:
                    restants[cat] = _list_ids(cat)
                except Exception:
                    restants[cat] = []
                rng.shuffle(restants[cat])
            for _ in range(essais):
                while restants[cat] and restants[cat][-1] in seen:
                    restants[cat].pop()
                if not restants[cat]:
                    cats.remove(cat)
                    break
                hid = restants[cat].pop()
                seen.add(hid)
                item = _lire(hid)
                if item:
                    yield item
                    break


def completer_textes(textes_publies, used_ids):
    """Ajoute le titre des hadiths publiés avant que ce suivi existe (une seule fois par hadith)."""
    for hid in used_ids:
        if str(hid) not in textes_publies:
            try:
                titre = _clean(_get("hadeeths/one/", language=LANG, id=hid).get("title"))
            except Exception:
                continue  # indisponible aujourd'hui : on réessaiera demain
            textes_publies[str(hid)] = titre


def pick(count, used_ids, seed=None, publies=()):
    publies = list(publies)
    rng = random.Random(seed)
    seen = set(used_ids)
    relations, coeur = RELATIONS[:], COEUR[:]
    rng.shuffle(relations)
    rng.shuffle(coeur)
    autres = [c for c in _categories() if c not in RELATIONS + COEUR]
    rng.shuffle(autres)
    flux = {"r": _parcourir(relations, rng, seen), "c": _parcourir(coeur, rng, seen), "a": _parcourir(autres, rng, seen)}
    chosen, reserve = [], []
    # 7 h et 20 h : nos rapports avec les autres ; 12 h : le cœur. Les autres rubriques servent de secours.
    for i in range(count):
        for source in ("rca", "cra", "rca")[i % 3]:
            for _ in range(40):
                item = next(flux[source], None)
                if item is None:
                    break
                if any(variete.ressemble(item["title"], t) for t in publies):
                    continue  # même hadith sous un autre numéro
                publies.append(item["title"])
                th = variete.theme(item["title"])
                if th is not None and th in [variete.theme(c["title"]) for c in chosen[-2:]]:
                    reserve.append(item)  # pas deux fois le même sujet dans la journée
                    continue
                if len(item["text"]) > IDEAL_HADITH_CHARS or not item["lecons"] or not textes.a_un_theme(item["title"], item["text"]):
                    reserve.append(item)  # correct, mais on cherche d'abord court et parlant
                    continue
                chosen.append(item)
                break
            if len(chosen) > i:
                break
        if len(chosen) <= i:
            if not reserve:
                break
            reserve.sort(key=lambda x: (not textes.a_un_theme(x["title"], x["text"]), not x["lecons"]))
            jour = [variete.theme(c["title"]) for c in chosen[-2:]]  # un autre sujet que dans la journée, si possible
            k = next((j for j, x in enumerate(reserve) if variete.theme(x["title"]) not in jour), 0)
            chosen.append(reserve.pop(k))
    if not chosen:
        raise RuntimeError("Aucun hadith trouvé")
    return chosen


def load_used(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else []


def save_used(path, used):
    Path(path).write_text(json.dumps(sorted(set(used)), indent=0))
