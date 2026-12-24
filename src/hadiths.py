"""Choix des hadiths du jour depuis HadeethEnc (hadiths authentiques, traduits et expliqués)."""
import json
import random
import re
import time
import unicodedata
from pathlib import Path

import requests

import textes

API = "https://hadeethenc.com/api/v1"
LANG = "fr"
MAX_HADITH_CHARS = 420      # au-delà, la vidéo dépasserait la minute
IDEAL_HADITH_CHARS = 280     # on préfère les hadiths courts, les longs servent de réserve
MIN_HADITH_CHARS = 40
EXPLANATION_CHARS = 240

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


def short_explanation(expl):
    """Garde les premières phrases de l'explication, sans dépasser EXPLANATION_CHARS."""
    expl = _clean(expl)
    sentences = re.split(r"(?<=[.!?])\s+", expl)
    out = ""
    for s in sentences:
        if len(out) + len(s) + 1 > EXPLANATION_CHARS:
            break
        out = (out + " " + s).strip()
    if not out:
        cut = expl[:EXPLANATION_CHARS]
        out = cut[: cut.rfind(" ")] + "…"
    return out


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


def pick(count, used_ids, seed=None):
    rng = random.Random(seed)
    cats = _categories()
    rng.shuffle(cats)
    chosen, reserve = [], []
    seen = set(used_ids)
    for cat in cats:
        try:
            ids = _list_ids(cat)
        except Exception:
            continue
        rng.shuffle(ids)
        essais = 0
        for hid in ids:
            if hid in seen:
                continue
            if essais >= 10:
                break
            essais += 1
            seen.add(hid)
            try:
                h = _get("hadeeths/one/", language=LANG, id=hid)
            except Exception:
                continue
            text = _clean(h.get("hadeeth"))
            srcs = sources_of(h.get("attribution"))
            if not srcs or not _is_authentic(h.get("grade")):
                continue
            if not (MIN_HADITH_CHARS <= len(text) <= MAX_HADITH_CHARS):
                continue
            title = _clean(h.get("title"))
            if not textes.adapte(title, text):
                continue
            item = {
                "id": hid,
                "title": _clean(h.get("title")),
                "text": text,
                "attribution": _clean(h.get("attribution")),
                "grade": _clean(h.get("grade")),
                "sources": srcs,
                "explanation": textes.lecon(h.get("hints"), short_explanation(h.get("explanation")), texte=text),
                "url": f"https://hadeethenc.com/fr/browse/hadith/{hid}",
            }
            if len(text) > IDEAL_HADITH_CHARS or not textes.a_un_theme(title, text):
                reserve.append(item)  # correct, mais on cherche d'abord court et parlant
                continue
            chosen.append(item)
            if len(chosen) == count:
                return chosen
            break  # un seul hadith par catégorie pour varier les thèmes
    reserve.sort(key=lambda x: len(x["text"]) > IDEAL_HADITH_CHARS)
    chosen += reserve[:count - len(chosen)]
    if len(chosen) < count:
        raise RuntimeError(f"Seulement {len(chosen)} hadiths trouvés")
    return chosen


def load_used(path):
    p = Path(path)
    return json.loads(p.read_text()) if p.exists() else []


def save_used(path, used):
    Path(path).write_text(json.dumps(sorted(set(used)), indent=0))
